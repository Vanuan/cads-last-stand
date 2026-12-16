"""Build one recipe inside freecadcmd and write down what happened.

Started by adapters/freecad.py with two environment variables: OC_BUILD, a JSON file that
holds only the item's id and build recipe, and OC_OUT, where the observation goes. This
file sees no expected value. It uses FreeCAD's public Python API (the Part module, and
other built-in workbenches' features where Part has no command) the way a user of the
Part workbench would.

A shape FreeCAD makes without raising an error is kept as it is made, also when it fails
FreeCAD's own check (Shape.isValid) or holds no solid: the step is built and the
observation's valid is false, or its bodies 0 (adapters/README.md). So a cone whose two
radii are 0 (Part's Cone answers with an invalid solid of volume 0), a sketched feature, a
thickening or a helix that is not one valid solid, and a thickening Part's 3D Offset
answers with a closed shell, are not refused; nor is any size or setting refused for
FreeCAD (a shell's wall of 0 goes to Part's Thickness). Bodies built whose Volume, Area or
CenterOfMass FreeCAD then cannot compute, or whose volume is not finite, make the
observation unmeasured (adapters/README.md), in FreeCAD's words, with the bodies counted;
a stage whose volume FreeCAD cannot give is null among the stage volumes.

A recipe's boolean (a step's join, cut or intersect, a combine, the join of a mirror) is
Part's own command, as its toolbar's Union, Cut and Intersection make it (BOPTools'
BOPFeatures: a Part::MultiFuse, Part::Cut or Part::MultiCommon of the two bodies as Part
features), recomputed at the settings a new feature has. Refine is on: FreeCAD 26.3's
default, read from freecadcmd with empty user preferences, so the faces a boolean splits
are merged again. The features also work to a fuzzy value of a millionth of the diagonal
of the two bodies' bounding box (measured in freecadcmd: cubes of side 10 side by side
fuse across a gap of 2e-5 and not 5e-5, cubes of side 1000 across 2e-3 and not 5e-3), and
check their result: one that is not valid fails with "Resulting shape is invalid". A
boolean feature that does not recompute is refused in FreeCAD's words. PartDesign
features (patterns, Hole, Chamfer, the history document's features) keep their default
Refine, on, too. Shape.fuse, cut and common, which do none of this, appear only in the
compositions listed under "Where the Part workbench has no command" and in the
interference measure.

A recipe's box, cylinder, cone, sphere and torus are the Part workbench's own primitives, as
its toolbar makes them: a Part::Box, Cylinder, Cone, Sphere or Torus at its default angles
(a torus's Angle1 -180 and Angle2 180 put the seam of its tube on the inner equator, where
makeTorus puts it on the outer one), the recipe's sizes set as its properties, placed at the
corner, base or centre and turned from its z to the axis by the shortest rotation (the
rotation a user gives the Placement as an axis and an angle), recomputed in a document of
its own. FreeCAD clamps a negative length at 0, and the objects refuse a size of 0 in their
own words ("Radius of cylinder too small"), save a cone, which builds with both radii 0 and
with one radius below 0 (clamped to 0, its apex at that end). The objects build the solid
at the origin and place it; Part.makeBox, makeCylinder, makeCone, makeSphere and makeTorus
build it where it stands, and later steps can answer the two differently (measured in
freecadcmd: an inward offset of a sphere of radius 10000 placed 230 m from the origin is
"not done", of the same sphere built there it is). Besides, makeCylinder turns the side
face the other way round with another parameter range, and along x or y puts the seam
elsewhere, and at a size of 0 or less makeCylinder, makeSphere and makeTorus answer with an
invalid solid of volume 0 or an error and makeCone with an error, where the objects refuse.

A fillet, a variable fillet and a chamfer are Part's own Fillet and Chamfer objects
(Part::Fillet, Part::Chamfer), as the Part workbench's Fillet and Chamfer dialogs make them:
the body as their Base, an element of their Edges for each picked edge (its number and its
two sizes), recomputed at the settings a new object has; one that does not recompute is
refused in FreeCAD's words, and a size of 0 or less is the objects' to answer. A
distance-and-angle chamfer is PartDesign's (Part's Chamfer has no angle).

Steps done with a command's own feature, Part's or, where Part has none, another built-in
workbench's, at the settings its dialog starts with:
  pattern_linear, pattern_circular   PartDesign's LinearPattern (a second direction is its
                                     Direction2) or PolarPattern of the feature, the feature
                                     made again as PartDesign's subtractive (or additive)
                                     cylinder or box in a Body whose base feature is the body
                                     before it
  std_hole                           PartDesign's Hole, ISO metric profile: the size's
                                     clearance hole at the fit (ISO 273) or, threaded with the
                                     thread not modelled, its tap drill (ISO 2306)
  hole                               PartDesign's Hole with no thread, at the recipe's
                                     diameter: through all, or to the depth with a flat
                                     bottom or a 90 degree point below the depth (DrillForDepth
                                     off); a counterbore (its diameter and depth) or a 90
                                     degree countersink (its diameter); placed as std_hole
  chamfer_angle                      PartDesign's Chamfer, Distance and Angle: Size the
                                     setback, Angle the arctangent of the recipe's tangent;
                                     FlipDirection where the recipe's face is not the face
                                     FreeCAD lays the setback on unflipped
  draft                              PartDesign's Draft about the face in the neutral plane;
                                     Reversed where FreeCAD's pull direction is against the
                                     recipe's normal
  edit, configurations, undo, redo,  one document of PartDesign features in a Body (see
  save_reopen                        parametric below), each step a transaction of its own:
                                     an edit sets the feature's property and recomputes;
                                     configurations is Spreadsheet's configuration table;
                                     undo and redo are the document's; save_reopen saves an
                                     FCStd file, closes the document and opens the file
  sheet_extend                       the Surface workbench's Extend of the sheet's face past
                                     the picked edge, at its default sampling (32 x 32) and
                                     tolerance (0.1 mm); the length is made the fraction of
                                     the face's parameter range the command takes
  mate                               the Assembly workbench: a grounded joint for each fixed
                                     part, a Cylindrical joint for concentric, a Distance joint
                                     between the planes for flush and coincident, an Angle joint
                                     for angle; the assembly's own solver places the parts
  pipe                               BIM's Pipe along a Draft Wire through the points, the
                                     wire's corners rounded at the bend radius (its FilletRadius)
  mesh_solid                         Mesh's import of the triangles (written as an STL file),
                                     Part's Create shape from mesh (Sew shape on, at the
                                     dialog's tolerance of 0.1 mm) and Part's Convert to solid
  split_face                         Part's Projection on surface (Edges mode) of the profile
                                     onto the picked face, Part's Explode compound of it, and
                                     Part's Slice to compound of the body by the edges
  split                              Part's Slice apart of the body by Part's Plane laid in
                                     the recipe's plane, a square reaching past the body
  mirror                             Part's Mirroring of the body, its Base the plane's point
                                     and its Normal the plane's normal
  scale                              Part's Scale of the body (Uniform where the factors are
                                     equal), which scales about the origin: the body moved by
                                     minus the recipe's centre first, and back after
  delete_face                        Part's Defeaturing of the faces, as the command runs it:
                                     Shape.defeaturing, refused in its words ("Defeaturing
                                     failed") where it hands back the body itself
  shell                              with faces removed, Part's Thickness of the body, those
                                     faces its Faces, inward by the thickness; with none,
                                     Part's 3D Offset of the body inward by the thickness and
                                     Part's Cut of the body by it; each at the command's
                                     starting settings, the thickness as the recipe gives it
  thicken                            Part's 3D Offset of the sheet with Fill, on the recipe's
                                     side; half on each side: a 3D Offset of the sheet by half
                                     the thickness against its normal, and the Fill offset of
                                     that by the whole thickness
  sheet_offset                       Part's 3D Offset of the sheet, without Fill
  extrude, revolve, loft             Part's Extrude, Revolve and Loft (Ruled surface) of the
                                     profile's wire, Create solid on; the extrusion along the
                                     plane's normal (a Custom direction), the taper its
                                     TaperAngle
  sheet_patch, sheet_extrude,        a sheet is a Part face or shell: Part's Make face from
  sheet_revolve, sheet_loft          wires, and Extrude, Revolve and Loft with Create solid
                                     off, of the curve's wire
  offset profile                     Part's 2D Offset of the polygon's wire, Join Intersection
                                     (sharp corners); what it gives is extruded as it is
  sweep, sheet_sweep                 Part's Sweep of the section along the path (Frenet),
                                     Create solid on for a solid and off for a sheet; a tube
                                     is Part's Cut of the outer circle's sweep by the inner's
                                     (the Sweep makes a solid of one closed wire only)
  link, combine, edit                a recipe with a link is built as one document of Part's
                                     Box and Cylinder objects, Part's Union, Cut and
                                     Intersection of them and an App::Link to the source: an
                                     edit sets the primitive's property and the document is
                                     recomputed
  measure face_area, volume_at       Face.Area of the face at the pick; Shape.Volume of the body
                                     whose solid Shape.isInside puts the point in
  measure curvature                  Face.curvatureAt the picked point: the larger of the two
                                     principal curvatures in magnitude

Unsupported, FreeCAD 26.3 having no command for them (with the reason, in the observation):
mold_split, frame, lattice, subdiv, and the measures draft_angle, min_thickness, undercut,
cut_length, compare and short_edges.

Where the Part workbench has no command for a step (Shape.common, cut and generalFuse in
these compositions are the adapter's, not a recipe's boolean):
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
                                     document of its own), joined or cut with Part's Union or Cut
  full_round                         unsupported (no full round)
  constrained profile                a Sketcher sketch of the rough polygon with the recipe's constraints,
                                     solved by Sketcher's solve() (anything but 0 is a refusal)
  resize_hole                        unsupported (no Part command)
  roundtrip                          Part's exportStep (or exportIges, the writer set to the IGES
                                     preference's B-REP mode) of all bodies as one compound, in
                                     inches where asked (the export preference's unit), then
                                     Part.read; with several bodies, the solids read back are given
                                     the bodies' names in the order they were written
  offset_face, vertex_chamfer, move_face   unsupported
  stitch                             sewShape of the sheets (no command sews sheets), then
                                     Part's Convert to solid of the closed shell, as it comes
  sheet_trim                         generalFuse of the sheet with each tool's surface, the
                                     surface made larger than the sheet (Part has no trim of a
                                     sheet by a surface); the piece at the point is kept, and a
                                     fuse that does not cut the sheet apart is refused
"""
import json
import math
import os
import time
import traceback

