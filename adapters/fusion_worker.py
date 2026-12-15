"""Build one recipe inside Autodesk Fusion and write down what happened.

adapters/fusion.py loads this file into Fusion's own Python, through Fusion's MCP server,
and then hands it one item at a time: the item's id and build recipe, nothing else. It
sees no expected value. It uses Fusion's public API (adsk.core and adsk.fusion) in a new
document for each item, set to direct modelling (no timeline), and closes the document
without saving it. A recipe with a step that needs a timeline (PARAMETRIC_OPS, or a
constrained sketch) keeps Fusion's default, a design with history; in one, a body or
construction geometry given by its shape is made in a base feature of its own.

Lengths. The recipe is in millimetres and Fusion's API in centimetres. Every length,
angle and factor a feature takes is passed as text with its unit ("0.05 mm", "2.86 deg"):
Fusion rounds a value given as a bare number to the precision it displays.

How each step is asked for (adapters/fusion.py lists the same in its notes):
  box, cylinder, cone, sphere, torus   the API's primitive bodies (TemporaryBRepManager),
                                       added to the design; join, cut and intersect are
                                       Fusion's Combine with the target. The torus is made
                                       at the origin about +z and moved into place (the
                                       API's torus ignores the centre it is given). Only
                                       when the job asks for it (--torus-revolve, a
                                       comparison) is a torus Fusion's Revolve of a circle
                                       a full turn
  extrude, revolve, sweep, loft        a sketch on a construction plane in the recipe's
                                       plane, then the feature, with its own join, cut or
                                       intersect operation on the target
  fillet, chamfer, shell, draft,       the features of those names on the picked edges or
  offset_face, delete_face, hole,      faces, tangent chains off; mirror, split, scale and
  mirror, split, scale, move           move of whole bodies
  pattern_linear, pattern_circular     composed: Fusion's pattern of a copy of the
                                       patterned step's tool body, then Combine of the
                                       copies with the target
  roundtrip                            Fusion's STEP export of the design, the document
                                       closed, and the file imported into a new document
  measure                              physical properties at very high accuracy (inertia),
                                       Interference, and Measure's minimum distance
  move_face                            unsupported: Fusion's API takes faces in Move but
                                       fails (parametric design) or takes Fusion down
                                       (direct modelling), on a plain box face as well
  vertex_chamfer                       unsupported: no feature cuts a corner off by a plane
  sheets                               Fusion's surface features: Extrude, Revolve and Sweep
                                       with isSolid false (an open chain of curves as an open
                                       profile), Loft (an open chain as a path), Patch of a
                                       sketch region; Thicken (symmetric: half the thickness to
                                       each side), Stitch at the recipe's 1e-5 mm, Trim by the
                                       tool's picked face (the sheet's cells that do not hold
                                       the kept point removed), Extend (natural) of the picked
                                       edge, Offset; the side of a thicken or an offset from the
                                       face's normal at the point (its evaluator)
  fillet_variable, full_round,         Fusion's variable-radius fillet (the start radius at the
  chamfer_angle                        end at `start`), full round fillet (middle face, one
                                       side face each side), distance-and-angle chamfer (built
                                       unflipped, then flipped if the distance is not on the
                                       picked face)
  constrained and offset profiles      the sketch's own dimensions and constraints (a design
                                       with history: only there do dimensions drive), a side
                                       not at its length afterwards refused; Fusion's sketch
                                       Offset of the polygon, whose own lines then are
                                       construction lines
  split_face, std_hole, pipe,          Split Face along a vector by sketched curves; the hole
  mesh_solid                           command with a size from Fusion's tables (an ISO
                                       clearance hole, a tapped hole with the thread not
                                       modelled); Pipe along sketch lines with the sketch's
                                       fillets at the bends (with history: in direct modelling
                                       Fusion's Pipe ends the process); a mesh body of the
                                       recipe's triangles made a solid by Mesh Convert (faceted)
  sheet_base, sheet_flange             sheet metal: a sheet metal component with a rule of the
                                       recipe's thickness, bend radius and K-factor, a base
                                       flange, edge flanges (height from the outer faces, bend
                                       inside), the flat pattern's top face for flat_area
  edit                                 a box or cylinder that is edited is Fusion's parametric
                                       one (a sketched rectangle or circle with driving
                                       dimensions, extruded); the edit sets those parameters
                                       and Fusion recomputes
  link, combine                        the linked part is built in a component of its own and
                                       the link is another occurrence of that component;
                                       Combine with the tools kept, the link's occurrence then
                                       hidden (a tool, not a body of the result)
  subdiv                               Form: the cage's faces added one by one (Add Face, next
                                       to those there, sharing their vertices), every edge
                                       creased, the form finished into a solid
  mate                                 each part in a component of its own; Fusion's assembly
                                       constraints (Align for concentric, flush and coincident;
                                       Angle about a face square to the axis), one set per pair
                                       of parts in the recipe's order, the fixed parts grounded
  roundtrip, save_reopen               STEP (in inches: the design's units set to inches,
                                       which Fusion's export ignores: unsupported) or IGES,
                                       and Fusion's own archive (.f3d, a local file), each
                                       imported into a new document
  measures                             as above, and BRepFace.area, BRepEdge.length, the volume
                                       of the body that holds a point, a face's curvature
                                       (SurfaceEvaluator), Fusion's STL export (measured by the
                                       adapter), the containment of points and the distance
                                       from a point (Measure), and the solids, voids and genus
                                       from the shells, faces, loops, edges and vertices
  not driven                           helix_sweep, undo, redo, frame, mold_split, lattice,
                                       move_face, vertex_chamfer (NO_COMMAND), and the
                                       measures in NO_MEASURE: each answers unsupported with
                                       the reason; IGES and configurations answer unsupported
                                       with Fusion's words where its licence forbids them

Every step built and then Fusion's physical properties of the bodies raised an error or
gave a volume that is not finite: the status unmeasured, with Fusion's words
(adapters/README.md); a stage whose volume Fusion cannot give is None among the stage
volumes.
"""
import json
import math
import os
import time
import traceback
from decimal import Decimal

import adsk.core
import adsk.fusion

APP = adsk.core.Application.get()
VH = adsk.fusion.CalculationAccuracy.VeryHighCalculationAccuracy
FO = adsk.fusion.FeatureOperations
EDGE = adsk.fusion.BRepEntityTypes.BRepEdgeEntityType
FACE = adsk.fusion.BRepEntityTypes.BRepFaceEntityType
AXES = {"+x": ("1", "0", "0"), "+y": ("0", "1", "0"), "+z": ("0", "0", "1")}
PROBE = 1e-4        # mm: the pieces of an edge split at the picked point are all taken
# steps Fusion's API has the means for that this worker does not drive (not written)
NOT_WRITTEN = {}
NO_COMMAND = {
    "vertex_chamfer": "Fusion has no feature that cuts a corner off by a plane",
    "helix_sweep": "Fusion's Coil is in its UI only: the API's CoilFeatures has no add, and a sketch has no helix",
    "frame": "Fusion has no frame (structural member) command",
    "mold_split": "Fusion has no mold command that splits a stock into core and cavity (its Parting Line Split "
                  "splits faces)",
    "lattice": "Fusion's Volumetric Lattice is in its UI only: the API's volumetric model takes a boundary body "
               "and no lattice",
    "undo": "Fusion's Undo is a command of its UI: the API has no undo, and a command it runs "
            "(CommandDefinition.execute) runs only after the script has ended",
    "redo": "Fusion's Redo is a command of its UI: the API has no redo, and a command it runs "
            "(CommandDefinition.execute) runs only after the script has ended",
    "move_face": "Fusion's API cannot move a face: its Move of faces fails in a parametric design "
                 "and ends the Fusion process in direct modelling",
}
# measures asked of the API's own query of the body (Build.ask_<name>), and those Fusion has no command for
ASKED = ("face_area", "edge_length", "volume_at", "curvature", "mesh", "flat_area")
NO_MEASURE = {
    "section": "Fusion's Section Analysis gives no area (its API holds only the cut plane and how it is shown)",
    "draft_angle": "Fusion's Draft Analysis gives no face's angle (its API holds only the pull and the colour bands)",
    "min_thickness": "Fusion has no thickness analysis",
    "undercut": "Fusion's Accessibility Analysis gives no count of faces (its API holds only the direction and "
                "how it is shown)",
    "cut_length": "Fusion has no frame or weldment command, so no cut list",
    "compare": "Fusion's Compare is a command of its UI only: the API has no compare and no volume of a difference",
    "short_edges": "Fusion has no model check that counts short edges",
}
SHEET_OPS = ("sheet_extrude", "sheet_revolve", "sheet_loft", "sheet_sweep", "sheet_patch", "sheet_offset")
CLEARANCE_FASTENER = "Hex Head Cap Screw ISO 4017"    # a plain-headed screw: a clearance hole and no more
THREAD_TYPE = "ISO Metric profile"
PLACEHOLDER = "0.123"       # mm: a standard hole's input diameter, which its table replaces
# steps that need a design with history (a timeline): Fusion's Pipe ends the Fusion process
# in direct modelling; sheet metal and configurations exist only with history; and a sketch
# of a constrained profile (observe), whose dimensions drive it only with history
PARAMETRIC_OPS = ("pipe", "sheet_base", "sheet_flange", "configurations", "edit", "link", "combine", "subdiv",
                  "mate")
OPERATION = {"new": FO.NewBodyFeatureOperation, "join": FO.JoinFeatureOperation,
             "cut": FO.CutFeatureOperation, "intersect": FO.IntersectFeatureOperation}


class Unsupported(Exception):
    pass


class Refused(Exception):
    pass


# ------------------------------------------------------------------ numbers and geometry
def D(s):
    return Decimal(str(s))


def cm(s):
    """A length in millimetres (a decimal string) in Fusion's centimetres."""
    return float(D(s) / 10)


def text(x):
    """A number as plain decimal text, with no exponent."""
    d = D(x) if isinstance(x, (str, Decimal)) else Decimal(repr(float(x)))
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s if s not in ("", "-", "-0") else "0"


def L(x):
    return adsk.core.ValueInput.createByString(text(x) + " mm")


def ANG(deg):
    return adsk.core.ValueInput.createByString(text(deg) + " deg")


def N(x):
    return adsk.core.ValueInput.createByString(text(x))


def axis_of(a):
    return AXES[a] if isinstance(a, str) else tuple(a)


def P(p):
    """A point given in millimetres (decimals) as Fusion's Point3D."""
    return adsk.core.Point3D.create(cm(p[0]), cm(p[1]), cm(p[2]))


def Vec(v):
    return adsk.core.Vector3D.create(float(D(v[0])), float(D(v[1])), float(D(v[2])))


def coll(xs):
    c = adsk.core.ObjectCollection.create()
    for x in xs:
        c.add(x)
    return c


def items(c):
    if c is None:
        return []
    return [c.item(i) for i in range(c.count)]


def dadd(a, b, k=Decimal(1)):
    return [D(a[i]) + D(b[i]) * k for i in range(3)]


def frame(pl):
    """A sketch plane's origin, x, y and normal, as decimals: y is normal x x."""
    o, x, n = [D(c) for c in pl["point"]], [D(c) for c in pl["x"]], [D(c) for c in pl["normal"]]
    y = [n[1] * x[2] - n[2] * x[1], n[2] * x[0] - n[0] * x[2], n[0] * x[1] - n[1] * x[0]]
    return o, x, y, n


def on(fr, u, v):
    """The point o + u x + v y of a frame, in millimetres (decimals)."""
    o, x, y = fr[0], fr[1], fr[2]
    u, v = D(u), D(v)
    return [o[i] + u * x[i] + v * y[i] for i in range(3)]


def fon(fr, u, v):
    """The same for float (u, v): an arc's middle point."""
    o, x, y = fr[0], fr[1], fr[2]
    return [float(o[i]) + u * float(x[i]) + v * float(y[i]) for i in range(3)]


def Pf(p):
    return adsk.core.Point3D.create(p[0] / 10.0, p[1] / 10.0, p[2] / 10.0)


