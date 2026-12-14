"""Build one recipe inside freecadcmd and write down what happened.

Started by adapters/freecad.py with two environment variables: OC_BUILD, a JSON file that
holds only the item's id and build recipe, and OC_OUT, where the observation goes. This
file sees no expected value. It uses FreeCAD's public Python API (the Part module, and
other built-in workbenches' features where Part has no command) the way a user of the
Part workbench would.

Steps done with another built-in workbench's own feature:
  pattern_linear, pattern_circular   PartDesign's LinearPattern (a second direction is its
                                     Direction2) or PolarPattern of the feature, the feature
                                     made again as PartDesign's subtractive (or additive)
                                     cylinder or box in a Body whose base feature is the body
                                     before it
  std_hole                           PartDesign's Hole, ISO metric profile: the size's
                                     clearance hole at the fit (ISO 273) or, threaded with the
                                     thread not modelled, its tap drill (ISO 2306)
  mate                               the Assembly workbench: a grounded joint for each fixed
                                     part, a Cylindrical joint for concentric, a Distance joint
                                     between the planes for flush and coincident, an Angle joint
                                     for angle; the assembly's own solver places the parts
  pipe                               BIM's Pipe along a Draft Wire through the points, the
                                     wire's corners rounded at the bend radius (its FilletRadius)
  mesh_solid                         Mesh's import of the triangles (written as an STL file),
                                     Part's Create shape from mesh (sewn, at the command's
                                     tolerance of 0.1 mm) and Part's Convert to solid
  split_face                         Part's Projection on surface (Edges mode) of the profile
                                     onto the picked face, then Part's Slice of the body by
                                     the projected edges, each edge a tool of its own
  link, combine, edit                a recipe with a link is built as one document of Part's
                                     Box, Cylinder, Fuse, Cut and Common objects and an
                                     App::Link to the source: an edit sets the primitive's
                                     property and the document is recomputed
  measure face_area, volume_at       Face.Area of the face at the pick; Shape.Volume of the body
                                     whose solid Shape.isInside puts the point in
  measure curvature                  Face.curvatureAt the picked point: the larger of the two
                                     principal curvatures in magnitude

Unsupported, FreeCAD 26.3 having no command for them (with the reason, in the observation):
mold_split, frame, lattice, subdiv, and the measures draft_angle, min_thickness, undercut,
cut_length, compare and short_edges.

Where the Part workbench has no command for a step:
  split                             the body is intersected with each half-space
  shell with no face removed         the body less its inward offset
  hole                               cuts with a cylinder, and a cone or a wider cylinder
  sweep of a tube                    the outer sweep less the inner one
  scale by unequal factors           transformGeometry, which rewrites every surface
  delete_face                        the kernel's defeaturing
  measure                            MatrixOfInertia of the solid; the volume of common() of the two
                                     solids; distToShape between them
  contains                           Shape.isInside, with and without the faces counted (on: only with)
  distance                           distToShape from a vertex at the point
  edge_length                        Edge.Length of the edge at the picked point
  section                            Shape.slice by the plane, the wires made a face
                                     (FaceMakerBullseye), its Area
  topology                           Solids, and each solid's Shells, Vertexes, Edges, Faces and
                                     the faces' Wires: Euler-Poincare gives the genus
  helix_sweep                        PartDesign's Additive Helix of a sketch of the profile (in a
                                     document of its own), joined or cut with Part's booleans
  fillet_variable                    makeFillet(r1, r2, edges), the radius linear from the edge's first vertex
  chamfer_angle, full_round          unsupported (Part's makeChamfer takes two distances; no full round)
  edit                               unsupported: the worker builds Part shapes, which keep no history
                                     (but see link above)
  constrained profile                a Sketcher sketch of the rough polygon with the recipe's constraints,
                                     solved by Sketcher's solve() (anything but 0 is a refusal)
  resize_hole, configurations        unsupported (no Part command)
  roundtrip                          Part's exportStep (or exportIges, the writer set to the IGES
                                     preference's B-REP mode) of all bodies as one compound, in
                                     inches where asked (the export preference's unit), then
                                     Part.read; with several bodies, the solids read back are given
                                     the bodies' names in the order they were written
  offset_face, vertex_chamfer, move_face   unsupported
  sheets                             a sheet is a Part face or shell; extrude, revolve, makeLoft
                                     (ruled, not solid), makePipeShell (not solid) and Part.Face
                                     of a wire make it
  thicken                            makeOffsetShape with fill (a closed shell it answers with
                                     is made a solid); half on each side: the sheet is first
                                     offset by half the thickness, then thickened
  stitch                             sewShape of the sheets, then Part.Solid of the closed shell
  sheet_trim                         generalFuse of the sheet with each tool's surface, the
                                     surface made larger than the sheet (Part has no trim of a
                                     sheet by a surface); the piece at the point is kept, and a
                                     fuse that does not cut the sheet apart is refused
  sheet_offset                       makeOffsetShape without fill
  sheet_extend                       unsupported
"""
import json
import math
import os
import time
import traceback

import FreeCAD as App
import Part

V = App.Vector
AXES = {"+x": V(1, 0, 0), "+y": V(0, 1, 0), "+z": V(0, 0, 1)}


class Unsupported(Exception):
    pass


class Refused(Exception):
    pass


# steps and measures with no command in FreeCAD 26.3 (Part, PartDesign, Sketcher, Draft, Mesh,
# Assembly, BIM, TechDraw or any other built-in workbench), each with the reason
NO_COMMAND = {
    "mold_split": "FreeCAD has no core and cavity command",
    "frame": "FreeCAD's frame command (BIM Frame) sweeps the profile along each edge with no mitre or "
             "butt corners and keeps no cut list; frame and weldment tools are add-ons",
    "lattice": "FreeCAD has no lattice command (lattice tools are add-ons)",
    "subdiv": "FreeCAD has no subdivision-surface (SubD or T-spline) body",
}
NO_MEASURE = {
    "draft_angle": "FreeCAD has no draft analysis",
    "min_thickness": "FreeCAD has no thickness analysis",
    "undercut": "FreeCAD has no draft or undercut analysis",
    "cut_length": "FreeCAD has no frame or weldment command, so no cut list",
    "compare": "FreeCAD has no command that compares two bodies (BIM's IFC Shape Diff compares two IFC "
               "documents by GlobalId, in the GUI only, and gives no volumes)",
    "short_edges": "FreeCAD's Check Geometry counts no edges shorter than a given length",
}


def F(x):
    return float(x)


def P(p):
    return V(*[float(c) for c in p])


def dist(shape, pt):
    return shape.distToShape(Part.Vertex(pt))[0]


def tol_of(pick):
    return max(1e-9, float(pick["margin"]) / 4)


def edges_at(shape, pick):
    pt, tol = P(pick["point"]), tol_of(pick)
    found = [e for e in shape.Edges if dist(e, pt) < tol]
    if not found:
        raise Refused("no edge at the picked point")
    return found


def face_at(shape, pick):
    pt = P(pick["point"])
    best = min(shape.Faces, key=lambda f: dist(f, pt))
    if dist(best, pt) > tol_of(pick):
        raise Refused("no face at the picked point")
    return best


def plane_face(shape, plane):
    """The flat face that lies in the given plane."""
    pt, n = P(plane["point"]), P(plane["normal"])
    n.normalize()
    size = max(shape.BoundBox.DiagonalLength, 1e-9)
    for f in shape.Faces:
        if f.Surface.TypeId != "Part::GeomPlane":
            continue
        fn = f.normalAt(0, 0)
        if abs(abs(fn.dot(n)) - 1) < 1e-9 and abs((f.CenterOfMass - pt).dot(n)) < 1e-9 * size:
            return f
    raise Refused("no face in the neutral plane")


def checked(shape, what):
    if shape is None or shape.isNull():
        raise Refused("%s returned no shape" % what)
    return shape