import FreeCAD as App
import Part
from BOPTools import BOPFeatures, SplitFeatures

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


# the Part workbench's primitive objects, as its toolbar's Box, Cylinder, Cone, Sphere and
# Torus make them: the recipe's sizes are the object's properties, the rest stays at its
# defaults; each with the field it is placed at
PRIMITIVES = {
    "box": ("Part::Box", lambda st: zip(("Length", "Width", "Height"), st["size"]), "min"),
    "cylinder": ("Part::Cylinder", lambda st: (("Radius", st["r"]), ("Height", st["h"])), "base"),
    "cone": ("Part::Cone", lambda st: (("Radius1", st["r0"]), ("Radius2", st["r1"]), ("Height", st["h"])), "base"),
    "sphere": ("Part::Sphere", lambda st: (("Radius", st["r"]),), "center"),
    "torus": ("Part::Torus", lambda st: (("Radius1", st["R"]), ("Radius2", st["r"])), "center"),
}


def tool_of(st):
    """Part's primitive object for the step in a document of its own: its sizes set (FreeCAD
    clamps a negative length at 0), placed at the corner, base or centre and turned from its z
    to the recipe's axis by the shortest rotation, recomputed. One that does not recompute is
    refused in FreeCAD's words. None for a step that is not a primitive."""
    if st["op"] not in PRIMITIVES:
        return None
    kind, sizes, at = PRIMITIVES[st["op"]]
    axis = st.get("axis", "+z")
    axis = AXES[axis] if isinstance(axis, str) else P(axis)
    doc = App.newDocument("primitive")
    try:
        o = doc.addObject(kind, kind.split("::")[1])
        for prop, value in sizes(st):
            setattr(o, prop, F(value))
        o.Placement = App.Placement(P(st[at]), App.Rotation(V(0, 0, 1), axis))
        doc.recompute()
        if not o.isValid() or o.Shape.isNull():
            raise Refused("%s did not build: %s" % (kind, o.getStatusString()))
        return o.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


# Part's own boolean commands, as its toolbar's Union, Cut and Intersection make them
# (BOPTools.BOPFeatures, the module the commands run): a Part::MultiFuse, a Part::Cut and a
# Part::MultiCommon of the selected objects
BOOLEANS = {"join": ("make_multi_fuse", "the union"), "cut": ("make_cut", "the cut"),
            "intersect": ("make_multi_common", "the intersection")}


def part_boolean(doc, mode, target, tool):
    """Part's own boolean command for the mode on two objects of the document, the target
    first, at the settings a new feature has: Refine on, FreeCAD 26.3's default (the
    preference Mod/Part/Boolean RefineModel, unset), so the faces a boolean splits are
    merged again."""
    if mode not in BOOLEANS:
        raise Unsupported("mode %r" % mode)
    return getattr(BOPFeatures.BOPFeatures(doc), BOOLEANS[mode][0])([target.Name, tool.Name])


def combine(bodies, mode, target, tool):
    """The body and the tool as Part features in a document of their own, and Part's own
    boolean of them (part_boolean). A boolean that does not recompute is refused in
    FreeCAD's own words."""
    if mode not in BOOLEANS:
        raise Unsupported("mode %r" % mode)
    what = BOOLEANS[mode][1]
    doc = App.newDocument("boolean")
    try:
        a = doc.addObject("Part::Feature", "Target")
        a.Shape = bodies[target]
        b = doc.addObject("Part::Feature", "Tool")
        b.Shape = tool
        o = part_boolean(doc, mode, a, b)
        doc.recompute()
        if not o.isValid():
            raise Refused("%s did not build: %s" % (what, o.getStatusString()))
        bodies[target] = checked(o.Shape, what).copy()
    finally:
        App.closeDocument(doc.Name)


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
        doc.recompute()
        for f in (feat, pat):
            if not f.isValid() or f.Shape.isNull():
                raise Refused("the %s did not build: %s" % (f.TypeId, f.getStatusString()))
        return pat.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def first_face_is(shape, edge, face):
    """Whether the face is the edge's first face in the body's map of edges to faces: the face
    on which FreeCAD's chamfers lay their first size (Part's chamfer its first distance,
    PartDesign's Distance and Angle chamfer its distance unless FlipDirection is set), as
    measured in freecadcmd on boxes and cylinders, as made, moved and turned.
    Shape.ancestorsOfType lists an edge's faces in that order."""
    return shape.ancestorsOfType(edge, Part.Face)[0].isSame(face)


def edge_number(shape, edge):
    """The edge's number among the body's edges, from 1, as FreeCAD names it (Edge1, ...)."""
    return next(i for i, g in enumerate(shape.Edges) if g.isSame(edge)) + 1