# ------------------------------------------------------------------ one item in one document
class Build:
    def __init__(self, tmp, torus_by_revolve=False, parametric=False, edited=(), linked=()):
        self.tmp = tmp
        self.torus_by_revolve = torus_by_revolve
        self.parametric = parametric
        self.edited = set(edited)     # the names of steps a later edit step changes
        self.params = {}              # name -> the parameters an edit of it sets
        self.linked = set(linked)     # parts a link step copies: each is built in a component of its own
        self.parts = {}               # such a part's name -> the occurrence of its component
        self.copies = {}              # a link step's name -> the occurrence it added
        self.hidden = set()           # occurrences hidden after use as a tool: not bodies of the result
        self.occ = None      # the occurrence whose component the steps work in (sheet metal), else the root
        self.docs = []
        self.new_document()
        self.names = {}      # recipe name -> [BRepBody]
        self.tools = {}      # recipe step name -> (mode, target, a copy of its tool body)
        self.filed = False

    def new_document(self):
        doc = APP.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        self.docs.append(doc)
        self.doc = doc
        self.design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        if not self.parametric:
            self.design.designType = adsk.fusion.DesignTypes.DirectDesignType
        self.root = self.design.rootComponent
        self.feats = self.root.features

    def add_body(self, temp):
        """A temporary body added to the design: directly, or in a design with history in a
        base feature of its own."""
        if not self.parametric:
            return self.root.bRepBodies.add(temp)
        before = {b.entityToken for b in items(self.root.bRepBodies)}
        bf = self.feats.baseFeatures.add()
        bf.startEdit()
        self.root.bRepBodies.add(temp, bf)
        bf.finishEdit()
        made = [b for b in items(self.root.bRepBodies) if b.entityToken not in before]
        if len(made) != 1:
            raise Refused("the base feature holds %d bodies" % len(made))
        return made[0]

    def close(self):
        for doc in self.docs:
            try:
                if doc.isValid:
                    doc.close(False)
            except Exception:  # noqa: BLE001
                pass

    # ---- bodies
    def all_bodies(self):
        """Every body in the design, those of components included (a STEP file read back
        may put them there), in the design's own frame."""
        out = items(self.root.bRepBodies)
        for occ in items(self.root.allOccurrences):
            if self.hidden and occ.fullPathName in self.hidden:
                continue
            out += items(occ.bRepBodies)
        return out

    def claim(self, name):
        """After a step that made or changed `name`: its bodies are every body that no
        other name holds."""
        others = set()
        for k, bs in self.names.items():
            if k != name:
                others |= {b.entityToken for b in bs if b.isValid}
        self.names[name] = [b for b in items(self.root.bRepBodies) if b.entityToken not in others]

    def of(self, name):
        bs = [b for b in self.names.get(name, []) if b.isValid]
        return bs

    def total(self):
        """The volume of every solid body, as the observation measures it; None where Fusion
        cannot measure them (the observation then says so, as unmeasured)."""
        try:
            return sum(b.getPhysicalProperties(VH).volume for b in self.all_bodies() if b.isSolid) * 1000.0
        except RuntimeError:
            return None

    # ---- picks
    def picks(self, kind, name, picks):
        """The entities the points pick on the bodies of `name`: for each point the nearest
        one within a quarter of its margin, and for an edge also any other no more than
        PROBE farther (the pieces of an edge split at the point). Not every entity within
        the margin: a margin can be wider than the gap to a neighbouring entity, and a
        program that picks the nearest entity is what the margin is written for."""
        mine = {b.entityToken for b in self.of(name)}
        out = []
        for pk in picks:
            p = P(pk["point"])
            tol = max(1e-9, float(D(pk["margin"]) / 4))
            found = items(self.root.findBRepUsingPoint(p, EDGE if kind == "edge" else FACE, tol / 10.0, True))
            got = []
            for e in found:
                if e.body.entityToken not in mine:
                    continue
                if self.occ is None:
                    d = APP.measureManager.measureMinimumDistance(e, p).value * 10.0
                else:
                    # in a component of an occurrence (sheet metal, a mated part) Measure takes the
                    # entity in the design's context, and the point where the occurrence puts it
                    q = p.copy()
                    q.transformBy(self.occ.transform2)
                    d = APP.measureManager.measureMinimumDistance(e.createForAssemblyContext(self.occ), q).value * 10.0
                if d <= tol:
                    got.append((d, e))
            if not got:
                raise Refused("no %s at the picked point %s" % (kind, json.dumps(pk["point"])))
            got.sort(key=lambda g: g[0])
            chosen = [e for d, e in got if d <= got[0][0] + PROBE] if kind == "edge" else [got[0][1]]
            for e in chosen:
                if not any(e == o for o in out):
                    out.append(e)
        return out

    # ---- construction geometry (in a design with history, inside a base feature: a plane,
    # axis or point given by its geometry is allowed only there)
    def construct(self, coll_, setter, geometry):
        ci = coll_.createInput()
        getattr(ci, setter)(geometry)
        if not self.parametric:
            return coll_.add(ci)
        bf = self.feats.baseFeatures.add()
        bf.startEdit()
        made = coll_.add(ci)
        bf.finishEdit()
        return made

    def cplane(self, point, normal):
        return self.construct(self.root.constructionPlanes, "setByPlane", adsk.core.Plane.create(P(point), Vec(normal)))

    def caxis(self, point, direction):
        return self.construct(self.root.constructionAxes, "setByLine",
                              adsk.core.InfiniteLine3D.create(P(point), Vec(direction)))

    def cpoint(self, point):
        return self.construct(self.root.constructionPoints, "setByPoint", P(point))

    # ---- sketches
    def sketch(self, pl):
        """A sketch on a construction plane through the recipe plane's point, square to its
        normal. Points are given in the design's frame and turned into the sketch's."""
        fr = frame(pl)
        sk = self.root.sketches.add(self.cplane(pl["point"], pl["normal"]))
        return sk, fr

    def profile(self, pl, prof):
        sk, fr = self.sketch(pl)
        draw(sk, fr, prof)
        profs = items(sk.profiles)
        if len(profs) != 1:
            raise Refused("the sketch of the profile has %d regions" % len(profs))
        return sk, profs[0]

    # ---- the steps
    def step(self, st):
        op = st["op"]
        if op in NO_COMMAND:
            raise Unsupported(NO_COMMAND[op])
        fn = getattr(self, "op_" + op, None)
        if fn is None and op in NOT_WRITTEN:
            raise Unsupported("the worker does not drive %s for %r" % (NOT_WRITTEN[op], op))
        if fn is None:
            raise Unsupported("no Fusion command for %r" % op)
        part = self.part_of(st)
        if part is None:
            return fn(st)
        # a step of a part that is linked: done in the part's own component
        occ = self.parts.get(part)
        if occ is None:
            occ = self.design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            occ.component.name = part
            self.parts[part] = occ
        top = (self.root, self.feats)
        self.root, self.feats = occ.component, occ.component.features
        try:
            return fn(st)
        finally:
            self.root, self.feats = top

    def part_of(self, st):
        """The linked part a step makes or changes, or None."""
        if not self.linked:
            return None
        for key in ("name", "target", "body"):
            n = st.get(key)
            if n in self.linked and (key != "name" or st.get("mode", "new") == "new"):
                return n
        return None

    # primitives
    def primitive(self, st):
        tbm = adsk.fusion.TemporaryBRepManager.get()
        op = st["op"]
        if op == "box":
            mn, sz = [D(c) for c in st["min"]], [D(c) for c in st["size"]]
            c = [mn[i] + sz[i] / 2 for i in range(3)]
            obb = adsk.core.OrientedBoundingBox3D.create(P(c), adsk.core.Vector3D.create(1, 0, 0),
                                                         adsk.core.Vector3D.create(0, 1, 0),
                                                         cm(sz[0]), cm(sz[1]), cm(sz[2]))
            return tbm.createBox(obb)
        if op == "cylinder":
            top = dadd(st["base"], axis_of(st["axis"]), D(st["h"]))
            return tbm.createCylinderOrCone(P(st["base"]), cm(st["r"]), P(top), cm(st["r"]))
        if op == "cone":
            top = dadd(st["base"], axis_of(st["axis"]), D(st["h"]))
            return tbm.createCylinderOrCone(P(st["base"]), cm(st["r0"]), P(top), cm(st["r1"]))
        if op == "sphere":
            return tbm.createSphere(P(st["center"]), cm(st["r"]))
        if op == "torus":
            # createTorus makes the torus about the world origin whatever centre it is given
            # (the body's torus surface, box and centre of mass are all there), so it is
            # made at the origin about +z and moved into place with a transform.
            body = tbm.createTorus(adsk.core.Point3D.create(0, 0, 0), adsk.core.Vector3D.create(0, 0, 1),
                                   cm(st["R"]), cm(st["r"]))
            if body is None:
                return None
            a = [float(D(c)) for c in axis_of(st["axis"])]
            n = math.sqrt(sum(c * c for c in a))
            a = [c / n for c in a]
            if a == [0.0, 0.0, 1.0]:
                x, y = [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]
            else:
                k = min(range(3), key=lambda i: abs(a[i]))
                x = [(1.0 if i == k else 0.0) - a[k] * a[i] for i in range(3)]
                xn = math.sqrt(sum(c * c for c in x))
                x = [c / xn for c in x]
                y = [a[1] * x[2] - a[2] * x[1], a[2] * x[0] - a[0] * x[2], a[0] * x[1] - a[1] * x[0]]
            m = adsk.core.Matrix3D.create()
            m.setWithCoordinateSystem(P(st["center"]), adsk.core.Vector3D.create(*x), adsk.core.Vector3D.create(*y),
                                      adsk.core.Vector3D.create(*a))
            if not tbm.transform(body, m):
                raise Refused("Fusion did not move the torus into place")
            return body
        raise Unsupported("no primitive %r" % op)

    def torus(self, st):
        """A torus as Fusion's Revolve of a circle a full turn about the axis, used only
        when the job asks for it ("torus": "revolve", the adapter's --torus-revolve): a
        comparison with the API's torus body, which is what a torus step otherwise is."""
        a = [D(c) for c in axis_of(st["axis"])]
        fa = [float(c) for c in a]
        k = min(range(3), key=lambda i: abs(fa[i]))           # the world axis least along the torus's
        u = [Decimal(1) if i == k else Decimal(0) for i in range(3)]
        dot = sum(u[i] * a[i] for i in range(3)) / sum(c * c for c in a)
        u = [u[i] - dot * a[i] for i in range(3)]
        un = Decimal(math.sqrt(float(sum(c * c for c in u))))
        if any(c not in (0, 1, -1) for c in u) or un != 1:
            u = [c / un for c in u]
        n = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]]
        c0 = [D(c) for c in st["center"]]
        sk = self.root.sketches.add(self.cplane(c0, n))
        sk.sketchCurves.sketchCircles.addByCenterRadius(model_to_sketch(sk, dadd(c0, u, D(st["R"]))), cm(st["r"]))
        profs = items(sk.profiles)
        if len(profs) != 1:
            raise Refused("the sketch of the torus's section has %d regions" % len(profs))
        rf = self.feats.revolveFeatures
        ins = rf.createInput(profs[0], self.caxis(c0, a), FO.NewBodyFeatureOperation)
        ins.setAngleExtent(False, ANG(360))
        before = {b.entityToken for b in items(self.root.bRepBodies)}
        rf.add(ins)
        made = [b for b in items(self.root.bRepBodies) if b.entityToken not in before]
        if len(made) != 1:
            raise Refused("the revolve of the torus's section made %d bodies" % len(made))
        return made[0]

    def drawn_box(self, st):
        """A box that a later step edits, as Fusion's parametric block (the API has no Box
        feature: BoxFeatures has no add): a rectangle sketched on the plane z = min z, its
        corner fixed and its sides driven by two dimensions, extruded by the height; the
        dimensions and the extent are the parameters an edit sets."""
        if st["mode"] != "new":
            raise Unsupported("an edit of a box that is %s with another body (not written)" % st["mode"])
        mn, sz = [D(c) for c in st["min"]], [D(c) for c in st["size"]]
        if mn[2] == 0:
            plane = self.root.xYConstructionPlane
        else:
            ci = self.root.constructionPlanes.createInput()
            ci.setByOffset(self.root.xYConstructionPlane, L(mn[2]))
            plane = self.root.constructionPlanes.add(ci)
        sk = self.root.sketches.add(plane)
        a = sk.modelToSketchSpace(P([mn[0], mn[1], mn[2]]))
        b = sk.modelToSketchSpace(P([mn[0] + sz[0], mn[1] + sz[1], mn[2]]))
        lines = sk.sketchCurves.sketchLines.addTwoPointRectangle(a, b)
        corner = [ln.startSketchPoint for ln in items(lines) if _near(ln.startSketchPoint, a)]
        if not corner:
            raise Refused("the sketched rectangle has no corner at the box's min")
        corner[0].isFixed = True
        dims = sk.sketchDimensions
        o = adsk.fusion.DimensionOrientations
        params = {}
        for ln in items(lines):
            p, q = ln.startSketchPoint.geometry, ln.endSketchPoint.geometry
            along_x = abs(q.x - p.x) > abs(q.y - p.y)
            key = "w" if along_x else "d"
            if key in params:
                continue
            text_at = adsk.core.Point3D.create((p.x + q.x) / 2 + 0.3, (p.y + q.y) / 2 + 0.3, 0)
            way = o.HorizontalDimensionOrientation if along_x else o.VerticalDimensionOrientation
            dim = dims.addDistanceDimension(ln.startSketchPoint, ln.endSketchPoint, way, text_at, True)
            params[key] = dim.parameter
        ef = self.feats.extrudeFeatures
        ins = ef.createInput(sk.profiles.item(0), FO.NewBodyFeatureOperation)
        ins.setDistanceExtent(False, L(sz[2]))
        ext = healthy(ef.add(ins))
        params["h"] = ext.extentOne.distance
        params["w"].expression = text(sz[0]) + " mm"
        params["d"].expression = text(sz[1]) + " mm"
        self.params[st["name"]] = params
        self.claim(st["name"])

    def drawn_cylinder(self, st):
        """A cylinder along +z that a later step edits, as Fusion's parametric one: a circle
        sketched on the plane z = base z, its centre fixed and its diameter driven by a
        dimension, extruded by the height, new or with the step's own join, cut or
        intersect on the target; the diameter and the extent are what an edit sets."""
        if st["op"] != "cylinder" or st["axis"] != "+z":
            raise Unsupported("an edit of a %s along %s (not written)" % (st["op"], st.get("axis")))
        base = [D(c) for c in st["base"]]
        if base[2] == 0:
            plane = self.root.xYConstructionPlane
        else:
            ci = self.root.constructionPlanes.createInput()
            ci.setByOffset(self.root.xYConstructionPlane, L(base[2]))
            plane = self.root.constructionPlanes.add(ci)
        sk = self.root.sketches.add(plane)
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P(base)), cm(st["r"]))
        c.centerSketchPoint.isFixed = True
        g = c.centerSketchPoint.geometry
        text_at = adsk.core.Point3D.create(g.x + cm(st["r"]) * 1.5, g.y, 0)
        dim = sk.sketchDimensions.addDiameterDimension(c, text_at, True)
        mode = st["mode"]
        ef = self.feats.extrudeFeatures
        ins = ef.createInput(sk.profiles.item(0), OPERATION[mode])
        ins.setDistanceExtent(False, L(st["h"]))
        if mode != "new":
            ins.participantBodies = self.of(st["target"])
        ext = healthy(ef.add(ins))
        dim.parameter.expression = text(2 * D(st["r"])) + " mm"
        self.params[st["name"]] = {"diameter": dim.parameter, "extent": ext.extentOne.distance}
        self.claim(st["name"] if mode == "new" else st["target"])

    def op_edit(self, st):
        """An edit of a step's parameters, and Fusion's recompute of every later feature:
        a box's size is its block's two dimensions and extent (drawn_box), a cylinder's
        radius and height its circle's diameter and extent (drawn_cylinder). A feature the
        recompute fails is a refusal in Fusion's words."""
        params = self.params.get(st["step"])
        if params is None:
            raise Unsupported("an edit of a step that is not a box or a cylinder (not written)")
        for k, v in st["set"].items():
            if k == "size" and "w" in params:
                params["w"].expression = text(v[0]) + " mm"
                params["d"].expression = text(v[1]) + " mm"
                params["h"].expression = text(v[2]) + " mm"
            elif k == "r" and "diameter" in params:
                params["diameter"].expression = text(2 * D(v)) + " mm"
            elif k == "h" and "extent" in params:
                params["extent"].expression = text(v) + " mm"
            else:
                raise Unsupported("an edit of %r (not written)" % k)
        for t in items(self.design.timeline):
            ent = t.entity
            if getattr(ent, "healthState", None) == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
                raise Refused("Fusion marked %s failed after the edit: %s"
                              % (t.name, " ".join((ent.errorOrWarningMessage or "(no message)").split())))
        for k in list(self.names):
            self.names[k] = [b for b in self.names[k] if b.isValid]

    def op_subdiv(self, st):
        """Fusion's Form: a T-spline body of the recipe's cage, built face by face with the
        T-spline manager's Add Face, each face added next to those already there (a corner
        already made is passed as its vertex, so the faces share it), every edge creased,
        and the form finished, which makes Fusion's own solid of it."""
        if st["mode"] != "new":
            raise Unsupported("a subdivision body that is %s with another (not written)" % st["mode"])
        if st.get("crease") != "all":
            raise Unsupported("a cage creased other than on every edge (not written)")
        verts, faces = st["vertices"], st["faces"]
        form = self.feats.formFeatures.add()
        if not form.startEdit():
            raise Refused("Fusion did not open the form for editing")
        mgr = form.tSplineManager
        made = {}           # cage vertex -> Fusion's T-spline vertex
        edges = set()
        left = list(range(len(faces)))
        while left:
            # the next face shares an edge with the faces there (Add Face cannot bridge two bodies)
            nxt = left[0] if not edges else next(
                (k for k in left if any(frozenset((faces[k][j], faces[k][(j + 1) % len(faces[k])])) in edges
                                        for j in range(len(faces[k])))), None)
            if nxt is None:
                raise Refused("the cage's faces are not connected by edges")
            left.remove(nxt)
            face = faces[nxt]
            f = mgr.addFace(adsk.fusion.FormAddFaceInput.create([made.get(i) or P(verts[i]) for i in face]))
            if f is None:
                raise Refused("Fusion's Add Face made no face for %s" % json.dumps(face))
            for v in f.vertices:
                g = v.geometry
                for i in face:
                    if g.distanceTo(P(verts[i])) < 1e-9:
                        made[i] = v
            edges |= {frozenset((face[j], face[(j + 1) % len(face)])) for j in range(len(face))}
        if form.tSplineBodies.count != 1:
            raise Refused("the cage made %d T-spline bodies" % form.tSplineBodies.count)
        for e in items(form.tSplineBodies.item(0).edges):
            e.isCreased = True
        if not form.finishEdit():
            raise Refused("Fusion did not finish the form")
        self.claim(st["name"])

    # ---- assembly by mates
    def part_face(self, side):
        """A rule's picked face of a part built in a component of its own, picked in the
        component (where the part was built: the rule's point is given there) and passed
        through the part's occurrence, so in the design's frame wherever the part is now."""
        occ = self.parts.get(side["body"])
        if occ is None:
            raise Refused("the part %r has no component of its own" % side["body"])
        top = (self.root, self.feats, self.occ)
        self.root, self.feats, self.occ = occ.component, occ.component.features, occ
        try:
            face = self.picks("face", side["body"], [side["face"]])[0]
        finally:
            self.root, self.feats, self.occ = top
        return face, face.createForAssemblyContext(occ)

    def square_face(self, name, axis):
        """A planar face of the part square to the axis (as the part was built), and whether
        its normal points against the axis."""
        a = Vec(axis)
        a.normalize()
        back = None
        for b in self.of(name):
            for f in items(b.faces):
                if not isinstance(f.geometry, adsk.core.Plane):
                    continue
                ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                if not ok:
                    continue
                n.normalize()
                c = n.dotProduct(a)
                if c > 1 - 1e-9:
                    return f.createForAssemblyContext(self.parts[name]), False
                if c < -1 + 1e-9 and back is None:
                    back = f.createForAssemblyContext(self.parts[name])
        if back is None:
            raise Refused("no planar face of %s is square to the angle's axis" % name)
        return back, True

    def op_mate(self, st):
        """Fusion's assembly constraints (its Constrain command; a preview in its API). Each
        part was built in a component of its own; the fixed ones are grounded; each run of
        rules between the same two parts is one constraint set, solved when it is added:
        concentric is an Align of the two round faces, their axes the same way round as
        built unless they were built opposed; flush an Align of the two planar faces, which
        unflipped puts their normals the same way, the second face `offset` along the first
        one's normal; coincident the same Align flipped (the normals opposed); angle an Angle
        from the first face to the second, measured about a face of the second part square to
        the axis by the right-hand rule. A set Fusion cannot solve is refused in its words."""
        for n in st["fixed"]:
            if n not in self.parts:
                raise Refused("the part %r has no component of its own" % n)
            self.parts[n].isGrounded = True
        sets = self.design.rootComponent.assemblyConstraintSets
        rules = st["rules"]
        k = 0
        while k < len(rules):
            pair = (rules[k]["a"]["body"], rules[k]["b"]["body"])
            inp = sets.createInput()
            defs = inp.assemblyConstraintDefinitions
            while k < len(rules) and (rules[k]["a"]["body"], rules[k]["b"]["body"]) == pair:
                r = rules[k]
                k += 1
                (na, fa), (nb, fb) = self.part_face(r["a"]), self.part_face(r["b"])
                t = r["type"]
                if t in ("concentric", "flush", "coincident"):
                    d = defs.addAlign(fa, fb, L(r.get("offset", "0")))
                    if t == "coincident":
                        d.isFlipped = True
                    elif t == "concentric":
                        ga, gb = fa.geometry, fb.geometry
                        if not (isinstance(ga, adsk.core.Cylinder) and isinstance(gb, adsk.core.Cylinder)):
                            raise Refused("a concentric rule's faces are not both cylinders")
                        if ga.axis.dotProduct(gb.axis) < 0:
                            d.isFlipped = True
                elif t == "angle":
                    deg = math.degrees(math.atan2(float(D(r["sin"])), float(D(r["cos"]))))
                    d = defs.addAngle(fa, fb, ANG(deg))
                    ref, against = self.square_face(r["b"]["body"], r["axis"])
                    d.angleReferenceEntity = ref
                    if against:
                        d.isFlipped = True
                else:
                    raise Unsupported("a %r mate rule (not written)" % t)
            s = sets.add(inp)
            if s is None:
                raise Refused("Fusion made no constraint set between %s and %s" % pair)
            if s.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                raise Refused("Fusion could not solve the rules between %s and %s: %s"
                              % (pair[0], pair[1], " ".join((s.errorOrWarningMessage or "(no message)").split())))
        for n, occ in self.parts.items():
            self.names[n] = items(occ.bRepBodies)

    def op_link(self, st):
        """A linked copy of a part: another occurrence of the part's own component (what
        Fusion's paste of an occurrence makes), in place. It is that component wherever it
        is, so it follows every change to the part."""
        occ = self.parts.get(st["source"])
        if occ is None or not self.of(st["source"]):
            raise Refused("the part %r has no component of its own" % st["source"])
        copy = self.design.rootComponent.occurrences.addExistingComponent(occ.component, adsk.core.Matrix3D.create())
        self.copies[st["name"]] = copy
        self.names[st["name"]] = items(copy.bRepBodies)

    def op_combine(self, st):
        """Fusion's Combine of the target with the tool's bodies, with tools kept: a linked
        copy is a body of the part's own component, and a combine that used it up would take
        it from the part as well. The copy's occurrence is hidden after, a tool and not a
        body of the result."""
        targets, tools = self.of(st["target"]), self.of(st["tool"])
        if len(targets) != 1 or not tools:
            raise Refused("a combine of %d target bodies with %d tool bodies" % (len(targets), len(tools)))
        cf = self.feats.combineFeatures
        ins = cf.createInput(targets[0], coll(tools))
        ins.operation = OPERATION[st["mode"]]
        ins.isKeepToolBodies = True
        healthy(cf.add(ins))
        copy = self.copies.get(st["tool"])
        if copy is not None:
            copy.isLightBulbOn = False
            self.hidden.add(copy.fullPathName)
        self.claim(st["target"])

    def shape(self, st):
        name, mode = st["name"], st["mode"]
        if name in self.edited and self.parametric:
            return self.drawn_box(st) if st["op"] == "box" else self.drawn_cylinder(st)
        if st["op"] == "torus" and self.torus_by_revolve:
            body = self.torus(st)
        else:
            temp = self.primitive(st)
            if temp is None:
                raise Refused("Fusion made no %s body" % st["op"])
            body = self.add_body(temp)
        if mode == "new":
            self.claim(name)
            return
        self.tools[name] = (mode, st["target"], adsk.fusion.TemporaryBRepManager.get().copy(body))
        self.combine(mode, st["target"], [body])

    op_box = op_cylinder = op_cone = op_sphere = op_torus = shape

    def combine(self, mode, target, tools):
        """Fusion's Combine of the target's bodies with the tool bodies; the tools are used up."""
        bodies = self.of(target)
        if not bodies:
            # nothing to combine with: a union is the tools, a cut or a common is nothing
            if mode == "join":
                self.claim(target)
            else:
                for t in tools:
                    t.deleteMe()
                self.names[target] = []
            return
        cf = self.feats.combineFeatures
        if mode == "join":
            ci = cf.createInput(bodies[0], coll(bodies[1:] + tools))
            ci.operation = FO.JoinFeatureOperation
            ci.isKeepToolBodies = False
            cf.add(ci)
        else:
            for k, b in enumerate(bodies):
                ci = cf.createInput(b, coll(tools))
                ci.operation = OPERATION[mode]
                ci.isKeepToolBodies = k < len(bodies) - 1
                cf.add(ci)
        self.claim(target)

    # sketched features
    def finish_sketched(self, st, fin, ins):
        mode = st["mode"]
        if mode != "new":
            ins.participantBodies = self.of(st["target"])
        fin.add(ins)
        self.claim(st["name"] if mode == "new" else st["target"])

    def op_extrude(self, st):
        sk, prof = self.profile(st["plane"], st["profile"])
        d1, d2 = D(st["d1"]), D(st["d2"])
        # which way Fusion's positive extent points: along the sketch's own normal
        n = Vec(st["plane"]["normal"])
        sn = sk.xDirection.crossProduct(sk.yDirection)
        if sn.dotProduct(n) < 0:
            d1, d2 = d2, d1
        ef = self.feats.extrudeFeatures
        ins = ef.createInput(prof, OPERATION[st["mode"]])
        taper = ANG(math.degrees(math.atan(float(D(st["taper"]))))) if "taper" in st else ANG(0)
        Dist = adsk.fusion.DistanceExtentDefinition
        Dir = adsk.fusion.ExtentDirections
        if d1 > 0 and d2 > 0:
            ins.setTwoSidesExtent(Dist.create(L(d1)), Dist.create(L(d2)), taper, taper)
        elif d2 > 0:
            ins.setOneSideExtent(Dist.create(L(d2)), Dir.NegativeExtentDirection, taper)
        else:
            ins.setOneSideExtent(Dist.create(L(d1)), Dir.PositiveExtentDirection, taper)
        self.finish_sketched(st, ef, ins)

    def op_revolve(self, st):
        sk, prof = self.profile(st["plane"], st["profile"])
        ax = self.caxis(st["axis"]["point"], st["axis"]["dir"])
        rf = self.feats.revolveFeatures
        ins = rf.createInput(prof, ax, OPERATION[st["mode"]])
        ins.setAngleExtent(False, ANG(st["angle"]))
        self.finish_sketched(st, rf, ins)

    def chain(self, sk, fr, path):
        """An open chain of lines and arcs drawn in the sketch: (its curves, the tangent at its start)."""
        curves, tangent = [], None
        at = [D(c) for c in path["start"]]
        start_pt = None
        prev_end = None
        for seg in path["segments"]:
            to = [D(c) for c in seg["to"]]
            a = prev_end if prev_end is not None else model_to_sketch(sk, on(fr, at[0], at[1]))
            if seg["kind"] == "line":
                b = model_to_sketch(sk, on(fr, to[0], to[1]))
                if start_pt is not None and to == [D(c) for c in path["start"]]:
                    b = start_pt
                c = sk.sketchCurves.sketchLines.addByTwoPoints(a, b)
                t = [float(to[0] - at[0]), float(to[1] - at[1])]
            else:
                cc = [float(D(c)) for c in seg["center"]]
                left = seg["turn"] == "left"
                fa, ft = [float(at[0]), float(at[1])], [float(to[0]), float(to[1])]
                r = math.hypot(fa[0] - cc[0], fa[1] - cc[1])
                a0 = math.atan2(fa[1] - cc[1], fa[0] - cc[0])
                a1 = math.atan2(ft[1] - cc[1], ft[0] - cc[0])
                if left and a1 <= a0:
                    a1 += 2 * math.pi
                if not left and a1 >= a0:
                    a1 -= 2 * math.pi
                if abs(ft[0] - fa[0]) + abs(ft[1] - fa[1]) < 1e-12 * max(r, 1e-300):
                    raise Unsupported("a path that is a whole circle")
                am = (a0 + a1) / 2
                mid = model_to_sketch(sk, fon(fr, cc[0] + r * math.cos(am), cc[1] + r * math.sin(am)), floats=True)
                b = model_to_sketch(sk, on(fr, to[0], to[1]))
                if start_pt is not None and to == [D(c) for c in path["start"]]:
                    b = start_pt
                c = sk.sketchCurves.sketchArcs.addByThreePoints(a, mid, b)
                t = [cc[1] - fa[1], fa[0] - cc[0]] if left else [fa[1] - cc[1], cc[0] - fa[0]]
            if start_pt is None:
                start_pt = c.startSketchPoint if _near(c.startSketchPoint, a) else c.endSketchPoint
            prev_end = c.endSketchPoint if not _near(c.endSketchPoint, a) else c.startSketchPoint
            tangent = tangent or t
            curves.append(c)
            at = to
        return curves, tangent

    def op_sweep(self, st):
        path, sec = st["path"], st["section"]
        sk, fr = self.sketch(path["plane"])
        curves, tangent = self.chain(sk, fr, path)
        pth = self.feats.createPath(coll(curves), False)
        # the section: on the plane through the start of the path, square to it; for a
        # rectangle w across the path in its plane, h along the plane's normal
        ln = math.hypot(*tangent)
        tu = [tangent[0] / ln, tangent[1] / ln]
        o, x, y, n = fr
        tdir = [tu[0] * float(x[i]) + tu[1] * float(y[i]) for i in range(3)]
        start = on(fr, path["start"][0], path["start"][1])
        ci = self.root.constructionPlanes.createInput()
        ci.setByPlane(adsk.core.Plane.create(P(start), adsk.core.Vector3D.create(*tdir)))
        ssk = self.root.sketches.add(self.root.constructionPlanes.add(ci))
        center = model_to_sketch(ssk, start)
        kind = sec["kind"]
        if kind in ("disc", "ring"):
            ssk.sketchCurves.sketchCircles.addByCenterRadius(center, cm(sec["r"]))
            if kind == "ring":
                ssk.sketchCurves.sketchCircles.addByCenterRadius(center, cm(D(sec["r"]) - D(sec["t"])))
        elif kind == "rect":
            nn = [float(c) for c in n]
            across = [nn[1] * tdir[2] - nn[2] * tdir[1], nn[2] * tdir[0] - nn[0] * tdir[2], nn[0] * tdir[1] - nn[1] * tdir[0]]
            w, h = float(D(sec["w"])) / 2, float(D(sec["h"])) / 2
            s0 = [float(c) for c in start]
            corners = [[s0[i] + across[i] * a + nn[i] * b for i in range(3)] for a, b in ((-w, -h), (w, -h), (w, h), (-w, h))]
            polygon(ssk, [model_to_sketch(ssk, q, floats=True) for q in corners])
        else:
            raise Unsupported("a sweep of a %s section" % kind)
        profs = items(ssk.profiles)
        if kind == "ring":
            profs = [p for p in profs if p.profileLoops.count == 2]
        if len(profs) != 1:
            raise Refused("the sketch of the section has %d regions" % len(profs))
        sf = self.feats.sweepFeatures
        ins = sf.createInput(profs[0], pth, OPERATION[st["mode"]])
        ins.orientation = adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType
        self.finish_sketched(st, sf, ins)

    def op_loft(self, st):
        lf = self.feats.loftFeatures
        ins = lf.createInput(OPERATION[st["mode"]])
        for sec in st["sections"]:
            if "apex" in sec:
                q = sec["apex"]["point"]
                sk = self.root.sketches.add(self.cplane(q, ("0", "0", "1")))
                ins.loftSections.add(sk.sketchPoints.add(model_to_sketch(sk, [D(c) for c in q])))
            else:
                _, prof = self.profile(sec["plane"], sec["profile"])
                ins.loftSections.add(prof)
        self.finish_sketched(st, lf, ins)

    # sheets (surface bodies): not counted, measured nor checked at the end
    def curve_profile(self, pl, curve):
        """A sheet's curve as (its sketch, a profile): a closed one's region, an open chain's
        open profile (which has no parent sketch of its own)."""
        if curve.get("kind") != "path":
            return self.profile(pl, curve)
        sk, fr = self.sketch(pl)
        curves, _ = self.chain(sk, fr, curve)
        return sk, self.root.createOpenProfile(coll(curves), False)

    def new_sheet(self, name, fin, ins):
        ins.isSolid = False
        fin.add(ins)
        self.claim(name)

    def op_sheet_extrude(self, st):
        sk, prof = self.curve_profile(st["plane"], st["curve"])
        d1, d2 = D(st["d1"]), D(st["d2"])
        if sk.xDirection.crossProduct(sk.yDirection).dotProduct(Vec(st["plane"]["normal"])) < 0:
            d1, d2 = d2, d1
        ef = self.feats.extrudeFeatures
        ins = ef.createInput(prof, FO.NewBodyFeatureOperation)
        Dist, Dir = adsk.fusion.DistanceExtentDefinition, adsk.fusion.ExtentDirections
        if d1 > 0 and d2 > 0:
            ins.setTwoSidesExtent(Dist.create(L(d1)), Dist.create(L(d2)), ANG(0), ANG(0))
        elif d2 > 0:
            ins.setOneSideExtent(Dist.create(L(d2)), Dir.NegativeExtentDirection, ANG(0))
        else:
            ins.setOneSideExtent(Dist.create(L(d1)), Dir.PositiveExtentDirection, ANG(0))
        self.new_sheet(st["name"], ef, ins)

    def op_sheet_revolve(self, st):
        _, prof = self.curve_profile(st["plane"], st["curve"])
        rf = self.feats.revolveFeatures
        ins = rf.createInput(prof, self.caxis(st["axis"]["point"], st["axis"]["dir"]), FO.NewBodyFeatureOperation)
        ins.setAngleExtent(False, ANG(st["angle"]))
        self.new_sheet(st["name"], rf, ins)

    def op_sheet_loft(self, st):
        lf = self.feats.loftFeatures
        ins = lf.createInput(FO.NewBodyFeatureOperation)
        for sec in st["sections"]:
            if "apex" in sec:
                q = sec["apex"]["point"]
                sk = self.root.sketches.add(self.cplane(q, ("0", "0", "1")))
                ins.loftSections.add(sk.sketchPoints.add(model_to_sketch(sk, [D(c) for c in q])))
            elif sec["curve"].get("kind") == "path":
                # an open section is a path of the chain's curves (a loft takes no open profile)
                sk, fr = self.sketch(sec["plane"])
                curves, _ = self.chain(sk, fr, sec["curve"])
                ins.loftSections.add(self.feats.createPath(coll(curves), False))
            else:
                ins.loftSections.add(self.curve_profile(sec["plane"], sec["curve"])[1])
        self.new_sheet(st["name"], lf, ins)

    def op_sheet_sweep(self, st):
        path, sec = st["path"], st["section"]
        sk, fr = self.sketch(path["plane"])
        curves, tangent = self.chain(sk, fr, path)
        pth = self.feats.createPath(coll(curves), False)
        ln = math.hypot(*tangent)
        tu = [tangent[0] / ln, tangent[1] / ln]
        o, x, y, n = fr
        tdir = [tu[0] * float(x[i]) + tu[1] * float(y[i]) for i in range(3)]
        start = on(fr, path["start"][0], path["start"][1])
        ci = self.root.constructionPlanes.createInput()
        ci.setByPlane(adsk.core.Plane.create(P(start), adsk.core.Vector3D.create(*tdir)))
        ssk = self.root.sketches.add(self.root.constructionPlanes.add(ci))
        if sec["kind"] == "circle":
            ssk.sketchCurves.sketchCircles.addByCenterRadius(model_to_sketch(ssk, start), cm(sec["r"]))
            profs = items(ssk.profiles)
            if len(profs) != 1:
                raise Refused("the sketch of the section has %d regions" % len(profs))
            prof = profs[0]
        elif sec["kind"] == "segment":
            # a segment h long along the path plane's normal, centred on the path
            h = D(sec["h"]) / 2
            a = model_to_sketch(ssk, dadd(start, n, -h))
            b = model_to_sketch(ssk, dadd(start, n, h))
            prof = self.root.createOpenProfile(ssk.sketchCurves.sketchLines.addByTwoPoints(a, b), False)
        else:
            raise Unsupported("a sheet swept from a %s section" % sec["kind"])
        sf = self.feats.sweepFeatures
        ins = sf.createInput(prof, pth, FO.NewBodyFeatureOperation)
        ins.orientation = adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType
        self.new_sheet(st["name"], sf, ins)

    def op_sheet_patch(self, st):
        _, prof = self.profile(st["plane"], st["profile"])
        pf = self.feats.patchFeatures
        pf.add(pf.createInput(prof, FO.NewBodyFeatureOperation))
        self.claim(st["name"])

    def faces_of(self, name):
        return [f for b in self.of(name) for f in items(b.faces)]

    def side(self, name, side):
        """+1 when the direction points the way the face's normal does at the point (the
        normal Fusion's Thicken and Offset go along): the face's own evaluator, asked at the point."""
        face = self.picks("face", name, [{"point": side["point"], "margin": "0.0004"}])[0]
        ok, nv = face.evaluator.getNormalAtPoint(P(side["point"]))
        if not ok:
            raise Refused("Fusion gives no normal of the face at the point")
        return 1 if nv.dotProduct(Vec(side["dir"])) > 0 else -1

    def op_thicken(self, st):
        name, t = st["body"], D(st["t"])
        tf = self.feats.thickenFeatures
        if st.get("both"):
            ins = tf.createInput(coll(self.faces_of(name)), L(t / 2), True, FO.NewBodyFeatureOperation, False)
        else:
            ins = tf.createInput(coll(self.faces_of(name)), L(self.side(name, st["toward"]) * t), False,
                                 FO.NewBodyFeatureOperation, False)
        tf.add(ins)
        self.claim(name)

    def op_stitch(self, st):
        bodies = [b for n in st["bodies"] for b in self.of(n)]
        sf = self.feats.stitchFeatures
        sf.add(sf.createInput(coll(bodies), L("0.00001"), FO.NewBodyFeatureOperation))
        for n in st["bodies"]:
            self.names[n] = []
        self.claim(st["name"])

    def op_sheet_trim(self, st):
        """Fusion's Trim by the tool's picked face; the cells of the sheet that do not hold
        the kept point are the ones removed."""
        keep = P(st["keep"]["point"])
        tol = float(D(st["keep"]["margin"]) / 4) / 10.0
        for tl in st["tools"]:
            face = self.picks("face", tl["body"], [{"point": tl["point"], "margin": "0.0004"}])[0]
            mine = self.of(st["body"])
            tf = self.feats.trimFeatures
            ins = tf.createInput(face)
            kept = 0
            for cell in items(ins.bRepCells):
                cf = items(cell.cellBody.faces)
                ours = any(APP.measureManager.measureMinimumDistance(b, f.pointOnFace).value < 1e-7
                           for b in mine for f in cf)
                if not ours:
                    continue
                holds = False
                for f in cf:
                    ok, par = f.evaluator.getParameterAtPoint(keep)
                    if ok and f.evaluator.isParameterOnFace(par):
                        ok2, q = f.evaluator.getPointAtParameter(par)
                        holds = holds or (ok2 and q.distanceTo(keep) < tol)
                cell.isSelected = not holds
                kept += holds
            if not kept:
                raise Refused("no piece of the cut sheet at the kept point")
            tf.add(ins)
            self.claim(st["body"])

    def op_sheet_extend(self, st):
        edges = self.picks("edge", st["body"], [st["edge"]])
        ef = self.feats.extendFeatures
        ef.add(ef.createInput(coll(edges), L(st["d"]), adsk.fusion.SurfaceExtendTypes.NaturalSurfaceExtendType,
                              False))
        self.claim(st["body"])

    def op_sheet_offset(self, st):
        name = st["body"]
        of = self.feats.offsetFeatures
        sign = self.side(name, st["toward"])
        of.add(of.createInput(coll(self.faces_of(name)), L(sign * D(st["d"])), FO.NewBodyFeatureOperation, False))
        self.claim(st["name"])

    # features on picked edges and faces
    def op_fillet(self, st):
        edges = self.picks("edge", st["body"], st["edges"])
        ff = self.feats.filletFeatures
        ins = ff.createInput()
        ins.edgeSetInputs.addConstantRadiusEdgeSet(coll(edges), L(st["r"]), False)
        ff.add(ins)
        self.claim(st["body"])

    def op_chamfer(self, st):
        name = st["body"]
        edges = self.picks("edge", name, st["edges"])
        d1, d2 = D(st["d1"]), D(st["d2"])
        cf = self.feats.chamferFeatures
        if d1 == d2 or "d1_face" not in st:
            ins = cf.createInput2()
            ins.chamferEdgeSets.addEqualDistanceChamferEdgeSet(coll(edges), L(d1), False)
            cf.add(ins)
            self.claim(name)
            return
        # Which face takes the first distance is set by a flip relative to the edge's own
        # direction. It is built unflipped; if the new edge on the d1 face is not d1 from
        # the picked edge, the body is put back as it was and the chamfer built flipped.
        pe = [float(D(c)) for c in st["edges"][0]["point"]]
        pf = [float(D(c)) for c in st["d1_face"]["point"]]
        ev = edges[0].evaluator
        ok, par = ev.getParameterAtPoint(Pf(pe))
        ok2, tv = ev.getTangent(par)
        t = [tv.x, tv.y, tv.z]
        tl = math.sqrt(sum(c * c for c in t))
        t = [c / tl for c in t]
        u = [pf[i] - pe[i] for i in range(3)]
        dot = sum(u[i] * t[i] for i in range(3))
        u = [u[i] - dot * t[i] for i in range(3)]
        ul = math.sqrt(sum(c * c for c in u))
        u = [c / ul for c in u]
        want = Pf([pe[i] + u[i] * float(d1) for i in range(3)])
        near = float(abs(d1 - d2)) / 2
        saved = [adsk.fusion.TemporaryBRepManager.get().copy(b) for b in self.of(name)]
        failed = {}
        for flipped in (False, True):
            if flipped:
                if False not in failed:
                    # the unflipped chamfer was built, on the wrong face: put the body back
                    for b in self.of(name):
                        b.deleteMe()
                    for s in saved:
                        self.root.bRepBodies.add(s)
                    self.claim(name)
                edges = self.picks("edge", name, st["edges"])
            ins = cf.createInput2()
            ins.chamferEdgeSets.addTwoDistancesChamferEdgeSet(coll(edges), L(d1), L(d2), flipped, False)
            try:
                cf.add(ins)
            except RuntimeError as e:
                failed[flipped] = e
                continue
            self.claim(name)
            mine = {b.entityToken for b in self.of(name)}
            hit = [e for e in items(self.root.findBRepUsingPoint(want, EDGE, near / 10.0, True))
                   if e.body.entityToken in mine]
            if hit:
                return
            if flipped and False in failed:
                # built flipped on the wrong face: the way round the recipe asks for failed
                raise failed[False]
        if True in failed:
            raise failed[True]
        raise Refused("the chamfer did not put d1 on the picked face either way round")

    def op_fillet_variable(self, st):
        """Fusion's variable-radius fillet of the picked edge, r0 at its end at `start` and
        r1 at the other (the API puts the start radius at the edge's start vertex)."""
        name = st["body"]
        edges = self.picks("edge", name, [st["edge"]])
        if len(edges) != 1:
            raise Refused("a variable radius along %d edges" % len(edges))
        e = edges[0]
        s = P(st["start"]["point"])
        r0, r1 = st["r0"], st["r1"]
        if e.endVertex.geometry.distanceTo(s) < e.startVertex.geometry.distanceTo(s):
            r0, r1 = r1, r0
        ff = self.feats.filletFeatures
        ins = ff.createInput()
        ins.edgeSetInputs.addVariableRadiusEdgeSet(coll([e]), L(r0), L(r1), False)
        ff.add(ins)
        self.claim(name)

    def op_full_round(self, st):
        """Fusion's full round fillet: the middle face replaced by a round tangent to the
        two side faces."""
        name = st["body"]
        middle = self.picks("face", name, [st["middle"]])[0]
        one, two = [self.picks("face", name, [s])[0] for s in st["sides"]]
        ff = self.feats.filletFeatures
        ins = ff.createFullRoundFilletInput()
        ins.faceSets.add(middle, [one], [two], False)
        ff.addFullRoundFillet(ins)
        self.claim(name)

    def op_chamfer_angle(self, st):
        """Fusion's distance-and-angle chamfer: the distance on the picked face and the angle
        from it. Which face takes the distance is set by a flip relative to the edge's own
        direction: built unflipped, and if the new edge on the picked face is not the
        distance from the picked edge, the body is put back and the chamfer built flipped."""
        name = st["body"]
        d, tan = D(st["d"]), D(st["tan"])
        ang = math.degrees(math.atan(float(tan)))
        pe = [float(D(c)) for c in st["edges"][0]["point"]]
        pf = [float(D(c)) for c in st["d_face"]["point"]]
        edges = self.picks("edge", name, st["edges"])
        ev = edges[0].evaluator
        ok, par = ev.getParameterAtPoint(Pf(pe))
        ok2, tv = ev.getTangent(par)
        t = [tv.x, tv.y, tv.z]
        tl = math.sqrt(sum(c * c for c in t))
        t = [c / tl for c in t]
        u = [pf[i] - pe[i] for i in range(3)]
        dot = sum(u[i] * t[i] for i in range(3))
        u = [u[i] - dot * t[i] for i in range(3)]
        ul = math.sqrt(sum(c * c for c in u))
        u = [c / ul for c in u]
        want = Pf([pe[i] + u[i] * float(d) for i in range(3)])
        near = max(float(abs(d - d * tan)) / 2, float(d) * 1e-6)
        cf = self.feats.chamferFeatures
        saved = [adsk.fusion.TemporaryBRepManager.get().copy(b) for b in self.of(name)]
        failed = {}
        for flipped in (False, True):
            if flipped:
                if False not in failed:
                    for b in self.of(name):
                        b.deleteMe()
                    for s in saved:
                        self.root.bRepBodies.add(s)
                    self.claim(name)
                edges = self.picks("edge", name, st["edges"])
            ins = cf.createInput2()
            ins.chamferEdgeSets.addDistanceAndAngleChamferEdgeSet(coll(edges), L(d), ANG(ang), flipped, False)
            try:
                cf.add(ins)
            except RuntimeError as e:
                failed[flipped] = e
                continue
            self.claim(name)
            mine = {b.entityToken for b in self.of(name)}
            hit = [e for e in items(self.root.findBRepUsingPoint(want, EDGE, near / 10.0, True))
                   if e.body.entityToken in mine]
            if hit:
                return
            if flipped and False in failed:
                raise failed[False]
        if True in failed:
            raise failed[True]
        raise Refused("the chamfer did not put the distance on the picked face either way round")

    def op_split_face(self, st):
        """Fusion's Split Face of the picked face by the sketched curves, projected along
        the direction (its 'along vector' split, the direction a construction axis)."""
        name = st["body"]
        face = self.picks("face", name, [st["face"]])[0]
        sk, fr = self.sketch(st["plane"])
        draw(sk, fr, st["profile"])
        tool = coll(items(sk.sketchCurves))
        sf = self.feats.splitFaceFeatures
        ins = sf.createInput(coll([face]), tool, False)
        ins.setAlongVectorSplitType(self.caxis(st["plane"]["point"], st["dir"]))
        sf.add(ins)
        self.claim(name)

    def op_std_hole(self, st):
        """Fusion's hole command with a size from its own tables: an ISO clearance hole
        (fine, medium and coarse are Fusion's close, normal and loose fits), or a tapped
        hole of the ISO metric thread with the thread not modelled."""
        name = st["body"]
        hf = self.feats.holeFeatures
        ins = hf.createSimpleInput(L(PLACEHOLDER))     # the table's diameter is to replace this one
        std = st["standard"]
        if std == "ISO 273":
            fits = adsk.fusion.ClearanceHoleFits
            fit = {"fine": fits.CloseClearanceHoleFit, "medium": fits.NormalClearanceHoleFit,
                   "coarse": fits.LooseClearanceHoleFit}[st["fit"]]
            info = adsk.fusion.ClearanceHoleInfo.create("ISO", CLEARANCE_FASTENER, st["size"], fit)
            if info is None or not ins.setToClearanceHole(info):
                raise Refused("Fusion has no ISO clearance hole for %s" % st["size"])
        elif std == "ISO 2306":
            tq = adsk.fusion.ThreadDataQuery.create(False)
            size = st["size"].lstrip("M")
            sizes = {D(s): s for s in tq.allSizes(THREAD_TYPE)}
            if D(size) not in sizes:
                raise Refused("Fusion's %s has no size %s" % (THREAD_TYPE, st["size"]))
            designations = list(tq.allDesignations(THREAD_TYPE, sizes[D(size)]))
            pitch = lambda s: D(s.split("x")[1]) if "x" in s else D(0)  # noqa: E731
            coarse = max(designations, key=pitch)            # the coarse thread: the largest pitch
            classes = list(tq.allClasses(True, THREAD_TYPE, coarse))
            cls = "6H" if "6H" in classes else classes[0]
            info = adsk.fusion.ThreadInfo.create(False, True, THREAD_TYPE, coarse, cls, True)
            if info is None or not ins.setToTappedHole(info):
                raise Refused("Fusion made no tapped hole for %s" % coarse)
            ins.isModeled = False
        else:
            raise Unsupported("a hole of the standard %r" % std)
        self.place_hole(ins, name, st["at"]["point"], st["dir"], st["depth"], st.get("tip"))
        hole = hf.add(ins)
        walls = [f.geometry.radius * 20.0 for f in items(getattr(hole, "sideFaces", None))
                 if isinstance(f.geometry, adsk.core.Cylinder)]
        if walls and all(abs(d - float(PLACEHOLDER)) < 1e-9 for d in walls):
            # seen with Fusion 2707.1.23: the API keeps a clearance hole's standard, size and
            # fit but cuts it at the input's diameter, and gives no way to read the table's
            raise Unsupported("Fusion's API does not size a hole from its clearance table: the hole was cut at "
                              "the input's diameter, and the API gives no way to read the table's")
        self.claim(name)

    def place_hole(self, ins, name, at, dr, depth, tip):
        """A hole placed on the flat face at the point if it faces against the hole, else on
        a construction plane through the point square to the hole; through all or to a depth."""
        up = [-D(c) for c in dr]
        place = None
        mine = {b.entityToken for b in self.of(name)}
        upv = Vec(up)
        upv.normalize()
        for f in items(self.root.findBRepUsingPoint(P(at), FACE, 1e-7, True)):
            if f.body.entityToken not in mine or f.geometry.objectType != adsk.core.Plane.classType():
                continue
            ok, nrm = f.evaluator.getNormalAtPoint(P(at))
            if ok and nrm.dotProduct(upv) > 1 - 1e-12:
                place = f
                break
        if place is None:
            place = self.cplane(at, up)
        ins.setPositionByPoint(place, P(at))
        if depth is None:
            ins.setAllExtent(adsk.fusion.ExtentDirections.PositiveExtentDirection)
        else:
            ins.setDistanceExtent(L(depth))
            ins.tipAngle = ANG(90 if tip == "cone" else 180)
        ins.participantBodies = self.of(name)

    def op_pipe(self, st):
        """Fusion's Pipe along a sketched route: the runs as sketch lines, each corner
        rounded by the sketch's own fillet of the bend radius, then the pipe (circular
        section, hollow to the wall) along the chain."""
        sec = st["section"]
        if sec["kind"] not in ("ring", "disc"):
            raise Unsupported("a pipe of a %s section" % sec["kind"])
        sk, fr = self.sketch(st["plane"])
        pts = [model_to_sketch(sk, on(fr, u, v)) for u, v in st["points"]]
        lines, prev = [], None
        for k in range(1, len(pts)):
            ln = sk.sketchCurves.sketchLines.addByTwoPoints(prev.endSketchPoint if prev else pts[0], pts[k])
            lines.append(ln)
            prev = ln
        R = cm(st["bend_radius"])
        for k in range(len(lines) - 1):
            a, b = lines[k], lines[k + 1]
            if sk.sketchCurves.sketchArcs.addFillet(a, a.endSketchPoint.geometry, b, b.startSketchPoint.geometry,
                                                    R) is None:
                raise Refused("the sketch made no fillet at corner %d" % (k + 1))
        path = self.feats.createPath(lines[0], True)
        pf = self.feats.pipeFeatures
        ins = pf.createInput(path, OPERATION[st.get("mode", "new")])
        ins.sectionType = adsk.fusion.PipeSectionTypes.CircularPipeSectionType
        ins.sectionSize = L(2 * D(sec["r"]))                # the section's size is its diameter
        if sec["kind"] == "ring":
            ins.sectionThickness = L(sec["t"])
        if st.get("mode", "new") != "new":
            ins.participantBodies = self.of(st["target"])
        healthy(pf.add(ins))
        self.claim(st["name"] if st.get("mode", "new") == "new" else st["target"])

    def op_mesh_solid(self, st):
        """The recipe's triangles as a mesh body (MeshBodies.addByTriangleMeshData, in
        centimetres), made a solid body by Fusion's Mesh Convert (faceted)."""
        xyz = [cm(c) for v in st["vertices"] for c in v]
        idx = [int(i) for tri in st["triangles"] for i in tri]
        mb = self.root.meshBodies.addByTriangleMeshData(xyz, idx, [], [])
        if mb is None:
            raise Refused("Fusion made no mesh body of the triangles")
        mf = self.feats.meshConvertFeatures
        ins = mf.createInput([mb])
        ins.meshConvertMethodType = adsk.fusion.MeshConvertMethodTypes.FacetedMeshConvertMethodType
        mf.add(ins)
        if mb.isValid:
            mb.deleteMe()                                   # the mesh itself is not a body of the answer
        if st.get("mode", "new") != "new":
            raise Unsupported("a mesh made a solid and then %s" % st["mode"])
        self.claim(st["name"])

    def op_shell(self, st):
        name = st["body"]
        faces = self.picks("face", name, st["open"]) if st["open"] else []
        sf = self.feats.shellFeatures
        ins = sf.createInput(coll(faces if faces else self.of(name)), False)
        ins.insideThickness = L(st["t"])
        sf.add(ins)
        self.claim(name)

    def op_offset_face(self, st):
        name = st["body"]
        faces = self.picks("face", name, [st["face"]])
        of = self.feats.offsetFacesFeatures
        of.add(of.createInput(faces, L(st["d"])))
        self.claim(name)

    def op_draft(self, st):
        """Fusion's Draft about a construction plane in the neutral plane, its pull
        direction the plane's normal: a positive angle leans the faces inward going
        along the normal (the direction Fusion takes unflipped)."""
        name = st["body"]
        faces = self.picks("face", name, st["faces"])
        nu = st["neutral"]
        df = self.feats.draftFeatures
        ins = df.createInput(faces, self.cplane(nu["point"], nu["normal"]), False)
        ins.setSingleAngle(False, ANG(math.degrees(math.atan(float(D(st["slope"]))))))
        ins.isDirectionFlipped = False
        df.add(ins)
        self.claim(name)

    def op_resize_hole(self, st):
        """A hole's wall offset (Offset Faces) by its radius, read from the face's
        cylinder, less the new one."""
        name = st["body"]
        face = self.picks("face", name, [st["face"]])[0]
        geo = face.geometry
        if not isinstance(geo, adsk.core.Cylinder):
            raise Refused("the picked face is not a cylinder")
        r0 = geo.radius * 10                    # cm to mm
        of = self.feats.offsetFacesFeatures
        of.add(of.createInput([face], adsk.core.ValueInput.createByString(repr(r0 - float(D(st["r"]))) + " mm")))
        self.claim(name)

    def op_delete_face(self, st):
        name = st["body"]
        faces = self.picks("face", name, st["faces"])
        self.feats.deleteFaceFeatures.add(coll(faces) if len(faces) > 1 else faces[0])
        self.claim(name)

    def op_hole(self, st):
        name = st["body"]
        hf = self.feats.holeFeatures
        kind = st["kind"]
        if kind == "simple":
            ins = hf.createSimpleInput(L(st["d"]))
        elif kind == "counterbore":
            ins = hf.createCounterboreInput(L(st["d"]), L(st["cb_d"]), L(st["cb_depth"]))
        elif kind == "countersink":
            ins = hf.createCountersinkInput(L(st["d"]), L(st["cs_d"]), ANG(90))
        else:
            raise Unsupported("a %s hole" % kind)
        at, dr = st["at"]["point"], st["dir"]
        up = [-D(c) for c in dr]
        # placed on the flat face at the point if it faces against the hole, else on a
        # construction plane through the point square to the hole
        place = None
        mine = {b.entityToken for b in self.of(name)}
        upv = Vec(up)
        upv.normalize()
        for f in items(self.root.findBRepUsingPoint(P(at), FACE, 1e-7, True)):
            if f.body.entityToken not in mine or f.geometry.objectType != adsk.core.Plane.classType():
                continue
            ok, nrm = f.evaluator.getNormalAtPoint(P(at))
            if ok and nrm.dotProduct(upv) > 1 - 1e-12:
                place = f
                break
        if place is None:
            place = self.cplane(at, up)
        ins.setPositionByPoint(place, P(at))
        if st["depth"] is None:
            ins.setAllExtent(adsk.fusion.ExtentDirections.PositiveExtentDirection)
        else:
            ins.setDistanceExtent(L(st["depth"]))
            ins.tipAngle = ANG(90 if st.get("tip") == "cone" else 180)
        ins.participantBodies = self.of(name)
        hf.add(ins)
        self.claim(name)

    # patterns: Fusion's pattern of a copy of the tool body, then Combine
    def pattern(self, st, make):
        if st["feature"] not in self.tools:
            raise Unsupported("a pattern of a step that is not a primitive joined, cut or intersected")
        mode, target, keep = self.tools[st["feature"]]
        seed = self.add_body(adsk.fusion.TemporaryBRepManager.get().copy(keep))
        before = {b.entityToken for b in items(self.root.bRepBodies)}
        make(seed)
        copies = [b for b in items(self.root.bRepBodies) if b.entityToken not in before]
        if not self.parametric:
            seed.deleteMe()
        want = int(st["count"]) * int(st.get("count2", 1)) - 1
        if len(copies) != want:
            for b in copies:
                b.deleteMe()
            raise Refused("the pattern made %d copies, not %d" % (len(copies), want))
        # with history the copies are the pattern's of the seed, which stays: it joins, cuts
        # or intersects with them (the target holds its place already, so it changes nothing)
        self.combine(mode, target, copies + ([seed] if self.parametric else []))

    def op_pattern_linear(self, st):
        def make(seed):
            rf = self.feats.rectangularPatternFeatures
            ins = rf.createInput(coll([seed]), self.caxis(("0", "0", "0"), st["dir"]), N(st["count"]), L(st["pitch"]),
                                 adsk.fusion.PatternDistanceType.SpacingPatternDistanceType)
            if "dir2" in st:
                # the grid's second direction, its count and its pitch
                ins.setDirectionTwo(self.caxis(("0", "0", "0"), st["dir2"]), N(st["count2"]), L(st["pitch2"]))
            else:
                ins.quantityTwo = N(1)          # one row: the input's second direction is not 1 by default
            rf.add(ins)
        self.pattern(st, make)

    def op_pattern_circular(self, st):
        def make(seed):
            cf = self.feats.circularPatternFeatures
            ins = cf.createInput(coll([seed]), self.caxis(st["axis"]["point"], st["axis"]["dir"]))
            ins.quantity = N(st["count"])
            ins.totalAngle = ANG(360)
            ins.isSymmetric = False
            cf.add(ins)
        self.pattern(st, make)

    # whole bodies
    def op_mirror(self, st):
        name = st["body"]
        mf = self.feats.mirrorFeatures
        ins = mf.createInput(coll(self.of(name)), self.cplane(st["plane"]["point"], st["plane"]["normal"]))
        ins.isCombine = bool(st["join"])
        mf.add(ins)
        self.claim(name if st["join"] else name + "_mirror")

    def op_split(self, st):
        name = st["body"]
        sf = self.feats.splitBodyFeatures
        plane = self.cplane(st["plane"]["point"], st["plane"]["normal"])
        for b in self.of(name):
            sf.add(sf.createInput(b, plane, True))
        self.claim(name)

    def op_scale(self, st):
        f = st["factors"]
        bodies = [b for k in st["bodies"] for b in self.of(k)]
        sf = self.feats.scaleFeatures
        uniform = D(f[0]) == D(f[1]) == D(f[2])
        ins = sf.createInput(coll(bodies), self.cpoint(st["about"]["point"]), N(f[0] if uniform else "1"))
        if not uniform:
            ins.setToNonUniform(N(f[0]), N(f[1]), N(f[2]))
        sf.add(ins)
        for k in st["bodies"]:
            self.claim(k)

    def op_move(self, st):
        bodies = items(self.root.bRepBodies)
        if not bodies:
            return
        r, t = st["rotation"], st["translation"]
        m = adsk.core.Matrix3D.create()
        m.setWithArray([float(D(r[0][0])), float(D(r[0][1])), float(D(r[0][2])), cm(t[0]),
                        float(D(r[1][0])), float(D(r[1][1])), float(D(r[1][2])), cm(t[1]),
                        float(D(r[2][0])), float(D(r[2][1])), float(D(r[2][2])), cm(t[2]),
                        0.0, 0.0, 0.0, 1.0])
        mf = self.feats.moveFeatures
        ins = mf.createInput2(coll(bodies))
        ins.defineAsFreeMove(m)
        mf.add(ins)

    def op_roundtrip(self, st):
        fmt, unit = st["format"], st.get("unit", "mm")
        if (fmt, unit) not in (("step", "mm"), ("step", "inch"), ("iges", "mm")):
            raise Unsupported("a %s file in %s" % (fmt, unit))
        was = [k for k, bs in self.names.items() if any(b.isValid for b in bs)]
        path = os.path.join(self.tmp, "filed." + ("igs" if fmt == "iges" else "step"))
        if os.path.exists(path):
            os.remove(path)
        em = self.design.exportManager
        if unit == "inch":
            # Fusion's STEP export has no unit of its own: it writes the design's units
            self.design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.InchDistanceUnits
        if fmt == "iges":
            done = em.execute(em.createIGESExportOptions(path, self.root))
        else:
            done = em.execute(em.createSTEPExportOptions(path, self.root))
        if not done or not os.path.exists(path):
            raise Refused("the %s file was not written" % fmt.upper())
        if unit == "inch":
            with open(path, encoding="latin-1") as f:
                head = f.read(200000).upper()
            if "INCH" not in head:
                raise Unsupported("Fusion's STEP export wrote no file in inches (it has no unit setting)")
        self.doc.close(False)
        im = APP.importManager
        if fmt == "iges":
            doc = im.importToNewDocument(im.createIGESImportOptions(path))
        else:
            doc = im.importToNewDocument(im.createSTEPImportOptions(path))
        if doc is None:
            raise Refused("the %s file was not read back" % fmt.upper())
        self.docs.append(doc)
        self.doc = doc
        self.design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        self.root = self.design.rootComponent
        self.feats = self.root.features
        self.names = {}
        back = items(self.root.bRepBodies)
        if len(was) == 1 and len(back) == 1:
            self.names[was[0]] = back          # later steps name the body as before the round trip
        if self.parts:
            # parts built in components of their own come back as components of their names
            occs = {}
            for occ in items(self.root.allOccurrences):
                occs.setdefault(occ.component.name, []).append(occ)
            self.parts, self.copies, self.hidden = {}, {}, set()
            for n in was:
                if len(occs.get(n, [])) == 1:
                    self.parts[n] = occs[n][0]
                    self.names[n] = items(occs[n][0].bRepBodies)
        self.filed = True
        try:
            os.remove(path)
        except OSError:
            pass

    def op_save_reopen(self, st):
        """The design written in Fusion's own format (a Fusion archive, .f3d, a local file:
        nothing goes to the cloud), the document closed, and the file opened again (imported
        into a new document). The bodies are named before and found by name after."""
        live = {k: [b for b in bs if b.isValid] for k, bs in self.names.items()}
        for k, bs in live.items():
            for j, b in enumerate(bs):
                b.name = "%s#%d" % (k, j)
        path = os.path.join(self.tmp, "filed.f3d")
        if os.path.exists(path):
            os.remove(path)
        em = self.design.exportManager
        if not em.execute(em.createFusionArchiveExportOptions(path, self.root)) or not os.path.exists(path):
            raise Refused("the Fusion archive was not written")
        self.doc.close(False)
        im = APP.importManager
        doc = im.importToNewDocument(im.createFusionArchiveImportOptions(path))
        if doc is None:
            raise Refused("the Fusion archive was not read back")
        self.docs.append(doc)
        self.doc = doc
        self.design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        self.root = self.design.rootComponent
        self.feats = self.root.features
        self.names = {}
        for b in self.all_bodies():
            k = b.name.rsplit("#", 1)[0] if "#" in b.name else None
            if k in live:
                self.names.setdefault(k, []).append(b)
        self.tools = {}
        try:
            os.remove(path)
        except OSError:
            pass

    # sheet metal (a design with history)
    def op_sheet_base(self, st):
        """Fusion's sheet metal: a new sheet metal component, activated (the later steps work
        in it), with a rule of the design copied from the component's own and set to the
        recipe's thickness, inner bend radius and K-factor; then Fusion's base flange of the
        sketched profile, its thickness on the side of the plane's normal."""
        occ = self.root.occurrences.addNewSheetMetalComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        rule = self.design.designSheetMetalRules.addByCopy(comp.activeSheetMetalRule, "cadexact")
        rule.thickness.expression = text(st["t"]) + " mm"
        rule.bendRadius.expression = text(st["R"]) + " mm"
        rule.kFactor = float(D(st["k"]))
        comp.activeSheetMetalRule = rule
        if not occ.activate():
            raise Refused("Fusion did not activate the sheet metal component")
        self.root, self.feats, self.occ = comp, comp.features, occ
        sk, prof = self.profile(st["plane"], st["profile"])
        ff = self.feats.flangeFeatures
        ins = ff.createBaseFlangeInput([prof])
        side = sk.xDirection.crossProduct(sk.yDirection).dotProduct(Vec(st["plane"]["normal"]))
        ins.orientation = (adsk.fusion.FlangeOrientations.SideOneFlangeOrientation if side > 0
                           else adsk.fusion.FlangeOrientations.SideTwoFlangeOrientation)
        healthy(ff.add(ins))
        self.claim(st["name"])

    def op_sheet_flange(self, st):
        """Fusion's edge flange on the picked edge: the angle is twice the angle whose tangent
        is tan_half, the height from the outer faces (the outer virtual sharp) and the bend
        inside the edge (the flange's outer face where the edge was)."""
        name = st["body"]
        edges = self.picks("edge", name, [st["edge"]])
        ff = self.feats.flangeFeatures
        ins = ff.createEdgeFlangeInput(edges, L(st["H"]))
        ins.angle = ANG(2 * math.degrees(math.atan(float(D(st["tan_half"])))))
        ins.heightDatumType = adsk.fusion.FlangeHeightDatumTypes.OuterFacesFlangeHeightDatumType
        ins.bendPositionType = adsk.fusion.BendPositionTypes.InsideBendPositionType
        healthy(ff.add(ins))
        self.claim(name)

    def ask_flat_area(self, st):
        """The area of Fusion's flat pattern (its top face), unfolded about the body's largest
        planar face."""
        bodies = self.of(st["body"]) if st.get("body") else [b for b in self.all_bodies() if b.isSolid]
        if len(bodies) != 1:
            raise Refused("a flat pattern of %d bodies" % len(bodies))
        planes = [f for f in items(bodies[0].faces) if f.geometry.objectType == adsk.core.Plane.classType()]
        if not planes:
            raise Refused("the sheet has no planar face")
        fp = self.root.createFlatPattern(max(planes, key=lambda f: f.area))
        if fp is None or fp.topFace is None:
            raise Refused("Fusion made no flat pattern")
        return {"flat_area": fp.topFace.area * 100.0}

    def op_configurations(self, st):
        """Fusion's configurations (a configured design's table of parameters). Only the
        table's creation is driven: where this Fusion user may not make one, Fusion's own
        refusal is the answer; past that the table is not written."""
        self.design.createConfiguredDesign()
        raise Unsupported("the adapter does not fill Fusion's configuration table (not written)")

    def op_measure(self, st):
        got = {}
        for what in st["what"]:
            if what == "inertia":
                got.update(self.inertia(st.get("body")))
            elif what in ("interference", "clearance"):
                got.update(self.two_bodies(what, st.get("bodies")))
            elif what in ("contains", "distance", "topology"):
                got.update(self.query(what, st))
            elif what in ASKED:
                got.update(getattr(self, "ask_" + what)(st))
            elif what in NO_MEASURE:
                raise Unsupported(NO_MEASURE[what])
            else:
                raise Unsupported("no measure of %r" % what)
        self.measures = dict(getattr(self, "measures", {}), **got)

    # questions asked of the finished body, each of the API's own measure of it
    def ask_face_area(self, st):
        """BRepFace.area of each picked face."""
        return {"face_area.%d" % k: self.picks("face", st["body"], [f])[0].area * 100.0
                for k, f in enumerate(st["faces"])}

    def ask_edge_length(self, st):
        """BRepEdge.length of the picked edge (the nearest piece)."""
        return {"edge_length": self.picks("edge", st["body"], [st["edge"]])[0].length * 10.0}

    def ask_volume_at(self, st):
        """The physical properties' volume of the solid body Fusion classes each point inside."""
        inside = adsk.fusion.PointContainment.PointInsidePointContainment
        got = {}
        for k, p in enumerate(st["points"]):
            holds = [b for b in self.all_bodies() if b.isSolid and b.pointContainment(P(p)) == inside]
            if len(holds) != 1:
                raise Refused("%d solid bodies hold the point %s" % (len(holds), json.dumps(p)))
            got["volume_at.%d" % k] = holds[0].getPhysicalProperties(VH).volume * 1000.0
        return got

    def ask_curvature(self, st):
        """The picked face's principal curvatures at the point, from its evaluator
        (SurfaceEvaluator.getCurvature): the larger in magnitude, per millimetre."""
        face = self.picks("face", st["body"], [st["face"]])[0]
        ev = face.evaluator
        ok, par = ev.getParameterAtPoint(P(st["face"]["point"]))
        if not ok:
            raise Refused("Fusion gives no parameter of the face at the point")
        ok, direction, kmax, kmin = ev.getCurvature(par)
        if not ok:
            raise Refused("Fusion gives no curvature of the face at the point")
        return {"curvature": max(abs(kmax), abs(kmin)) / 10.0}

    def ask_mesh(self, st):
        """Fusion's STL export of the design (binary, in millimetres) with a surface
        deviation of the chord asked; the adapter measures the file with cadexact.mesh."""
        if st.get("format") != "stl":
            raise Unsupported("a %s mesh" % st.get("format"))
        path = os.path.join(self.tmp, "asked.stl")
        if os.path.exists(path):
            os.remove(path)
        em = self.design.exportManager
        so = em.createSTLExportOptions(self.root, path)
        so.isBinaryFormat = True
        so.unitType = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        so.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementCustom
        so.surfaceDeviation = cm(st["chord"])
        if not em.execute(so) or not os.path.exists(path):
            raise Refused("the STL file was not written")
        self.mesh_file = path
        return {}

    def query(self, what, st):
        """Questions of the finished body from the documented API (implemented, not run):
        BRepBody.pointContainment for contains, MeasureManager.measureMinimumDistance from
        a Point3D for distance (cm), and the body's shells, faces' loops, edges and
        vertices for the Euler-Poincare counts (adapters/README.md)."""
        bodies = [b for b in self.all_bodies() if b.isSolid]
        if what == "topology":
            solids = voids = genus = 0
            for b in bodies:
                for lump in b.lumps:
                    shells = lump.shells.count
                    v = sum(sh.vertices.count for sh in lump.shells)
                    e = sum(sh.edges.count for sh in lump.shells)
                    f = sum(sh.faces.count for sh in lump.shells)
                    loops = sum(fc.loops.count for sh in lump.shells for fc in sh.faces)
                    # a face is a disc less a hole per further loop, except a whole torus
                    # (a face with no loop on a torus): that one has a handle of its own
                    closed_tori = sum(1 for sh in lump.shells for fc in sh.faces
                                      if fc.loops.count == 0 and isinstance(fc.geometry, adsk.core.Torus))
                    solids += 1
                    voids += shells - 1
                    # V - E + F - (L - F) - 2 T = 2 (S - G)
                    genus += shells - (v - e + 2 * f - loops - 2 * closed_tori) // 2
            return {"solids": solids, "voids": voids, "genus": genus}
        if len(bodies) != 1:
            raise Refused("%d solid bodies" % len(bodies))
        body = bodies[0]
        if what == "contains":
            names = {adsk.fusion.PointContainment.PointInsidePointContainment: "inside",
                     adsk.fusion.PointContainment.PointOnPointContainment: "on",
                     adsk.fusion.PointContainment.PointOutsidePointContainment: "outside"}
            got = {}
            for k, p in enumerate(st["points"]):
                c = body.pointContainment(P(p))
                if c not in names:
                    raise Refused("Fusion does not classify the point %s (containment %r)" % (json.dumps(p), c))
                got["contains.%d" % k] = names[c]
            return got
        res = APP.measureManager.measureMinimumDistance(P(st["point"]), body)
        return {"distance": res.value * 10}

    def inertia(self, name):
        bodies = [b for b in self.of(name)] if (name and not self.filed) else []
        if len(bodies) != 1:
            bodies = [b for b in self.all_bodies() if b.isSolid]
        if len(bodies) != 1:
            raise Refused("the inertia of %d bodies" % len(bodies))
        pp = bodies[0].getPhysicalProperties(VH)
        m, v = pp.mass, pp.volume
        if not m > 0:
            raise Refused("Fusion gives the body a mass of %r" % m)
        c = pp.centerOfMass
        cx, cy, cz = c.x, c.y, c.z
        ok, xx, yy, zz, xy, yz, xz = pp.getXYZMomentsOfInertia()
        if not ok:
            raise Refused("Fusion gave no moments of inertia")
        # Fusion's moments are about the world origin, in kg cm^2, for the body's material,
        # with the products as entries of the tensor (the negatives of the integrals):
        # moved to the centre of mass, and to density 1 in mm^5 (V / m cm^3 per kg, 1e5 mm^5 per cm^5)
        k = v / m * 1e5
        return {"ixx": (xx - m * (cy * cy + cz * cz)) * k, "iyy": (yy - m * (cx * cx + cz * cz)) * k,
                "izz": (zz - m * (cx * cx + cy * cy)) * k, "pxy": (-xy - m * cx * cy) * k,
                "pyz": (-yz - m * cy * cz) * k, "pzx": (-xz - m * cz * cx) * k}

    def two_bodies(self, what, pair=None):
        """The pair the measure names, else the two solid bodies there are."""
        if pair:
            bodies = [b for n in pair for b in self.of(n) if b.isSolid]
        else:
            bodies = [b for b in self.all_bodies() if b.isSolid]
        if len(bodies) != 2:
            raise Refused("%s between %d bodies" % (what, len(bodies)))
        if what == "interference":
            ii = self.design.createInterferenceInput(coll(bodies))
            ii.areCoincidentFacesIncluded = False
            res = self.design.analyzeInterference(ii)
            return {"interference": sum(r.interferenceBody.volume for r in items(res)) * 1000.0}
        return {"clearance": APP.measureManager.measureMinimumDistance(bodies[0], bodies[1]).value * 10.0}

    # ---- what was built
    def observe(self, sheets=False):
        bodies = self.all_bodies()
        if sheets:
            bodies = [b for b in bodies if b.isSolid]      # a surface body is a sheet: not counted
        sols = [b for b in bodies if b.isSolid]
        obs = {"bodies": sum(b.lumps.count for b in sols)}
        if not bodies:
            obs.update(volume=0.0, area=0.0, valid=True)
            return obs
        vol = area = 0.0
        com = [0.0, 0.0, 0.0]
        lo, hi = [math.inf] * 3, [-math.inf] * 3
        for b in sols:
            pp = b.getPhysicalProperties(VH)
            v = pp.volume * 1000.0
            vol += v
            area += pp.area * 100.0
            c = pp.centerOfMass
            for i, x in enumerate((c.x, c.y, c.z)):
                com[i] += v * x * 10.0
            bb = b.preciseBoundingBox
            for i, (a, z) in enumerate(((bb.minPoint.x, bb.maxPoint.x), (bb.minPoint.y, bb.maxPoint.y),
                                        (bb.minPoint.z, bb.maxPoint.z))):
                lo[i] = min(lo[i], a * 10.0)
                hi[i] = max(hi[i], z * 10.0)
        if not math.isfinite(vol):
            obs.update(status="unmeasured", message="Fusion gives the volume %r" % vol)
            return obs
        obs["volume"] = vol
        obs["area"] = area
        if vol > 0:
            obs["centroid"] = [c / vol for c in com]
        if sols:
            obs["bbox"] = {"min": lo, "max": hi}
        obs["valid"] = len(sols) == len(bodies)
        if not obs["valid"]:
            obs["message"] = "Fusion says %d of %d bodies are not solid (not closed)" % (len(bodies) - len(sols), len(bodies))
        return obs