def tool_of(st):
    op = st["op"]
    if op == "box":
        s = [F(x) for x in st["size"]]
        return Part.makeBox(s[0], s[1], s[2], P(st["min"]))
    if op == "cylinder":
        return Part.makeCylinder(F(st["r"]), F(st["h"]), P(st["base"]),
                                 AXES[st["axis"]] if isinstance(st["axis"], str) else P(st["axis"]))
    if op == "cone":
        return Part.makeCone(F(st["r0"]), F(st["r1"]), F(st["h"]), P(st["base"]), AXES[st["axis"]])
    if op == "sphere":
        return Part.makeSphere(F(st["r"]), P(st["center"]))
    if op == "torus":
        return Part.makeTorus(F(st["R"]), F(st["r"]), P(st["center"]), AXES[st["axis"]])
    return None


def combine(bodies, mode, target, tool):
    if mode == "join":
        bodies[target] = checked(bodies[target].fuse(tool), "the union")
    elif mode == "cut":
        bodies[target] = checked(bodies[target].cut(tool), "the cut")
    elif mode == "intersect":
        bodies[target] = checked(bodies[target].common(tool), "the intersection")
    else:
        raise Unsupported("mode %r" % mode)


def pattern(bodies, feats, st):
    """PartDesign's LinearPattern (a second direction is its Direction2) or PolarPattern
    (all round: Extent mode, 360 degrees) of the patterned feature. The feature is made
    again as PartDesign's own subtractive (cut) or additive (join) cylinder or box in a Body
    whose base feature is the body before it; the pattern's shape is the body's."""
    fst, before, after = feats[st["feature"]]
    if fst.get("mode") not in ("cut", "join") or fst["op"] not in ("cylinder", "box"):
        raise Unsupported("a pattern of a %s %s (the worker makes only a cut or joined cylinder or box "
                          "again as a PartDesign feature)" % (fst.get("mode"), fst["op"]))
    if bodies.get(fst["target"]) is not after:
        raise Unsupported("a pattern of a feature that a later step changed")
    doc = App.newDocument("pattern")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = before
        body = doc.addObject("PartDesign::Body", "Body")
        body.BaseFeature = base
        kind = ("Subtractive" if fst["mode"] == "cut" else "Additive") + fst["op"].capitalize()
        feat = body.newObject("PartDesign::" + kind, "Feature")
        if fst["op"] == "cylinder":
            feat.Radius, feat.Height = F(fst["r"]), F(fst["h"])
            axis = AXES[fst["axis"]] if isinstance(fst["axis"], str) else P(fst["axis"])
            feat.Placement = App.Placement(P(fst["base"]), App.Rotation(V(0, 0, 1), axis))
        else:
            feat.Length, feat.Width, feat.Height = [F(x) for x in fst["size"]]
            feat.Placement = App.Placement(P(fst["min"]), App.Rotation())

        def line(point, direction):
            """A PartDesign datum line through the point along the direction (its z)."""
            ln = body.newObject("PartDesign::Line", "Line")
            ln.Placement = App.Placement(point, App.Rotation(V(0, 0, 1), direction))
            return (ln, [""])

        n = int(st["count"])
        if st["op"] == "pattern_linear":
            pat = body.newObject("PartDesign::LinearPattern", "Pattern")
            pat.Originals = [feat]
            pat.Direction = line(V(0, 0, 0), P(st["dir"]))
            pat.Mode, pat.Offset, pat.Occurrences = "Spacing", F(st["pitch"]), n
            # each spacing the Offset (-1). Spacings2 starts as [0.0], which would put the
            # second row on the first: both are set
            pat.Spacings = [-1.0] * (n - 1)
            n2 = int(st.get("count2", 1))
            if n2 > 1:
                pat.Direction2 = line(V(0, 0, 0), P(st["dir2"]))
                pat.Mode2, pat.Offset2, pat.Occurrences2 = "Spacing", F(st["pitch2"]), n2
                pat.Spacings2 = [-1.0] * (n2 - 1)
        else:
            pat = body.newObject("PartDesign::PolarPattern", "Pattern")
            pat.Originals = [feat]
            pat.Axis = line(P(st["axis"]["point"]), P(st["axis"]["dir"]))
            pat.Mode, pat.Angle, pat.Occurrences = "Extent", 360, n
        for f in (feat, pat):
            f.Refine = False                    # as Part's booleans: faces are not merged
        doc.recompute()
        for f in (feat, pat):
            if not f.isValid() or f.Shape.isNull():
                raise Refused("the %s did not build: %s" % (f.TypeId, f.getStatusString()))
        return pat.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def chamfer(shape, st):
    edges = [e for pk in st["edges"] for e in edges_at(shape, pk)]
    d1, d2 = F(st["d1"]), F(st["d2"])
    if d1 == d2 or "d1_face" not in st:
        return checked(shape.makeChamfer(d1, edges), "the chamfer")
    # Part's chamfer takes two distances and no face. Build it both ways and keep the one
    # whose new edge on the d1 face is d1 from the picked edge.
    pe, pf = P(st["edges"][0]["point"]), P(st["d1_face"]["point"])
    # the tangent at the picked point: on a curved edge it is not the tangent at the edge's start
    try:
        t = edges[0].tangentAt(edges[0].Curve.parameter(pe))
    except Exception:
        t = edges[0].tangentAt(edges[0].FirstParameter)
    u = pf - pe
    u = u - t * u.dot(t)
    u.normalize()
    want = pe + u * d1
    last = None
    for a, b in ((d1, d2), (d2, d1)):
        try:
            s = checked(shape.makeChamfer(a, b, edges), "the chamfer")
        except Exception as e:  # noqa: PERF203
            last = e
            continue
        if any(dist(e, want) < max(1e-9, d1 * 1e-6) for e in s.Edges):
            return s
    raise Refused("the chamfer did not put d1 on the picked face: %s" % last)


def shell(shape, st):
    t = F(st["t"])
    if t <= 0:
        raise Refused("a wall thickness of %r" % t)
    if st["open"]:
        return checked(shape.makeThickness([face_at(shape, pk) for pk in st["open"]], -t, 1e-6), "the shell")
    last = None
    for join in (0, 2):
        try:
            inner = shape.makeOffsetShape(-t, 1e-6, join=join)
            if inner.isNull() or not inner.Solids:
                raise Refused("the inward offset is empty")
            return checked(shape.cut(inner), "the shell")
        except Exception as e:  # noqa: PERF203
            last = e
    raise Refused(str(last))


def draft(shape, st):
    def index(f):
        return next(i for i, g in enumerate(shape.Faces) if g.isSame(f)) + 1

    sides = ["Face%d" % index(face_at(shape, pk)) for pk in st["faces"]]
    neutral = "Face%d" % index(plane_face(shape, st["neutral"]))
    angle = math.degrees(math.atan(F(st["slope"])))
    v0 = shape.Volume
    doc = App.newDocument("draft")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        body = doc.addObject("PartDesign::Body", "Body")
        body.BaseFeature = base
        d = body.newObject("PartDesign::Draft", "Draft")
        d.Base = (base, sides)
        d.NeutralPlane = (base, [neutral])
        d.Angle = angle
        status = ""
        for rev in (False, True):
            d.Reversed = rev
            doc.recompute()
            status = d.getStatusString()
            if not d.isValid() or d.Shape.isNull():
                continue
            s = d.Shape.copy()
            if s.Volume < v0:           # the recipe leans the faces inward
                return s
        raise Refused("the draft did not build leaning inward: %s" % status)
    finally:
        App.closeDocument(doc.Name)


def split(shape, plane):
    n = P(plane["normal"])
    n.normalize()
    bb = shape.BoundBox
    size = 4 * bb.DiagonalLength + 1
    half = Part.makeBox(2 * size, 2 * size, size, V(-size, -size, 0))
    sols = []
    for sign in (1, -1):
        h = half.copy()
        h.Placement = App.Placement(P(plane["point"]), App.Rotation(V(0, 0, 1), n * sign))
        sols += shape.common(h).Solids
    if len(sols) < 2:
        raise Refused("the plane does not split the body")
    return Part.makeCompound(sols)