def part_blend(shape, kind, elements, what):
    """Part's own Fillet or Chamfer object (Part::Fillet, Part::Chamfer), as the Part
    workbench's Fillet and Chamfer dialogs make it: its Base the body as a Part feature, each
    edge an element of its Edges (the edge's number and its two sizes: a fillet's radius at
    the start and the end of the edge, a chamfer's two distances), recomputed at the
    settings a new object has. One that does not recompute is refused in FreeCAD's words."""
    doc = App.newDocument(kind.lower())
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        o = doc.addObject("Part::" + kind, kind)
        o.Base = base
        o.Edges = elements
        doc.recompute()
        if not o.isValid() or o.Shape.isNull():
            raise Refused("%s did not build: %s" % (what, o.getStatusString()))
        return o.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def chamfer(shape, st):
    """Part's Chamfer of the picked edges (part_blend), at one distance or two. Of two,
    FreeCAD lays an element's first distance on its edge's first face (first_face_is) and
    the second on the other face, so each edge's element gives d1 first where the recipe's
    d1 face is that edge's first face and second where it is the other: worked out once,
    before building, and built once."""
    edges = [e for pk in st["edges"] for e in edges_at(shape, pk)]
    d1, d2 = F(st["d1"]), F(st["d2"])
    if d1 == d2 or "d1_face" not in st:
        return part_blend(shape, "Chamfer", [(edge_number(shape, e), d1, d1) for e in edges], "the chamfer")
    face = face_at(shape, st["d1_face"])
    return part_blend(shape, "Chamfer", [(edge_number(shape, e),) + ((d1, d2) if first_face_is(shape, e, face) else (d2, d1))
                                         for e in edges], "the chamfer")


def face_name(shape, face):
    """The face's name among the body's faces, as FreeCAD names it (Face1, ...)."""
    return "Face%d" % (next(i for i, g in enumerate(shape.Faces) if g.isSame(face)) + 1)


def shell(shape, st):
    """Hollow the body inward to the wall thickness, the thickness given to FreeCAD as the
    recipe has it: one of 0 or less is FreeCAD's to answer. With faces removed: Part's
    Thickness (Part::Thickness) of the body, those faces its Faces and the thickness its
    Value, negative for inward (measured in freecadcmd: -2 hollows a block to walls 2 thick,
    the solid makeThickness gave, face for face), at the settings the command starts with
    (Mode Skin, Join Arc, no Intersection, no Self-intersection). With none (a sealed
    void): Part's 3D Offset (Part::Offset) of the body inward by the thickness, at the
    settings the command starts with (Mode Skin, Join Arc, no Intersection, no
    Self-intersection, no Fill), and Part's Cut of the body by it. Each is recomputed once;
    one that does not recompute is refused in FreeCAD's words. Part's Thickness, which
    removes faces, refuses none ("Null input shape"), and PartDesign's Thickness with none
    leaves the body as it was (measured in freecadcmd)."""
    t = F(st["t"])
    doc = App.newDocument("shell")
    try:
        base = doc.addObject("Part::Feature", "Body")
        base.Shape = shape
        if st["open"]:
            th = doc.addObject("Part::Thickness", "Thickness")
            th.Faces = (base, [face_name(shape, face_at(shape, pk)) for pk in st["open"]])
            th.Value = -t
            doc.recompute()
            if not th.isValid() or th.Shape.isNull():
                raise Refused("the thickness did not build: %s" % th.getStatusString())
            return th.Shape.copy()
        off = doc.addObject("Part::Offset", "Offset")
        off.Source, off.Value = base, -t
        doc.recompute()
        if not off.isValid():
            raise Refused("the inward offset did not build: %s" % off.getStatusString())
        cut = part_boolean(doc, "cut", base, off)
        doc.recompute()
        if not cut.isValid():
            raise Refused("the cut did not build: %s" % cut.getStatusString())
        return checked(cut.Shape, "the shell").copy()
    finally:
        App.closeDocument(doc.Name)


def draft(shape, st):
    """PartDesign's Draft of the faces, in a Body whose base feature is the body, about the
    body's face in the neutral plane, at the arctangent of the slope. The Draft pulls along
    the neutral face's plane axis taken in the body's own frame (the axis turned back by the
    body's placement), whichever way the face itself faces, and with Reversed off leans the
    faces inward going along it: measured in freecadcmd on boxes as made, moved, turned a
    quarter about z and half a turn about x and y, and after Part's Cut, with the neutral
    face at either end. So Reversed is set, once, where that axis is against the recipe's
    normal; a draft that does not recompute is refused in FreeCAD's words."""
    def index(f):
        return next(i for i, g in enumerate(shape.Faces) if g.isSame(f)) + 1

    sides = ["Face%d" % index(face_at(shape, pk)) for pk in st["faces"]]
    face = plane_face(shape, st["neutral"])
    neutral = "Face%d" % index(face)
    angle = math.degrees(math.atan(F(st["slope"])))
    pull = shape.Placement.Rotation.inverted().multVec(face.Surface.Axis)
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
        d.Reversed = pull.dot(P(st["neutral"]["normal"])) < 0
        doc.recompute()
        if not d.isValid() or d.Shape.isNull():
            raise Refused("the draft did not build: %s" % d.getStatusString())
        return d.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def split(shape, plane):
    """Part's Slice apart (Part > Split > Slice apart: BOPTools' Slice feature in Split mode,
    whose pieces the command then explodes into an object each) of the body by Part's Plane
    primitive laid in the recipe's plane: a square centred where the plane meets the line
    through the centre of the body's bounding box along the normal, its side twice the box's
    diagonal, so that it reaches past the body all round. The slice is recomputed at the
    settings a new one has (Tolerance 0); one that does not recompute is refused in
    FreeCAD's words. Whatever pieces it gives are the result: the body whole where the plane
    only touches it, and nothing where the plane misses it (the slice is then an empty
    compound)."""
    n = P(plane["normal"])
    n.normalize()
    bb = shape.BoundBox
    centre = bb.Center - n * (bb.Center - P(plane["point"])).dot(n)
    side = 2 * bb.DiagonalLength
    turn = App.Rotation(V(0, 0, 1), n)
    doc = App.newDocument("split")
    try:
        App.setActiveDocument(doc.Name)             # the Slice is made in the active document
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        tool = doc.addObject("Part::Plane", "Plane")
        tool.Length, tool.Width = side, side
        tool.Placement = App.Placement(centre - turn.multVec(V(side / 2, side / 2, 0)), turn)
        f = SplitFeatures.makeSlice(name="Slice")
        f.Base, f.Tools, f.Mode = base, [tool], "Split"
        doc.recompute()
        if not f.isValid() or f.Shape.isNull():
            raise Refused("the slice did not build: %s" % f.getStatusString())
        return f.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def mirror(shape, plane):
    """Part's Mirroring (Part::Mirroring, Part > Mirroring...) of the body, its Base the
    recipe's point and its Normal the plane's normal (no MirrorPlane), recomputed once; one
    that does not recompute is refused in FreeCAD's words."""
    doc = App.newDocument("mirror")
    try:
        base = doc.addObject("Part::Feature", "Body")
        base.Shape = shape
        m = doc.addObject("Part::Mirroring", "Mirror")
        m.Source, m.Base, m.Normal = base, P(plane["point"]), P(plane["normal"])
        doc.recompute()
        if not m.isValid() or m.Shape.isNull():
            raise Refused("the mirror did not build: %s" % m.getStatusString())
        return m.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def frame(pl):
    """A sketch plane's origin, x, y and normal: y is normal x x."""
    o, x, n = P(pl["point"]), P(pl["x"]), P(pl["normal"])
    return o, x, n.cross(x), n


def on(fr, uv):
    return fr[0] + fr[1] * F(uv[0]) + fr[2] * F(uv[1])