def write_mesh(bodies, obs, path):
    """Fusion's own triangulation of every solid body (each body's mesh calculator), as an
    OBJ file in millimetres for the adapter to measure. The calculator is asked for a
    surface tolerance of 1e-5 of the part's size, the chord recorded. The nodes of one
    body at the same point are written once, so that the file can show whether its mesh
    is closed."""
    size = max(obs["bbox"]["max"][i] - obs["bbox"]["min"][i] for i in range(3))
    chord = max(size * 1e-5, 1e-9)
    verts, tris = [], []
    for b in bodies:
        index = {}
        mc = b.meshManager.createMeshCalculator()
        mc.surfaceTolerance = chord / 10.0
        mesh = mc.calculate()
        xyz = mesh.nodeCoordinatesAsDouble
        ids = []
        for k in range(0, len(xyz), 3):
            key = (xyz[k], xyz[k + 1], xyz[k + 2])
            i = index.get(key)
            if i is None:
                i = index[key] = len(verts)
                verts.append(key)
            ids.append(i)
        nodes = mesh.nodeIndices
        for k in range(0, len(nodes), 3):
            tris.append((ids[nodes[k]], ids[nodes[k + 1]], ids[nodes[k + 2]]))
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join("v %r %r %r\n" % (x * 10.0, y * 10.0, z * 10.0) for x, y, z in verts))
        f.write("".join("f %d %d %d\n" % (a + 1, b + 1, c + 1) for a, b, c in tris))
    return chord