def frame(pl):
    """A sketch plane's origin, x, y and normal: y is normal x x."""
    o, x, n = P(pl["point"]), P(pl["x"]), P(pl["normal"])
    return o, x, n.cross(x), n


def on(fr, uv):
    return fr[0] + fr[1] * F(uv[0]) + fr[2] * F(uv[1])


def profile(pl, prof):
    """The closed wire of a sketched profile."""
    fr = frame(pl)
    kind = prof["kind"]
    if kind == "polygon":
        pts = [on(fr, p) for p in prof["points"]]
        return Part.makePolygon(pts + [pts[0]])
    if kind == "constrained":
        return constrained(fr, prof)
    if kind == "offset":
        # Part's makeOffset2D of the polygon's face, join 2 (sides extended to meet: sharp corners)
        face = Part.Face(profile(pl, prof["of"]))
        try:
            off = face.makeOffset2D(F(prof["d"]), 2)
        except Part.OCCError as e:
            raise Refused("makeOffset2D failed: %s" % e)
        faces = off.Faces
        if len(faces) != 1 or faces[0].Area < 1e-9:
            raise Refused("makeOffset2D gave %d faces" % len(faces))
        return faces[0].OuterWire
    c, r = on(fr, prof["center"]), F(prof["r"])
    if kind == "circle":
        return Part.Wire([Part.Circle(c, fr[3], r).toShape()])
    if kind == "halfdisc":       # the half on the +x side of its diameter
        a, m, b = c - fr[2] * r, c + fr[1] * r, c + fr[2] * r
        return Part.Wire([Part.Arc(a, m, b).toShape(), Part.makeLine(b, a)])
    raise Unsupported("a %s profile" % kind)


def constrained(fr, prof):
    """A Sketcher sketch of the rough polygon (side i from point i to i + 1, its ends held
    coincident), the recipe's constraints added (Distance, Equal, Perpendicular,
    Parallel) and solved by Sketcher's solver; its wire, placed in the recipe's plane."""
    import Sketcher
    doc = App.newDocument("constrained")
    try:
        sk = doc.addObject("Sketcher::SketchObject", "Profile")
        pts = [App.Vector(F(u), F(v), 0) for u, v in prof["points"]]
        n = len(pts)
        for i in range(n):
            sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % n]), False)
        for i in range(n):
            sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % n, 1))
        for c in prof["constraints"]:
            if c["type"] == "length":
                sk.addConstraint(Sketcher.Constraint("Distance", c["line"], F(c["value"])))
            elif c["type"] in ("equal", "perpendicular", "parallel"):
                a, b = c["lines"]
                sk.addConstraint(Sketcher.Constraint(c["type"].capitalize(), a, b))
            else:
                raise Unsupported("a sketch constraint of type %r" % c["type"])
        got = sk.solve()
        if got != 0:
            raise Refused("Sketcher's solver did not solve the sketch (solve() = %d)" % got)
        doc.recompute()
        wires = sk.Shape.Wires
        if len(wires) != 1 or not wires[0].isClosed():
            raise Refused("the solved sketch is not one closed wire")
        m = App.Matrix(fr[1].x, fr[2].x, fr[3].x, fr[0].x, fr[1].y, fr[2].y, fr[3].y, fr[0].y,
                       fr[1].z, fr[2].z, fr[3].z, fr[0].z, 0, 0, 0, 1)
        w = wires[0].copy()
        w.transformShape(m)
        return w
    finally:
        App.closeDocument(doc.Name)


def chain_edges(pl, chain):
    """The edges of an open chain of lines and arcs in a sketch plane."""
    fr = frame(pl)
    at = [F(c) for c in chain["start"]]
    edges = []
    for seg in chain["segments"]:
        to = [F(c) for c in seg["to"]]
        if seg["kind"] == "line":
            edges.append(Part.makeLine(on(fr, at), on(fr, to)))
        else:
            c = [F(x) for x in seg["center"]]
            right = seg["turn"] == "right"
            r = math.hypot(at[0] - c[0], at[1] - c[1])
            a0 = math.atan2(at[1] - c[1], at[0] - c[0])
            a1 = math.atan2(to[1] - c[1], to[0] - c[0])
            if right and a1 >= a0:
                a1 -= 2 * math.pi
            if not right and a1 <= a0:
                a1 += 2 * math.pi
            am = (a0 + a1) / 2
            mid = [c[0] + r * math.cos(am), c[1] + r * math.sin(am)]
            edges.append(Part.Arc(on(fr, at), on(fr, mid), on(fr, to)).toShape())
        at = to
    return edges


def curve_wire(pl, curve):
    if curve.get("kind") == "path":
        return Part.Wire(chain_edges(pl, curve))
    return profile(pl, curve)


def sheet_of(st):
    """The sheet a sheet step makes."""
    op = st["op"]
    if op == "sheet_patch":
        return Part.Face(profile(st["plane"], st["profile"]))
    if op == "sheet_extrude":
        fr = frame(st["plane"])
        w = curve_wire(st["plane"], st["curve"])
        w.translate(fr[3] * -F(st["d2"]))
        return w.extrude(fr[3] * (F(st["d1"]) + F(st["d2"])))
    if op == "sheet_revolve":
        ax = st["axis"]
        return curve_wire(st["plane"], st["curve"]).revolve(P(ax["point"]), P(ax["dir"]), F(st["angle"]))
    if op == "sheet_loft":
        secs = [Part.Vertex(P(s["apex"]["point"])) if "apex" in s else curve_wire(s["plane"], s["curve"])
                for s in st["sections"]]
        return Part.makeLoft(secs, False, True)
    if op == "sheet_sweep":
        route, sec = st["path"], st["section"]
        fr = frame(route["plane"])
        edges = []
        for e in chain_edges(route["plane"], dict(route, kind="path")):
            edges.append(e)
        wire = Part.Wire(edges)
        start = on(fr, route["start"])
        t = edges[0].tangentAt(edges[0].FirstParameter)
        t.normalize()
        if sec["kind"] == "circle":
            w = Part.Wire([Part.Circle(start, t, F(sec["r"])).toShape()])
        elif sec["kind"] == "segment":
            h = F(sec["h"]) / 2
            w = Part.Wire([Part.makeLine(start - fr[3] * h, start + fr[3] * h)])
        else:
            raise Unsupported("a %s section" % sec["kind"])
        return wire.makePipeShell([w], False, True)
    raise Unsupported(op)


def side_sign(sheet, side):
    """+1 when the direction points the way the sheet's own normal does at the point."""
    pt, d = P(side["point"]), P(side["dir"])
    face = min(sheet.Faces, key=lambda f: dist(f, pt))
    if dist(face, pt) > 1e-6 * max(1.0, sheet.BoundBox.DiagonalLength):
        raise Refused("the point is not on the sheet")
    u, v = face.Surface.parameter(pt)
    n = face.normalAt(u, v)
    return 1 if n.dot(d) > 0 else -1


def thicken_sheet(sheet, st):
    t = F(st["t"])
    if st.get("both"):
        sheet = checked(sheet.makeOffsetShape(-t / 2, 1e-7), "the half offset")
        out = sheet.makeOffsetShape(t, 1e-7, fill=True)
    else:
        out = sheet.makeOffsetShape(side_sign(sheet, st["toward"]) * t, 1e-7, fill=True)
    if not out.Solids and out.ShapeType == "Shell" and out.isClosed():
        # the offset can answer with the closed shell of the wall rather than its solid
        out = Part.Solid(out)
    return solid_of(out, "the thickening")