def offset2d(wire, d):
    """Part's 2D Offset (Part::Offset2D) of the polygon's wire by d, Join Intersection (the
    sides extended or trimmed to meet in sharp corners, as the recipe's offset is), every
    other setting as the command's task panel starts (Mode Pipe, Fill, Intersection and
    Self-intersection off), recomputed once; one that does not recompute is refused in
    FreeCAD's words. What it gives is the profile, as it is."""
    doc = App.newDocument("offset2d")
    try:
        src = doc.addObject("Part::Feature", "Profile")
        src.Shape = wire
        o = doc.addObject("Part::Offset2D", "Offset2D")
        o.Source, o.Value, o.Join = src, d, "Intersection"
        return built(doc, o, "the 2D offset")
    finally:
        App.closeDocument(doc.Name)


def profile(pl, prof):
    """The closed wire of a sketched profile (an offset: what Part's 2D Offset gives)."""
    fr = frame(pl)
    kind = prof["kind"]
    if kind == "polygon":
        pts = [on(fr, p) for p in prof["points"]]
        return Part.makePolygon(pts + [pts[0]])
    if kind == "constrained":
        return constrained(fr, prof)
    if kind == "offset":
        return offset2d(profile(pl, prof["of"]), F(prof["d"]))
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
        return part_face(profile(st["plane"], st["profile"]))
    if op == "sheet_extrude":
        return part_extrude(st["plane"], curve_wire(st["plane"], st["curve"]), F(st["d1"]), F(st["d2"]), False)
    if op == "sheet_revolve":
        return part_revolve(curve_wire(st["plane"], st["curve"]), st["axis"], F(st["angle"]), False)
    if op == "sheet_loft":
        return part_loft([Part.Vertex(P(s["apex"]["point"])) if "apex" in s else curve_wire(s["plane"], s["curve"])
                          for s in st["sections"]], False)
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
        return part_sweep(wire, [w], False)
    raise Unsupported(op)


def side_sign(sheet, side):
    """+1 when the direction points the way the sheet's own normal does at the point: at
    the point of the sheet nearest it, which is the point itself unless FreeCAD has fitted
    the sheet's surface anew (an extended sheet lies within its fit's tolerance of it)."""
    pt, d = P(side["point"]), P(side["dir"])
    face = min(sheet.Faces, key=lambda f: dist(f, pt))
    u, v = face.Surface.parameter(pt)
    n = face.normalAt(u, v)
    return 1 if n.dot(d) > 0 else -1


def part_offset(sheet, steps, what):
    """Part's 3D Offset (Part::Offset) of the sheet, each (value, fill) of steps an offset of
    the one before (the first of the sheet), every other setting as the command starts (Mode
    Skin, Join Arc, no Intersection, no Self-intersection), recomputed once. One that does
    not recompute is refused in FreeCAD's words; what the last one gives is the result, as
    it is (a closed shell where Fill gives one is not made a solid)."""
    doc = App.newDocument("offset")
    try:
        src = doc.addObject("Part::Feature", "Sheet")
        src.Shape = sheet
        for i, (value, fill) in enumerate(steps):
            off = doc.addObject("Part::Offset", "Offset%d" % i)
            off.Source, off.Value, off.Fill = src, value, fill
            doc.recompute()
            if not off.isValid() or off.Shape.isNull():
                raise Refused("%s did not build: %s" % (what, off.getStatusString()))
            src = off
        return src.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def thicken_sheet(sheet, st):
    """Part's 3D Offset of the sheet by the thickness with Fill on (the command's own way of
    making a solid of a sheet), on the side the recipe's direction points to. Half on each
    side: a 3D Offset of the sheet by half the thickness against its normal, without Fill,
    and the Fill offset of that by the whole thickness (the command offsets one way)."""
    t = F(st["t"])
    if st.get("both"):
        return part_offset(sheet, [(-t / 2, False), (t, True)], "the thickening")
    return part_offset(sheet, [(side_sign(sheet, st["toward"]) * t, True)], "the thickening")


def stitch_sheets(sheets):
    """The sheets sewn with sewShape at the recipe's tolerance (FreeCAD 26.3 has no command
    that sews sheets: no command makes the Surface workbench's Sewing object, and Part's
    Shape builder makes a shell of faces without sewing them, measured on two sheets of a
    cube 1e-6 apart) and, where one closed shell comes of it, Part's Convert to solid as
    the command runs it, Part.Solid of the shell, kept as it comes."""
    comp = Part.makeCompound(sheets)
    comp.sewShape(1e-5)             # the recipe's tolerance, mm
    shells = comp.Shells
    if len(shells) == 1 and shells[0].isClosed():
        return Part.Solid(shells[0])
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


def built(doc, obj, what):
    """The document recomputed once and the feature's shape; a feature that does not
    recompute is refused in FreeCAD's words."""
    doc.recompute()
    if not obj.isValid() or obj.Shape.isNull():
        raise Refused("%s did not build: %s" % (what, obj.getStatusString()))
    return obj.Shape.copy()


def part_face(wire):
    """Part's Make face from wires (Part::Face) of the profile, at the command's face maker
    (Part::FaceMakerUnified)."""
    doc = App.newDocument("face")
    try:
        src = doc.addObject("Part::Feature", "Profile")
        src.Shape = wire
        f = doc.addObject("Part::Face", "Face")
        f.Sources = [src]
        return built(doc, f, "the face")
    finally:
        App.closeDocument(doc.Name)


def part_extrude(plane, wire, d1, d2, solid, taper=None):
    """Part's Extrude (Part::Extrusion) of the profile: LengthFwd d1 along the plane's normal
    and LengthRev d2 against it, Create solid on for a solid and off for a sheet, the taper's
    arctangent its TaperAngle and TaperAngleRev where the recipe has one (outward is
    positive), every other setting as the command's task panel starts (Reversed and
    Symmetric off, face maker Part::FaceMakerUnified). The direction is the plane's normal
    as a Custom direction: what the panel's starting Along normal gives a sketch in the
    recipe's plane; the profile here is a plain wire, whose own normal FreeCAD may turn
    either way."""
    fr = frame(plane)
    doc = App.newDocument("extrude")
    try:
        base = doc.addObject("Part::Feature", "Profile")
        base.Shape = wire
        e = doc.addObject("Part::Extrusion", "Extrude")
        e.Base, e.DirMode, e.Dir, e.Solid = base, "Custom", fr[3], solid
        e.LengthFwd, e.LengthRev = d1, d2
        if taper is not None:
            e.TaperAngle = e.TaperAngleRev = math.degrees(math.atan(taper))
        return built(doc, e, "the extrusion")
    finally:
        App.closeDocument(doc.Name)


def part_revolve(wire, axis, angle, solid):
    """Part's Revolve (Part::Revolution) of the profile about the axis (its Base the axis's
    point, its Axis the direction) by the angle, Create solid on for a solid and off for a
    sheet, Symmetric angle off as the task panel starts."""
    doc = App.newDocument("revolve")
    try:
        src = doc.addObject("Part::Feature", "Profile")
        src.Shape = wire
        r = doc.addObject("Part::Revolution", "Revolve")
        r.Source, r.Base, r.Axis, r.Angle, r.Solid = src, P(axis["point"]), P(axis["dir"]), angle, solid
        return built(doc, r, "the revolve")
    finally:
        App.closeDocument(doc.Name)


def part_loft(sections, solid):
    """Part's Loft (Part::Loft) through the sections in the recipe's order, each a wire or
    an apex's vertex: Ruled surface on (the recipe joins each section to the next by
    straight lines), Create solid on for a solid and off for a sheet, Closed off as the
    task panel starts."""
    doc = App.newDocument("loft")
    try:
        secs = []
        for i, s in enumerate(sections):
            o = doc.addObject("Part::Feature", "Section%d" % i)
            o.Shape = s
            secs.append(o)
        lo = doc.addObject("Part::Loft", "Loft")
        lo.Sections, lo.Ruled, lo.Solid, lo.Closed = secs, True, solid, False
        return built(doc, lo, "the loft")
    finally:
        App.closeDocument(doc.Name)