def _near(sp, p):
    """Whether a sketch point is at a Point3D or sketch point (in sketch space)."""
    q = p.geometry if hasattr(p, "geometry") else p
    return sp.geometry.distanceTo(q) < 1e-12 + 1e-12 * max(abs(q.x), abs(q.y), abs(q.z), 1.0)


def model_to_sketch(sk, p, floats=False):
    """A point of the design (millimetres, decimals or floats) in the sketch's frame."""
    q = Pf(p) if floats else P(p)
    return sk.modelToSketchSpace(q)


def polygon(sk, pts):
    """A closed chain of sketch lines through the points, each line's end the next one's
    start; side k runs from point k to point k + 1. Returns the lines."""
    lines = sk.sketchCurves.sketchLines
    first = prev = None
    out = []
    for k in range(len(pts)):
        a = prev.endSketchPoint if prev else pts[0]
        b = first.startSketchPoint if (k == len(pts) - 1 and first) else pts[(k + 1) % len(pts)]
        ln = lines.addByTwoPoints(a, b)
        first = first or ln
        prev = ln
        out.append(ln)
    return out


def draw(sk, fr, prof):
    kind = prof["kind"]
    if kind == "polygon":
        polygon(sk, [model_to_sketch(sk, on(fr, u, v)) for u, v in prof["points"]])
    elif kind == "circle":
        sk.sketchCurves.sketchCircles.addByCenterRadius(model_to_sketch(sk, on(fr, *prof["center"])), cm(prof["r"]))
    elif kind == "halfdisc":       # the half on the +u side of its diameter, which is parallel to v
        cu, cv, r = D(prof["center"][0]), D(prof["center"][1]), D(prof["r"])
        a = model_to_sketch(sk, on(fr, cu, cv - r))
        m = model_to_sketch(sk, on(fr, cu + r, cv))
        b = model_to_sketch(sk, on(fr, cu, cv + r))
        arc = sk.sketchCurves.sketchArcs.addByThreePoints(a, m, b)
        sk.sketchCurves.sketchLines.addByTwoPoints(arc.endSketchPoint, arc.startSketchPoint)
    elif kind == "constrained":
        constrained(sk, fr, prof)
    elif kind == "offset":
        offset_polygon(sk, fr, prof)
    else:
        raise Unsupported("a %s profile" % kind)