def stitch_sheets(sheets):
    comp = Part.makeCompound(sheets)
    comp.sewShape(1e-5)             # the recipe's tolerance, mm
    shells = comp.Shells
    if len(shells) == 1 and shells[0].isClosed():
        s = Part.Solid(shells[0])
        if s.Volume < 0:
            s = s.reversed()
        return s
    return shells[0] if len(shells) == 1 else comp


def big_surface(face, size):
    """The tool face's surface, made far larger than the sheet it cuts."""
    srf = face.Surface
    u0, u1, v0, v1 = face.ParameterRange
    pu, pv = srf.isUPeriodic(), srf.isVPeriodic()
    if pu:
        u0, u1 = 0.0, srf.UPeriod()
    else:
        u0, u1 = u0 - size, u1 + size
    if pv:
        v0, v1 = 0.0, srf.VPeriod()
    else:
        v0, v1 = v0 - size, v1 + size
    return srf.toShape(u0, u1, v0, v1)


def inner_point(face):
    """A point inside the face: the middle of the first triangle of its mesh, put back on
    the face's surface."""
    pts, tris = face.tessellate(face.BoundBox.DiagonalLength / 50)
    a, b, c = (pts[i] for i in tris[0])
    u, v = face.Surface.parameter((a + b + c) * (1.0 / 3))
    return face.Surface.value(u, v)


def trim_sheet(bodies, st):
    sheet = bodies[st["body"]]
    size = 4 * sheet.BoundBox.DiagonalLength + 1
    for tl in st["tools"]:
        tool = bodies[tl["body"]]
        pt = P(tl["point"])
        face = min(tool.Faces, key=lambda f: dist(f, pt))
        res, _ = sheet.generalFuse([big_surface(face, size)])
        # the pieces of the sheet: the faces of the fused result that lie on the sheet (a
        # point inside each face, the middle of one of its triangles, on the uncut sheet)
        eps = 1e-7 * max(1.0, sheet.BoundBox.DiagonalLength)
        pieces = [f for f in res.Faces if dist(sheet, inner_point(f)) < eps]
        if len(pieces) <= len(sheet.Faces):
            # a trim cuts the sheet apart; a tool the fuse finds no crossing with is refused
            raise Refused("the tool's surface does not cut the sheet")
        keep = P(st["keep"]["point"])
        near = [f for f in pieces if dist(f, keep) < tol_of(st["keep"])]
        if not near:
            raise Refused("no piece of the cut sheet at the kept point")
        sheet = near[0] if len(near) == 1 else Part.Shell(near)
    return sheet


def solid_of(shape, what):
    """The solid a sketched feature made. Which way round the sketch's face is turned is
    this file's choice, not the recipe's: a solid that comes out inside out is turned."""
    checked(shape, what)
    if len(shape.Solids) != 1:
        raise Refused("%s made %d solids" % (what, len(shape.Solids)))
    s = shape.Solids[0]
    if s.Volume < 0:
        s = s.reversed()
    if not s.isValid() or s.Volume <= 0:
        raise Refused("%s is not a solid" % what)
    return s


def extrude(st):
    fr = frame(st["plane"])
    d1, d2 = F(st["d1"]), F(st["d2"])
    face = Part.Face(profile(st["plane"], st["profile"]))
    if "taper" not in st:
        face.translate(fr[3] * -d2)
        return solid_of(face.extrude(fr[3] * (d1 + d2)), "the extrusion")
    doc = App.newDocument("extrude")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = face
        e = doc.addObject("Part::Extrusion", "Extrude")
        e.Base, e.DirMode, e.Dir, e.Solid = base, "Custom", fr[3], True
        e.LengthFwd, e.LengthRev = d1, d2
        e.TaperAngle = e.TaperAngleRev = math.degrees(math.atan(F(st["taper"])))   # outward is positive
        doc.recompute()
        if not e.isValid() or e.Shape.isNull():
            raise Refused("the tapered extrusion did not build: %s" % e.getStatusString())
        return solid_of(e.Shape.copy(), "the tapered extrusion")
    finally:
        App.closeDocument(doc.Name)


def revolve(st):
    face = Part.Face(profile(st["plane"], st["profile"]))
    ax = st["axis"]
    return solid_of(face.revolve(P(ax["point"]), P(ax["dir"]), F(st["angle"])), "the revolve")


def sweep(st):
    path, sec = st["path"], st["section"]
    fr = frame(path["plane"])
    at = [F(c) for c in path["start"]]
    edges, first = [], None
    for seg in path["segments"]:
        to = [F(c) for c in seg["to"]]
        if seg["kind"] == "line":
            edges.append(Part.makeLine(on(fr, at), on(fr, to)))
            tangent = [to[0] - at[0], to[1] - at[1]]
        else:
            c = [F(x) for x in seg["center"]]
            right = seg["turn"] == "right"
            r = math.hypot(at[0] - c[0], at[1] - c[1])
            a0 = math.atan2(at[1] - c[1], at[0] - c[0])
            a1 = math.atan2(to[1] - c[1], to[0] - c[0])
            if right and a1 >= a0:
                a1 -= 2 * math.pi
            if not right and a1 <= a0:
                a1 += 2 * math.pi
            if abs(to[0] - at[0]) + abs(to[1] - at[1]) < 1e-12 * max(r, 1e-300):      # a whole circle
                edges.append(Part.Circle(on(fr, c), fr[3] * (-1 if right else 1), r).toShape())
            else:
                am = (a0 + a1) / 2
                mid = [c[0] + r * math.cos(am), c[1] + r * math.sin(am)]
                edges.append(Part.Arc(on(fr, at), on(fr, mid), on(fr, to)).toShape())
            tangent = [at[1] - c[1], c[0] - at[0]] if right else [c[1] - at[1], at[0] - c[0]]
        first = first or tangent
        at = to
    wire = Part.Wire(edges)
    ln = math.hypot(*first)
    t = fr[1] * (first[0] / ln) + fr[2] * (first[1] / ln)
    across = fr[3].cross(t)                      # in the path's plane, left of the path
    start = on(fr, path["start"])

    def swept(w):
        return solid_of(wire.makePipeShell([w], True, True), "the sweep")

    if sec["kind"] == "disc":
        return swept(Part.Wire([Part.Circle(start, t, F(sec["r"])).toShape()]))
    if sec["kind"] == "ring":                    # Part sweeps one wire: the tube is the outer sweep less the inner
        outer = swept(Part.Wire([Part.Circle(start, t, F(sec["r"])).toShape()]))
        inner = swept(Part.Wire([Part.Circle(start, t, F(sec["r"]) - F(sec["t"])).toShape()]))
        return solid_of(outer.cut(inner), "the tube")
    if sec["kind"] == "rect":
        w, h = F(sec["w"]) / 2, F(sec["h"]) / 2
        pts = [start + across * a + fr[3] * b for a, b in ((-w, -h), (w, -h), (w, h), (-w, h))]
        return swept(Part.makePolygon(pts + [pts[0]]))
    raise Unsupported("a %s section" % sec["kind"])


def loft(st):
    secs = [Part.Vertex(P(s["apex"]["point"])) if "apex" in s else profile(s["plane"], s["profile"])
            for s in st["sections"]]
    return solid_of(Part.makeLoft(secs, True, True), "the loft")


def hole(shape, st):
    """Part has no hole command: the hole is cut with a cylinder, and a cone or a wider
    cylinder where the recipe asks for a point, a countersink or a counterbore."""
    p, d = P(st["at"]["point"]), P(st["dir"])
    d.normalize()
    r = F(st["d"]) / 2
    if r <= 0:
        raise Refused("a hole of diameter %r" % (2 * r))
    tools = []
    if st["depth"] is None:
        tools.append(Part.makeCylinder(r, 2 * shape.BoundBox.DiagonalLength + 1, p, d))
    else:
        depth = F(st["depth"])
        if depth <= 0:
            raise Refused("a hole of depth %r" % depth)
        tools.append(Part.makeCylinder(r, depth, p, d))
        if st["tip"] == "cone":                  # a 90 degree point below the shoulder
            tools.append(Part.makeCone(r, 0, r, p + d * depth, d))
    if st["kind"] == "counterbore" and F(st["cb_depth"]) > 0:
        tools.append(Part.makeCylinder(F(st["cb_d"]) / 2, F(st["cb_depth"]), p, d))
    if st["kind"] == "countersink" and F(st["cs_d"]) / 2 > r:      # 90 degrees: as deep as it is wider
        R = F(st["cs_d"]) / 2
        tools.append(Part.makeCone(R, r, R - r, p, d))
    for t in tools:
        shape = checked(shape.cut(t), "the hole")
    return shape