def extrude(st):
    return part_extrude(st["plane"], profile(st["plane"], st["profile"]), F(st["d1"]), F(st["d2"]), True,
                        F(st["taper"]) if "taper" in st else None)


def revolve(st):
    return part_revolve(profile(st["plane"], st["profile"]), st["axis"], F(st["angle"]), True)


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
    if sec["kind"] == "disc":
        return part_sweep(wire, [Part.Wire([Part.Circle(start, t, F(sec["r"])).toShape()])], True)
    if sec["kind"] == "ring":
        return part_sweep(wire, [Part.Wire([Part.Circle(start, t, F(sec["r"])).toShape()]),
                                 Part.Wire([Part.Circle(start, t, F(sec["r"]) - F(sec["t"])).toShape()])], True)
    if sec["kind"] == "rect":
        w, h = F(sec["w"]) / 2, F(sec["h"]) / 2
        pts = [start + across * a + fr[3] * b for a, b in ((-w, -h), (w, -h), (w, h), (-w, h))]
        return part_sweep(wire, [Part.makePolygon(pts + [pts[0]])], True)
    raise Unsupported("a %s section" % sec["kind"])


def part_sweep(path, sections, solid):
    """Part's Sweep (Part::Sweep) of the section along the path (its Spine the path's
    edges), Create solid on for a solid and off for a sheet, Frenet on as the task panel
    starts, the feature's starting Transition (Right corner). Each recomputed once; one that
    does not recompute is refused in FreeCAD's words. Part's Sweep makes a solid of one
    closed wire only (measured in freecadcmd: of an annulus face it sweeps the outer circle
    alone, of the two circles as one compound it fails), so a tube is Part's Cut of the
    sweep of the outer circle by the sweep of the inner one: sections holds the outer wire
    and, for a tube, the inner."""
    doc = App.newDocument("sweep")
    try:
        spine = doc.addObject("Part::Feature", "Path")
        spine.Shape = path
        made = []
        for i, s in enumerate(sections):
            sec = doc.addObject("Part::Feature", "Section%d" % i)
            sec.Shape = s
            sw = doc.addObject("Part::Sweep", "Sweep%d" % i)
            sw.Sections = [sec]
            sw.Spine = (spine, ["Edge%d" % (k + 1) for k in range(len(path.Edges))])
            sw.Solid, sw.Frenet = solid, True
            made.append(sw)
        if len(made) == 1:
            return built(doc, made[0], "the sweep")
        cut = part_boolean(doc, "cut", made[0], made[1])
        doc.recompute()
        for o in made:
            if not o.isValid() or o.Shape.isNull():
                raise Refused("the sweep did not build: %s" % o.getStatusString())
        return built(doc, cut, "the tube")
    finally:
        App.closeDocument(doc.Name)


def loft(st):
    return part_loft([Part.Vertex(P(s["apex"]["point"])) if "apex" in s else profile(s["plane"], s["profile"])
                      for s in st["sections"]], True)


def setp(obj, **props):
    """Set a feature's properties, in the order given. A property this FreeCAD's feature
    does not have, or a choice its enumeration does not offer, makes the step unsupported:
    the release has no such command."""
    for name, value in props.items():
        if name not in obj.PropertiesList:
            raise Unsupported("FreeCAD %s's %s has no %s" % (".".join(App.Version()[:3]), obj.TypeId, name))
        if isinstance(value, str) and obj.getTypeIdOfProperty(name) == "App::PropertyEnumeration" \
                and value not in obj.getEnumerationsOfProperty(name):
            raise Unsupported("FreeCAD %s's %s offers no %s %r" % (".".join(App.Version()[:3]), obj.TypeId,
                                                                     name, value))
        setattr(obj, name, value)


def set_hole(h, st):
    """The recipe's hole as PartDesign Hole's settings: no thread, the recipe's diameter;
    through all, or to the depth with a flat bottom or a 90 degree point below the depth
    (DrillForDepth off: the depth is the cylinder's); a counterbore (its diameter and
    depth) or a 90 degree countersink (its diameter)."""
    setp(h, ThreadType="None", Diameter=F(st["d"]))
    if st["depth"] is None:
        setp(h, DepthType="ThroughAll")
    else:
        setp(h, DepthType="Dimension", Depth=F(st["depth"]))
    if st["tip"] == "cone":
        setp(h, DrillPoint="Angled", DrillPointAngle=90.0, DrillForDepth=False)
    elif st["tip"] == "flat":
        setp(h, DrillPoint="Flat")
    else:
        raise Unsupported("a hole with a %s tip" % st["tip"])
    if st["kind"] == "counterbore":
        setp(h, HoleCutType="Counterbore", HoleCutDiameter=F(st["cb_d"]), HoleCutDepth=F(st["cb_depth"]))
    elif st["kind"] == "countersink":
        setp(h, HoleCutType="Countersink", HoleCutDiameter=F(st["cs_d"]), HoleCutCountersinkAngle=90.0)
    elif st["kind"] != "simple":
        raise Unsupported("a %s hole" % st["kind"])


def hole_in(body, st):
    """PartDesign's Hole in the body, placed by a sketch on the recipe's point square to its
    direction (the hole runs against the sketch's normal) that holds a circle at the
    centre, as in std_hole."""
    p, d = P(st["at"]["point"]), P(st["dir"])
    d.normalize()
    sk = body.newObject("Sketcher::SketchObject", "Position")
    sk.Placement = App.Placement(p, App.Rotation(V(0, 0, 1), -d))
    sk.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 1.0), False)
    body.Document.recompute()
    h = body.newObject("PartDesign::Hole", "Hole")
    h.Profile = (sk, ["Edge1"])
    set_hole(h, st)
    return h