def constrained(sk, fr, prof):
    """The rough polygon, then each constraint with the sketch's own dimensions (aligned
    distance between a side's two ends, its value set with its unit) and geometric
    constraints (equal, perpendicular, parallel); Fusion's sketch solver moves the points
    as each is added. A constraint it cannot satisfy raises an error, a refusal."""
    lines = polygon(sk, [model_to_sketch(sk, on(fr, u, v)) for u, v in prof["points"]])
    dims, gc = sk.sketchDimensions, sk.geometricConstraints
    aligned = adsk.fusion.DimensionOrientations.AlignedDimensionOrientation
    for c in prof["constraints"]:
        if c["type"] == "length":
            ln = lines[c["line"]]
            a, b = ln.startSketchPoint.geometry, ln.endSketchPoint.geometry
            mid = adsk.core.Point3D.create((a.x + b.x) / 2 + 0.1, (a.y + b.y) / 2 + 0.1, 0)
            dim = dims.addDistanceDimension(ln.startSketchPoint, ln.endSketchPoint, aligned, mid, True)
            if dim.parameter is not None:
                dim.parameter.expression = text(c["value"]) + " mm"
            else:
                dim.value = cm(c["value"])          # direct modelling: a dimension has no parameter
        elif c["type"] in ("equal", "perpendicular", "parallel"):
            i, j = c["lines"]
            getattr(gc, "add" + c["type"].capitalize())(lines[i], lines[j])
        else:
            raise Unsupported("a sketch constraint of type %r" % c["type"])
    # with history, a dimension the solver cannot meet is kept unmet (the sketch is marked)
    # rather than refused: the sketch's own state, and each side's length, are read back
    if sk.healthState == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
        raise Refused("Fusion's sketch did not solve: %s" % " ".join((sk.errorOrWarningMessage or "").split()))
    for c in prof["constraints"]:
        if c["type"] == "length":
            got = lines[c["line"]].length * 10.0
            if abs(got - float(D(c["value"]))) > 1e-9 * max(1.0, abs(got)):
                raise Refused("Fusion's sketch did not solve: line %d is %r long, not %s"
                              % (c["line"], got, c["value"]))