def scale(shape, st):
    f = [F(x) for x in st["factors"]]
    c = P(st["about"]["point"])
    m = App.Matrix(f[0], 0, 0, c.x * (1 - f[0]), 0, f[1], 0, c.y * (1 - f[1]), 0, 0, f[2], c.z * (1 - f[2]), 0, 0, 0, 1)
    if f[0] == f[1] == f[2]:
        s = shape.copy()
        s.transformShape(m)
        return s
    return checked(shape.transformGeometry(m), "the scale")


def delete_faces(shape, st):
    faces = [face_at(shape, pk) for pk in st["faces"]]
    out = checked(shape.defeaturing(faces), "the face removal")
    if len(out.Faces) == len(shape.Faces) and abs(out.Volume - shape.Volume) <= 1e-12 * abs(shape.Volume):
        raise Refused("the faces were not removed")       # the kernel hands back the body unchanged
    return out


def helix(st):
    """PartDesign's Additive Helix of a sketch of the profile, about the sketch's V axis (the
    recipe's axis: the plane's point is on it and its y is the axis), in pitch-turns mode,
    right-handed (counter-clockwise about the axis, checked on a quarter turn). The helix
    is made in a document of its own and its shape joined to the Part bodies."""
    import Sketcher  # noqa: F401
    o, x, y, n = frame(st["plane"])
    doc = App.newDocument("helix")
    try:
        body = doc.addObject("PartDesign::Body", "Body")
        sk = body.newObject("Sketcher::SketchObject", "Profile")
        sk.Placement = App.Placement(App.Matrix(x.x, y.x, n.x, o.x, x.y, y.y, n.y, o.y, x.z, y.z, n.z, o.z, 0, 0, 0, 1))
        prof = st["profile"]
        if prof["kind"] == "polygon":
            pts = [V(F(u), F(v), 0) for u, v in prof["points"]]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                sk.addGeometry(Part.LineSegment(a, b))
        elif prof["kind"] == "circle":
            sk.addGeometry(Part.Circle(V(F(prof["center"][0]), F(prof["center"][1]), 0), V(0, 0, 1), F(prof["r"])))
        else:
            raise Unsupported("a helix of a %s profile" % prof["kind"])
        doc.recompute()
        h = body.newObject("PartDesign::AdditiveHelix", "Helix")
        h.Profile = sk
        h.ReferenceAxis = (sk, ["V_Axis"])
        h.Mode = "pitch-turns-angle"
        h.Pitch = F(st["pitch"])
        h.Turns = F(st["turns"])
        h.LeftHanded = False
        doc.recompute()
        if "Invalid" in h.State or "Error" in h.State or h.Shape.isNull():
            raise Refused("the helix was not made: %s" % ", ".join(h.State))
        return h.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def mesh_solid(st):
    """Mesh's import of the recipe's triangles, written as an ASCII STL file (a change of
    format only), Part's Create shape from mesh (makeShapeFromMesh, sewn, at the command's
    tolerance of 0.1 mm) and Part's Convert to solid (Part.Solid of the shell)."""
    import Mesh
    path = os.path.join(os.path.dirname(os.environ["OC_OUT"]), "triangles.stl")
    vs = [[F(c) for c in v] for v in st["vertices"]]
    lines = ["solid triangles"]
    for tri in st["triangles"]:
        lines += [" facet normal 0 0 0", "  outer loop"]
        lines += ["   vertex %r %r %r" % tuple(vs[k]) for k in tri]
        lines += ["  endloop", " endfacet"]
    with open(path, "w", encoding="ascii") as f:
        f.write("\n".join(lines + ["endsolid triangles", ""]))
    mesh = Mesh.Mesh(path)
    shape = Part.Shape()
    shape.makeShapeFromMesh(mesh.Topology, 0.1, True)
    shell = shape if shape.ShapeType == "Shell" else Part.Shell(shape.Faces)
    return solid_of(Part.Solid(shell), "the solid of the mesh")


def pipe(st):
    """BIM's Pipe (Arch.makePipe) along a Draft Wire through the points, the wire's corners
    rounded at the bend radius by its own FilletRadius; the pipe's profile a circle of the
    section's outer diameter, with its wall thickness."""
    import Arch
    import Draft
    sec = st["section"]
    if sec["kind"] != "ring":
        raise Unsupported("a pipe of a %s section" % sec["kind"])
    fr = frame(st["plane"])
    doc = App.newDocument("pipe")
    try:
        wire = Draft.make_wire([on(fr, uv) for uv in st["points"]], closed=False, face=False)
        wire.FilletRadius = F(st["bend_radius"])
        doc.recompute()
        p = Arch.makePipe(wire)
        p.ProfileType = "Circle"
        p.Diameter = 2 * F(sec["r"])
        p.WallThickness = F(sec["t"])
        doc.recompute()
        if not p.isValid() or p.Shape.isNull():
            raise Refused("the pipe did not build: %s" % p.getStatusString())
        return solid_of(p.Shape.copy(), "the pipe")
    finally:
        App.closeDocument(doc.Name)


def std_hole(shape, st):
    """PartDesign's Hole in a Body whose base feature is the body, placed by a sketch on the
    point square to the direction: ISO metric profile at the size, unthreaded at the fit
    (FreeCAD's clearance table, ISO 273) or threaded with the thread not modelled (its tap
    drill, ISO 2306); through all, or to the depth with a flat bottom."""
    p, d = P(st["at"]["point"]), P(st["dir"])
    d.normalize()
    fits = {"fine": "Fine", "medium": "Medium", "coarse": "Coarse"}
    doc = App.newDocument("hole")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        body = doc.addObject("PartDesign::Body", "Body")
        body.BaseFeature = base
        sk = body.newObject("Sketcher::SketchObject", "Position")
        sk.Placement = App.Placement(p, App.Rotation(V(0, 0, 1), -d))     # the hole runs against the normal
        sk.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 1.0), False)
        doc.recompute()
        h = body.newObject("PartDesign::Hole", "Hole")
        h.Profile = (sk, ["Edge1"])
        h.ThreadType = "ISOMetricProfile"
        sizes = [s for s in h.getEnumerationsOfProperty("ThreadSize") if s.split("x")[0] == st["size"]]
        if not sizes:
            raise Unsupported("no ISO metric size %s in FreeCAD's table" % st["size"])
        h.ThreadSize = sizes[0]
        if st["standard"] == "ISO 273" and st.get("fit") in fits:
            h.Threaded = False
            h.ThreadFit = fits[st["fit"]]
        elif st["standard"] == "ISO 2306":
            h.Threaded, h.ModelThread = True, False
        else:
            raise Unsupported("a %s hole" % st["standard"])
        if st["depth"] is None:
            h.DepthType = "ThroughAll"
        else:
            h.DepthType, h.Depth = "Dimension", F(st["depth"])
        h.DrillPoint = "Flat"
        h.Refine = False
        doc.recompute()
        if not h.isValid() or h.Shape.isNull():
            raise Refused("the hole did not build: %s" % h.getStatusString())
        return h.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def split_face(shape, st):
    """Part's Projection on surface (Part::ProjectOnSurface, Edges mode) of the profile's
    edges along the direction onto the picked face, then Part's Slice (BOPTools' slice,
    Standard mode) of the body by the projected edges, which splits the face along them.
    The projection is a compound of separate edges, and the slice joins the edges of one
    tool shape at their ends only if they are separate tools: given as one compound, a
    projected rectangle splits no face of a cylinder. So each edge is a tool of its own,
    as Part's Explode compound would make them."""
    from BOPTools import SplitAPI
    face = face_at(shape, st["face"])
    name = "Face%d" % (next(i for i, g in enumerate(shape.Faces) if g.isSame(face)) + 1)
    doc = App.newDocument("project")
    try:
        body = doc.addObject("Part::Feature", "Body")
        body.Shape = shape
        prof = doc.addObject("Part::Feature", "Profile")
        prof.Shape = profile(st["plane"], st["profile"])
        pj = doc.addObject("Part::ProjectOnSurface", "Projection")
        pj.SupportFace = (body, [name])
        pj.Projection = [(prof, ["Edge%d" % (i + 1) for i in range(len(prof.Shape.Edges))])]
        pj.Direction = P(st["dir"])
        pj.Mode = "Edges"
        doc.recompute()
        if not pj.isValid() or pj.Shape.isNull() or not pj.Shape.Edges:
            raise Refused("the projection gave no edges on the face: %s" % pj.getStatusString())
        return checked(SplitAPI.slice(shape, [e.copy() for e in pj.Shape.Edges], "Standard"), "the slice")
    finally:
        App.closeDocument(doc.Name)