def hole(shape, st):
    """PartDesign's Hole (hole_in) in a Body whose base feature is the body."""
    doc = App.newDocument("hole")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        body = doc.addObject("PartDesign::Body", "Body")
        body.BaseFeature = base
        h = hole_in(body, st)
        doc.recompute()
        if not h.isValid() or h.Shape.isNull():
            raise Refused("the hole did not build: %s" % h.getStatusString())
        return h.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def chamfer_angle(shape, st):
    """PartDesign's Chamfer, Distance and Angle, in a Body whose base feature is the body:
    Size is the setback on one face of the edge and Angle the angle from that face (the
    arctangent of the recipe's tangent). FreeCAD lays the setback on the edge's first face
    (first_face_is), or with FlipDirection on its other face, so FlipDirection is set, once,
    where the recipe's d face is the other face; a chamfer that does not recompute is
    refused in FreeCAD's words."""
    edges = [e for pk in st["edges"] for e in edges_at(shape, pk)]
    names = ["Edge%d" % (next(i for i, g in enumerate(shape.Edges) if g.isSame(e)) + 1) for e in edges]
    d = F(st["d"])
    face = face_at(shape, st["d_face"])
    first = {first_face_is(shape, e, face) for e in edges}
    if len(first) != 1:
        raise Unsupported("a distance-and-angle chamfer on edges whose d face is the first face of some and "
                          "not of others (FlipDirection is one setting for all the feature's edges)")
    doc = App.newDocument("chamfer")
    try:
        base = doc.addObject("Part::Feature", "Base")
        base.Shape = shape
        body = doc.addObject("PartDesign::Body", "Body")
        body.BaseFeature = base
        c = body.newObject("PartDesign::Chamfer", "Chamfer")
        c.Base = (base, names)
        setp(c, ChamferType="Distance and Angle", Size=d, Angle=math.degrees(math.atan(F(st["tan"]))),
             FlipDirection=not first.pop())
        doc.recompute()
        if not c.isValid() or c.Shape.isNull():
            raise Refused("the chamfer did not build: %s" % c.getStatusString())
        return c.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def extend_sheet(sheet, st):
    """The Surface workbench's Extend (Surface::Extend) of the sheet's face past the picked
    edge: FreeCAD samples the face's surface over its parameter range made longer on that
    side (32 x 32 points, its default) and fits a B-spline surface through the points (at
    its default tolerance, 0.1 mm). The command takes the extension as a fraction of the
    face's parameter range: the recipe's length divided by the range and by the surface's
    speed across the edge (constant along the parameter on a plane, a cylinder and a
    cone)."""
    import Surface  # noqa: F401
    faces = sheet.Faces
    if len(faces) != 1:
        raise Unsupported("an extension of a sheet of %d faces" % len(faces))
    face = faces[0]
    pt = P(st["edge"]["point"])
    edge = min(edges_at(face, st["edge"]), key=lambda e: dist(e, pt))
    u0, u1, v0, v1 = face.ParameterRange
    srf = face.Surface
    uvs = [srf.parameter(edge.valueAt(edge.FirstParameter + k * (edge.LastParameter - edge.FirstParameter) / 4))
           for k in (1, 2, 3)]
    tol = 1e-7 * max(1.0, u1 - u0, v1 - v0)
    sides = [s for s, k, at in (("UNeg", 0, u0), ("UPos", 0, u1), ("VNeg", 1, v0), ("VPos", 1, v1))
             if all(abs(uv[k] - at) < tol for uv in uvs)]
    if len(sides) != 1:
        raise Unsupported("the picked edge is not one side of the face's parameter range")
    side = sides[0]
    u, v = uvs[1]
    speed = srf.getDN(u, v, 1, 0).Length if side[0] == "U" else srf.getDN(u, v, 0, 1).Length
    span = (u1 - u0) if side[0] == "U" else (v1 - v0)
    doc = App.newDocument("extend")
    try:
        f = doc.addObject("Part::Feature", "Sheet")
        f.Shape = face
        e = doc.addObject("Surface::Extend", "Extend")
        e.Face = (f, ["Face1"])
        setp(e, ExtendUSymetric=False, ExtendVSymetric=False)
        setp(e, ExtendUNeg=0.0, ExtendUPos=0.0, ExtendVNeg=0.0, ExtendVPos=0.0)
        setp(e, **{"Extend" + side: F(st["d"]) / (speed * span)})
        doc.recompute()
        if not e.isValid() or e.Shape.isNull():
            raise Refused("the extension did not build: %s" % e.getStatusString())
        return e.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def scale(shape, st):
    """Part's Scale (Part::Scale, Part > Scale) of the body: Uniform with its UniformScale
    where the three factors are equal, otherwise XScale, YScale and ZScale, recomputed once;
    one that does not recompute is refused in FreeCAD's words. The command has no centre:
    it scales about the origin, so the body's Placement is first moved by minus the recipe's
    centre and the scaled body is moved back by it, as a user scales about a point with it.
    Part's Scale lays the result off where the body it scales is placed (measured in
    freecadcmd and through the command's own task panel: a 1 x 2 x 3 Part Box made at the
    origin and scaled by 2, 3, 4 spans (0, 0, 0) to (2, 6, 12); placed at (10, 20, 30) it
    spans (10, 40, 90) to (12, 46, 102), not (20, 60, 120) to (22, 66, 132)); that is
    FreeCAD's answer."""
    f = [F(x) for x in st["factors"]]
    c = P(st["about"]["point"])
    moved = shape.copy()
    moved.translate(-c)
    doc = App.newDocument("scale")
    try:
        base = doc.addObject("Part::Feature", "Body")
        base.Shape = moved
        s = doc.addObject("Part::Scale", "Scale")
        s.Base = base
        if f[0] == f[1] == f[2]:
            s.Uniform, s.UniformScale = True, f[0]
        else:
            s.Uniform = False
            s.XScale, s.YScale, s.ZScale = f
        doc.recompute()
        if not s.isValid() or s.Shape.isNull():
            raise Refused("the scale did not build: %s" % s.getStatusString())
        out = s.Shape.copy()
    finally:
        App.closeDocument(doc.Name)
    out.translate(c)
    return out