def offset_polygon(sk, fr, prof):
    """The polygon `of`, then Fusion's sketch Offset of its chain of lines by |d|, toward a
    point just off the middle of side 0 on the side the offset goes (outward for d > 0);
    the polygon's own lines are then made construction lines, so that the offset alone
    bounds the profile."""
    poly = prof["of"]
    if poly["kind"] != "polygon":
        raise Unsupported("an offset of a %s profile" % poly["kind"])
    pts = poly["points"]
    lines = polygon(sk, [model_to_sketch(sk, on(fr, u, v)) for u, v in pts])
    d = D(prof["d"])
    (ax, ay), (bx, by) = [[float(D(c)) for c in p] for p in pts[:2]]
    ln = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / ln, (bx - ax) / ln          # toward the inside (the polygon is counter-clockwise)
    k = -1.0 if d > 0 else 1.0
    step = min(abs(float(d)), 1.0) / 2
    side = model_to_sketch(sk, fon(fr, (ax + bx) / 2 + k * nx * step, (ay + by) / 2 + k * ny * step), floats=True)
    sk.offset(coll(lines), side, cm(abs(d)))
    for line in lines:
        line.isConstruction = True


def healthy(feature):
    """A feature of a design with history may be made and yet fail (marked in the
    timeline) instead of raising: that is a refusal, in Fusion's own words."""
    if feature is None:
        raise Refused("Fusion made no feature")
    if feature.healthState == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
        raise Refused("Fusion marked the feature failed: %s"
                      % " ".join((feature.errorOrWarningMessage or "(no message)").split()))
    return feature


