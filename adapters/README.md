# Adapters

An adapter runs the corpus on one CAD program. It is the only program-specific code in
this repository, and it is deliberately dumb:

1. read `corpus/items.jsonl`;
2. for each item, turn `build` (the neutral recipe) into that program's commands and run them;
3. write down what the program did, one JSON line per item, in `results/<program>-<version>.jsonl`.

An adapter **never reads** `expected`, `accept`, `class`, `alts`, `traps` or `reference`, and
**never decides** whether a result is right. Verdicts are worked out afterwards by
`python -m cadexact.judge`, from the corpus as it is that day. So a results file stays valid
when the corpus's rules change, and nobody can tune an adapter to the answers.

Anything that can drive a CAD program can be an adapter: a Python script, a macro in the
program's own language that reads the JSON, or a person with a spreadsheet. `solidcraft.py`
drives a command-line tool; `freecad.py` starts the program's own Python console on
`freecad_worker.py`, which is handed the recipe and nothing else; `mitcad.py` talks to the
program's MCP server, JSON-RPC over its standard input and output, with no window;
`fusion.py` sends one script per item to the MCP server of a running Fusion, over HTTP on
the local machine, and the script runs `fusion_worker.py` inside Fusion on the item's
recipe and nothing else; `solidworks.py` drives SOLIDWORKS over COM from one worker process,
`solidworks_worker.py` (Windows, with pywin32), which is handed each item's id and recipe and
nothing else.

## The recipe

`build` is a list of steps, run in order. All numbers are decimal strings: read them with
a decimal or rational type if the program takes one, otherwise as 64-bit floats.
Lengths are millimetres. The frame is right-handed.

Steps that make a shape take `name`, and `mode`: `new` (a new body called `name`), or
`join`, `cut`, `intersect` against the body `target`.

