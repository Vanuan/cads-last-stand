# Design

This corpus asks one question of a CAD program: *given a request whose answer is known
exactly, did you build that answer?* Everything below follows from wanting the word
"known" to be literally true, for any program, on any machine, every time.

## 1. What went wrong before

Three earlier efforts shaped this one.

**A 10,000-item random stress corpus**, run on two programs (SolidWorks and SolidCraft):

| observation | consequence here |
|---|---|
| 8,930 of 10,000 items had no closed-form volume, so "correct" meant only "the right number of bodies" | every scored item has an exact expected volume |
| of 6,239 items that both programs passed with a volume, 702 differed between the two by more than 1e-4, some by a factor of two; the corpus could not say which was right | an item with no known answer is not an item |
| 4,720 items allowed a refusal, so a program could pass nearly half the corpus by declining | a refusal passes only where the mathematics says no solid exists or the feature is below tolerance |
| failures clustered at gaps of −τ, +τ and +2τ (5 to 16%) and were near zero at "exact" and at ±1e-6 | gaps are swept in ladders through zero, dense around τ |
| the two programs failed in different places (self-touching bodies 14% vs 4%; features at a seam 4% vs 10%; variable fillets 6% vs 29%) | results are broken down by subsystem, not summed to one number |
| items were random, so two failures were rarely comparable | families: one shape, one parameter moved at a time |
| a result recorded a verdict; when a rule changed, old results were stale | results record observations; verdicts are recomputed |

**Ten hand-derived "acid tests"**, run on three programs: analytic expected values made
cross-program comparison meaningful for the first time, but ten points cannot locate a
cliff, a hand derivation can be wrong with nothing to catch it, and each test needed
program-specific files.

**A long run of bug reports and fixes** against one kernel: almost every defect lived at a
boundary: tangency, coincidence, a face shrinking to nothing, a feature the size of the
tolerance, a seam or a pole, a body far from the origin.

## 2. An item is three descriptions of one thing

```
build      what a program is asked to do      a neutral recipe: box, cut a cylinder, fillet this edge
reference  what the answer is, as a point set  unions, intersections and differences of simple solids
expected   what the answer measures            exact closed forms: volume, area, centre of mass, box
```

They are written separately and checked against each other:

- `expected` against `reference`: numerically and with proven brackets (`cadexact.verify`);
- `expected`'s digits against its closed form: in Lean, for every value of the form
  c0 + c1 π + c2 π² (`lean/`);
- `build` against `reference`: by a CAD program. That is the test.

A program is never compared with another program, and never with a number that some
program produced.

## 3. No floating point in the expected values

Expected values are expressions over the rationals, π, square roots and arctangents
(`cadexact/exact.py`), evaluated by interval arithmetic on integers with outward rounding.
Each published bound is a decimal string that is proven to lie on its side of the true
value. The generator has no clock, no random numbers and no floats: run anywhere, it
writes the same bytes, and CI checks that (`cadexact.gen --check`).

Values come in three tiers:

- **Tier A**: c0 + c1 π + c2 π² with rational coefficients. Three fifths of volumes. Each has a
  Lean theorem.
- **Tier B**: values with a square root, an arctangent or an arcsine (lens-shaped overlaps,
  three crossing cylinders, slots in round faces). Certified by the interval arithmetic only.
- **Tier P**: values with no elementary closed form (two crossing cylinders of unequal
  radius are an elliptic integral). The expected value is `between(lo, hi)`: two exact
  numbers and a proof that the true value lies between them. The proof is by hand, in
  docs/DERIVATIONS.md; a volume enclosure is never more than 20 tolerance bands wide and
  usually under a thousandth of one. Tier P exists so that a singular case can have neighbours: the
  equal-radius crossing has a closed form, and radius + 0.00001 does not.

## 4. Tolerance is part of the question

A CAD kernel works to a resolution. Pretending otherwise produces tests that punish
correct behaviour. The corpus fixes:

- **τ = 1e-5 mm**, the reference modelling tolerance: two points closer than τ may be
  treated as one;