def mate(bodies, st):
    """The Assembly workbench, driven as its own tests drive it from the console: each body
    a Part::Feature in an assembly, a grounded joint for each fixed part, and a joint for
    each rule between the faces picked where the parts start. concentric is a Cylindrical
    joint; flush and coincident a Distance joint between the two planes, which holds the
    second plane at the distance from the first along the z of the first face's joint frame
    (FreeCAD takes that from the plane's own normal, so the offset along a's outward normal
    is given its sign); angle an Angle joint, the angle between the joint frames' z (the
    angle, or 180 degrees less it where one frame's z points out of its part and the other's
    in; which way round is the start place's, as for every rule). As in the GUI, each joint
    is solved when it is made, the part it brings in moved to it first; then the assembly is
    solved, and each part's placement is its body's."""
    import JointObject
    import UtilsAssembly
    kinds = {"concentric": "Cylindrical", "coincident": "Distance", "flush": "Distance", "angle": "Angle"}
    doc = App.newDocument("mate")
    try:
        asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
        group = asm.newObject("Assembly::JointGroup", "Joints")
        parts = {}
        for name, shape in bodies.items():
            parts[name] = asm.newObject("Part::Feature", "Part")
            parts[name].Shape = shape
        doc.recompute()

        def element(side):
            shape = parts[side["body"]].Shape
            f = face_at(shape, side["face"])
            return "Face%d" % (next(i for i, g in enumerate(shape.Faces) if g.isSame(f)) + 1)

        def outward(ref, plc):
            """+1 where the joint frame's z is the face's outward normal, -1 where it is the opposite."""
            face = ref[0].Shape.getElement(ref[1][0])
            n = face.normalAt(*face.Surface.parameter(face.CenterOfMass))
            z = UtilsAssembly.getJcsGlobalPlc(plc, ref).Rotation.multVec(V(0, 0, 1))
            return 1 if z.dot(n) > 0 else -1

        named = [(element(r["a"]), element(r["b"])) for r in st["rules"]]     # where the parts start
        for name in st["fixed"]:
            JointObject.GroundedJoint(group.newObject("App::FeaturePython", "Ground"), parts[name])
        for rule, (fa, fb) in zip(st["rules"], named):
            if rule["type"] not in kinds:
                raise Unsupported("a %s mate" % rule["type"])
            a, b = parts[rule["a"]["body"]], parts[rule["b"]["body"]]
            j = group.newObject("App::FeaturePython", "Joint")
            JointObject.Joint(j, JointObject.JointTypes.index(kinds[rule["type"]]))
            j.Proxy.setJointConnectors(j, [[a, [fa, fa]], [b, [fb, fb]]])
            first = outward(j.Reference1, j.Placement1)      # the joint may have put b first
            if rule["type"] in ("flush", "coincident"):
                d = F(rule.get("offset", "0")) * first
                j.Distance = d if j.Reference1[0] is a else -d
            elif rule["type"] == "angle":
                deg = math.degrees(math.atan2(abs(F(rule["sin"])), F(rule["cos"])))
                j.Angle = deg if first * outward(j.Reference2, j.Placement2) > 0 else 180 - deg
        got = asm.solve()
        if got != 0:
            raise Refused("the assembly's solver did not solve it (solve() = %d)" % got)
        for name, part in parts.items():
            bodies[name] = part.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


SKETCHED = {"extrude": extrude, "revolve": revolve, "sweep": sweep, "loft": loft, "helix_sweep": helix,
            "mesh_solid": mesh_solid, "pipe": pipe}


def measure(bodies, st):
    """The measures a closing step asks for, from the Part module's own properties."""
    sols = [s for b in bodies.values() for s in b.Solids]
    got = {}
    for what in st["what"]:
        if what == "mesh":
            # MeshPart's mesher at the chord asked (LinearDeflection, absolute), written as STL
            # for the adapter to measure with cadexact.mesh
            import Mesh
            import MeshPart
            if st.get("format") != "stl":
                raise Unsupported("a %s mesh" % st.get("format"))
            mesh = Mesh.Mesh()
            for s in sols:
                mesh.addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=F(st["chord"]), Relative=False))
            path = os.path.join(os.path.dirname(os.environ["OC_OUT"]), "asked.stl")
            mesh.write(path)
            got["_stl"] = path
            continue
        if what == "inertia":
            if len(sols) != 1:
                raise Refused("the inertia of %d solids" % len(sols))
            m = sols[0].MatrixOfInertia          # about the centre of mass, along the world axes, density 1
            got.update(ixx=m.A11, iyy=m.A22, izz=m.A33, pxy=-m.A12, pyz=-m.A23, pzx=-m.A31)
        elif what in ("interference", "clearance"):
            if "bodies" in st:                  # more than two bodies: the two named
                pair = [bodies[k] for k in st["bodies"]]
            elif len(sols) != 2:
                raise Refused("%s between %d solids" % (what, len(sols)))
            else:
                pair = sols
            if what == "interference":
                got[what] = sum(s.Volume for s in pair[0].common(pair[1]).Solids)
            else:
                got[what] = pair[0].distToShape(pair[1])[0]
        elif what == "contains":
            body = bodies[st["body"]]
            for k, pt in enumerate(st["points"]):
                got["contains.%d" % k] = place(body, P(pt))
        elif what == "distance":
            got[what] = bodies[st["body"]].distToShape(Part.Vertex(P(st["point"])))[0]
        elif what == "edge_length":
            found = edges_at(bodies[st["body"]], st["edge"])
            if len(found) != 1:
                raise Refused("%d edges at the picked point" % len(found))
            got[what] = found[0].Length
        elif what == "section":
            got[what] = section_area(bodies[st["body"]], st["plane"])
        elif what == "topology":
            got.update(topology(sols))
        elif what == "face_area":
            for k, pk in enumerate(st["faces"]):
                got["face_area.%d" % k] = face_at(bodies[st["body"]], pk).Area
        elif what == "volume_at":
            for k, pt in enumerate(st["points"]):
                holds = [b for b in bodies.values() if any(s.isInside(P(pt), 1e-7, False) for s in b.Solids)]
                if len(holds) != 1:
                    raise Refused("%d bodies hold the point %s" % (len(holds), json.dumps(pt)))
                got["volume_at.%d" % k] = sum(s.Volume for s in holds[0].Solids)
        elif what == "curvature":
            face = face_at(bodies[st["body"]], st["face"])
            u, v = face.Surface.parameter(P(st["face"]["point"]))
            try:
                k1, k2 = face.curvatureAt(u, v)
            except Part.OCCError as e:
                raise Refused("Face.curvatureAt gives no curvature at the picked point: %s" % e)
            got[what] = max(abs(k1), abs(k2))
        elif what in NO_MEASURE:
            raise Unsupported(NO_MEASURE[what])
        else:
            raise Unsupported("no measure of %r" % what)
    return got


