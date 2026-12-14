"""Build one recipe inside Autodesk Fusion and write down what happened.

adapters/fusion.py loads this file into Fusion's own Python, through Fusion's MCP server,
and then hands it one item at a time: the item's id and build recipe, nothing else. It
sees no expected value. It uses Fusion's public API (adsk.core and adsk.fusion) in a new
document for each item, set to direct modelling (no timeline), and closes the document
without saving it.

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
  sheets                               Fusion's surface features: Extrude, Revolve, Loft and
                                       Sweep with isSolid false (an open chain of curves as an
                                       open profile), Patch of a sketch region; Thicken
                                       (symmetric: half the thickness to each side), Stitch at
                                       the recipe's 1e-5 mm, Trim by the tool's picked face (the
                                       sheet's cells that do not hold the kept point removed),
                                       Extend (natural) of the picked edge, Offset; the side of
                                       a thicken or an offset from the face's normal at the
                                       point (its evaluator). Written from the API reference and
                                       not yet run: no Fusion was reachable when it was written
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
# steps Fusion has a command for that this worker does not drive yet (not run: no Fusion here)
NOT_WRITTEN = {"mate": "joints", "split_face": "Split Face", "mesh_solid": "Mesh to BRep", "pipe": "Pipe",
               "std_hole": "the hole command's standard sizes", "link": "derived components",
               "combine": "Combine", "subdiv": "Form (T-spline) bodies"}
NO_COMMAND = {
    "vertex_chamfer": "Fusion has no feature that cuts a corner off by a plane",
    "helix_sweep": "the adapter does not drive Fusion's Coil from a sketched profile (not written)",
    "edit": "the adapter builds features but does not edit them after (not written)",
    "fillet_variable": "the adapter does not write Fusion's variable-radius fillet (not written)",
    "full_round": "Fusion's API has no full round fillet",
    "chamfer_angle": "the adapter does not write Fusion's distance-and-angle chamfer (not written)",
    "move_face": "Fusion's API cannot move a face: its Move of faces fails in a parametric design "
                 "and ends the Fusion process in direct modelling",
}
SHEET_OPS = ("sheet_extrude", "sheet_revolve", "sheet_loft", "sheet_sweep", "sheet_patch", "sheet_offset")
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
    def __init__(self, tmp, torus_by_revolve=False):
        self.tmp = tmp
        self.torus_by_revolve = torus_by_revolve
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
        self.design.designType = adsk.fusion.DesignTypes.DirectDesignType
        self.root = self.design.rootComponent
        self.feats = self.root.features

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
        """The volume of every solid body, as the observation measures it."""
        return sum(b.getPhysicalProperties(VH).volume for b in self.all_bodies() if b.isSolid) * 1000.0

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
                d = APP.measureManager.measureMinimumDistance(e, p).value * 10.0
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

    # ---- construction geometry
    def cplane(self, point, normal):
        ci = self.root.constructionPlanes.createInput()
        ci.setByPlane(adsk.core.Plane.create(P(point), Vec(normal)))
        return self.root.constructionPlanes.add(ci)

    def caxis(self, point, direction):
        ci = self.root.constructionAxes.createInput()
        ci.setByLine(adsk.core.InfiniteLine3D.create(P(point), Vec(direction)))
        return self.root.constructionAxes.add(ci)

    def cpoint(self, point):
        ci = self.root.constructionPoints.createInput()
        ci.setByPoint(P(point))
        return self.root.constructionPoints.add(ci)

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
        return fn(st)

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

    def shape(self, st):
        name, mode = st["name"], st["mode"]
        if st["op"] == "torus" and self.torus_by_revolve:
            body = self.torus(st)
        else:
            temp = self.primitive(st)
            if temp is None:
                raise Refused("Fusion made no %s body" % st["op"])
            body = self.root.bRepBodies.add(temp)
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
        """A sheet's curve as a profile: a closed one's region, an open chain's open profile."""
        if curve.get("kind") != "path":
            return self.profile(pl, curve)[1]
        sk, fr = self.sketch(pl)
        curves, _ = self.chain(sk, fr, curve)
        return self.root.createOpenProfile(coll(curves), False)

    def new_sheet(self, name, fin, ins):
        ins.isSolid = False
        fin.add(ins)
        self.claim(name)

    def op_sheet_extrude(self, st):
        prof = self.curve_profile(st["plane"], st["curve"])
        d1, d2 = D(st["d1"]), D(st["d2"])
        sk = prof.parentSketch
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
        prof = self.curve_profile(st["plane"], st["curve"])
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
            else:
                ins.loftSections.add(self.curve_profile(sec["plane"], sec["curve"]))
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
        seed = self.root.bRepBodies.add(adsk.fusion.TemporaryBRepManager.get().copy(keep))
        before = {b.entityToken for b in items(self.root.bRepBodies)}
        make(seed)
        copies = [b for b in items(self.root.bRepBodies) if b.entityToken not in before]
        seed.deleteMe()
        if len(copies) != int(st["count"]) - 1:
            for b in copies:
                b.deleteMe()
            raise Refused("the pattern made %d copies, not %d" % (len(copies), int(st["count"]) - 1))
        self.combine(mode, target, copies)

    def op_pattern_linear(self, st):
        if "dir2" in st:
            raise Unsupported("a pattern in two directions (the adapter drives one)")
        def make(seed):
            rf = self.feats.rectangularPatternFeatures
            ins = rf.createInput(coll([seed]), self.caxis(("0", "0", "0"), st["dir"]), N(st["count"]), L(st["pitch"]),
                                 adsk.fusion.PatternDistanceType.SpacingPatternDistanceType)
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
        if st["format"] != "step" or st.get("unit", "mm") != "mm":
            raise Unsupported("a %s file in %s" % (st["format"], st.get("unit", "mm")))
        was = [k for k, bs in self.names.items() if any(b.isValid for b in bs)]
        path = os.path.join(self.tmp, "filed.step")
        if os.path.exists(path):
            os.remove(path)
        em = self.design.exportManager
        if not em.execute(em.createSTEPExportOptions(path, self.root)) or not os.path.exists(path):
            raise Refused("the STEP file was not written")
        self.doc.close(False)
        im = APP.importManager
        doc = im.importToNewDocument(im.createSTEPImportOptions(path))
        if doc is None:
            raise Refused("the STEP file was not read back")
        self.docs.append(doc)
        self.doc = doc
        self.design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        self.root = self.design.rootComponent
        self.feats = self.root.features
        self.names = {}
        back = items(self.root.bRepBodies)
        if len(was) == 1 and len(back) == 1:
            self.names[was[0]] = back          # later steps name the body as before the round trip
        self.filed = True
        try:
            os.remove(path)
        except OSError:
            pass

    def op_measure(self, st):
        got = {}
        for what in st["what"]:
            if what == "inertia":
                got.update(self.inertia(st.get("body")))
            elif what in ("interference", "clearance"):
                got.update(self.two_bodies(what))
            elif what in ("contains", "distance", "topology"):
                got.update(self.query(what, st))
            else:
                raise Unsupported("no measure of %r" % what)
        self.measures = dict(getattr(self, "measures", {}), **got)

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
                    solids += 1
                    voids += shells - 1
                    # V - E + F - (L - F) = 2 (S - G)
                    genus += shells - (v - e + 2 * f - loops) // 2
            return {"solids": solids, "voids": voids, "genus": genus}
        if len(bodies) != 1:
            raise Refused("%d solid bodies" % len(bodies))
        body = bodies[0]
        P = lambda p: adsk.core.Point3D.create(*(F(c) / 10 for c in p))
        if what == "contains":
            names = {adsk.fusion.PointContainment.PointInsidePointContainment: "inside",
                     adsk.fusion.PointContainment.PointOnPointContainment: "on",
                     adsk.fusion.PointContainment.PointOutsidePointContainment: "outside"}
            return {"contains.%d" % k: names.get(body.pointContainment(P(p)), "outside")
                    for k, p in enumerate(st["points"])}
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

    def two_bodies(self, what):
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
    lines = sk.sketchCurves.sketchLines
    first = prev = None
    for k in range(len(pts)):
        a = prev.endSketchPoint if prev else pts[0]
        b = first.startSketchPoint if (k == len(pts) - 1 and first) else pts[(k + 1) % len(pts)]
        ln = lines.addByTwoPoints(a, b)
        first = first or ln
        prev = ln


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
    else:
        raise Unsupported("a %s profile" % kind)


def classify(e):
    """A Fusion API error: (status, the program's own words). Fusion reports a feature it
    could not make as an error of the call; only its 'UnexpectedError' (an exception
    inside Fusion) is taken for a crash."""
    msg = " ".join(str(e).split())
    head = msg.split(":", 1)[0].strip()
    if head == "1":
        return "crash", msg
    return "refused", msg


def observe(job):
    """The observation of one item: {"id", "status", ...}, never raising."""
    b = None
    obs = {"id": job["id"]}
    stage = "build"
    try:
        build = job["build"]
        for st in build:
            if st["op"] in NO_COMMAND:
                raise Unsupported(NO_COMMAND[st["op"]])
        b = Build(job["tmp"], torus_by_revolve=job.get("torus") == "revolve")
        stages = []
        for st in build:
            b.step(st)
            stages.append(b.total())
        stage = "measure"
        obs.update(b.observe(any(st["op"] in SHEET_OPS for st in build)))
        obs["stage_volumes"] = stages
        if getattr(b, "measures", None) is not None:
            obs["measures"] = b.measures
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