def delete_faces(shape, st):
    """Part's Defeaturing (Part > Defeaturing) of the picked faces, as the command runs it
    (logged in FreeCAD's Python console when run in the GUI): Shape.defeaturing of the
    faces, and a plain Part::Feature of the result unless the result is the body itself
    (Shape.isPartner), where the command prints "Defeaturing failed" and makes nothing."""
    faces = [face_at(shape, pk) for pk in st["faces"]]
    out = shape.defeaturing(faces)
    if shape.isPartner(out):
        raise Refused("Defeaturing failed")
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
    format only); Part's Create shape from mesh (makeShapeFromMesh at the dialog's tolerance
    of 0.1 mm, with its Sew shape on: unsewn, the triangles are a compound of faces, which
    Convert to solid does not take); and Part's Convert to solid as the command runs it
    (logged in FreeCAD's Python console when run in the GUI), Part.Solid of the shape, kept
    as it comes."""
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
    return Part.Solid(shape)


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
        return p.Shape.copy()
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
        doc.recompute()
        if not h.isValid() or h.Shape.isNull():
            raise Refused("the hole did not build: %s" % h.getStatusString())
        return h.Shape.copy()
    finally:
        App.closeDocument(doc.Name)


def split_face(shape, st):
    """Part's Projection on surface (Part::ProjectOnSurface, Edges mode) of the profile's
    edges along the direction onto the picked face; Part's Explode compound of the
    projection, an object for each edge; and Part's Slice to compound of the body by those
    edges, which splits the face along them. The last two as the commands run them (logged
    in FreeCAD's Python console when run in the GUI): CompoundTools' explodeCompound, and
    BOPTools' Slice feature with the body its Base, the edges its Tools and Mode Split.
    Each is recomputed once; one that does not recompute is refused in FreeCAD's words. The
    projection is exploded because the slice joins the edges of one tool shape at their ends
    only if they are separate tools: given the projection as one tool, a projected rectangle
    splits no face of a cylinder (measured in freecadcmd)."""
    import CompoundTools.Explode
    face = face_at(shape, st["face"])
    doc = App.newDocument("project")
    try:
        App.setActiveDocument(doc.Name)             # the Slice is made in the active document
        body = doc.addObject("Part::Feature", "Body")
        body.Shape = shape
        prof = doc.addObject("Part::Feature", "Profile")
        prof.Shape = profile(st["plane"], st["profile"])
        pj = doc.addObject("Part::ProjectOnSurface", "Projection")
        pj.SupportFace = (body, [face_name(shape, face)])
        pj.Projection = [(prof, ["Edge%d" % (i + 1) for i in range(len(prof.Shape.Edges))])]
        pj.Direction = P(st["dir"])
        pj.Mode = "Edges"
        doc.recompute()
        if not pj.isValid():
            raise Refused("the projection did not build: %s" % pj.getStatusString())
        _, edges = CompoundTools.Explode.explodeCompound(pj)
        f = SplitFeatures.makeSlice(name="Slice")
        f.Base, f.Tools, f.Mode = body, list(edges), "Split"
        doc.recompute()
        if not f.isValid() or f.Shape.isNull():
            raise Refused("the slice did not build: %s" % f.getStatusString())
        return f.Shape.copy()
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
        return stage_volume(bodies.values())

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
                bodies[st["name"]] = part_offset(sh, [(side_sign(sh, st["toward"]) * F(st["d"]), False)], "the offset")
            else:
                bodies[st["body"]] = extend_sheet(bodies[st["body"]], st)
            stages.append(total())
            continue
        tool = SKETCHED[op](st) if op in SKETCHED else tool_of(st)
        if tool is not None:
            # used as FreeCAD made it: a tool that fails isValid is built with, and the
            # observation's valid says so
            before = bodies.get(st.get("target"))
            if st["mode"] == "new":
                bodies[st["name"]] = tool
            else:
                combine(bodies, st["mode"], st["target"], tool)
            # the step, and its target before and after it: a pattern makes the feature again
            feats[st["name"]] = (st, before, bodies.get(st.get("target")))
        elif op == "fillet":
            # Part's Fillet (part_blend), the radius at both ends of each edge; a radius of 0
            # or less is FreeCAD's to answer
            r, b = F(st["r"]), bodies[st["body"]]
            edges = [e for pk in st["edges"] for e in edges_at(b, pk)]
            bodies[st["body"]] = part_blend(b, "Fillet", [(edge_number(b, e), r, r) for e in edges], "the round")
        elif op == "chamfer":
            bodies[st["body"]] = chamfer(bodies[st["body"]], st)
        elif op == "shell":
            bodies[st["body"]] = shell(bodies[st["body"]], st)
        elif op == "draft":
            bodies[st["body"]] = draft(bodies[st["body"]], st)
        elif op in ("pattern_linear", "pattern_circular"):
            made = pattern(bodies, feats, st)
            bodies[feats[st["feature"]][0]["target"]] = made
        elif op == "mirror":
            m = mirror(bodies[st["body"]], st["plane"])
            if st["join"]:
                # Part's Union of the body and its image (combine), which merges the halves of
                # each face that crosses the plane (Refine, on by default)
                combine(bodies, "join", st["body"], m)
            else:
                bodies[st["body"] + "_mirror"] = m
        elif op == "split":
            bodies[st["body"]] = split(bodies[st["body"]], st["plane"])
        elif op == "hole":
            bodies[st["body"]] = hole(bodies[st["body"]], st)
        elif op == "scale":
            for k in st["bodies"]:
                bodies[k] = scale(bodies[k], st)
        elif op == "chamfer_angle":
            bodies[st["body"]] = chamfer_angle(bodies[st["body"]], st)
        elif op == "fillet_variable":
            b = bodies[st["body"]]
            found = edges_at(b, st["edge"])
            if len(found) != 1:
                raise Refused("%d edges at the picked point" % len(found))
            e = found[0]
            # Part's Fillet with a variable radius (part_blend): an element's first radius is
            # where the edge's parameter range starts (Edge.valueAt(FirstParameter)), whichever
            # way the edge is oriented, and the radius linear between: measured in freecadcmd
            # on every edge of boxes as made, moved and turned. That end is not always
            # Vertexes[0] (on Part's Box, as on makeBox's, it never is), so r0 goes first
            # where the recipe's start is that end: set once, before building
            s = P(st["start"]["point"])
            r0, r1 = F(st["r0"]), F(st["r1"])
            if (e.valueAt(e.FirstParameter) - s).Length > (e.valueAt(e.LastParameter) - s).Length:
                r0, r1 = r1, r0
            bodies[st["body"]] = part_blend(b, "Fillet", [(edge_number(b, e), r0, r1)], "the variable fillet")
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
    source: Part's Box and Cylinder objects, Part's own Union, Cut and Intersection of them
    (part_boolean), and an App::Link to the source body. combine is Part's boolean of the
    two bodies' objects (the tool consumed); an edit sets the primitive's property (r:
    Radius, h: Height, size: Length, Width, Height), and the document's recompute rebuilds
    every object after it."""
    doc = App.newDocument("linked")
    try:
        objs, made, stages, asked = {}, {}, [], {}

        def shapes():
            doc.recompute()
            for o in doc.Objects:
                if not o.isValid():
                    raise Refused("%s did not recompute: %s" % (o.TypeId, o.getStatusString()))
            return {k: Part.getShape(o) for k, o in objs.items()}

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
                objs[st["target"]] = part_boolean(doc, st["mode"], objs[st["target"]], objs.pop(st["tool"]))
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
                    objs[st["target"]] = part_boolean(doc, st["mode"], objs[st["target"]], o)
            stages.append(stage_volume(shapes().values()))
        return shapes(), stages, asked
    finally:
        App.closeDocument(doc.Name)


HISTORY = ("edit", "configurations", "undo", "redo", "save_reopen")


def values_of(feature, step, values):
    """The feature properties a recipe's values set: a box's size is its Length, Width and
    Height, a cylinder's r and h its Radius and Height."""
    kind = feature.TypeId if feature is not None else ""
    out = []
    for field, value in values.items():
        if field == "size" and kind.endswith("Box"):
            out += list(zip(("Length", "Width", "Height"), [F(x) for x in value]))
        elif field == "r" and kind.endswith("Cylinder"):
            out.append(("Radius", F(value)))
        elif field == "h" and kind.endswith("Cylinder"):
            out.append(("Height", F(value)))
        else:
            raise Unsupported("a change of %s of the step %s" % (field, step))
    return out


def pattern_in(body, feat, st):
    """PartDesign's LinearPattern or PolarPattern of the feature in its body, set as in
    pattern() above."""
    def line(point, direction):
        ln = body.newObject("PartDesign::Line", "Line")
        ln.Placement = App.Placement(point, App.Rotation(V(0, 0, 1), direction))
        return (ln, [""])

    n = int(st["count"])
    if st["op"] == "pattern_linear":
        pat = body.newObject("PartDesign::LinearPattern", "Pattern")
        pat.Originals = [feat]
        pat.Direction = line(V(0, 0, 0), P(st["dir"]))
        pat.Mode, pat.Offset, pat.Occurrences = "Spacing", F(st["pitch"]), n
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
    # a pattern made with no Originals is not taken as the Body's next solid feature, so
    # its tip stays where it was: FreeCAD's own pattern command sets the tip itself
    body.Tip = pat
    return pat


def configure(doc, st, feature_of, recompute):
    """Spreadsheet's configuration table, done from the console as its dialog does it: the
    rows' values in a sheet, each row's name in column A from A2; an enumeration
    Configuration on the Body whose items are those names (Enum, an expression on the
    names); the sheet's A1 the active name and its first row bound to the active row (a
    Bind through hiddenref of the enumeration, as the dialog writes it); and each value a
    row sets driven by an expression on its cell in that first row. Each configuration
    asked for is made active in turn and the document recomputed."""
    cols, rows = [], []
    for row in st["rows"]:
        vals = {}
        for step, values in row["set"].items():
            f = feature_of(step)
            for prop, v in values_of(f, step, values):
                if (f.Name, prop) not in cols:
                    cols.append((f.Name, prop))
                vals[(f.Name, prop)] = v
        rows.append((row["name"], vals))
    if not cols or len(cols) > 25:
        raise Unsupported("a configuration table of %d values" % len(cols))
    letters = [chr(ord("B") + k) for k in range(len(cols))]
    sheet = doc.addObject("Spreadsheet::Sheet", "Configurations")
    for r, (name, vals) in enumerate(rows):
        sheet.set("A%d" % (r + 2), name)
        for k, key in enumerate(cols):
            v = vals[key] if key in vals else getattr(doc.getObject(key[0]), key[1]).Value
            sheet.set("%s%d" % (letters[k], r + 2), repr(v))
    recompute()
    holder = doc.getObject(cols[0][0]).getParentGeoFeatureGroup()      # the Body
    holder.addProperty("App::PropertyEnumeration", "Configuration")
    holder.setExpression(".Configuration.Enum", "%s.cells[<<A2:A%d>>]" % (sheet.Name, len(rows) + 1))
    recompute()
    ref = "hiddenref(%s.Configuration)" % holder.Name
    sheet.set("A1", "=hiddenref(%s.Configuration.String)" % holder.Name)
    sheet.setExpression(".cells.Bind.B1.%s1" % letters[-1],
                        "tuple(.cells; address(2 + %s; 2; 4); address(2 + %s; %d; 4))" % (ref, ref, len(cols) + 1))
    recompute()
    for k, (name, prop) in enumerate(cols):
        doc.getObject(name).setExpression(prop, "%s.%s1" % (sheet.Name, letters[k]))
    recompute()
    for name in st["activate"]:
        holder.Configuration = name
        recompute()


def parametric(build):
    """A recipe that changes an earlier step (edit), sets up configurations, undoes or
    redoes steps, or saves the model and opens it again, built as one FreeCAD document as a
    user of PartDesign builds it: a Body for each body, its steps the Body's features
    (box and cylinder: AdditiveBox or AdditiveCylinder, or the Subtractive one for a cut;
    fillet: Fillet; hole: Hole, as hole_in; shell: Thickness of the open faces, inward;
    pattern_linear, pattern_circular: LinearPattern, PolarPattern of the feature), the
    picks named in the shape of the Body's tip as the step is made (FreeCAD carries the
    names through later changes), each step a transaction of its own.
      edit             the step's feature property set (values_of) and the document
                       recomputed
      configurations   Spreadsheet's configuration table (configure)
      undo, redo       the document's undo() and redo(), as many times as asked
      save_reopen      saveAs to an FCStd file, closeDocument, openDocument"""
    path = os.path.join(os.path.dirname(os.environ["OC_OUT"]), "model.FCStd")
    live = {"doc": App.newDocument("model")}
    live["doc"].UndoMode = 1
    try:
        bodies, feats, stages, asked = {}, {}, [], {}       # recipe names: object names

        def obj(name):
            return live["doc"].getObject(name)

        def recompute():
            live["doc"].recompute()
            for o in live["doc"].Objects:
                if not o.isValid():
                    raise Refused("%s did not recompute: %s" % (o.TypeId, o.getStatusString()))

        def shapes():
            return {k: obj(n).Shape.copy() for k, n in bodies.items()}

        def feature_of(step):
            if step not in feats:
                raise Unsupported("a change of the step %s (only a box or a cylinder is changed)" % step)
            return obj(feats[step])

        def names(feature, picks, kind):
            shape = feature.Shape
            if kind == "Edge":
                found, every = [e for pk in picks for e in edges_at(shape, pk)], shape.Edges
            else:
                found, every = [face_at(shape, pk) for pk in picks], shape.Faces
            return ["%s%d" % (kind, next(i for i, g in enumerate(every) if g.isSame(x)) + 1) for x in found]

        for st in build:
            op = st["op"]
            doc = live["doc"]
            if op in ("undo", "redo"):
                for _ in range(int(st["count"])):
                    (doc.undo if op == "undo" else doc.redo)()
                recompute()
            elif op == "save_reopen":
                name = doc.Name
                doc.saveAs(path)
                live["doc"] = None
                App.closeDocument(name)
                live["doc"] = App.openDocument(path)
            elif op == "measure":
                asked.update(measure(shapes(), st))
            else:
                doc.openTransaction(op)
                if op in ("box", "cylinder"):
                    if st["mode"] == "new":
                        body = doc.addObject("PartDesign::Body", "Body")
                        bodies[st["name"]] = body.Name
                        kind = "Additive"
                    elif st["mode"] in ("join", "cut"):
                        body = obj(bodies[st["target"]])
                        kind = "Additive" if st["mode"] == "join" else "Subtractive"
                    else:
                        raise Unsupported("mode %r in the document a history is built in" % st["mode"])
                    f = body.newObject("PartDesign::%s%s" % (kind, op.capitalize()), op.capitalize())
                    if op == "box":
                        f.Length, f.Width, f.Height = [F(x) for x in st["size"]]
                        f.Placement = App.Placement(P(st["min"]), App.Rotation())
                    else:
                        f.Radius, f.Height = F(st["r"]), F(st["h"])
                        axis = AXES[st["axis"]] if isinstance(st["axis"], str) else P(st["axis"])
                        f.Placement = App.Placement(P(st["base"]), App.Rotation(V(0, 0, 1), axis))
                    feats[st["name"]] = f.Name
                elif op == "fillet":
                    body = obj(bodies[st["body"]])
                    tip = body.Tip
                    f = body.newObject("PartDesign::Fillet", "Fillet")
                    f.Base = (tip, names(tip, st["edges"], "Edge"))
                    setp(f, Radius=F(st["r"]))
                elif op == "hole":
                    hole_in(obj(bodies[st["body"]]), st)
                elif op == "shell":
                    if not st["open"]:
                        raise Unsupported("a shell with no face open (PartDesign's Thickness removes faces)")
                    body = obj(bodies[st["body"]])
                    tip = body.Tip
                    t = body.newObject("PartDesign::Thickness", "Shell")
                    t.Base = (tip, names(tip, st["open"], "Face"))
                    setp(t, Value=F(st["t"]), Reversed=True)        # Reversed: inward
                elif op in ("pattern_linear", "pattern_circular"):
                    feat = feature_of(st["feature"])
                    pattern_in(feat.getParentGeoFeatureGroup(), feat, st)
                elif op == "edit":
                    f = feature_of(st["step"])
                    for prop, v in values_of(f, st["step"], st["set"]):
                        setattr(f, prop, v)
                elif op == "configurations":
                    configure(doc, st, feature_of, recompute)
                else:
                    raise Unsupported("no command for %r in the document a history is built in" % op)
                recompute()
                doc.commitTransaction()
            stages.append(stage_volume(shapes().values()))
        return shapes(), stages, asked
    finally:
        if live["doc"] is not None:
            App.closeDocument(live["doc"].Name)


# errors of this file rather than of FreeCAD: a crash, never a refusal or an unmeasured body
ADAPTER_ERRORS = (KeyError, AttributeError, TypeError, NameError, IndexError)


def stage_volume(bodies):
    """The total volume of the bodies' solids after a step, or None where FreeCAD cannot
    give it (an error, or a volume that is not finite)."""
    try:
        v = sum(s.Volume for b in bodies for s in b.Solids)
    except ADAPTER_ERRORS:
        raise
    except Exception:  # noqa: BLE001  FreeCAD's own error: this stage's volume is not known
        return None
    return v if math.isfinite(v) else None


def observe(build):
    if any(st["op"] == "link" for st in build):
        bodies, stages, asked = linked(build)
    elif any(st["op"] in HISTORY for st in build):
        bodies, stages, asked = parametric(build)
    else:
        bodies, stages, asked = run(build)
    sols = [s for b in bodies.values() for s in b.Solids]
    obs = {"status": "built", "bodies": len(sols), "stage_volumes": stages}
    if asked:
        obs["measures"] = asked
    if not sols:
        obs.update(volume=0.0, valid=True)
        return obs
    # every step built; FreeCAD's measure of a body that raises, or a volume that is not
    # finite, is the status unmeasured, in FreeCAD's words (adapters/README.md)
    try:
        volumes = [s.Volume for s in sols]
        vol = sum(volumes)
        why = None if math.isfinite(vol) else "Shape.Volume gives %r" % vol
        if why is None:
            area = sum(s.Area for s in sols)
            centres = [s.CenterOfMass for s in sols] if vol > 0 else None
    except ADAPTER_ERRORS:
        raise
    except Exception as e:  # noqa: BLE001  FreeCAD's own error measuring the bodies it built
        why = "%s: %s" % (type(e).__name__, e)
    if why is not None:
        return {"status": "unmeasured", "bodies": len(sols), "stage_volumes": stages, "message": why[:400]}
    obs["volume"] = vol
    obs["area"] = area
    if centres is not None:
        obs["centroid"] = [sum(v * c[i] for v, c in zip(volumes, centres)) / vol for i in range(3)]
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
        if isinstance(e, ADAPTER_ERRORS):
            obs = {"status": "crash", "message": traceback.format_exc()[-400:]}
    obs["id"] = job["id"]
    obs["seconds"] = round(time.perf_counter() - t0, 3)
    with open(os.environ["OC_OUT"], "w", encoding="utf-8") as f:
        json.dump(obs, f)


main()