def place(body, pt):
    """Shape.isInside, FreeCAD's solid classifier, at its default tolerance (1e-7 mm): a
    point it counts in only when points on a face count is on the boundary."""
    tol = 1e-7
    with_faces = body.isInside(pt, tol, True)
    without = body.isInside(pt, tol, False)
    if with_faces and not without:
        return "on"
    return "inside" if without else "outside"


def section_area(body, plane):
    """Shape.slice (Part's section of a shape by a plane), its wires made one face with the
    holes inside the outlines (FaceMakerBullseye), and that face's area."""
    n = P(plane["normal"])
    n.normalize()
    wires = body.slice(n, n.dot(P(plane["point"])))
    if not wires:
        return 0.0
    face = Part.makeFace(wires, "Part::FaceMakerBullseye")
    return face.Area


def topology(sols):
    """solids, voids and genus. Part counts a solid's shells, vertices, edges, faces and
    each face's wires (loops); Euler-Poincare, V - E + F - (L - F) = 2 (S - G), gives the
    genus G summed over the solid's shells. Degenerate edges (a sphere's poles) are not
    edges of the cell complex and are not counted."""
    voids = genus2 = 0
    for s in sols:
        V_ = len(s.Vertexes)
        E = sum(1 for e in s.Edges if not e.Degenerated)
        Fc = len(s.Faces)
        L = sum(len(f.Wires) for f in s.Faces)
        S = len(s.Shells)
        voids += S - 1
        genus2 += 2 * S - (V_ - E + Fc - (L - Fc))
    if genus2 % 2:
        raise Refused("the topology counts give an odd Euler characteristic")
    return {"solids": len(sols), "voids": voids, "genus": genus2 // 2}


def run(build):
    bodies, feats, stages, asked = {}, {}, [], {}

    def total():
        return sum(s.Volume for b in bodies.values() for s in b.Solids)

    for st in build:
        op = st["op"]
        if op in ("sheet_patch", "sheet_extrude", "sheet_revolve", "sheet_loft", "sheet_sweep"):
            bodies[st["name"]] = checked(sheet_of(st), "the sheet")
            stages.append(total())
            continue
        if op in ("thicken", "stitch", "sheet_trim", "sheet_offset", "sheet_extend"):
            if op == "thicken":
                bodies[st["body"]] = thicken_sheet(bodies[st["body"]], st)
            elif op == "stitch":
                made = stitch_sheets([bodies.pop(b) for b in st["bodies"]])
                bodies[st["name"]] = made
            elif op == "sheet_trim":
                bodies[st["body"]] = trim_sheet(bodies, st)
            elif op == "sheet_offset":
                sh = bodies[st["body"]]
                bodies[st["name"]] = checked(sh.makeOffsetShape(side_sign(sh, st["toward"]) * F(st["d"]), 1e-7),
                                             "the offset")
            else:
                raise Unsupported("no Part command extends a sheet past an edge")
            stages.append(total())
            continue
        tool = SKETCHED[op](st) if op in SKETCHED else tool_of(st)
        if tool is not None:
            if not tool.isValid() or tool.Volume <= 0:
                raise Refused("the %s is not a solid" % op)
            before = bodies.get(st.get("target"))
            if st["mode"] == "new":
                bodies[st["name"]] = tool
            else:
                combine(bodies, st["mode"], st["target"], tool)
            # the step, and its target before and after it: a pattern makes the feature again
            feats[st["name"]] = (st, before, bodies.get(st.get("target")))
        elif op == "fillet":
            r = F(st["r"])
            if r <= 0:
                raise Refused("a round of radius %r" % r)
            b = bodies[st["body"]]
            bodies[st["body"]] = checked(b.makeFillet(r, [e for pk in st["edges"] for e in edges_at(b, pk)]), "the round")
        elif op == "chamfer":
            if F(st["d1"]) <= 0 or F(st["d2"]) <= 0:
                raise Refused("a chamfer of size 0")
            bodies[st["body"]] = chamfer(bodies[st["body"]], st)
        elif op == "shell":
            bodies[st["body"]] = shell(bodies[st["body"]], st)
        elif op == "draft":
            bodies[st["body"]] = draft(bodies[st["body"]], st)
        elif op in ("pattern_linear", "pattern_circular"):
            made = pattern(bodies, feats, st)
            bodies[feats[st["feature"]][0]["target"]] = made
        elif op == "mirror":
            b = bodies[st["body"]]
            m = b.mirror(P(st["plane"]["point"]), P(st["plane"]["normal"]))
            if st["join"]:
                # A body joined to its image has every face that crosses the plane in two
                # halves. Refine it, as the Mirrored feature does by default, so that a later
                # pick of such a face names the whole face.
                joined = checked(b.fuse(m), "the union")
                try:
                    refined = joined.removeSplitter()
                    if not refined.isNull() and refined.isValid():
                        joined = refined
                except Exception:
                    pass
                bodies[st["body"]] = joined
            else:
                bodies[st["body"] + "_mirror"] = m
        elif op == "split":
            bodies[st["body"]] = split(bodies[st["body"]], st["plane"])
        elif op == "hole":
            bodies[st["body"]] = hole(bodies[st["body"]], st)
        elif op == "scale":
            for k in st["bodies"]:
                bodies[k] = scale(bodies[k], st)
        elif op == "edit":
            raise Unsupported("the worker builds Part shapes, which keep no history to edit")
        elif op == "fillet_variable":
            b = bodies[st["body"]]
            found = edges_at(b, st["edge"])
            if len(found) != 1:
                raise Refused("%d edges at the picked point" % len(found))
            e = found[0]
            # makeFillet(r1, r2, edges): r1 at the edge's first vertex, the radius linear between
            first = e.Vertexes[0].Point
            r0, r1 = F(st["r0"]), F(st["r1"])
            if (first - P(st["start"]["point"])).Length > (e.Vertexes[-1].Point - P(st["start"]["point"])).Length:
                r0, r1 = r1, r0
            bodies[st["body"]] = checked(b.makeFillet(r0, r1, [e]), "the variable fillet")
        elif op == "delete_face":
            bodies[st["body"]] = delete_faces(bodies[st["body"]], st)
        elif op == "std_hole":
            bodies[st["body"]] = std_hole(bodies[st["body"]], st)
        elif op == "split_face":
            bodies[st["body"]] = split_face(bodies[st["body"]], st)
        elif op == "mate":
            mate(bodies, st)
        elif op == "combine":
            combine(bodies, st["mode"], st["target"], bodies.pop(st["tool"]))
        elif op in NO_COMMAND:
            raise Unsupported(NO_COMMAND[op])
        elif op == "measure":
            asked.update(measure(bodies, st))
        elif op == "roundtrip":
            unit = st.get("unit", "mm")
            if st["format"] not in ("step", "iges") or unit not in ("mm", "inch"):
                raise Unsupported("a %s file in %s" % (st["format"], unit))
            path = os.path.join(os.path.dirname(os.environ["OC_OUT"]), "filed." + st["format"])
            comp = Part.makeCompound(list(bodies.values()))
            if unit != "mm":
                # the export preference "Units for export of STEP" (or IGES): Inch, set for
                # this process only as the writer's unit, like the IGES mode below
                Part.setStaticValue("write.%s.unit" % st["format"], "INCH")
            if st["format"] == "iges":
                # the IGES export preference "Solids (type 186) and shells (type 514) / B-REP
                # mode", set for this process only: the default writes trimmed surfaces
                # (type 144), which come back as faces. The preference itself is read when
                # Part loads, so it is the writer's setting that is changed here
                Part.setStaticValue("write.iges.brep.mode", 1)
                comp.exportIges(path)
            else:
                comp.exportStep(path)
            back = Part.read(path)
            if back.isNull() or not back.Solids:
                raise Refused("the %s file read back holds no solid" % st["format"].upper())
            was = list(bodies)
            sizes = [len(bodies[k].Solids) for k in was]
            bodies.clear()
            if len(was) == 1 and len(back.Solids) == 1:
                bodies[was[0]] = back.Solids[0]     # later steps name the body as before the round trip
            elif len(was) > 1 and all(sizes) and sum(sizes) == len(back.Solids):
                # the compound's solids come back in the order they were written: each body's
                # solids get its name again
                at = 0
                for k, n in zip(was, sizes):
                    got = back.Solids[at:at + n]
                    bodies[k] = got[0] if n == 1 else Part.makeCompound(got)
                    at += n
            else:
                bodies["filed"] = back
        elif op == "move":
            r, t = st["rotation"], [F(x) for x in st["translation"]]
            m = App.Matrix(F(r[0][0]), F(r[0][1]), F(r[0][2]), t[0],
                           F(r[1][0]), F(r[1][1]), F(r[1][2]), t[1],
                           F(r[2][0]), F(r[2][1]), F(r[2][2]), t[2], 0, 0, 0, 1)
            for k in list(bodies):
                s = bodies[k].copy()
                s.transformShape(m)
                bodies[k] = s
        else:
            raise Unsupported("no Part command for %r" % op)
        stages.append(total())
    return bodies, stages, asked


def linked(build):
    """A recipe with a link, built as one FreeCAD document so that the link follows its
    source: Part's Box and Cylinder objects, Part's Fuse, Cut and Common of them, and an
    App::Link to the source body. combine is Part's boolean of the two bodies' objects (the
    tool consumed); an edit sets the primitive's property (r: Radius, h: Height, size:
    Length, Width, Height), and the document's recompute rebuilds every object after it."""
    doc = App.newDocument("linked")
    try:
        objs, made, stages, asked = {}, {}, [], {}

        def shapes():
            doc.recompute()
            for o in doc.Objects:
                if not o.isValid():
                    raise Refused("%s did not recompute: %s" % (o.TypeId, o.getStatusString()))
            return {k: Part.getShape(o) for k, o in objs.items()}

        def boolean(mode, base, tool):
            kind = {"join": "Part::Fuse", "cut": "Part::Cut", "intersect": "Part::Common"}.get(mode)
            if kind is None:
                raise Unsupported("mode %r" % mode)
            b = doc.addObject(kind, "Boolean")
            b.Base, b.Tool = base, tool
            return b

        for st in build:
            op = st["op"]
            if op == "box":
                o = doc.addObject("Part::Box", "Box")
                o.Length, o.Width, o.Height = [F(x) for x in st["size"]]
                o.Placement = App.Placement(P(st["min"]), App.Rotation())
            elif op == "cylinder":
                o = doc.addObject("Part::Cylinder", "Cylinder")
                o.Radius, o.Height = F(st["r"]), F(st["h"])
                axis = AXES[st["axis"]] if isinstance(st["axis"], str) else P(st["axis"])
                o.Placement = App.Placement(P(st["base"]), App.Rotation(V(0, 0, 1), axis))
            elif op == "link":
                o = doc.addObject("App::Link", "Link")
                o.LinkedObject = objs[st["source"]]
                objs[st["name"]] = o
            elif op == "combine":
                objs[st["target"]] = boolean(st["mode"], objs[st["target"]], objs.pop(st["tool"]))
            elif op == "edit":
                o = made.get(st["step"])
                for field, value in st["set"].items():
                    if field == "r" and o is not None and o.TypeId == "Part::Cylinder":
                        o.Radius = F(value)
                    elif field == "h" and o is not None and o.TypeId == "Part::Cylinder":
                        o.Height = F(value)
                    elif field == "size" and o is not None and o.TypeId == "Part::Box":
                        o.Length, o.Width, o.Height = [F(x) for x in value]
                    else:
                        raise Unsupported("an edit of %s of the step %s" % (field, st["step"]))
            elif op == "measure":
                asked.update(measure(shapes(), st))
            else:
                raise Unsupported("no command for %r in the document a link is built in" % op)
            if op in ("box", "cylinder"):
                made[st["name"]] = o
                if st["mode"] == "new":
                    objs[st["name"]] = o
                else:
                    objs[st["target"]] = boolean(st["mode"], objs[st["target"]], o)
            stages.append(sum(s.Volume for b in shapes().values() for s in b.Solids))
        return shapes(), stages, asked
    finally:
        App.closeDocument(doc.Name)


def observe(build):
    bodies, stages, asked = (linked if any(st["op"] == "link" for st in build) else run)(build)
    sols = [s for b in bodies.values() for s in b.Solids]
    obs = {"status": "built", "bodies": len(sols), "stage_volumes": stages}
    if asked:
        obs["measures"] = asked
    if not sols:
        obs.update(volume=0.0, valid=True)
        return obs
    vol = sum(s.Volume for s in sols)
    obs["volume"] = vol
    obs["area"] = sum(s.Area for s in sols)
    if vol > 0:
        obs["centroid"] = [sum(s.Volume * s.CenterOfMass[i] for s in sols) / vol for i in range(3)]
    bbs = [s.BoundBox for s in sols]
    obs["bbox"] = {"min": [min(b.XMin for b in bbs), min(b.YMin for b in bbs), min(b.ZMin for b in bbs)],
                   "max": [max(b.XMax for b in bbs), max(b.YMax for b in bbs), max(b.ZMax for b in bbs)]}
    obs["valid"] = bool(all(b.isValid() for b in bodies.values())
                        and all(s.isValid() and all(sh.isClosed() for sh in s.Shells) for s in sols))
    if os.environ.get("OC_MESH"):
        # the body's own numbers are written first: a mesh that never finishes must not
        # cost the observation
        with open(os.environ["OC_OUT"], "w", encoding="utf-8") as f:
            json.dump(obs, f)
        write_mesh(sols, obs, os.environ["OC_MESH"])
    return obs


def write_mesh(sols, obs, path):
    """The program's own triangulation of every body, as an OBJ file for the adapter to
    measure. The chord is 1e-5 of the body's size: fine enough to tell a wrong body from
    a wrong volume report."""
    size = max(obs["bbox"]["max"][i] - obs["bbox"]["min"][i] for i in range(3))
    chord = max(size * 1e-5, 1e-9)
    try:
        lines, base = [], 1
        for s in sols:
            pts, tris = s.tessellate(chord)
            lines.extend("v %r %r %r" % (p.x, p.y, p.z) for p in pts)
            lines.extend("f %d %d %d" % (a + base, b + base, c + base) for a, b, c in tris)
            base += len(pts)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        obs["mesh_chord"] = chord
    except Exception as e:  # no mesh is an observation too
        obs["mesh_error"] = ("%s: %s" % (type(e).__name__, e))[:200]


def main():
    with open(os.environ["OC_BUILD"], encoding="utf-8") as f:
        job = json.load(f)
    t0 = time.perf_counter()
    try:
        obs = observe(job["build"])
    except Unsupported as e:
        obs = {"status": "unsupported", "message": str(e)}
    except Refused as e:
        obs = {"status": "refused", "message": str(e)}
    except Exception as e:  # an error FreeCAD or its kernel raised: a refusal in its own words
        obs = {"status": "refused", "message": ("%s: %s" % (type(e).__name__, e))[:400]}
        if isinstance(e, (KeyError, AttributeError, TypeError, NameError, IndexError)):
            obs = {"status": "crash", "message": traceback.format_exc()[-400:]}
    obs["id"] = job["id"]
    obs["seconds"] = round(time.perf_counter() - t0, 3)
    with open(os.environ["OC_OUT"], "w", encoding="utf-8") as f:
        json.dump(obs, f)


main()