def classify(e):
    """A Fusion API error: (status, the program's own words). Fusion reports a feature it
    could not make as an error of the call; only its 'UnexpectedError' (an exception
    inside Fusion) is taken for a crash."""
    msg = " ".join(str(e).split())
    head = msg.split(":", 1)[0].strip()
    if head == "1":
        return "crash", msg
    if "the user is restricted" in msg:
        # the command is there, but this Fusion user's licence does not allow it
        return "unsupported", "this Fusion user may not use the command (licence): " + msg
    return "refused", msg


def first_unsupported(build):
    """Why the worker cannot express the recipe, or None: a step first, then a measure."""
    for st in build:
        op = st["op"]
        if op in NO_COMMAND:
            return NO_COMMAND[op]
        if getattr(Build, "op_" + op, None) is None:
            if op in NOT_WRITTEN:
                return "the worker does not drive %s for %r" % (NOT_WRITTEN[op], op)
            return "no Fusion command for %r" % op
    for st in build:
        if st["op"] == "measure":
            for w in st["what"]:
                if w in NO_MEASURE:
                    return NO_MEASURE[w]
    return None


def observe(job):
    """The observation of one item: {"id", "status", ...}, never raising."""
    b = None
    obs = {"id": job["id"]}
    stage = "build"
    try:
        build = job["build"]
        why = first_unsupported(build)
        if why:
            raise Unsupported(why)
        b = Build(job["tmp"], torus_by_revolve=job.get("torus") == "revolve",
                  parametric=any(st["op"] in PARAMETRIC_OPS or (st.get("profile") or {}).get("kind") == "constrained"
                                 for st in build),
                  edited=[st["step"] for st in build if st["op"] == "edit"],
                  linked=[st["source"] for st in build if st["op"] == "link"]
                  # every part of an assembly by mates is a component of its own
                  + ([st["name"] for st in build if st.get("mode") == "new"]
                     if any(st["op"] == "mate" for st in build) else []))
        stages = []
        for st in build:
            b.step(st)
            stages.append(b.total())
        stage = "measure"
        try:
            obs.update(b.observe(any(st["op"] in SHEET_OPS for st in build)))
        except RuntimeError as e:
            # every step built and Fusion then could not measure what it built: unmeasured
            # (adapters/README.md), in Fusion's own words
            obs.update(status="unmeasured", message=" ".join(str(e).split())[:600])
        obs["stage_volumes"] = stages
        if obs.get("status") == "unmeasured":
            return obs
        if getattr(b, "measures", None) is not None:
            obs["measures"] = b.measures
        if getattr(b, "mesh_file", None):
            obs["asked_mesh"] = b.mesh_file          # measured by the adapter, outside Fusion
        obs["status"] = "built"
        obs.setdefault("message", "")
        if job.get("mesh") and obs.get("bbox"):
            stage = "mesh"
            try:
                obs["mesh_chord"] = write_mesh([x for x in b.all_bodies() if x.isSolid], obs, job["mesh"])
            except Exception as e:  # noqa: BLE001  no mesh is an observation too
                obs["mesh_error"] = ("%s: %s" % (type(e).__name__, " ".join(str(e).split())))[:200]
    except Unsupported as e:
        obs = {"id": job["id"], "status": "unsupported", "message": str(e)[:600]}
    except Refused as e:
        obs = {"id": job["id"], "status": "refused", "message": str(e)[:600]}
    except RuntimeError as e:
        status, msg = classify(e)
        obs = {"id": job["id"], "status": status, "message": msg[:600]}
    except Exception as e:  # noqa: BLE001  an error of this file, not of Fusion
        obs = {"id": job["id"], "status": "crash",
               "message": ("adapter error at %s: %s" % (stage, traceback.format_exc()[-500:]))[:600]}
    finally:
        if b is not None:
            b.close()
    return obs


def observe_json(job_text):
    return json.dumps(observe(json.loads(job_text)))