| `op` | fields | meaning |
|---|---|---|
| `box` | `min` [x,y,z], `size` [x,y,z] | an axis-aligned block |
| `cylinder` | `base`, `axis`, `r`, `h` | from the centre of its base along the axis: `+x`, `+y`, `+z`, or a unit vector [x,y,z] whose components are exact decimals |
| `cone` | `base`, `axis`, `r0`, `r1`, `h` | radius `r0` at the base and `r1` at the top; `r1` may be 0 |
| `sphere` | `center`, `r` | |
| `torus` | `center`, `axis`, `R`, `r` | centre-circle radius `R`, tube radius `r` |
| `fillet` | `body`, `edges`, `r` | a constant-radius round on each picked edge |
| `chamfer` | `body`, `edges`, `d1`, `d2`, `d1_face` | setback `d1` on the picked face `d1_face`, `d2` on the other; `d1_face` is absent when they are equal |
| `shell` | `body`, `open`, `t` | hollow to wall thickness `t`, inward; `open` lists the faces removed (may be empty: a sealed void) |
| `offset_face` | `body`, `face`, `d` | move one face along its outward normal by `d` (negative: inward) |
| `draft` | `body`, `faces`, `slope`, `neutral` {`point`, `normal`} | tilt the faces inward by `slope` (the tangent of the draft angle) per unit of distance along `normal` from the neutral plane, which stays fixed |
| `pattern_linear` | `feature`, `dir`, `count`, `pitch`; optional `dir2`, `count2`, `pitch2` | `count` copies in all (the original included) of the named earlier step; with a second direction, `count` x `count2` copies on a grid |
| `pattern_circular` | `feature`, `axis` {`point`, `dir`}, `count` | `count` copies in all, evenly around the axis |
| `mirror` | `body`, `plane` {`point`, `normal`}, `join` | mirror the body; `join` says whether to unite the copy with the original |
| `split` | `body`, `plane` | cut the body in two along the plane, keeping both pieces |
| `extrude` | `plane`, `profile`, `d1`, `d2`, `taper` | push the profile `d1` along the plane's normal and `d2` against it; `taper` (optional) is how far each wall moves outward per unit of distance, negative for inward |
| `revolve` | `plane`, `profile`, `axis` {`point`, `dir`}, `angle` | turn the profile about the axis by the right-hand rule, starting in its plane; degrees, 360 a full turn |
| `sweep` | `section`, `path` {`plane`, `start`, `segments`} | carry the section along the path, centred on it and square to it all the way |
| `loft` | `sections` | join each section to the next by straight lines; a section is {`plane`, `profile`} or {`apex`: {`point`}} |
| `hole` | `body`, `at` {`point`}, `dir`, `d`, `depth`, `kind`, `tip`, `cb_d`, `cb_depth`, `cs_d` | a hole of diameter `d` from a point on a face along `dir`; `depth` null is through the body; `tip` `cone` adds a 90° drill point below the depth; `kind` `counterbore` widens it to `cb_d` for `cb_depth`, `countersink` opens it with a 90° cone from diameter `cs_d` |
| `scale` | `bodies`, `factors` [x,y,z], `about` {`point`} | stretch the bodies by a factor along each axis |
| `vertex_chamfer` | `body`, `vertex`, `d` [x,y,z] | cut the picked corner off by the plane through the points `d` along its three edges (the edge along x, y, z) |
| `delete_face` | `body`, `faces` | delete the picked faces and close the gap by extending the faces around it |
| `move_face` | `body`, `faces`, `by` [x,y,z] | move the picked faces by a vector, their neighbours following |
| `helix_sweep` | `name`, `mode`, `axis` {`point`, `dir`}, `plane`, `profile`, `pitch`, `turns` | carry the profile round the axis `turns` times by the right-hand rule while it rises `pitch` per turn along `dir`; the profile lies in `plane`, which holds the axis (`plane.point` is `axis.point` and the plane's y is `axis.dir`), at u > 0; the solid ends in the profile's first and last places, half planes through the axis. Where turns overlap, the solid is the set swept |
| `fillet_variable` | `body`, `edge` (one pick), `r0`, `r1`, `start` {`point`} | round one straight edge with a radius running linearly from `r0` at the end at `start` to `r1` at the other (the section's shape is the program's own: these items are `convention`) |
| `full_round` | `body`, `middle` (a face pick), `sides` (two face picks) | replace the middle face by a round tangent to both side faces: the radius is the program's to find, not given |
| `chamfer_angle` | `body`, `edges`, `d`, `tan`, `d_face` (a face pick) | bevel the edges by a setback `d` on `d_face` and an angle from `d_face` whose tangent is `tan` (an adapter passes atan(tan) in its program's angle unit) |
| `edit` | `step` (an earlier step's `name`), `set` {field: value} | change the named step's fields (in the recipe's own terms: a box's `size`, a cylinder's `r` or `h`) with the program's own history edit and rebuild everything after it. Picks are not given again: each later feature keeps what it was given when it was built, as the program carries it through the edit. A rebuild in which a later feature fails is a refusal. A program without a history edit is `unsupported` (never rebuilt from scratch with the new value) |
| `configurations` | `rows` [{`name`, `set` {step: {field: value}}}], `activate` [row names] | give the model a table of configurations with the program's own table command: one row per entry, each setting the named earlier steps' fields (a box's `size`, a cylinder's `r` or `h`, in the recipe's terms); every row sets every field the table sets. Then make the rows in `activate` active, in order, and rebuild; the part is the last one's. Picks are carried as for `edit`; a row whose rebuild fails is a refusal. A program without configurations is `unsupported` (never rebuilt from scratch with the row's values) |
| `sheet_base` | `name`, `plane`, `profile`, `t`, `R`, `k` | a flat sheet-metal body of thickness `t` filling the profile, on the side of the plane its normal points to, with the sheet's rule: inner bend radius `R` and K-factor `k` (the neutral sheet lies `k t` from the inside of a bend) |
| `sheet_flange` | `body`, `edge` (a pick on an edge of the sheet's face on the normal's side), `tan_half`, `H` | bend a flange up (toward the normal's side) from the picked edge through the bend angle a with tan(a/2) = `tan_half` (90 degrees is 1), round the rule's radius. Its outer virtual sharp lies on the edge (the folded part's outer faces, continued, meet in it: the bend is set back inside the sheet's outline), and `H` is measured from that sharp along the flange's outer face to its far edge. A flange too short to leave a flat part is refused |
| `undo` | `count` | undo the last `count` recipe steps with the program's own undo |
| `redo` | `count` | redo `count` undone steps with the program's own redo |
| `save_reopen` | | save the model in the program's own file format, close it, and open the file again |
| `move` | `rotation` (3 rows), `translation` | apply `x -> R x + t` to every body; the last step that builds anything |
| `roundtrip` | `format` (`step` or `iges`), `unit` (`mm`, the default, or `inch`) | write every body to one file in that format, its lengths in that unit, discard the model, read the file back; every later step and measure acts on what came back. The bodies keep the names they had before it: a program that renames them on import maps each recipe name to the body read back (where one body went in and one came back, that one) |
| `resize_hole` | `body`, `face` (a pick), `r` | give the picked cylindrical face (a hole's wall) the radius `r` about the same axis, the faces at its ends following. The program's own hole edit counts; so does its face offset of the wall by the old radius less `r`, the old radius read with the program's own measure of the face (SolidCraft `solid.offset_face`, MitCad `offset_face`, Fusion Offset Faces) |
| `measure` | `what`, `body`; `bodies` [a, b] | report the numbers named in `what` (below) |
| `mesh_solid` | `name`, `mode`, `vertices` [[x,y,z]...], `triangles` [[i,j,k]...] | a solid from a closed triangle mesh: the program's own mesh import and its own conversion of a mesh to a solid (an adapter may write the triangles to a mesh file, such as STL, to import: a change of format only). Each triangle is counter-clockwise seen from outside; the solid is the polyhedron they bound |
| `subdiv` | `name`, `mode`, `vertices`, `faces` (quads, counter-clockwise from outside), `crease` (`all`) | a subdivision (T-spline, SubD) body from the control cage given, every edge fully creased, converted to a solid with the program's own conversion |
| `lattice` | `body`, `kind` (`cubic`), `cell`, `strut` | the program's own lattice command: the block becomes square struts `strut` wide along every line of a cubic grid of pitch `cell` from its least corner (the bars along X fill y in [y0 + j cell, y0 + j cell + strut] and z likewise, the block's whole length; the same along Y and Z); each side of the block is a whole number of cells plus `strut` |
| `link` | `name`, `source` | a body that is a linked copy of the body `source` (a derived part, or a body linked in from the source's own document): where the source is, and following every later change to it |
| `combine` | `target`, `tool`, `mode` | `cut` (or `join`, `intersect`) the body `tool` from the body `target`, with the program's own boolean between bodies; the tool is consumed |
| `std_hole` | `body`, `at` {`point`}, `dir`, `depth`, `standard`, `size`, `fit` | a hole named by a standard and a size, its diameter from the program's own table: `ISO 273` clearance holes (`fit` `fine`, `medium` or `coarse`); `ISO 2306`, a tapped hole for the size's ISO metric coarse thread: the program's own standard tapped hole, the thread not modelled (below). Otherwise as `hole` |
| `pipe` | `name`, `mode`, `plane`, `points`, `bend_radius`, `section` | the program's own pipe or route command: a tube of `section` (`{"kind": "ring", "r", "t"}`) along the open polyline through `points` (sketch coordinates), each corner bent round a centre line of radius `bend_radius` tangent to both runs |
| `frame` | `name`, `plane`, `points`, `closed`, `section`, `corner`, `through` | the program's own frame or weldment command: one member along each side of the polygon (sketch coordinates, closed back to the first point), the section centred on the line (`{"kind": "rect", "w", "h"}`, `w` in the plane and `h` along its normal, or `{"kind": "ring", "r", "t"}`), each member a body; the corners `mitre` (cut by the plane bisecting the corner) or `butt` (the sides listed in `through`, by index, run to the outside of the members they meet, which stop at their inside) |
| `mold_split` | `part`, `stock` {`min`, `size`}, `pull`, `parting` {`point`, `normal`} | the program's own core and cavity command: the stock block less the part, split by the parting plane (square to the pull) into a cavity on the pull's side and a core on the other; the part stays as a body of its own |
| `split_face` | `body`, `face` (a pick), with `faces` (picks, all on the one face, `face` first) where given, `plane`, `profile`, `dir` | project the closed profile, drawn in the plane, along `dir` onto the picked face (where each projecting line first meets it; every item's face is met once) and split the face along the projected curve, with the program's own projection or split-line command. The face is split whole: where a program keeps it in several pieces (split at a seam), every piece the profile meets is split. `faces` gives a pick on each side of where such a seam may fall; picks that land on one face of the program pick that face once |
| `mate` | `fixed` [names], `rules` [{`type`, `a` {`body`, `face`}, `b` {`body`, `face`}, ...}] | place the parts by rules between their faces with the program's own assembly mates or joints. Each body is one part, built where the recipe puts it (its start place); the parts in `fixed` stay, every other moves rigidly until each rule holds. The faces are picked where the parts start. `coincident`: two planar faces in one plane, facing each other; `flush`: two planar faces facing the same way, b's plane `offset` from a's along a's outward normal; `concentric`: two round faces on one axis; `angle`: b's outward normal is a's turned about `axis` by the angle with cosine `cos` and sine `sin`. Where the rules leave more than one placement (a linkage that closes two ways) the answer is the one next to the start places, and every item's start lies next to it |
| `sheet_extrude` | `name`, `plane`, `curve`, `d1`, `d2` | a sheet: the curve swept straight `d1` along the plane's normal and `d2` against it; walls only, no ends |
| `sheet_revolve` | `name`, `plane`, `curve`, `axis` {`point`, `dir`}, `angle` | a sheet: the curve turned about the axis, as `revolve` turns a profile |
| `sheet_loft` | `name`, `sections` | a sheet: each section's curve joined to the next by straight lines, as `loft`; a section is {`plane`, `curve`} or {`apex`: {`point`}} |
| `sheet_sweep` | `name`, `section`, `path` | a sheet: the section's curve carried along the path, as `sweep`, giving only the wall |
| `sheet_patch` | `name`, `plane`, `profile` | a sheet: the flat face filling a closed profile |
| `thicken` | `body`, `t`, `toward` {`point`, `dir`} or `both`: true | turn the sheet into a solid of thickness `t`: the set its normal segments of length `t` sweep, on the side `dir` points to from `point` (a point exactly on the sheet, away from its edges), or `t/2` on each side; the solid takes the sheet's name |
| `stitch` | `name`, `bodies` | join the sheets along edges they share (within the tolerance, 1e-5 mm); if they enclose a volume the result is one solid, called `name` |
| `sheet_trim` | `body`, `tools` [{`body`, `point`}], `keep` {`point`, `margin`} | cut the sheet along its crossing with each tool's surface (the surface of the tool's face at `point`, continued as itself as far as needed: a plane stays a plane, a cylinder a cylinder), and keep the piece that holds `keep` |
| `sheet_extend` | `body`, `edge`, `d` | continue the sheet's surface as itself (a plane stays a plane, a cylinder a cylinder) by `d` past the picked boundary edge, measured along the surface, square to the edge; the edges beside it run on to meet the new edge |
| `sheet_offset` | `name`, `body`, `d`, `toward` {`point`, `dir`} | a new sheet: every point of the sheet moved by `d` along its normal, on the side `dir` points to from `point`; the sheet stays |

A sketch **plane** is `{"point", "x", "normal"}`: sketch coordinates (u, v) are the point
`point + u x + v y`, with `y = normal × x`. A **profile** is `{"kind": "polygon", "points"}`
(counter-clockwise seen from the normal's side), `{"kind": "circle", "center", "r"}`, or
`{"kind": "halfdisc", "center", "r"}`: the half of that disc on the +u side of its
diameter parallel to v. A profile may instead be given by constraints:
`{"kind": "constrained", "points", "constraints"}`, a rough closed polygon (side i runs from
point i to point i + 1, the last back to the first) and what its sides must satisfy:
`{"type": "length", "line": i, "value"}`, and `{"type": "equal" | "perpendicular" |
"parallel", "lines": [i, j]}`. The program's own sketch solver moves the points from where
they are drawn until every constraint holds; a set of constraints it cannot satisfy is a
refusal, never a profile extruded unsolved. A sweep's **path** starts at `start` in its plane and is a list of
`{"kind": "line", "to"}` and `{"kind": "arc", "center", "to", "turn"}` (`left` is
counter-clockwise seen from the normal's side); consecutive pieces meet tangent. Its
**section** is `{"kind": "disc", "r"}`, `{"kind": "ring", "r", "t"}` (outer radius and
wall) or `{"kind": "rect", "w", "h"}` (`w` in the path's plane, `h` along its normal).
`{"kind": "offset", "of", "d"}` is the polygon profile `of` offset by `d` in its plane
(`d` > 0 outward), every side moved along its normal and neighbours extended or trimmed
to meet in sharp corners; `of` itself is not part of the profile.

A **sheet** is a surface body with no inside: it has area and no volume. Sheets are not
counted in `bodies`, which counts solids only, and they add nothing to `volume`, `area`,
`centroid` or `bbox`; an adapter reports only what is solid at the end, and a sheet left
over is not a fault of the body check. A sheet's **curve** is a closed profile (its
outline), or `{"kind": "path", "start", "segments"}`, an open chain of lines and tangent
arcs in the sketch plane, written as a sweep's path. A sheet sweep's **section** is
`{"kind": "circle", "r"}` (a circle round the path, square to it) or
`{"kind": "segment", "h"}` (a straight segment `h` long along the path plane's normal,
centred on the path). `thicken` and `sheet_offset` say which side by a point on the sheet
and a direction, not by the sheet's own normal: which way a program turns a sheet's normal
is the program's business, and the adapter asks it at the point.

`roundtrip` and `measure` come after `move`: they act on the bodies where they finally
are. Steps may follow a `roundtrip` (face edits of the body read back, with no history);
`measure` is always last. `measure` asks for:

- `inertia` of the body named: `ixx`, `iyy`, `izz`, the moments about the axes through its
  centre of mass parallel to the world axes, and `pxy`, `pyz`, `pzx`, the integrals of
  xy, yz and zx about that centre. Density is 1, so the unit is mm⁵. Most programs give
  an inertia tensor whose off-diagonal entries are the **negatives** of these, and many
  give it for a density other than 1: the adapter converts, and says how in its notes.
- `interference`: the volume the two bodies share (0 when they do not overlap).
- `clearance`: the shortest distance between the two bodies (0 when they touch or
  overlap). With more than two bodies, `bodies` names the two.
- `contains`, with `points`: where each point is, as the program classifies it:
  `"inside"`, `"on"` (on the boundary, at the program's own tolerance) or `"outside"`,
  reported as `contains.0`, `contains.1`, ... in the order of the points.
- `distance`, with `point`: the shortest distance from the point (outside the body) to
  the body.
- `section`, with `plane` {`point`, `normal`}: the area of the part of the plane inside
  the body (every piece together).
- `edge_length`, with `edge` (a pick): the length of the picked edge.
- `mesh`, with `format` (`stl`) and `chord`: export every body as one mesh file in that
  format, no point of a facet more than `chord` from the body's faces, with the program's
  own export; the adapter measures the file with `cadexact.mesh` and reports
  `mesh_volume` and `watertight` (1 when every edge is shared by exactly two triangles,
  else 0).
- `face_area`, with `faces` (picks): the area of each picked face, reported as
  `face_area.0`, `face_area.1`, ... A face a program keeps in several pieces (split at a
  seam) is the whole piece the pick lies in.
- `volume_at`, with `points`: the volume of the body that holds each point, reported as
  `volume_at.0`, `volume_at.1`, ... (from the program's own mass properties of that body).
- `draft_angle`, with `face` (a pick) and `pull`: the angle between the face and the pull
  direction, in radians, from the program's own draft analysis.
- `min_thickness`: the least thickness of material behind any point of the body's faces,
  measured along the face's inward normal to the face across, from the program's own
  thickness analysis.
- `curvature`, with `face` (a pick): the larger principal curvature of the face (in
  magnitude, 1 over the least radius of curvature), from the program's own curvature
  analysis.
- `undercut`, with `pull`: how many faces have a point from which the line along +pull and
  the line along −pull both pass through the body's inside, from the program's own draft
  or undercut analysis.
- `cut_length`: each member's cut length, its longest extent along its line, longest
  first, as `cut_length.0`, `cut_length.1`, ... from the program's own cut list.
- `compare`, with `bodies` [a, b]: from the program's own comparison of two bodies, the
  volume only a has (`only_a`, a less b) and only b has (`only_b`); 0 where there is none.
- `short_edges`, with `length`: how many of the body's edges are shorter than `length`,
  from the program's own model check.
- `flat_area`: the area of the body's flat pattern (every bend developed at the rule's
  K-factor), from the program's own flat pattern command.

- `topology` (of every body): `solids`, the number of solid bodies; `voids`, the number of
  sealed cavities (inner shells); `genus`, the number of handles of the bodies' boundary
  surfaces taken together (a block with n separate through holes: n). Where a program
  reports its own topology counts but no genus, the adapter may compute it by
  Euler-Poincaré from the program's counts, per solid V − E + F − (L − F) = 2 (S − G)
  (vertices, edges without degenerate ones, faces, the faces' loops, shells), and must say
  so in its notes; it may not count faces of its own making.

Each is asked of the program's own command for it (a point classifier, a distance
measure, a section analysis, an edge measure). An adapter whose program has none reports
the item `unsupported`; it does not cut the body with a plane and measure the cut face,
or sample points, to make one.

An edge or face is picked by a **point that lies exactly on it**: `{"point": [x,y,z],
"margin": m}`. `margin` is a lower bound on the distance from that point to every other
entity of the same kind, so a program that picks by nearest entity cannot pick the wrong
one, and a program that selects by name or index can use the point to find which.

If a program has no command for a step, the adapter reports the item as `unsupported`.
It must not build the shape some other way: a fillet made by sweeping a profile tests the
sweep, not the fillet. Where an adapter does compose a step from other commands because
the program's interface offers nothing closer, the results' notes must say so, row by
row, so that a reader knows which command those rows tested.

A recipe's boolean (a step's `join`, `cut` or `intersect`, a `combine`, the join of a
`mirror`) is the program's own boolean command, the feature its interface makes for a user,
at the settings the program starts with; never a lower-level call that leaves out part of
what the command does. FreeCAD's `Shape.fuse`, `cut` and `common` leave out three things
its Union, Cut and Intersection features do by default: a fuzzy value of a millionth of
the diagonal of the two bodies' bounding box, so that what is nearer than that is treated
as touching; a check of the result, refusing one that is not valid; and Refine, which
merges the faces a boolean splits. Such a call may remain only where the recipe asks for no
boolean: in a measure, or inside a step the adapter composes, noted as above.

A recipe's primitive (`box`, `cylinder`, `cone`, `sphere`, `torus`) is likewise the one the
program's own command makes, at its defaults, and not a lower-level maker whose solid
differs from it in any way (the seam elsewhere, a face the other way round, another
parameter range, another answer to a size of 0, the solid built where it stands rather than
built at the origin and placed). FreeCAD's `Part.makeTorus` puts the seam of the tube on the
outer equator where Part's Torus puts it on the inner one, `Part.makeCylinder` turns the
side face the other way and, along x or y, puts the seam elsewhere, and all five makers
build the solid where it stands, which later steps can answer differently; so the FreeCAD
adapter builds Part's Box, Cylinder, Cone, Sphere and Torus objects.

A `split` is the program's own command that cuts a body by a plane and keeps the pieces, at
its defaults: in FreeCAD, Part's Split > Slice apart, its tool Part's Plane primitive laid in
the recipe's plane (a square reaching past the body), and not two intersections with
half-spaces. Whatever pieces it gives are the result: one where the plane only touches the
body, none where it misses it.

A command that fails at the settings it starts with has given the program's answer: the
adapter does not try it again at other settings. FreeCAD's sealed shell (a `shell` with no
face removed) is Part's 3D Offset of the body inward by the thickness, at the settings the
command starts with (Join Arc), and Part's Cut of the body by it, each recomputed once.

A setting whose meaning depends on the geometry (which face takes a chamfer's first
distance, which way a chamfer's angle or a draft leans, which end of an edge a variable
fillet starts from) is worked out from the recipe's geometry and the program's convention,
read from its documentation or measured on solids of the adapter's own, and set once before
the feature is built. The adapter never builds a feature both ways to keep the one that
builds, or the one whose result looks right; where the program then fails, or builds the
other thing, that is its result.

A recipe's `fillet`, `fillet_variable` and `chamfer` are the program's own Fillet and
Chamfer features at their defaults, and a size of 0 or less is theirs to answer: in
FreeCAD, Part's Fillet and Chamfer objects (and PartDesign's Chamfer for a distance and an
angle, which Part's has not), not `Shape.makeFillet` or `makeChamfer`.

Every other step is likewise the program's own command at the settings its dialog starts
with, the recipe's sizes passed as the recipe gives them, save the steps listed under
Known limits below. The adapter refuses no size or setting on the program's behalf (a
shell's wall of 0 goes to the shell command), and keeps what the command gives as it gives
it: it does not make a solid of a closed shell a thickening answers with, or turn a solid
of negative volume right side out. In FreeCAD, the shell with faces removed is Part's
Thickness; a thickening and a sheet offset, Part's 3D Offset (with Fill for the
thickening); an offset outline, Part's 2D Offset; a mirror, Part's Mirroring; a scale,
Part's Scale; a deleted face, Part's Defeaturing as the command runs it; a projected
outline, Part's Projection on surface, Explode compound and Slice to compound; the sketched
solids and sheets, Part's Extrude, Revolve, Loft, Sweep and Make face from wires; and a
solid made of a closed shell, Part's Convert to solid as the command runs it. Not
`makeThickness`, `makeOffsetShape`, `makeOffset2D`, `Shape.mirror`, `transformGeometry`,
`extrude`, `revolve`, `makeLoft` or `makePipeShell`.

A tapped hole to a standard (`std_hole` with `ISO 2306`) is the program's own standard
tapped hole of the size, its thread not modelled: the adapter names the thread and never a
diameter, and never cuts a plain hole of a diameter it chooses where the program has a
tapped-hole command. The bore is the one the program's own thread table gives. The item
accepts the standard's tap drill and, through its `alts`, each other bore that a program's
own thread table documents, every value taken from the published standard and never from
running a program (docs/DERIVATIONS.md, Standard holes, names the standard for each).

## The observation

One JSON object per item:

| field | |
|---|---|
| `id` | the item's id |
| `adapter`, `version` | the program and its version, as it reports itself |
| `status` | `built`, `refused`, `crash`, `timeout`, `unsupported` or `unmeasured` |
| `message` | the program's own words when it refused, crashed or could not measure |
| `seconds` | wall time |
| `bodies` | how many solid bodies exist at the end |
| `volume`, `area` | totals over all bodies, as the program reports them |
| `centroid` | centre of mass of all bodies together |
| `bbox` | `{"min": [...], "max": [...]}` |
| `valid` | the result of the program's own body check, if it has one |
| `stage_volumes` | total volume after each step (optional, but it is what locates a fault) |
| `mesh` | `{"volume", "watertight", "triangles", "chord"}` of an exported mesh, measured by `cadexact.mesh` (optional) |
| `measures` | the numbers a `measure` step asked for, by name: `{"ixx": …, "pxy": …}` or `{"interference": …, "clearance": …}` |

`status` rules:

- `built`: the program finished every step and says it succeeded, whatever it built.
- `refused`: the program stopped with an error it raised on purpose and left no result.
  A program that reports success and changes nothing has **not** refused; report `built`
  and the judge will find the unchanged volume.
- `crash`: the process died, panicked, or raised an internal error.
- `timeout`: no answer inside the time limit (state the limit in the results' notes).
- `unsupported`: the adapter cannot express the item. Not a result of the program.
- `unmeasured`: the program finished every step and says it succeeded, and then could not
  measure what it built: its own measure of the bodies raised an error, or gave a volume
  that is not a finite number. The row has `message` (the program's own words), `seconds`,
  `bodies` where the program counted them, and `stage_volumes` where the adapter records
  them (`null` for a stage the program could not measure); it has no `volume`, `area`,
  `centroid`, `bbox`, `valid`, `measures` or `mesh`. Every adapter writes it so, and the
  judge calls it `invalid-body`, as it does a body the program's own check calls invalid.
  Results written before this status existed say the same thing as `built` with `valid`
  false and no `volume`, and the judge reads them so.

Report numbers exactly as the program gives them. Do not round, and do not replace a
missing measure with zero: leave the field out. If the program is asked for a measure (a
`measure` step) and answers that it could not compute it, that is `refused`, with the
program's own reason; if it cannot give the volume of the bodies it built, that is
`unmeasured`.

## Running

Every adapter takes `--only PREFIX` (the items whose id starts with it), `--ids FILE` (the
ids listed in a file), `--merge` (replace those items in an existing results file) and
`--missing` (run only what the results file does not have yet). Each observation is
appended to `<out>.partial` as it arrives, so a run that is interrupted loses nothing:
start it again with `--missing`.

```
python adapters/solidcraft.py --cli PATH/solidcraft-cli --stages --mesh
python adapters/freecad.py --cmd PATH/freecadcmd
python adapters/mitcad.py --cli PATH/mitcad-cli
python adapters/fusion.py --exe PATH/Fusion360.exe
python adapters/solidworks.py --stages
python -m cadexact.judge results/solidcraft-0.55.0.jsonl
python -m cadexact.judge results/a.jsonl results/b.jsonl     # also lists corpus disputes
```

## Known limits

The FerroCAD and Fusion entries are read from the adapters' code; those programs were not
run when they were written. The FreeCAD entries were measured in FreeCAD 26.3 (freecadcmd,
and its GUI where a command's own settings are named).

- The FerroCAD adapter still makes primitives with `Part.makeBox`, `makeCylinder`,
  `makeCone`, `makeSphere` and `makeTorus`, booleans and the mirror's join with
  `Shape.fuse`, `cut` and `common` (the join refined where refining works and kept
  unrefined where it fails), holes as cylinder cuts, patterns as that boolean repeated
  with moved copies, fillets and chamfers with `makeFillet` and `makeChamfer` behind
  refusals of its own for a size of 0 (a chamfer of two distances built in both orders, a
  variable fillet's first radius put at the edge's first vertex), the sealed shell with a
  second try at another join setting, the draft by building it both ways (`Reversed`) and
  keeping the one whose volume fell, and the split as two commons with half-spaces. It
  also makes the open shell with `makeThickness`, a thickening and a sheet offset with
  `makeOffsetShape` (a thickening's closed shell made a solid with `Part.Solid`), the
  mirror with `Shape.mirror`, a scale with `transformShape` or `transformGeometry`, and
  sketched solids and sheets with `extrude`, `revolve`, `makeLoft` and `makePipeShell`;
  refuses of its own a wall thickness, or a hole's diameter or depth, of 0 or less, a
  sketched feature that is not one valid solid of positive volume, and a face removal
  whose face count and volume it judges unchanged; and turns a sketched, thickened or
  stitched solid of negative volume right side out; untested here.
- The Fusion adapter builds a chamfer of two distances, or of a distance and an angle,
  unflipped and, where the distance does not land on the picked face or the feature fails,
  puts the body back and builds it again flipped; untested here.
- FreeCAD has no command for these, and its adapter composes them: `sheet_trim` is a
  `generalFuse` of the sheet with each tool's surface made larger than the sheet,
  keeping the piece at the recipe's point, and the adapter refuses where the fuse does
  not cut the sheet apart or no piece lies at the point (Part has no trim of a sheet by
  a surface); `stitch` sews the sheets with `sewShape` at the recipe's tolerance, then
  makes a solid of the closed shell with Part's Convert to solid as the command runs it
  (no command sews sheets: none makes the Surface workbench's Sewing object, and Part's
  Shape builder makes a shell of faces without sewing them, an open shell of two sheets
  of a cube 1e-6 apart); the measures are read with Part's shape calls
  (`MatrixOfInertia`, the volume of `common`, `distToShape`, `isInside`, `Edge.Length`,
  `Face.Area`, `curvatureAt`, the area of a face made of the wires `Shape.slice` gives,
  the topology counts).
- FreeCAD's commands do some steps only in parts, and its adapter joins them: a sealed
  shell (no face removed) is Part's Cut of the body by its inward 3D Offset, since
  Part's Thickness with no face removed refuses ("Null input shape"); a thickening half
  on each side is two of Part's 3D Offsets (half the thickness against the normal, then
  the Fill offset by the whole), the command offsetting one way; a swept tube is Part's
  Cut of the outer circle's Sweep by the inner one's, since Part's Sweep makes a solid
  of one closed wire only (of an annulus face it sweeps the outer circle); and a scale
  about a point moves the body so that the point is at the origin, scales it with Part's
  Scale, which has no centre, and moves it back. Part's Scale of a placed body lays the
  result off by minus the body's placement (a 1 x 2 x 3 box placed at (10, 20, 30) and
  scaled by 2, 3, 4 spans (10, 40, 90) to (12, 46, 102), not (20, 60, 120) to
  (22, 66, 132)), in its task panel too; that is FreeCAD's answer, and the adapter keeps
  it.
- The FreeCAD adapter makes a mesh solid with Part's Create shape from mesh with its Sew
  shape option on, where the command's dialog starts with it off (unsewn, the triangles
  are a compound of faces, which Convert to solid does not take: "No shells or compsolids
  found in shape"); and writes and reads a round trip with Part's `exportStep` or
  `exportIges` and `Part.read`, rather than the File menu's Export and Import.