- **a size box of 1000 m** about the origin: every item fits inside it.

From τ follows the **band** on volume. If every face of a body lies within τ of where it
should be, the volume is off by at most τ × area, to first order. So

```
band = τ × area + 1e-9 × volume
```

The second term allows for arithmetic. A reported volume inside the band is `exact`; no
tuning, no per-program allowance. Volume is forgiving in this sense: it moves smoothly
with the boundary. Area does not (a hole that overlaps its neighbour by 1e-5 mm and one
that just touches it differ by a slot's worth of wall), which is why area is a secondary
measure and is not compared at all inside tolerance.

Some items ask for a number besides the volume (`expected.measures`), and each has a band
from the same argument:

- a **moment or product of inertia** about the centre of mass: τ × area × reach², where
  the reach is a radius about the centre of mass that holds the body (every face moved by
  τ moves at most τ × area of volume, no farther out than the reach), plus a millionth of
  the sum of the three moments for the integration;
- the **volume two bodies share**: τ × (the area of both) + 1e-9 × that volume, because
  the shared part is bounded by pieces of both bodies' faces;
- the **shortest distance between two bodies**: 2 τ, one for each surface, plus 1e-9 of
  the pair's size.

A volume inside its band with one of these outside its own is `mismeasured`: the body is
right and a number reported for it is not.

## 5. What should be rejected, what may be, and what must not be

Each item has a class. The class is decided by mathematics, never by what programs do.

| class | meaning | accepted verdicts |
|---|---|---|
| `regular` | a solid, every feature well above τ | `exact` |
| `degenerate` | a solid whose topology is special: a tangent contact, a face shrunk to a line, a cube rounded into a sphere | `exact` |
| `subtol` | a gap, overlap or feature of size ≤ τ | `exact`, `snapped`, `refused` |
| `nonmanifold` | the regularised result is not a manifold solid (two cubes sharing an edge) | `exact`, `split`, `refused` |
| `empty` | the result is nothing (a cut that removes everything) | `empty`, `refused` |
| `invalid` | the request has no solid answer (radius 0, a shell thicker than the body) | `refused` |
| `convention` | programs legitimately differ (a draft past the apex) | recorded, not scored |

And every observation gets a verdict:

| verdict | |
|---|---|
| `exact` | right body count, volume in the band; or in the band of another right answer the item names (a variable round by another documented radius law) |
| `snapped` | the body left when a sub-tolerance feature is merged away; nothing at all, when the whole result is nowhere thicker than τ |
| `split` | the right volume in more bodies (a non-manifold contact resolved by separating) |
| `empty` | no body |
| `refused` | a deliberate error, nothing built |
| `wrong` | a body that is none of the above |
| `mismeasured` | the right body, with a requested measure (inertia, shared volume, distance) missing or outside its band |
| `invalid-body` | the program's own check rejects what it built |
| `crash`, `hang` | |
| `skipped` | the adapter cannot express the item, or did not ask for its measures |

Three rules carry most of the weight:

1. **`wrong`, `mismeasured`, `invalid-body`, `crash` and `hang` are never accepted, in any class.** A
   program may decline. It may not hand over a bad body and call it good.
2. **Declining an `invalid` request is the only pass.** "Success, nothing changed" is
   `wrong`: the caller believes the fillet exists.
3. **Declining a `regular` or `degenerate` request fails, but is reported apart from
   defects.** The report separates *capability gaps* (refusals of valid requests) from
   *defects* (rule 1). They call for different work and must not be averaged.
4. **No single pass rate is reported.** A rate that counts an allowed refusal as a pass
   rewards declining, and it moves with τ. `regular` and `degenerate` items *must build*:
   they are reported as built exactly, gap or defect. `invalid` items *must be refused*.
   On `subtol`, `nonmanifold` and `empty` items what the program chose is shown and not
   scored; only a defect counts there. See §12.

`degenerate` is deliberately strict. A full round, a tangent boss, a pyramid's apex are
ordinary engineering shapes, the answer is a perfectly good solid, and they are where
kernels break.

## 6. Ladders, sizes and placements

- **Ladders.** A family names one length that changes the topology at zero: a wall
  thickness, an overlap, the distance of a radius from its limit. The corpus builds it at
  ±1e-2, ±1e-4, ±2e-5, ±1e-5, ±1e-6 and 0. The gap is absolute; it is not scaled with
  the part, because τ is not.
- **Sizes.** Each family's main cases, and the ladder steps at and next to τ, are built at
  scales 0.01, 1 and 1000 (parts from 0.1 mm to 100 m); the other ladder steps at scale 1
  only. Outside the ladders the smallest feature a `regular` item asks for is 100 τ.
  Inside them `regular` starts at 2 τ: one step above the tolerance is exactly where a
  program has to commit.
- **Placements.** `origin`; `far` (shifted 100 to 200 m, where absolute and relative
  tolerances part ways); `turned` (a rotation with exact decimal entries, so no face is
  axis-aligned); `turned+far`. One placement per item in rotation, and each family's
  first case in all four: an **orbit**, whose members must agree with each other. That is
  a check that needs no expected value at all.
- **Depth.** The corpus has a budget of 10,000 items and does not spend it evenly
  (`cadexact/depth.py`). A family at depth 1 builds every case in all four placements; at
  depth 2 also every ladder step at every size; at depth 3 also eight more steps (±1e-3,
  ±5e-5, ±5e-6, ±3e-6) and two more placements, `skew` and `skew+far`, a rotation that
  leaves no axis in a coordinate plane. Depth follows the mathematics: a family is deep
  when its swept number passes through a self-crossing or pinching intersection curve, a
  tangency along a whole curve, a vanishing face or wall, or two features meeting. Depth
  is also spent where a repeat asks something new: a feature applied to faces an earlier
  feature made, rather than one more placement of a boolean between two primitives.
  Three fifths of the corpus is in families at depth 2 or 3. Depth never changes an
  expected value or a class. Corpus 0.6.0 has 10,413 items: the surface families
  and then the queries, topology counts, helices, round variants and history edits
  came on top of the budget, at depth 0 and in one pose and scale each (85 items), and
  the application areas after them (direct edits after import, configurations,
  constrained and offset sketches, sheet metal, exchange formats, undo and save, many
  features: 37 items; then mates, projection, mesh to solid, mold tools, analysis
  readouts, weldments, pipes, standard holes, linked geometry, lattices, subdivision,
  compare and model checking: 41 items).
  The budget is now treated as the limit for depth, not for breadth: depth (more poses,
  scales and ladder steps of a family already in) is spent only within 10,000, and a
  new kind of question is added at depth 0 with as few items as it needs, even past it.
  A new area that would need more than about a hundred items to be asked at all, or
  extra depth in an old family, comes out of the 10,000 by lowering another family's
  depth.

## 7. Can the measurement see the fault?

A volume check is blind to a feature smaller than its band. Each item therefore lists
**traps**, the volumes of the likeliest wrong answers (the step did nothing; an earlier
stage), and its **discrimination**: the distance from the right volume to the nearest
trap, in bands. Below 4 the item is flagged `weak`, and the report says so instead of
counting a pass that proves nothing. Weak items still earn their place: a crash, an
invalid body or a wrong body count is visible at any size.

Beyond the final volume, an adapter may report:

- **stage volumes** after every step, which turn "wrong" into "wrong from step 2";
- **area, centre of mass, bounding box**: secondary, never deciding a verdict;
- **an exported mesh**, which `cadexact/mesh.py` measures with exact rational arithmetic.
  It is a second channel: the kernel's mass properties and its tessellator rarely share a
  bug, so disagreement between them is a finding whichever is right.

## 8. Adapters observe; the judge decides

`adapters/README.md` is the whole contract. An adapter translates the recipe, runs it,
and records what happened. It never reads an expected value and never issues a verdict.
`cadexact.judge` computes verdicts from the corpus of the day, so old results are re-judged
when a class or a band is corrected, and an adapter cannot be tuned to the answers.

Selection is by a point exactly on the edge or face, with a stated margin to every other
candidate. No names, no indices, no "the third edge": those are the program's business.

Two kinds of step come after the placement, because they act on the bodies where they
finally are. `roundtrip` writes every body to one STEP file, discards the model and reads
the file back: the expected values do not change, so the body that comes back must be the
body that went in, and a turned or far placement makes it a different file. `measure`
asks for the item's extra numbers: the moments of inertia of the one body, or the shared
volume and the shortest distance of the two.

## 9. When the corpus is the suspect

Given two or more results files, the judge lists **corpus disputes**: items where
programs agree with each other to nine digits and the corpus calls them wrong. Either
they share a defect or the expected value is mistaken. Each one is re-derived by hand
before anything else is concluded. An expected value is changed only when its derivation
is shown to be wrong, never to match a program.

## 10. What each family stresses

| subsystem | families | the part of a kernel under load |
|---|---|---|
| primitive | box, cylinder, sphere, cone, torus | surface construction, seams and poles, mass properties, extreme proportions |
| boolean | hole, blind, boss | face-face intersection in general position; imprint and merge |
| intersection | steinmetz, steinmetz3, napkin, torus_half, cap, lens | surface-surface intersection: singular curves, curves through tangent points, a curve shrinking to a point |
| intersection | isect.cyl_angle, cyl_ratio, cyl_offset, viviani, cone_ball, torus_plane | the same pairs swept through the singular case by one number: crossing angle down to 4.3°, radius ratio through 1, axis offset to 0, a tangent point moved in and out, a cone's apex inside a sphere, a plane tangent to a torus along a circle |
| intersection | isect.sphere_torus, torus_cyl, cone_inball, ball_bore, cone_cyl | coaxial surfaces of revolution tangent along a whole circle: the intersection is one circle counted twice, then two a hair apart; rings that vanish; a body cut in two all the way round |
| intersection | isect.villarceau | a torus cut by a plane that touches it at two points: the section is two circles that cross, between two separate ovals and two nested curves |
| seam | slot_cyl, pole_notch, torus_meridian | cuts placed at and next to a round face's seam and a sphere's poles, at 0°, 90°, 180° and 270° |
| contact | wall, boss, flush, edge, void, coaxial, ball | coincidence and tangency detection, zero-thickness walls, non-manifold results, voids |
| contact | torus_stack, cyl_parallel, apex, ball_in_ball | contact along a circle and along a line; a cone's apex on a face; tangency from inside |
| blend | fillet_edges, fillet_all, fillet_rim, chamfer_edge, chamfer_rim | rolling-ball blends, vertex blends, faces consumed by a blend, limits |
| offset | shell_box, shell_sphere, shell_cylinder, face | offsetting, self-intersection as the offset reaches the medial surface |
| draft | box | face replacement, a face collapsing to a line or point |
| pattern | linear, circular, mirror, split, ring_touch | feature replay, instances that touch or merge, scaling with count; instances that merge into a closed ring and cut the body in two |
| interaction | combo.fillet_shell | two features in both orders: an offset of a blended skin, a blend beside a cavity |
| interaction | combo.hole_shell, draft_hole, fillet_hole | a hole and a hollowing, a draft or a round, in both orders, moved until they touch and then overlap; where the order matters the other order's volume is a trap |
| interaction | combo.cross_holes | two holes at right angles: radius ratio through 1, axes missing by a hair, walls touching at a point and then opening a window |
| chain | chain.cup, chamfer_cap, cone_cap | a round or a chamfer on a cylinder or a cone, then a hollowing that has to offset it, in both orders: an offset torus that stays tangent to an offset cone, a blend or chamfer face that the offset shrinks to nothing |
| chain | chain.boss, cone_boss, flange | four or five features on one turned part: rounds in an inside corner and on a rim, on a cylinder and on a cone, a hole, a chamfer, a pattern of holes, built in two orders that must agree; a flat face between two of them shrunk to nothing |
| chain | chain.tray, mirror_tray, crown | rounds, then a hollowing, on a block: three orders with three answers; a round that runs over another round (torus and sphere corners) and its offset; thin walls mirrored and joined end to end |
| chain | chain.draft_tub, pocket | a hollowing of drafted faces and a draft of a hollowed block, down to a knife edge; rounds in the inside corners of a pocket, around its floor loop, with a hole in the floor |
| sketch | extrude, extrude_on, pocket_floor | profiles in a plane and their extrusion, one- and two-sided, on a face of a block; a pocket whose floor thins to nothing |
| sketch | taper, revolve, revolve_axis | a tapered extrusion closing to an apex, a ridge or a tip; a revolve whose slit or wedge shrinks under the tolerance; a profile moved onto the axis of revolution and across it |
| sketch | sweep, sweep_bend, loft, loft_top | a section along lines and arcs, a closed path, a tube; a bend as tight as the section, where the inner wall closes to a point; lofts to a smaller section, a shifted one, a point |
| feature | hole, hole_limit | the hole command: through, blind, drilled point, counterbore, countersink; the limits where the floor, the cone or the narrow part has no length left |
| edit | scale, vertex_chamfer, delete_face, move_face | edits with no history: a stretch that turns a sphere, a cone and a torus into more general surfaces; a corner cut to its limit; a feature's faces deleted and the gap healed; a hole moved by its wall to and through a face |
| exchange | io.step | 38 of the hardest bodies above written to STEP and read back, at three sizes and in turned and far placements: seams, poles, an apex, tangent faces, intersection curves with no simple form, a void, two bodies, stretched surfaces |
| mass | mass.inertia | the six second moments of 16 bodies, in four placements: the tensor seen along other axes, and far from the origin, where a sum about the origin loses its digits |
| assembly | asm.balls, pin, rods, plates, ball_plate, rod_plate | two bodies that are never joined, moved from a gap through contact (a point, a line, a face, a cylinder) to an overlap: the volume they share and the shortest distance between them |
| assembly | asm.socket, links | pairs whose shortest distance is reached on a whole sphere or along a whole closed curve at once |
| surface | surface.thicken, thicken_axis | sheets (planes, a J-shaped wall, cylinders, cones, half balls, a 3-4-5 cap) made solid by a thickness out, in or to both sides; a cylinder's wall thickened inward until the wall reaches the axis |
| surface | surface.stitch, stitch_gap | sheets sewn into a closed solid (a box, a tube, a frustum, half a ball, a quarter torus); a cap lifted off its wall by a gap that crosses the sewing tolerance |
| surface | surface.loft, loft_tip, sweep, sweep_bend | lofted and swept sheets thickened; a loft whose top circle shrinks to an apex; a swept tube's wall bent until the thickened bend closes on the bend's centre |
| surface | surface.trim, trim_reach, extend, offset, offset_axis | sheets cut by other sheets' surfaces and closed; a cylinder cutting a square through its sides, at them and inside them; sheets continued as themselves past an edge; sheets offset and closed with rings, down to an offset that reaches the axis |
| query | query.contains, distance, section, edge_length | questions asked of a finished body: a point inside, on or outside it (and moved through a face, a hole's wall and a ball within the tolerance), a point's distance from it, a plane section's area, an edge's length |
| topology | topo.holes, void, torus, cross_holes, membrane | the counts no face split changes: solid bodies, sealed voids, genus; a block with 1 to 3 holes, sealed voids, a torus, two holes that cross (genus 3) or pass (genus 2), a membrane between two blind holes thinned through zero until they open |
| helix | helix.spring, thread, pitch | a profile in a plane through an axis swept along a helix (`helix_sweep`): a spring, a square and a triangular ridge joined to a cylinder and a square groove cut in it, and the pitch moved through the profile's height until the turns touch and overlap; volume by Pappus, independent of the pitch |
| blend | blend.fillet_variable, full_round, chamfer_angle | a round whose radius runs linearly along the edge (`convention`: the quarter-circle-section value, with the rolling ball's and the smooth law's values accepted as right too), the thin end face of a slab replaced by a full round (the radius found, not given), and a chamfer by a distance and an angle with a rational tangent |
| history | history.edit | a block's size changed under a round, a through hole, a shell and a pattern, and the history rebuilt (`edit`); the expected part is the one built directly with the new size; an edit that leaves the shell impossible must be refused |
| edit | direct.after_import | a body read back from STEP with no history, edited by its faces: an end face moved, a top face offset with a hole's wall following, a round and a hole's wall deleted and healed, a hole's wall given a new radius (`resize_hole`) |
| configuration | config.table | one model with a table of two size rows (block size, hole radius), each row made active, and one row left for the other: each must be the part built directly at that row's sizes |
| sketch | sketch.constrained | a profile given by side lengths, equal sides, right angles and parallels from a rough start, solved by the program's sketch solver and extruded: a 3-4-5 triangle, a square, a right trapezoid; side lengths no triangle has must be refused |
| sheet | sheet.flange | a sheet with a flange bent from an edge at 90 degrees, at the 3-4-5 angle and at its supplement, and a channel of two flanges: the folded volume (flat parts and ring sectors) and the flat pattern's area (`flat_area`, bend allowance a (R + K t)); a flange shorter than its setback must be refused |
| exchange | io.iges, step_inch, mesh | a holed block and a torus through IGES and through STEP written in inches; a holed block and a cylinder exported as STL at a chord of 0.01, judged on watertightness and a volume band proven from the chord |
| state | state.undo | a block, a hole and a round, then one step undone, two undone and one redone, or the model saved in the native format and reopened: exactly the part the steps in force build |
| many | many.features | 1,000 holes cut one step at a time, a 50 x 50 pattern of holes, 200 edges rounded in one step, and seventeen more parts (up to 10,000 holes in one pattern, 2,400 cut one by one, blind holes, pockets, slots, studs, pins, 1,024 edges rounded in one step, a disc for a plate): elementary answers, the count is the test, and each sum is done again from the steps; a timeout reads as a hang |
| sketch | sketch.offset | a triangle and an L-shape offset outward and inward with sharp corners and extruded; an inward offset past the inradius (invalid) |
| assembly | asm.mate | parts placed by mates (`mate`) between named faces instead of coordinates: a pin made concentric and flush with a hole (an interference fit and a clearance fit), a cube moved by three flush rules onto a block's corner, and a four-bar linkage closed at a crank angle with rational coordinates, also written to STEP and read back: the volume two parts share and the distance between them |
| sketch | sketch.project | a closed curve projected onto a face and splitting it (`split_face`): a circle on a block's top face, a rectangle on a half cylinder's round face across the middle and off to one side: the pieces' areas (`face_area`) |
| exchange | mesh.solid | a closed triangle mesh carried in the recipe (`mesh_solid`: a block, a triangular prism, a corner tetrahedron) made a solid by the program's own conversion, then one boolean with a primitive: the polyhedron's volume, rational in the vertices |
| mold | mold.split | a drafted block in a stock block split into core and cavity (`mold_split`) by a parting plane at its bottom and at mid-height: each piece's volume (`volume_at`) and the three together; the draft angle of a side against the pull (`draft_angle`, atan(1/10)) |
| query | query.analysis | readouts of a finished body: the thinnest wall of a hollowed block and of a tube (`min_thickness`), the curvature of a cylinder's and a sphere's face (`curvature`, 1/R), the faces of a side groove that neither mold half can be drawn off (`undercut`, 3) |
| frame | frame.members | weldment members along the sides of a rectangle and of a 3-4-5 triangle (`frame`): a bar and a tube, mitred and butted; volume A × perimeter; the butted members' cut lengths (`cut_length`) |
| pipe | pipe.route | a ring tube along runs given by points with a bend radius (`pipe`): an L and a U of 90° bends and a bend of the 3-4-5 angle; the centre line's length and Pappus |
| feature | feature.std_hole | holes named by standard and size (`std_hole`): ISO 273 clearance holes in three fits and an ISO 2306 tap drill, only sizes stated with confidence |
| link | link.follow | a block cut by a linked copy of a plate with a boss (`link`, `combine`); the boss's radius or height edited: the block's hole follows |
| lattice | lattice.cubic | a block filled with a cubic lattice of square struts (`lattice`): inclusion and exclusion of axis-aligned bars |
| subdivision | subdiv.creased | fully creased subdivision cages (`subdiv`: a cube, an L-shaped prism of quads) converted to solids: the cage's own polyhedron |
| compare | compare.feature | a block compared with itself with a hole, a boss or a round (`compare`): the volume only one has, the feature's |
| check | check.short_edges | a model check's count of edges shorter than a length (`short_edges`) on a notched block (4), a block with a small chamfer (2), and eighteen more parts (notches, slots, pockets, square holes, a rib, steps, chamfers; from none to 720 short edges), each counted by hand and again by finding every edge of the part exactly |
| validation | refuse.input | input checking: the program must say no |

Every item also carries a **label**, the part of a program it loads: `kernel` (geometry
and topology a modelling kernel provides: primitives, booleans, blends, offsets, sweeps,
local face edits, questions asked of a body), `modeler` (what a feature history adds:
features replayed or re-evaluated, such as patterns, the hole command, helical features
and editing an earlier step) or `application` (what the application does around the
model: assemblies, file exchange, tables of sizes). Of the families written before the
labels, pattern.* and feature.* are `modeler`, asm.* and io.* are `application`, and
every other one is `kernel`. A program with no command for a whole area shows as items
it could not attempt, counted by label on the site, so a missing tool is visible and is
not mistaken for a defect.

The corpus should grow by new axes, not by repeats. Within a family every item differs
from its neighbour in one thing; a new family for the same surface pair is worth having
when it moves a different number through the singular case (angle, radius ratio, offset,
seam position), because each of those is a different branch of an intersection routine.
Pairs of features are where order effects live, and many pairs keep a closed form (an
inward offset of a rounded block is a rounded block; a hole through a drafted block is a
cylinder less a part of a wedge). Longer chains keep one too when the part stays a body
of revolution or a prism with rounded corners: the chain families use exactly those two
shapes (`cadexact/shapes.py`), and they are the place to add more. They exist because a
corpus of booleans between primitives says little about a program that has improved its
rounds, chamfers, hollowings and drafts: most parts are made by applying those to each
other's faces.

Not yet covered, with the exact answer each would use: profiles with spline edges (areas
by Green's theorem: rational for Bézier curves); a helix with a profile out of the
plane through the axis (a thread cut square to the helix, not Pappus); spline-radius
blends (no closed form in general: orbit and symmetry relations only); file formats other
than STEP (the same items, another format); a history edit and back again (change a
value and return: an orbit; history.edit covers one edit forward); degrees of freedom left in an assembly (integers, by counting: asm.mate fixes every part).

Application areas left as design notes, and why. Deform (bend, twist, taper of a body):
the programs' definitions differ (what stays fixed, how a section maps), so there is no
one answer to state. Tolerance stack-up: the result is a statistical or worst-case
figure that depends on the method a program chooses, not a property of a body. Drawings
(views, dimensions) and nesting (parts laid on a sheet): their outputs are documents and
layouts, which the judge cannot score without an interface for them stated in the
recipe. In model checking, faces "narrower than a width" have no single definition of a
face's width; short edges are asked. Shrink scaling for a mold ((1 + s)³ V) is the
scale step already in the corpus.

Sheets are covered only where they end in a solid: a sheet has no volume, so every
surface item thickens, stitches or closes what it makes, and the volume of that solid is
the answer. Two things about surfaces are left out on purpose. Fill patches with tangency
or curvature conditions: the patching surface is not unique, so there is no one volume.
Continuity and fairness measures: they are not a volume. Free-form sheets from an exact
Bézier control net (volumes rational in the control points) wait until two programs can
take a control net by their own commands.

## 11. What is verified, and what is not

| claim | checked by | strength |
|---|---|---|
| the generator is deterministic | `cadexact.gen --check` in CI | exact |
| each published bound is on the right side of its closed form | interval arithmetic on integers | exact, trusting `exact.py` |
| the same, for Tier A | Lean 4 with Mathlib, one theorem per value | machine-checked, trusting nothing in this repository |
| each Tier P enclosure contains the true value | a hand proof (docs/DERIVATIONS.md), integer quadrature (`quad.py`), and a 30-digit numerical integration run once when the family was written | by hand; not machine-checked |
| the rules for join, cut, contact, move, turn, scale; the volumes of a ball and a block | Lean 4 with Mathlib | machine-checked |
| each volume closed form is the volume of its reference solid | proven subdivision brackets (wide) and numerical integration (0.4%) | numerical: catches a wrong formula, not a wrong 6th digit |
| the same, formally | not done | open |
| each moment and product of inertia is that of its reference solid | numerical integration of the second moments, turned to the item's placement (1% of the sum of the moments) | numerical: catches a wrong formula or a wrong sign |
| the volume two overlapping bodies share | the shared part as a solid of its own, where it is at least 1 mm thick; the thinner steps use the same formula | numerical, for the thick steps |
| the shortest distance between two bodies | hand derivation only | unverified here |
| area and centre-of-mass closed forms | hand derivation only | unverified here; secondary measures |
| the recipe denotes the reference solid | reading; then every program that builds it | by agreement |
| each adapter builds a recipe with the program's own commands at the settings they start with, and refuses no size or setting for the program | reading the adapters against the rules in adapters/README.md; what an adapter still composes or does otherwise is listed there under Known limits, the FreeCAD entries measured in FreeCAD 26.3 | by reading; the rows of a step listed there test the calls it names |

The gap is the fifth row: Lean checks the arithmetic and the laws, not that
"16 r³ / 3" is the volume of two crossing cylinders. Closing it means formalising each
family's integral. The ball and the block are done as examples of what that looks like.

## 12. Reading a report

```
headline          the must-build exact rate on the core set, every subsystem weighing
                  the same (and the core items' rate one by one)
must build        regular and degenerate items: built exactly / gaps / defects
                  (and the exact rate with every family weighing the same)
must refuse       invalid items: how many were refused
defects           over every scored item asked, by kind
more than one     subtol, nonmanifold, empty: what the program chose; not scored
  right answer
by subsystem      must-build items: exact, defects, gaps
secondary         area, centre of mass, box, mesh: agreement on exact results
volume digits     how many digits of the expected volume were reproduced
the rest          one line per gap, defect or unaccepted answer, with the program's message
```

`cadexact/metrics.py` is the one place these are computed; the judge, the history and
the site all use it. Five choices keep the numbers from flattering anyone:

- **No pass rate.** Read the defects first (`wrong`, `mismeasured`, `invalid-body`,
  `crash`, `hang`): no choice of tolerance moves them and no refusal hides them. Then the
  gaps. An accepted refusal is never added to either.
- **The same items.** Two programs are compared only on the scored items both adapters
  can express (`python -m cadexact.judge a.jsonl b.jsonl` prints that block), and the
  skipped items are counted beside it.
- **Families weighing the same.** The corpus holds 2,220 must-build chain items and 33
  boolean ones; that mix is the author's. The exact rate is given per item and as the
  mean over families.
- **Paired changes.** Between two versions the report gives the items gained and the
  items lost, on the items both were asked, never only the net.
- **A headline on the core set.** A run is quoted by its must-build exact rate on the
  core items (at most four of a design and 48 of a family, marked by a fixed rule, never
  by results) with every subsystem weighing the same and, inside a subsystem, every family
  (`metrics.headline`). The rate over
  every item, one by one, stays beside it as the smaller figure; every item is still run
  and judged. A corpus from before 0.7.0 marks no core set, and then every item is core.

One bias is left that no number removes: every adapter was written by the corpus's
author, so a weak adapter can look like a weak program.
