# Results

Each file here is what one program did on the corpus: raw observations, no verdicts.
Judge them with today's corpus:

```
python -m cadexact.judge results/solidcraft-0.66.0.jsonl results/freecad-26.3.jsonl results/mitcad-0.91.0.jsonl results/fusion-2707.1.23.jsonl results/solidworks-2027-sp0.0.jsonl
python -m cadexact.history results/solidcraft-*.jsonl
python -m cadexact.history results/mitcad-*.jsonl
python -m cadexact.history results/freecad-*.jsonl
```

The files were recorded on three versions of the corpus. SolidCraft 0.66.0 and 0.65.0,
MitCad 0.91.0 and 0.85.0 and FreeCAD 26.3 were run on the whole of corpus 0.7.0 (11,469
items, 11,287 scored), and Fusion 2707.1.23's file has a row for every item of it too: its
10,381 rows of the items corpus 0.6.0 and 0.7.0 share are its earlier runs', unchanged,
and the 1,088 items 0.7.0 added were run on their own (see its section), and SOLIDWORKS
2027 SP0.0's holds the whole of it as well (its runs are in the notes on the adapters).
SolidCraft 0.64.0 was run on the whole of corpus 0.6.0 (10,413 items, 10,252 scored);
every earlier release on the 9,992 items of corpus 0.5.0. Every figure below for
SolidCraft 0.66.0 and 0.65.0, MitCad 0.91.0 and 0.85.0, FreeCAD 26.3 and Fusion
2707.1.23, every figure in the section on SOLIDWORKS 2027 SP0.0 on
corpus 0.7.0, every figure under "The five programs on the same items" and "Each program
on everything its adapter can express", and the disputes and the area and centre-of-mass
counts under "What the runs say about the corpus", are judged with corpus 0.7.0, but where
the text names a file one of these replaced: the judge's output, or `cadexact.metrics`'
counts over the items the text names. Every other row, section and figure is as those
commands gave it on corpus 0.6.0, when it was written. Corpus 0.7.0 removed 32 items of
corpus 0.5.0 (docs/DERIVATIONS.md, Removed in 0.7.0), and the judge passes over them in
the files that hold them. The comparisons below are all on items of corpus 0.5.0: the
9,960 of them that corpus 0.7.0 keeps. The items that 0.6.0 and 0.7.0 added have a section
for each of the five programs run on them:
[SolidCraft 0.66.0](#solidcraft-0660-on-corpus-070),
[MitCad 0.91.0](#mitcad-0910-on-corpus-070),
[FreeCAD 26.3](#freecad-263-on-corpus-070),
[SOLIDWORKS 2027 SP0.0](#solidworks-2027-sp00-on-corpus-070) and
[Fusion 2707.1.23](#fusion-2707123-on-corpus-070).

### What is reported, and why there is no pass rate

A program may decline a request that mathematics lets it decline. A single pass rate
counts those refusals as passes, so it rewards declining and it moves with where the
tolerance is put: of the 8,686 "passes" this page used to give SolidCraft 0.57.0, 960
were refusals. The items are reported in three groups instead (`cadexact/metrics.py`):

- **Must build** (`regular` and `degenerate`): a solid exists and the only right answer
  is that solid. Each item is **built exactly**, or is a **gap** (a valid request refused,
  or nothing usable built), or is a **defect**. The three add up to the group.
- **Must refuse** (`invalid`): no solid answer exists; refusing is the only right answer.
- **More than one right answer** (`subtol`, `nonmanifold`, `empty`): the program may
  build it, merge a sliver away, split the bodies or refuse. What it chose is shown and
  **not scored**. Only a defect counts against it.

A **defect** is a wrong body, a body the program's own check rejects, the right body with
a wrong number reported for it, a crash, or no answer in 120 s. No refusal can hide one.
Its rate is over every scored item the program was asked.

### The five programs on the same items

Only these figures compare like with like: the five programs, on the 9,664 scored items
that all five adapters can express, every one of them an item of corpus 0.5.0 that 0.7.0
keeps, judged with corpus 0.7.0. The judge, given the five files, counts 10,562 items that
all five were asked: these, 277 of the items 0.6.0 added and 621 of those 0.7.0 added,
which the comparisons leave out. The figures here are `cadexact.metrics`' counts over the
9,664.

| | SolidCraft 0.66.0 | FreeCAD 26.3 | MitCad 0.91.0 | Fusion 2707.1.23 | SOLIDWORKS 2027 SP0.0 |
|---|---|---|---|---|---|
| must-build items asked | 7,045 | 7,045 | 7,045 | 7,045 | 7,045 |
| **built exactly** | 6,642 (94.3%) | 5,239 (74.4%) | 6,668 (94.6%) | 6,464 (91.8%) | 6,674 (94.7%) |
| the same, every family weighing the same | 94.2% | 84.4% | 96.1% | 95.5% | 94.2% |
| **gaps**: valid request refused, or nothing usable built | 386 (5.5%) | 784 (11.1%) | 242 (3.4%) | 37 (0.5%) | 110 (1.6%) |
| defects among them | 17 (0.2%) | 1,022 (14.5%) | 135 (1.9%) | 544 (7.7%) | 261 (3.7%) |
| must-refuse items refused | 31 of 31 | 23 of 31 | 29 of 31 | 30 of 31 | 28 of 31 |
| **defects**, over all scored items asked | 29 of 9,664 (0.30%) | 1,368 of 9,664 (14.16%) | 190 of 9,664 (1.97%) | 714 of 9,664 (7.39%) | 415 of 9,664 (4.29%) |

"Every family weighing the same" is the mean of each family's exact rate. The corpus
holds many variants of some families and few of others, so the item-weighted figure
follows that mix; FreeCAD's two figures differ by ten points because 1,250 of its 1,806
misses sit in the two largest subsystems, the feature chains and the intersections, and
Fusion's by four because 419 of its 581 sit in four intersection families.

Where more than one answer is right, on the same items:

| class | program | asked | built exactly | sliver merged away | split into bodies | returned nothing | refused | not an accepted answer | defects |
|---|---|---|---|---|---|---|---|---|---|
| `subtol` | SolidCraft 0.66.0 | 2,332 | 1,646 | 115 | 0 | 0 | 559 | 0 | 12 |
| `subtol` | FreeCAD 26.3 | 2,332 | 1,609 | 125 | 0 | 0 | 272 | 11 | 315 |
| `subtol` | MitCad 0.91.0 | 2,332 | 2,114 | 38 | 0 | 0 | 127 | 0 | 53 |
| `subtol` | Fusion 2707.1.23 | 2,332 | 1,975 | 84 | 0 | 0 | 110 | 8 | 155 |
| `subtol` | SOLIDWORKS 2027 SP0.0 | 2,332 | 1,527 | 145 | 0 | 0 | 509 | 0 | 151 |
| `nonmanifold` | SolidCraft 0.66.0 | 193 | 70 | 0 | 99 | 0 | 24 | 0 | 0 |
| `nonmanifold` | FreeCAD 26.3 | 193 | 67 | 0 | 104 | 0 | 0 | 0 | 22 |
| `nonmanifold` | MitCad 0.91.0 | 193 | 86 | 0 | 104 | 0 | 3 | 0 | 0 |
| `nonmanifold` | Fusion 2707.1.23 | 193 | 179 | 0 | 0 | 0 | 0 | 0 | 14 |
| `nonmanifold` | SOLIDWORKS 2027 SP0.0 | 193 | 0 | 0 | 94 | 0 | 99 | 0 | 0 |
| `empty` | SolidCraft 0.66.0 | 63 | 0 | 0 | 0 | 26 | 37 | 0 | 0 |
| `empty` | FreeCAD 26.3 | 63 | 0 | 0 | 0 | 62 | 0 | 0 | 1 |
| `empty` | MitCad 0.91.0 | 63 | 0 | 0 | 0 | 26 | 37 | 0 | 0 |
| `empty` | Fusion 2707.1.23 | 63 | 0 | 0 | 0 | 63 | 0 | 0 | 0 |
| `empty` | SOLIDWORKS 2027 SP0.0 | 63 | 0 | 0 | 0 | 0 | 63 | 0 | 0 |

### Each program on everything its adapter can express, among the items of corpus 0.5.0

These are not over the same items: each program is counted on the items of corpus 0.5.0
that 0.7.0 keeps and its adapter can express, judged with corpus 0.7.0.

| | SolidCraft 0.66.0 | FreeCAD 26.3 | MitCad 0.91.0 | Fusion 2707.1.23 | SOLIDWORKS 2027 SP0.0 |
|---|---|---|---|---|---|
| must-build items asked | 7,142 | 7,045 | 7,129 | 7,097 | 7,142 |
| **built exactly** | 6,739 (94.4%) | 5,239 (74.4%) | 6,752 (94.7%) | 6,516 (91.8%) | 6,771 (94.8%) |
| the same, every family weighing the same | 94.4% | 84.4% | 96.2% | 95.5% | 94.4% |
| **gaps**: valid request refused, or nothing usable built | 386 (5.4%) | 784 (11.1%) | 242 (3.4%) | 37 (0.5%) | 110 (1.5%) |
| defects among them | 17 (0.2%) | 1,022 (14.5%) | 135 (1.9%) | 544 (7.7%) | 261 (3.7%) |
| must-refuse items refused | 32 of 32 | 23 of 31 | 30 of 32 | 31 of 32 | 29 of 32 |
| **defects**, over all scored items asked | 29 of 9,821 (0.30%) | 1,368 of 9,664 (14.16%) | 190 of 9,804 (1.94%) | 714 of 9,732 (7.34%) | 417 of 9,821 (4.25%) |

| | SolidCraft 0.66.0 | FreeCAD 26.3 | MitCad 0.91.0 | Fusion 2707.1.23 | SOLIDWORKS 2027 SP0.0 |
|---|---|---|---|---|---|
| a wrong body | 1 | 948 | 172 | 668 | 286 |
| a body the program's own check rejects, or that it cannot measure | 1 | 404 | 6 | 1 | 130 |
| the right body with a wrong number reported for it | 24 | 16 | 12 | 41 | 1 |
| no answer in 120 s | 3 | 0 | 0 | 4 | 0 |
| skipped: no command for the step | 0 | 157 | 17 | 89 | 0 |
| area agrees, on exact results | 5,243 of 5,247 | 4,439 of 4,504 | 5,161 of 5,198 | 5,243 of 5,258 | 5,153 of 5,198 |
| centre of mass agrees | 1,567 of 1,571 | 1,258 of 1,296 | 1,646 of 1,648 | 1,442 of 1,497 | 1,534 of 1,541 |
| bounding box agrees | 2,866 of 2,872 | 2,184 of 2,526 | 3,116 of 3,118 | 3,098 of 3,116 | 3,074 of 3,084 |
| exported mesh volume agrees | 4,396 of 4,396 (0.55.0) | 536 of 540 (1.1.4) | - | - | - |
| exported mesh is closed | 4,148 of 4,222 (0.55.0) | 423 of 438 (1.1.4) | - | - | - |
| volume digits reproduced, median | 15 | 15 | 15 | 13 | 14 |

This is not a ranking. The five adapters do not exercise the same things (see the notes),
and all five were written by the corpus's author. FreeCAD and MitCad are both built on
Open CASCADE, so a defect of that kernel can show in both; Fusion's kernel is Autodesk's
own, whose errors begin `ASM_`, and SOLIDWORKS' is Parasolid. Times are not given: the
runs shared one machine, and a time measured that way says little.

The mesh rows for SolidCraft are from the 0.55.0 run and FreeCAD's from 1.1.4's file,
both on the items kept from corpus 0.4.0; neither exported meshes for the feature chains.
The 4 meshes of 1.1.4 whose volume disagrees are of plates with a row of patterned holes
that overlap by 0.00002 or 0.00001: each body is exact, and its mesh is open and holds
two-thirds of its volume.
Fusion's meshes were made only for items first judged wrong, so none of its exact results
has one. FreeCAD 26.3's file has no meshes, and the MitCad and SOLIDWORKS adapters export
none: their wrong bodies are judged by the volume the program reports.

On those items, of SolidCraft 0.66.0's 1,110 refusals, 386 are gaps (valid must-build
requests), 32 are the right answer to a request with no solid, 662 are accepted choices
where more than one answer is right (586 of features thinner than the tolerance, 36 of
contacts along a line or at a point, 40 of results that are empty), and 30 are on
unscored convention items.
Of MitCad 0.91.0's 546, 235 are gaps, 30 are the right answer to a request with no solid,
170 are accepted choices (127 thinner than the tolerance, 3 contacts along a line or at a
point, 40 empty results), and 111 are on unscored convention items. Of Fusion
2707.1.23's 224, 37 are gaps, 31 are the right answer to a request with no solid, 125 are
accepted choices (122 thinner than the tolerance, 3 empty results), and 31 are on
unscored convention items. Of SOLIDWORKS 2027 SP0.0's 883, 110 are gaps, 29 are the right
answer to a request with no solid, 701 are accepted choices (524 thinner than the
tolerance, 111 contacts along a line or at a point, 66 empty results), and 43 are on
unscored convention items.

### SolidCraft 0.66.0 on corpus 0.7.0

Corpus 0.6.0 added 421 items in 52 new families: sheets made into solids, questions asked
of a finished body, topology counts, helical sweeps, parts placed by mates, history and
direct edits, configurations, sheet metal, file exchange and more. Corpus 0.7.0 added
1,088 items to 73 of the 150 families, 48 of them families 0.6.0 began, so that each
family has at least 20 items in the core set. Neither set is in the comparisons above.
SolidCraft 0.66.0, MitCad 0.91.0, FreeCAD 26.3, SOLIDWORKS 2027 SP0.0 and Fusion 2707.1.23
each have a section here on corpus 0.7.0. The judge's headline, on the core set with every
subsystem weighing the same, is 94.8% for SolidCraft 0.66.0 (3,131 must-build items
asked). SolidCraft 0.66.0 over the whole of corpus 0.7.0, over the 421 items that 0.6.0
added and over the 1,088 that 0.7.0 added:

| | the whole corpus | the 421 items of 0.6.0 | the 1,088 items of 0.7.0 |
|---|---|---|---|
| must-build items asked | 8,308 | 313 | 853 |
| **built exactly** | 7,868 (94.7%) | 296 (94.6%) | 833 (97.7%) |
| the same, every family weighing the same | 94.7% | 94.8% | 97.2% |
| **gaps**: valid request refused, or nothing usable built | 402 (4.8%) | 9 (2.9%) | 7 (0.8%) |
| defects among them | 38 (0.5%) | 8 (2.6%) | 13 (1.5%) |
| must-refuse items refused | 49 of 51 | 4 of 4 | 13 of 15 |
| **defects**, over all scored items asked | 52 of 11,082 (0.47%) | 8 of 368 (2.17%) | 15 of 893 (1.68%) |
| a wrong body | 3 | 0 | 2 |
| the right body with a wrong number reported for it | 32 | 6 | 2 |
| a body the program's own check rejects, or that it cannot measure | 1 | 0 | 0 |
| no answer in 120 s | 16 | 2 | 11 |
| skipped: no command for the step or the question | 205 | 31 | 174 |
| designs right in every pose and scale | 1,617 of 1,747 (92.6%) | 164 of 177 (92.7%) | 502 of 522 (96.2%) |
| area agrees, on exact results | 6,267 of 6,271 | 274 of 274 | 750 of 750 |
| centre of mass agrees | 1,972 of 1,977 | 106 of 107 | 299 of 299 |
| bounding box agrees | 3,117 of 3,123 | 52 of 52 | 199 of 199 |

Where more than one answer is right, the 421 items add 46 `subtol` items (31 built
exactly, 15 refused) and 5 `empty` ones (all 5 returned no body), and the 1,088 add 21
`subtol` (14 built exactly, 7 refused) and 4 `empty` (3 with no body, 1 refused); none is
a defect. Of the 22 unscored `convention` items of 0.6.0, 14 are refused (a cylinder's
wall thickened past its axis, 7, or offset to it or past it, 7) and 6 are skipped (lofts
that close at a point, which `surface.loft` does not take as a section); of the 21 of
0.7.0, 3 such lofts are skipped, and a block's edge rounded with a radius wider than the
face beside it and a cylinder of height −20 are built. All 18 variable rounds, 2 of 0.6.0
and 16 of 0.7.0, are exact, 15 of them by the rolling ball's value, which corpus 0.7.0
accepts as well as the quarter circles' (docs/DERIVATIONS.md): among them the round from
radius 1 to 5, 0.19 above the quarter circles' value, as a rolling ball takes a little
less than quarter circles do.

- **Defects on the 421 (8).** Six points 0.00002 from the block's face, the hole's wall
  or the ball's skin are called on the boundary by `inspect.classify_points`
  (`query.contains`): it answers "on" up to 0.00002 from each of the three surfaces and
  the right side from 0.0000201. A plate with 1,000 holes cut one step at a time
  (`many.features`) gets no answer in 120 s; built alone with no limit, 0.64.0 took 512 s
  and was exact. Nor does a plate with one hole patterned 2,500 times, which 0.64.0 built
  exactly in 114.7 s (`many.features`). Where a projected outline splits a cylinder's
  round face, the face that is left, which 0.64.0 gave 2.39 and 2.83 mm² short (0.07% and
  0.09%), is exact (`sketch.project`, 2).
- **Gaps on the 421 (9)**, all in the surface families: a cylinder's wall thickened to
  its axis (`surface.thicken_axis`, g = 0, 3 `degenerate` items: "the offset ...
  collapses"); the same wall thickened or offset to 0.00002 from its axis, at size 1 (2:
  SMLib's check calls the inner wall, of radius 0.00002, a zero-area face) and at size
  1000 (2: "not a closed solid" and an empty offset, at the origin as well); half a ball's
  skin of radius 0.2 offset outward far from the origin (`surface.offset`: SMLib's check
  fails the offset sphere's parameterization; exact at the origin); and a square trimmed
  by a circle that reaches 0.00002 past its sides, at size 1000, then thickened
  (`surface.trim_reach`: "not a closed solid"). A cone lofted up to a circle of radius
  0.00002 and thickened outward, at size 1000 far from the origin (`surface.loft_tip`),
  which 0.65.0 refused (the offset "not proved regular"), is built exactly.
- **No command on the 421 (31 scored items)**: in the kernel, the distance from a point
  to a body (6), a plane section's area (6), a full round (2), a strut lattice (2), a
  subdivision cage (2) and the faces in undercut (1); in the application, IGES (2) and a
  STEP file in inches (2), a linked copy of a body (2), a mold's core and cavity (2) and a
  face's draft angle (1), a frame's cut list (1) and a model's short edges (2).
- The other 296 must-build items of the 421 are built and measured exactly, among them
  199 of the 208 surface items, all 13 topology counts, the 10 helical sweeps, 5
  assemblies placed by mates, 5 direct edits after a STEP round trip, 4 history edits, 3
  configuration tables, 4 sheet-metal flanges with their flat areas, 4 standard holes, 3
  pipes, 3 frames of members, 3 meshes made solid, 3 geometry compares, the 3 projected
  outlines and the undo, redo, save and reopen items. All 4 must-refuse items are refused.
  On these 421 items 0.66.0 gives every verdict 0.65.0 gave but on two of those cones
  thickened outward, refused before and built exactly here: the one above, and one
  thinner than the tolerance (`subtol`).
- **Defects on the 1,088 (15).** Eleven more plates with many features get no answer in
  120 s (`many.features`; of the family's 20, 6 are exact, 13 get no answer and 1 is
  refused). A rectangle projected onto the round face of half a cylinder gives both pieces
  the area of the whole face, 900π and 520π, where the corpus has 143.88 and 2,683.55,
  and 203.12 and 1,430.51 (`sketch.project`, 2). Two requests with no solid are built: a
  profile constrained to sides 40, 70 and 30, a triangle with no area, extruded to 0.061
  (`sketch.constrained`), and a flange on a sheet 4 long, less than its bend's setback of
  5, with a flat pattern of 2,128.32 (`sheet.flange`); the other 13 must-refuse items are
  refused.
- **Gaps on the 1,088 (7)**: a cone with radius 0 at its base, at sizes 0.01, 1 and 1000
  (`prim.cone`, 3: "the cone's radius must be positive"); a 3 × 1 rectangle carried 3
  turns while it rises 0.99998 per turn, its turns overlapping by 0.00002 (`helix.pitch`:
  an internal error in `solid.coil`); a cone's wall lofted between circles of radius 40000
  and 4000 and thickened, far from the origin (`surface.loft`: the approximation of a
  surface is 5.3e-5 from it); a cylinder's wall of radius 25000 offset to 0.01 from its
  axis and turned (`surface.offset_axis`: an empty body); and the 1,024 edges of 256
  blocks rounded in one step (`many.features`: `solid.fillet` takes at most 1,000 edges).
- **No command on the 1,088 (174 scored items)**: the same steps as on the 421, a full
  round, IGES, a STEP file in inches, a linked copy, a strut lattice, a subdivision cage
  and a model's short edges (18 each), a mold's core and cavity (13) and a face's draft
  angle (4), the distance from a point and a plane section's area (14 each) and a frame's
  cut list (3).
- The other 833 must-build items of the 1,088 are built and measured exactly, among them
  all 108 of the intersections (48 solids of three cylinders, 36 torus halves, 24 napkin
  rings), the 39 Booleans, the 79 topology counts, 35 springs and threads, 16 standard
  holes, 15 assemblies placed by mates, 15 direct edits after a STEP round trip, 12
  history edits, 17 configuration tables, 12 sheet-metal flanges, 17 pipes, 14 frames of
  members and the 17 undo, redo, save and reopen items.

### MitCad 0.91.0 on corpus 0.7.0

The judge's headline, on the core set with every subsystem weighing the same, is 96.1%
for MitCad 0.91.0 (3,166 must-build items asked). MitCad 0.91.0 over the whole of corpus
0.7.0, over the 421 items that 0.6.0 added and over the 1,088 that 0.7.0 added:

| | the whole corpus | the 421 items of 0.6.0 | the 1,088 items of 0.7.0 |
|---|---|---|---|
| must-build items asked | 8,343 | 321 | 893 |
| **built exactly** | 7,943 (95.2%) | 314 (97.8%) | 877 (98.2%) |
| the same, every family weighing the same | 96.5% | 97.8% | 98.2% |
| **gaps**: valid request refused, or nothing usable built | 250 (3.0%) | 4 (1.2%) | 4 (0.4%) |
| defects among them | 150 (1.8%) | 3 (0.9%) | 12 (1.3%) |
| must-refuse items refused | 48 of 51 | 3 of 4 | 15 of 15 |
| **defects**, over all scored items asked | 209 of 11,105 (1.88%) | 7 of 372 (1.88%) | 12 of 929 (1.29%) |
| a wrong body | 173 | 1 | 0 |
| the right body with a wrong number reported for it | 22 | 6 | 4 |
| a body the program's own check rejects, or that it cannot measure | 6 | 0 | 0 |
| no answer in 120 s | 8 | 0 | 8 |
| skipped: no command for the step or the question | 182 | 27 | 138 |
| designs right in every pose and scale | 1,689 of 1,791 (94.3%) | 179 of 185 (96.8%) | 550 of 564 (97.5%) |
| area agrees, on exact results | 6,252 of 6,299 | 295 of 300 | 796 of 801 |
| centre of mass agrees | 2,069 of 2,071 | 125 of 125 | 298 of 298 |
| bounding box agrees | 3,378 of 3,380 | 63 of 63 | 199 of 199 |

Where more than one answer is right, the 421 items add 42 `subtol` items (35 built
exactly; 2 stitched sheets whose top disc is 0.00001 clear of the wall, left open with no
body; 2 refused; 3 defects, below) and 5 `empty` ones (all 5 returned no body), and the
1,088 add 21 `subtol` (12 built exactly, 5 refused, 4 topology counts skipped) and 4
`empty` (3 with no body, 1 refused). Of the 22 unscored `convention` items of 0.6.0, the 7
cylinder walls thickened past their axis are built at the value the convention records,
and the 7 offset to the axis or past it are built as the whole cylinder, π r² h, which
the end discs close with or without the offset sheet (docs/DERIVATIONS.md), where the
convention records no solid. All 18 variable rounds, 2 of 0.6.0 and 16 of 0.7.0,
MitCad's variable fillet with its `natural` law, have the value the convention records,
to 12 digits from radius 2 to 4 and to 11 from 1 to 5. The 6 lofts of 0.6.0 that close
at a point, and the 3 of 0.7.0, are skipped ("a surface loft takes chains of curves only,
not a point"); a block's edge rounded with a radius wider than the face beside it and a
cylinder of height −20, conventions of 0.7.0, are built. Of the 5 areas on the 421 that
disagree, four are of those walls thickened past their axis, 0.00075 above 800π, and one
is a tapped hole's (below); the 5 on the 1,088 are tapped holes' too.

- **Defects on the 421 (7).** Points 0.00002 and 0.00001 inside a block's face and a
  ball's skin, and 0.000001 inside the block's face, come back outside (`query.contains`,
  5, three of them `subtol`): MitCad has no command that classes a point, and the
  adapter's answer is MitCad's `measure` of the point against the body, which finds none
  of them inside. At 0.000001 inside the ball the answer is on the boundary, which the
  corpus accepts; every point near the hole's wall is inside, and every point 0.01 inside
  is right. A tube of radii 20 and 17 is given a least thickness of 2.9855
  (`thickness_analysis`), where its wall is 3 (`query.analysis`). A triangle with sides
  30, 40 and 50 offset 12 inward, past its inradius of 10, is built where the request has
  no solid (`sketch.offset`, must refuse): MitCad's offset is the triangle turned over
  about its incentre at a fifth of the size, (12, 12), (4, 12), (12, 6), extruded to a
  volume of 240. SolidCraft, FreeCAD ("makeOffset2D: offset result has no wires.") and
  Fusion ("The sketch offset created no geometry.") refuse it.
- **A tapped hole at the basic minor diameter.** A tapped hole for M8 × 1.25
  (`feature.std_hole`) removes the volume of a bore of 6.6468, the thread's basic minor
  diameter (8 − 1.0825 × 1.25), where ISO 2306's tap drill is 6.8: MitCad's own tapped
  hole bores there, and its area is a plain bore's, the thread not modelled. Corpus 0.7.0
  accepts that bore's volume (docs/DERIVATIONS.md), so the item is exact; its area,
  10,252.64, is the smaller bore's, where the corpus gives the tap drill's, 9,800 +
  3,672π/25. The same holds for 5 of the 16 standard holes of 0.7.0.
- **Gaps on the 421 (4)**: a cylinder's wall thickened to its axis
  (`surface.thicken_axis`, 3 `degenerate`: "thicken produced an invalid shape (face:
  BRepCheck_UnorientableShape; its wire: BRepCheck_NotClosed)"); and a cone lofted up to
  a circle of radius 0.00002 and thickened outward, at size 1000 far from the origin
  (`surface.loft_tip`: "the surface could not be thickened (a face may be more tightly
  curved than the thickness, or the faces meet at an inside corner the wall crosses)").
- **No command on the 421 (27 scored items)**: in the kernel, the topology counts (17:
  "MitCad reports no shells, vertices or face loops of a body"), a strut lattice (2) and
  the faces in undercut (1); in the application, frames of members and a cut list (4:
  MitCad's members are profiles from a parts library, none of which ships with
  mitcad-cli), a mold's core and cavity (2) and a face's draft angle (1).
- The other 314 must-build items of the 421 are built and measured exactly, among them
  204 of the 208 surface items, the 10 sketch items (the 3 projected outlines among
  them), the 10 helical sweeps (a 2 × 2 square carried 3 turns at a pitch of 1.99, where
  its turns overlap, at their union, 1,578.08, and at a pitch of 2, where they touch, at
  504π), the 4 sheet-metal flanges with their flat areas, 5 assemblies placed by mates, 5
  direct edits after a STEP round trip, 4 history edits, 3 configuration tables, the 4
  standard holes, the IGES and inch STEP round trips (4), 3 meshes made solid, 2
  subdivision cages, 2 linked copies, 3 pipes, 3 geometry compares, the distances from a
  point (6) and plane sections (6), the undo, redo, save and reopen items, and the three
  plates with many features. Of the 4 must-refuse items asked, 3 are refused, among them
  a flange shorter than its bend's setback ("sheet flange length is shorter than its
  requested setback").
- **Defects on the 1,088 (12).** Eight plates with many features get no answer in 120 s
  (`many.features`; of the family's 20, 11 are exact, 8 get no answer and 1 is refused):
  the 7 that 0.85.0 gave none for, and 100 blocks joined on a plate with their 400
  vertical edges rounded in one step, which 0.85.0 built exactly in 83.3 s. 0.91.0 takes
  longer on the family: the plate with 1,000 holes cut one step at a time, of the 421, is
  exact in 111.4 s, where 0.85.0 took 87.7 s.
  Four more tubes are given a least thickness short of their wall, by 0.2% to 3% (0.48537
  for a wall of 0.5, 4.98543 for 5; `query.analysis`): of the 6 tubes asked, one is exact,
  and every hollowed block is.
- **Gaps on the 1,088 (4)**: a cylinder's wall extended past its top circle and closed
  with discs, at sizes 0.01, 1 and 1000 (`surface.extend`, 3: "no opening of the face has
  the picked edge"); and the 1,024 edges of 256 blocks rounded in one step
  (`many.features`: "arguments.command must have at most 1000 items").
- **No command on the 1,088 (138 scored items)**: in the kernel, the topology counts (83),
  a strut lattice (18) and a corner cut by a plane (3); in the application, frames of
  members (17), a mold's core and cavity (13) and a face's draft angle (4).
- The other 877 must-build items of the 1,088 are built and measured exactly, among them
  all 108 of the intersections, the 39 Booleans, 35 springs and threads, the 16 standard
  holes, the full rounds, IGES and inch STEP round trips, linked copies, subdivision cages
  and short-edge counts (18 each), the distances from a point and plane sections (14
  each), 17 geometry compares, 15 assemblies placed by mates, 15 direct edits after a STEP
  round trip, 12 history edits, 12 sheet-metal flanges, 17 pipes, the 17 undo, redo, save
  and reopen items, and 8 of the 17 plates with many features. All 15 must-refuse items
  are refused.

### FreeCAD 26.3 on corpus 0.7.0

The judge's headline, on the core set with every subsystem weighing the same, is 87.6%
for FreeCAD 26.3 (3,095 must-build items asked). FreeCAD 26.3 over the whole of corpus
0.7.0, over the 421 items that 0.6.0 added and over the 1,088 that 0.7.0 added (1.1.4
was run on neither):

| | the whole corpus | the 421 items of 0.6.0 | the 1,088 items of 0.7.0 |
|---|---|---|---|
| must-build items asked | 8,232 | 316 | 871 |
| **built exactly** | 6,352 (77.2%) | 280 (88.6%) | 833 (95.6%) |
| the same, every family weighing the same | 87.0% | 91.6% | 95.1% |
| **gaps**: valid request refused, or nothing usable built | 826 (10.0%) | 27 (8.5%) | 15 (1.7%) |
| defects among them | 1,054 (12.8%) | 9 (2.8%) | 23 (2.6%) |
| must-refuse items refused | 31 of 46 | 2 of 3 | 6 of 12 |
| **defects**, over all scored items asked | 1,416 of 10,942 (12.94%) | 14 of 370 (3.78%) | 34 of 908 (3.74%) |
| a wrong body | 963 | 5 | 10 |
| the right body with a wrong number reported for it | 18 | 1 | 1 |
| a body the program's own check rejects, or that it cannot measure | 419 | 6 | 9 |
| no answer in 120 s | 16 | 2 | 14 |
| skipped: no command for the step or the question | 345 | 29 | 159 |
| designs right in every pose and scale | 1,428 of 1,748 (81.7%) | 162 of 179 (90.5%) | 505 of 539 (93.7%) |
| area agrees, on exact results | 5,471 of 5,536 | 267 of 267 | 765 of 765 |
| centre of mass agrees | 1,659 of 1,699 | 111 of 111 | 290 of 292 |
| bounding box agrees | 2,398 of 2,776 | 48 of 56 | 166 of 194 |

Where more than one answer is right, the 421 items add 46 `subtol` items (37 built
exactly; 4 stitched sheets whose top disc is 0.000001 or 0.00001 clear of the wall, left
open with no body; 1 refused; 4 defects, below) and 5 `empty` ones (all 5 returned no
body), and the 1,088 add 21 `subtol` (13 built exactly, 3 more such stitched sheets, 5
defects, below) and 4 `empty` (all 4 with no body). Of the 22 unscored `convention` items
of 0.6.0, 14 are refused (a cylinder's wall thickened past its axis, 7, or offset to it
or past it, 7: "BRepOffsetAPI_MakeOffsetShape not done"); five of the six lofts that close
at a point come back with no body, and the sixth, far from the origin, is refused
("gp_Dir() - input vector has zero norm"). Of the 21 of 0.7.0, the 3 such lofts come back
with no body, and a block's edge rounded with a radius wider than the face beside it and
a cylinder of height −20 are refused. Every one of the 18 variable rounds, 2 of 0.6.0 and
16 of 0.7.0, is below the value the convention records: by 1.06 from radius 2 to 4, by
4.24 from 1 to 5, by up to 3 parts in 1,000 (from 1 to 9, and from 0.25 to 40), and
inside its band only from 2 to 2.5. FreeCAD takes more than the quarter-circle sections
that value counts, where a rolling ball takes less.

- **Defects on the 421 (14).** A 2 × 2 square carried 3 turns at a pitch of 1.99 has the
  volume with the overlap of its turns counted twice, 1,583.36, its volume at any pitch of
  2 or more, where the union is 1,578.08 (`helix.pitch`); at a pitch of 2, where its turns
  touch (`degenerate`), of 2.00002, and of 1.99999 and 2.00001 (`subtol`, 2), the sweep
  has that same volume, 1,583.3631 (504π is 1,583.3627), and fails FreeCAD's check (4).
  A cone lofted up to a circle of radius 0.000001 and thickened outward is built with the
  expected volume and fails the check (`surface.loft_tip`, `subtol`), and so does a
  cylinder's wall thickened to 0.000001 short of its axis, 8,795.32 where the corpus has
  9,424.78 (`surface.thicken_axis`, `subtol`). A quarter of a cylinder's wall extended by
  5 along the circle past its straight edge with the Surface workbench's Extend, then
  thickened, is 1,115.13 where the corpus has 270 + 270π, 1,118.23: 0.28% short at sizes
  1 and 0.01, and 1.7 parts in 10^5 at size 1000 (`surface.extend`, 3). A history edit
  that leaves a shelled box too narrow for its walls, 60 × 5 × 25 with walls of 3 (must
  refuse), is built as the whole box, 7,500 (`history.edit`). A block with two holes of
  radius 8, one from each face, that stop 0.00002 short of each other is given genus 1,
  as if they met (`topo.membrane`). The plate with 1,000 holes cut one step at a time,
  and a plate with 50 blocks joined on it one at a time, get no answer in 120 s
  (`many.features`).
- **Gaps on the 421 (27)**: a sphere's skin, half a ball or a cap, thickened comes back
  with no body at every size and place asked (`surface.thicken`, 12; the other 40
  sheets, flat, cylindrical, conical or swept, are built exactly); so do the wall of a
  cylinder or of a cone extended past a circular edge with Extend and stitched to a disc
  at each end (`surface.extend`, 6: 3 cylinders, 3 cones), and a tube's wall swept round
  a bend and thickened outward until it reaches the bend's axis (`surface.sweep_bend`, 5
  of the 6 `degenerate` items; the sixth is built exactly). A cylinder's wall thickened to
  its axis is refused (`surface.thicken_axis`, 3 `degenerate`:
  "BRepOffsetAPI_MakeOffsetShape not done"), and so is the curvature of a ball at its
  pole (`query.analysis`: "curvature not defined").
- **No command on the 421 (29 scored items)**: in the kernel, a face moved, offset or
  resized after a STEP round trip (3), a full round (2), a strut lattice (2), a
  subdivision cage (2), a wall's least thickness (2) and the faces in undercut (1); in the
  modeler, the sheet-metal flanges (5, one of them must refuse); in the application,
  frames of members and a cut list (4: BIM's Frame sweeps the profile with no mitre or
  butt corners and keeps no cut list), geometry compares (3), a mold's core and cavity
  (2) and a face's draft angle (1), and a model's short edges (2).
- The other 280 must-build items of the 421 are built and measured exactly, among them
  179 of the 208 surface items (the 6 flat sheets extended with Extend among them), 12 of
  the 13 topology counts, 7 of the 10 helical sweeps, 5 assemblies placed by the Assembly
  workbench's joints, 4 standard holes by PartDesign's Hole, the 2 angle chamfers by
  PartDesign's Chamfer, the 4 history edits that have a solid answer, 3 configuration
  tables, the 3 projected outlines, the undo, redo, save and reopen items, 3 pipes by
  BIM's Pipe, 3 meshes made solid, 2 linked copies, the IGES and inch STEP round trips
  (4), 2 direct edits after a STEP round trip, the distances from a point (6) and plane
  sections (6), and one of the three plates with many features, the one with 2,500
  patterned holes. Of the 3 must-refuse items asked, 2 are refused.
- **Defects on the 1,088 (34).** Fourteen plates with many features get no answer in
  120 s (`many.features`; of the family's 20, 4 are exact and 16 get no answer). Of the
  11 must-build rectangles carried round a helix (`helix.pitch`), 4 whose turns overlap
  have the volume with the overlap counted twice, and 4 whose turns touch, or clear or
  overlap each other by 0.00002, fail FreeCAD's check; so do 2 `subtol` ones, within
  0.000005. Three cones lofted up to a circle of radius 0.000005 and thickened outward
  fail the check (`surface.loft_tip`, `subtol`). Six requests with no solid are built: 3
  shelled boxes
  made too narrow for their walls by a history edit, as the whole box (`history.edit`);
  a block hollowed to walls 25 thick across its width of 40, as the whole block, and a
  cone with radius −3 at its base, as the cone from radius 0 to 5, 250π/3
  (`refuse.input`); and the triangle with sides 40, 70 and 30 (`sketch.constrained`).
  Another block whose two holes stop 0.00002 short of each other is given genus 1
  (`topo.membrane`).
- **Gaps on the 1,088 (15)**: a ball hollowed with no face removed, moved far from the
  origin, at each size (`offset.shell_sphere`, 6: "BRepOffsetAPI_MakeOffsetShape not
  done"; at the origin, turned, or turned and moved, the 18 others are exact); cylinder
  and cone walls extended with Extend and stitched to their discs, which come back with
  no body (`surface.extend`, 6); and tubes thickened out to their bend's axis, with no
  body (`surface.sweep_bend`, 3 `degenerate`).
- **No command on the 1,088 (159 scored items)**: in the kernel, a full round, a strut
  lattice and a subdivision cage (18 each), a wall's least thickness (9), a face moved,
  offset or resized after a STEP round trip (9) and a corner cut by a plane (3); in the
  modeler, the sheet-metal flanges (15, three of them must refuse); in the application, a
  model's short edges (18), frames of members (17), geometry compares (17), a mold's core
  and cavity (13) and a face's draft angle (4).
- The other 833 must-build items of the 1,088 are built and measured exactly, among them
  all 108 of the intersections, the 39 Booleans, 78 of the 79 topology counts, 35 springs
  and threads, the 16 standard holes, the IGES and inch STEP round trips and linked
  copies (18 each), the distances from a point and plane sections (14 each), the 17
  projected outlines, 15 assemblies placed by mates, 12 history edits, 17 configuration
  tables, 17 pipes, 17 meshes made solid, the 17 undo, redo, save and reopen items, and 3
  of the 17 plates with many features. Of the 12 must-refuse items asked, 6 are refused.
  The 2 centres of mass that disagree are of three cylinders joined at size 0.01, up to
  3e-7 from the origin, where the centre is; the 28 bounding boxes that disagree, of tori
  and torus halves (24), a disc and a ring swept along a path, and two walls thickened
  toward their axis, are larger than the body.

### SOLIDWORKS 2027 SP0.0 on corpus 0.7.0

The judge's headline, on the core set with every subsystem weighing the same, is 95.0% for
SOLIDWORKS 2027 SP0.0 (3,118 must-build items asked). SOLIDWORKS 2027 SP0.0 over the whole
of corpus 0.7.0, over the 421 items that 0.6.0 added and over the 1,088 that 0.7.0 added
(its runs are in the notes on the adapters):

| | the whole corpus | the 421 items of 0.6.0 | the 1,088 items of 0.7.0 |
|---|---|---|---|
| must-build items asked | 8,295 | 296 | 857 |
| **built exactly** | 7,851 (94.6%) | 274 (92.6%) | 806 (94.0%) |
| the same, every family weighing the same | 93.8% | 93.0% | 93.8% |
| **gaps**: valid request refused, or nothing usable built | 138 (1.7%) | 17 (5.7%) | 11 (1.3%) |
| defects among them | 306 (3.7%) | 5 (1.7%) | 40 (4.7%) |
| must-refuse items refused | 48 of 51 | 4 of 4 | 15 of 15 |
| **defects**, over all scored items asked | 463 of 11,057 (4.19%) | 6 of 339 (1.77%) | 40 of 897 (4.46%) |
| a wrong body | 314 | 4 | 24 |
| the right body with a wrong number reported for it | 8 | 1 | 6 |
| a body the program's own check rejects, or that it cannot measure | 131 | 0 | 1 |
| no answer in 120 s | 10 | 1 | 9 |
| skipped: no command for the step or the question | 230 | 60 | 170 |
| designs right in every pose and scale | 1,612 of 1,734 (93.0%) | 150 of 160 (93.8%) | 494 of 526 (93.9%) |
| area agrees, on exact results | 6,150 of 6,199 | 256 of 259 | 741 of 742 |
| centre of mass agrees | 1,918 of 1,926 | 107 of 108 | 277 of 277 |
| bounding box agrees | 3,315 of 3,325 | 55 of 55 | 186 of 186 |

Where more than one answer is right, the 421 items add 34 `subtol` items (20 built
exactly, 13 refused, 1 defect, below) and 5 `empty` ones, and the 1,088 add 21 `subtol`
(12 built exactly, 9 refused) and 4 `empty`; every empty result is refused. Of the 43
unscored `convention` items, the 14 cylinder walls thickened or offset to their axis or
past it are refused, all 18 variable rounds have the value the convention records, the 9
lofts that close at a point are built, one at the value recorded, and of 0.7.0's two
requests a cylinder of height −20 is refused and a block's edge rounded wider than the
face beside it is built. Every defect and gap below was built again by hand through
SOLIDWORKS' own commands, by scripts that share no code with the adapter (those of the 421
for corpus 0.6.0), and SOLIDWORKS gave the same answers.

- **Defects on the 421 (6).** Three surfaces extended and knitted into solids
  (`surface.extend`): Extend Surface makes the new edge a spline on the surface, and a
  quarter cylinder's wall of radius 10000 extended along its circle ends 0.0155 off (7.5
  parts in 10^7 over); a cone's wall at size 0.01 comes out 1.1 parts in 10^3 over and one
  at size 1000 7 in 10^9 under. Two blind holes 0.00002 apart make one through hole, genus
  1 (`topo.membrane`): the cut takes any wall of 0.001 or less. The plate with 1,000 holes
  cut one step at a time gets no answer in 120 s (`many.features`), and a knitted solid at
  size 1000 (`subtol`) is 3.3 parts in 10^8 under.
- **Gaps on the 421 (17)**: Thicken refuses a cylinder's wall thickened to its axis
  (`surface.thicken_axis`, 3, `degenerate`) and a bent tube's wall thickened to the bend's
  axis (`surface.sweep_bend`, 6, `degenerate`); the sketch flags a circle of radius
  0.00002 as invalid, so three lofts up to one are refused (`surface.loft_tip`, 3), and a
  fourth, between circles of radius 15.01 and 0.01, is refused in the adapter's words (see
  the notes on the adapters); a helical sweep whose turns overlap by 0.01 fails
  (`helix.pitch`); and three extended walls end 0.00073 past the caps they are knitted to
  (`surface.extend`, 3: "Knit Surface: swFeatureErrorUnknown").
- **Defects on the 1,088 (40).** The 16 of the 48 solids of three cylinders joined that
  are at size 1000 (`bool.steinmetz3`) are 9 parts in 10^9 to 3 in 10^8 off, the error at
  size 1000 described below for corpus 0.5.0: built by hand they give the same volumes.
  Nine plates with 600 to 2,400 features made one step at a time get no answer in 120 s,
  nor again without the volume after each step (`many.features`; of the family's 20, 10
  are exact and 10 get no answer): built by hand with no limit, one sketch and one cut a
  slot, the plate with 600 slots had 250 after 944 s, 1.6 s a slot over the first 25 and
  7.1 s over the last 25, where rebuilding the 250 takes 4 s. Four more extended surfaces,
  at size 1000 (2, 8 parts in 10^9 and 3 in 10^8 under), size 1 (2 in 10^6 over, its
  extended face the exact cylinder) and size 0.01 (5 in 10^4 over). Three squares lofted
  to a square 0.05 or 0.01 wide (`sketch.loft_top`) are 2 parts in 10^7 to 2 in 10^4
  short, their sides twisted a quarter turn by the way SOLIDWORKS resolves the adapter's
  picks (see the notes on the adapters). The IGES round trip of a block with a hole
  (`io.iges`, 1 of 18) is 2.9 parts in 10^7 short: SOLIDWORKS reads the block's flat faces
  back as B-spline surfaces and the hole's wall as a surface of revolution of radius 50.
  Plane sections by an oblique plane (`query.section`, 2) are 3.6 and 2.8 parts in 10^5
  off by the adapter's route (Intersection Curve, Section Properties), and 5.1 and 4.0 by
  cutting with the plane; the faces a projected outline splits (`sketch.project`, 3), up
  to 5.9 parts in 10^5 (`IFace2.GetArea`, and Measure gives the same). Two blind holes
  again make one through hole (`topo.membrane`), and a ball of radius 0.068 with a hole
  through its centre, far from the origin, fails Check3 however the ball is drawn
  (`bool.napkin`, 1 of 24).
- **Gaps on the 1,088 (11)**: rectangles carried round a helix whose turns overlap
  (`helix.pitch`, 5: "self-intersecting geometry", "Sweep operation failed to complete";
  with turns apart, the same sweeps build); a bent tube's wall thickened outward to the
  bend's axis (`surface.sweep_bend`, 3, `degenerate`: "Unable to thicken the surface";
  thickened by 499 of the 500, it builds); a square lofted to one 0.01 wide at size 0.01
  (`sketch.loft_top`: "Cannot make two planar end faces to cap the side sheet"); a cone's
  wall at size 0.01 extended past its bottom circle, which ends 0.0006 past the disc it is
  knitted to (`surface.extend`: "Knit Surface: swFeatureErrorUnknown"); and a cone lofted
  between circles of radius 30000.5 and 0.5, refused in the adapter's words
  (`surface.loft_tip`, see the notes on the adapters).
- **No command on the 1,088 (170 scored items)**: in the application, the short edges a
  model has (18), a linked copy of a body (18), a routed pipe (17, SOLIDWORKS Premium),
  the volumes two bodies do not share (17, SOLIDWORKS Utilities), a frame of members (17),
  parts placed by mates (15), a mold's core and cavity (13), a redo of whole steps (6) and
  a face's draft angle (4); in the kernel, a strut lattice and a subdivision cage (18
  each) and the least wall thickness (9, SOLIDWORKS Utilities). On the 421, the same,
  where a point lies (30) and a count of undercut faces (1).
- **The hand check found two faults of the adapter's**, both put right and their items run
  again. The STL files were written in place ("Do not translate STL output data to
  positive space"), where the export's dialog starts with them moved; in place, a
  cylinder's seam point can come out twice with different low bits, and 5 files were not
  closed (1 of corpus 0.6.0, which the first check put down to SOLIDWORKS). All 20 now
  are. And a sphere of radius −5 was drawn as the half disc its numbers give, a ball of
  radius 5; given −5 as the arc's radius, SOLIDWORKS rejects it
  (`swSetValue_InvalidValue`), and the item is now refused so.
- **Three requests with no solid, of corpus 0.5.0, are now refused**, where every earlier
  run built them. A round of radius 0 or −2 was built at radius 10: the round's definition
  (`IFeatureManager.CreateDefinition`) keeps SOLIDWORKS' default radius of 10, without a
  message, when it is given 0 or less, and the adapter now reads the radius back ("the
  radius could not be set"). A cylinder of radius −5 was built at radius 5, the circle
  `CreateCircleByRadius` makes for −5; the radius is now set on the circle as a driving
  dimension too, as the sphere's is, and SOLIDWORKS rejects the diameter of −10
  (`swSetValue_InvalidValue`). Built by hand, with scripts that share no code with the
  adapter, SOLIDWORKS gives the same answers. The 3 must-refuse items still built are the
  blocks hollowed to walls that close the cavity, which SOLIDWORKS makes with a cavity of
  zero height and its own check rejects.
- The other 806 must-build items of the 1,088 are built and measured exactly: every one in
  the blend (98), boolean (39), configuration (17), edit (18), feature (19), history (12),
  offset (48), pattern (24), primitive (54) and sheet-metal (12) subsystems, among them
  all 16 standard holes and the 18 chamfers by angle and distance; and 36 torus halves, 35
  springs and threads, 18 STEP files in inches, 18 STL meshes, 17 meshes made solid and 78
  of the 79 topology counts.

### Fusion 2707.1.23 on corpus 0.7.0

The judge's headline, on the core set with every subsystem weighing the same, is 97.9%
for Fusion 2707.1.23 (3,013 must-build items asked). An item the adapter has no command
for is not asked: of the 3,336 must-build items of the core set, Fusion's adapter has none
for 323, SolidCraft's for 205, MitCad's for 170, FreeCAD's for 241 and SOLIDWORKS' for
218, so the five headlines are not over the same items. The site's side by side counts the
five only on the 3,795 core items all of them were asked.

Its file has a row for every item of corpus 0.7.0, from three runs of the one release. The
10,381 rows of the items corpus 0.6.0 and 0.7.0 share are the earlier runs', on corpus
0.5.0 and then on the 421 items 0.6.0 added, unchanged. The one change to the adapter
since those runs records a body Fusion builds and then cannot measure as `unmeasured`; it
acts only where a measuring call fails, which those runs recorded as a refusal in Fusion's
own words with its error number, and the 232 rows refused so were run again with it and
came back the same but for their seconds. The 32 items 0.7.0 removed are dropped. The
1,088 items 0.7.0 added were run with the adapter as 0.7.0 leaves it, one item at a time
in one Fusion process, started again after each item that got no answer, in 36 minutes;
the 11 of them first judged wrong were run again with a mesh, which moved one verdict,
`surface.sweep_bend.b8077aec79`, from a wrong body to the right body with a wrong number.
Its 7 items with no answer in 120 s, 4 of corpus 0.5.0 (each run twice then) and 3 of the
1,088, were not run again. Fusion 2707.1.23 over the whole of corpus 0.7.0, over the 421
items that 0.6.0 added and over the 1,088 that 0.7.0 added:

| | the whole corpus | the 421 items of 0.6.0 | the 1,088 items of 0.7.0 |
|---|---|---|---|
| must-build items asked | 8,182 | 298 | 787 |
| **built exactly** | 7,585 (92.7%) | 291 (97.7%) | 778 (98.9%) |
| the same, every family weighing the same | 96.2% | 97.7% | 98.8% |
| **gaps**: valid request refused, or nothing usable built | 42 (0.5%) | 2 (0.7%) | 3 (0.4%) |
| defects among them | 555 (6.8%) | 5 (1.7%) | 6 (0.8%) |
| must-refuse items refused | 49 of 51 | 4 of 4 | 14 of 15 |
| **defects**, over all scored items asked | 734 of 10,908 (6.73%) | 10 of 351 (2.85%) | 10 of 825 (1.21%) |
| a wrong body | 684 | 10 | 6 |
| the right body with a wrong number reported for it | 42 | 0 | 1 |
| a body the program's own check rejects, or that it cannot measure | 1 | 0 | 0 |
| no answer in 120 s | 7 | 0 | 3 |
| skipped: no command for the step or the question | 379 | 48 | 242 |
| designs right in every pose and scale | 1,534 of 1,656 (92.6%) | 158 of 162 (97.5%) | 451 of 458 (98.5%) |
| area agrees, on exact results | 6,262 of 6,283 | 287 of 288 | 732 of 737 |
| centre of mass agrees | 1,842 of 1,916 | 117 of 124 | 283 of 295 |
| bounding box agrees | 3,357 of 3,375 | 62 of 62 | 197 of 197 |

Where more than one answer is right, the 421 items add 46 `subtol` items (36 built
exactly, 7 refused, 1 defect, below, and 2 helical sweeps skipped) and 5 `empty` ones (1
returned no body; the other 4 are defects, below), and the 1,088 add 21 `subtol` (7 built
exactly, 9 refused, 3 defects, below, and 2 helical sweeps skipped) and 4 `empty` (all 4
with no body). Of the 22 unscored `convention` items of 0.6.0, the 7 cylinder walls
thickened past their axis are built at the value the convention records, and the 7 offset
to it or past it are refused ("OFFSET_GENERIC_FAILURE - The offset cannot be created at
this distance."). The six lofts that close at a point are all built at 2,616.46 at size 1,
above both the value the convention records (830π, 2,607.52) and the filled apex
(2,614.22). Of the 21 of 0.7.0, the 3 such lofts, thickened by 0.5
where those are by 2, are built at 1,533.24 at size 1, within the band of the filled apex
(1,533.20) and above the value the convention records (488π, 1,533.10), and a block's
edge rounded with a radius wider than the face beside it and a cylinder of height −20 are
built. All 18 variable rounds, 2 of 0.6.0 and 16 of 0.7.0, have SolidCraft's volumes to
ten digits and are exact, 15 of them by the rolling ball's value, which corpus 0.7.0
accepts as well as the quarter circles' (docs/DERIVATIONS.md). Of the 7 centres of mass
on the 421 that disagree, six are of sheets at size 0.01, trimmed and thickened, whose
centre Fusion gives as the origin, as it does for other small bodies (see "What they say
about the programs"), and one is the `subtol` stitch whose top disc is 0.00001 clear of
the wall, which Fusion closes as SolidCraft does (see "An area in corpus 0.6.0"); the 12
on the 1,088 are all of bodies smaller than 0.001 mm³, whose centre Fusion gives as the
origin.

- **Defects on the 421 (10).** A quarter of a cylinder's wall of radius 10, extended by 5
  along the circle past its straight edge and then thickened (`surface.extend`, 3):
  Fusion's extension is an arc of atan(1/2) = 0.4636 rad, 4.64 long, where 5 along the
  circle is 0.5 rad, so that at size 1 the volume is 540(π/2 + atan(1/2)) = 1,098.60 where
  it is 270 + 270π = 1,118.23. Two sheets at size 1000 far from the origin are a little
  off: a cone lofted up to a circle of radius 0.00002 and thickened outward, 8.9 parts in
  10^8 short where the band allows 1.2 (`surface.loft_tip`), and a tube's wall swept round
  a bend 0.00002 wider than the tube and its thickness, 2.7 parts in 10^6 over where the
  band allows 1.3 in 10^8 (`surface.sweep_bend`); with the bend 0.00001 wider (`subtol`,
  at size 1000 turned about the origin), the body's volume is 0.
  All but the stitched sheets below were run again with a mesh, and no mesh has the
  expected volume. A cylinder's wall closed by discs, the top one lifted 0.00002 clear of
  it (at sizes 1000, 1 and 0.01) or 0.0001 (at size 1), encloses nothing (`empty`), and
  Fusion stitches it into one body, the cylinder up to the lifted disc, π r² (h + g)
  (`surface.stitch_gap`, 4); lifted 0.01, it is left open.
- **A tapped hole at the middle of the 6H minor diameter.** A tapped hole for M8 × 1.25
  (`feature.std_hole`) removes the volume of a bore of 6.7795, the middle of the minor
  diameter's limits for the internal class 6H (ISO 965-2), where ISO 2306's tap drill is
  6.8: Fusion's thread table gives that middle as the minor diameter, and its tapped hole
  bores there, the thread not modelled. Corpus 0.7.0 accepts that bore's volume
  (docs/DERIVATIONS.md), so the item is exact; its area, 10,260.26, is the smaller bore's,
  where the corpus gives the tap drill's, 9,800 + 3,672π/25. The 5 tapped holes of 0.7.0,
  M4, M6, M10, M12 and M16, are bored the same way: exact, each with its bore's area where
  the corpus gives the tap drill's.
- **Gaps on the 421 (2)**: a cylinder's wall offset to 0.00002 from its axis and stitched
  to two flat rings comes back with no body, at size 1, and at size 0.01 turned and far
  from the origin (`surface.offset_axis`).
- **No command on the 421 (48 scored items)**: in the kernel, a plane section's area (6:
  "Fusion's Section Analysis gives no area"), a wall's least thickness (2), the faces in
  undercut (1), a strut lattice (2: in Fusion's UI only) and a face moved after a STEP
  round trip (1: Fusion's Move of faces fails in a parametric design and ends the Fusion
  process in direct modelling); in the modeler, the helical sweeps (12: "Fusion's Coil is
  in its UI only: the API's CoilFeatures has no add, and a sketch has no helix") and
  clearance holes (3: the API cuts the input's diameter and gives no way to read the
  clearance table's); in the application, IGES (2) and configuration tables (3), which
  this Fusion user's licence does not allow ("Cannot create configuration top table as the
  user is restricted."), a STEP file in inches (2), frames of members and a cut list (4),
  a mold's core and cavity (2) and a face's draft angle (1), geometry compares (3), undo
  (2) and a model's short edges (2).
- The other 291 must-build items of the 421 are built and measured exactly, among them 201
  of the 208 surface items, the tapped hole, all 13 topology counts, the 4 sheet-metal
  flanges with their flat areas, 5 assemblies placed by mates, 4 direct edits after a STEP
  round trip, 4 history edits, 2 subdivision cages, 2 linked copies, 3 pipes, 3 meshes
  made solid, the full rounds and angle chamfers (4), the save and reopen item, and the
  three plates with many features. All 4 must-refuse items are refused.
- **Defects on the 1,088 (10).** Three parts with many features get no answer in 120 s
  (`many.features`; of the family's 20, 17 are exact and 3 get no answer): a plate with
  10,000 holes and a disc with 4,900, each one hole patterned in two directions, and a
  plate with 2,058 pockets cut one step at a time. Of the 14 exact, the slowest, 2,400
  holes cut one step at a time, took 93 s, and the 1,024 edges of 256 blocks rounded in
  one step took 25 s. Two torus halves 85 metres across, turned about the origin and one
  of them moved far from it, are 3.9 parts in 10^8 over where the band allows 1.4
  (`bool.torus_half`; the other 34 of 0.7.0 are exact). A tube's wall swept round a
  quarter turn and thickened outward until it reaches the bend's axis, at size 1000
  (`surface.sweep_bend`, `degenerate`; at sizes 1 and 0.01 it is exact), or until it is
  0.00001 short of the axis, at each size (3, `subtol`), is given a volume of 0, as the
  one of corpus 0.6.0 above is; at size 1000 the `subtol` tube's mesh has the expected
  volume, so there the body is right and the number wrong. A profile constrained to sides
  40, 70 and 30, a triangle with no area, is extruded to a body of 0.0057 where the
  request has no solid (`sketch.constrained`); the other 14 must-refuse items are refused.
- **Gaps on the 1,088 (3)**: a cone with radius 0 at its base, at sizes 0.01, 1 and 1000
  (`prim.cone`: "InternalValidationError", from the API's cone primitive).
- **No command on the 1,088 (242 scored items)**: in the kernel, a strut lattice (18), a
  plane section's area (14), a wall's least thickness (9), a face moved after a STEP round
  trip (3) and a corner cut by a plane (3); in the modeler, the helical sweeps (48) and
  clearance holes (11); in the application, IGES (18) and configuration tables (17), which
  this Fusion user's licence does not allow, a STEP file in inches (18), a model's short
  edges (18), frames of members (17), geometry compares (17), undo and redo (14), a mold's
  core and cavity (13) and a face's draft angle (4).
- The other 778 must-build items of the 1,088 are built and measured exactly, among them
  106 of the 108 intersections (48 solids of three cylinders, 34 torus halves, 24 napkin
  rings), the 39 Booleans, the 79 topology counts, the 5 tapped holes, 15 assemblies
  placed by mates, 12 direct edits after a STEP round trip, 12 history edits, 12
  sheet-metal flanges, 17 pipes, the full rounds, linked copies and subdivision cages (18
  each), 17 meshes made solid, the 17 projected outlines, the distances from a point (14),
  the 3 save and reopen items, and 14 of the 17 parts with many features.

## Twenty-one SolidCraft releases

Each row is the judge's output on that release's file when the row was written: the
0.66.0 and 0.65.0 rows judged with corpus 0.7.0, the others with corpus 0.6.0. So a row
changes only when the program does, or when a release is run on items that the ones
before it were not. The 0.66.0 and 0.65.0 rows are over corpus 0.7.0: they count the 421
items added in 0.6.0 and the 1,088 added in 0.7.0 (1,166 must-build items asked, 19
must-refuse, 76 with more than one right answer, 205 skipped for want of a command and 43
unscored conventions), and not the 32 items of corpus 0.5.0 that 0.7.0 removed, which the
other rows count and every release from 0.51.2 built exactly. The 0.64.0 row counts the
421 items of 0.6.0, which no earlier release was asked (313 must-build items asked, 4
must-refuse, 51 with more than one right answer, 31 skipped for want of a command and 22
unscored conventions). On the items of corpus 0.5.0 that 0.7.0 keeps, 0.66.0 reads 7,142
must build, 6,739 exact (94.4%; 94.4% by family), 386 gaps (5.4%), 17 defects there, 32
of 32 refused, 29 defects of all asked (0.30%: 1 wrong, 1 invalid body, 24 mismeasured, 3
hangs), none skipped; 0.65.0, judged the same way, reads 6,717 exact (94.0%; 94.2% by
family), 408 gaps (5.7%) and the same defects; 0.64.0 reads 6,569 exact (92.0%; 92.1% by
family), 557 gaps (7.8%), 16 defects there and 28 of all asked (0.29%: 1 wrong, 24
mismeasured, 3 hangs).

| version | must build | exact | | by family | gaps | | defects there | must refuse | defects, all asked | | wrong | invalid-body | mismeasured | hang | crash | skipped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.66.0 | 8,308 | 7,868 | 94.7% | 94.7% | 402 | 4.8% | 38 | 49 of 51 | 52 | 0.47% | 3 | 1 | 32 | 16 | 0 | 205 |
| 0.65.0 | 8,308 | 7,845 | 94.4% | 94.4% | 425 | 5.1% | 38 | 49 of 51 | 52 | 0.47% | 3 | 1 | 32 | 16 | 0 | 205 |
| 0.64.0 | 7,487 | 6,895 | 92.1% | 92.5% | 567 | 7.6% | 25 | 36 of 36 | 37 | 0.36% | 1 | 0 | 32 | 4 | 0 | 31 |
| 0.63.0 | 7,174 | 6,554 | 91.4% | 91.8% | 605 | 8.4% | 15 | 32 of 32 | 26 | 0.26% | 1 | 0 | 22 | 3 | 0 | 0 |
| 0.62.0 | 7,174 | 6,505 | 90.7% | 91.0% | 618 | 8.6% | 51 | 32 of 32 | 64 | 0.65% | 1 | 33 | 27 | 3 | 0 | 0 |
| 0.61.0 | 7,174 | 6,408 | 89.3% | 90.3% | 706 | 9.8% | 60 | 32 of 32 | 76 | 0.77% | 4 | 42 | 27 | 3 | 0 | 0 |
| 0.60.0 | 7,174 | 6,266 | 87.3% | 88.9% | 850 | 11.8% | 58 | 32 of 32 | 76 | 0.77% | 1 | 44 | 27 | 4 | 0 | 0 |
| 0.59.0 | 7,174 | 6,263 | 87.3% | 88.9% | 855 | 11.9% | 56 | 32 of 32 | 74 | 0.75% | 1 | 42 | 27 | 4 | 0 | 0 |
| 0.58.3 | 7,174 | 6,193 | 86.3% | 88.5% | 925 | 12.9% | 56 | 32 of 32 | 74 | 0.75% | 1 | 42 | 27 | 4 | 0 | 0 |
| 0.58.0 | 7,174 | 6,194 | 86.3% | 88.5% | 923 | 12.9% | 57 | 32 of 32 | 75 | 0.76% | 2 | 42 | 27 | 4 | 0 | 0 |
| 0.57.0 | 7,174 | 6,034 | 84.1% | 85.8% | 1,000 | 13.9% | 140 | 32 of 32 | 160 | 1.62% | 5 | 48 | 103 | 4 | 0 | 0 |
| 0.56.0 | 7,174 | 6,033 | 84.1% | 85.8% | 1,001 | 14.0% | 140 | 32 of 32 | 160 | 1.62% | 5 | 48 | 103 | 4 | 0 | 0 |
| 0.55.0 | 7,174 | 6,030 | 84.1% | 85.8% | 1,002 | 14.0% | 142 | 32 of 32 | 164 | 1.66% | 5 | 52 | 103 | 4 | 0 | 0 |
| 0.54.1 | 7,174 | 6,035 | 84.1% | 85.8% | 1,004 | 14.0% | 135 | 32 of 32 | 153 | 1.55% | 35 | 3 | 111 | 4 | 0 | 0 |
| 0.54.0 | 7,174 | 6,035 | 84.1% | 85.8% | 1,004 | 14.0% | 135 | 32 of 32 | 153 | 1.55% | 35 | 3 | 111 | 4 | 0 | 0 |
| 0.53.0 | 7,161 | 5,949 | 83.1% | 85.3% | 1,077 | 15.0% | 135 | 32 of 32 | 151 | 1.54% | 34 | 3 | 111 | 3 | 0 | 17 |
| 0.52.0 | 7,161 | 5,830 | 81.4% | 84.6% | 1,195 | 16.7% | 136 | 32 of 32 | 158 | 1.61% | 43 | 2 | 109 | 4 | 0 | 17 |
| 0.51.2 | 7,129 | 5,789 | 81.2% | 84.5% | 1,204 | 16.9% | 136 | 32 of 32 | 152 | 1.56% | 41 | 2 | 103 | 6 | 0 | 89 |
| 0.51.1 | 7,129 | 5,753 | 80.7% | 83.6% | 1,241 | 17.4% | 135 | 32 of 32 | 150 | 1.54% | 41 | 2 | 103 | 4 | 0 | 89 |
| 0.51.0 | 7,129 | 5,753 | 80.7% | 83.6% | 1,241 | 17.4% | 135 | 32 of 32 | 150 | 1.54% | 41 | 2 | 103 | 4 | 0 | 89 |
| 0.50.0 | 7,130 | 5,455 | 76.5% | 79.1% | 1,505 | 21.1% | 170 | 32 of 32 | 192 | 1.97% | 65 | 1 | 101 | 25 | 0 | 85 |

Skipped items are the ones a version has no command for, so the rows are not over quite
the same items. Must-build items built exactly, by subsystem:

| subsystem | 0.50.0 | 0.51.0 | 0.51.1 | 0.51.2 | 0.52.0 | 0.53.0 | 0.54.0 | 0.54.1 | 0.55.0 | 0.56.0 | 0.57.0 | 0.58.0 | 0.58.3 | 0.59.0 | 0.60.0 | 0.61.0 | 0.62.0 | 0.63.0 | 0.64.0 | 0.65.0 | 0.66.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| assembly | 141/200 | 153/200 | 153/200 | 154/200 | 156/200 | 153/200 | 156/200 | 156/200 | 156/200 | 156/200 | 156/200 | 164/200 | 164/200 | 164/200 | 164/200 | 164/200 | 168/200 | 172/200 | 176/205 | 204/220 | 204/220 |
| blend | 271/316 | 276/316 | 276/316 | 276/316 | 276/316 | 277/316 | 277/316 | 277/316 | 287/316 | 287/316 | 287/316 | 287/316 | 287/316 | 287/316 | 287/316 | 299/316 | 299/316 | 301/316 | 303/318 | 382/394 | 382/394 |
| boolean | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 32/33 | 33/33 | 33/33 | 72/72 | 72/72 |
| chain | 1611/2220 | 1740/2220 | 1740/2220 | 1740/2220 | 1740/2220 | 1768/2220 | 1830/2220 | 1830/2220 | 1830/2220 | 1830/2220 | 1830/2220 | 1855/2220 | 1853/2220 | 1852/2220 | 1855/2220 | 1896/2220 | 1956/2220 | 1975/2220 | 1994/2220 | 2060/2220 | 2077/2220 |
| check |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| compare |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3/3 | 20/20 | 20/20 |
| configuration |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3/3 | 20/20 | 20/20 |
| contact | 417/502 | 431/502 | 431/502 | 439/502 | 440/502 | 443/502 | 433/502 | 433/502 | 431/502 | 431/502 | 433/502 | 438/502 | 438/502 | 438/502 | 438/502 | 438/502 | 438/502 | 445/502 | 446/502 | 454/502 | 454/502 |
| draft | 28/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 39/64 | 50/64 | 50/64 | 50/64 | 63/64 | 63/64 |
| edit | 150/157 | 153/156 | 153/156 | 153/156 | 173/188 | 173/188 | 183/201 | 183/201 | 183/201 | 183/201 | 183/201 | 183/201 | 183/201 | 183/201 | 183/201 | 186/201 | 186/201 | 186/201 | 191/206 | 220/224 | 224/224 |
| exchange | 80/91 | 84/91 | 84/91 | 85/91 | 85/91 | 83/91 | 83/91 | 83/91 | 82/91 | 84/91 | 84/91 | 84/91 | 85/91 | 85/91 | 85/91 | 88/91 | 88/91 | 88/91 | 93/96 | 128/131 | 128/131 |
| feature | 41/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 42/48 | 42/48 | 42/48 | 42/48 | 42/48 | 42/48 | 42/48 | 42/48 | 46/52 | 66/71 | 66/71 |
| frame |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3/3 | 17/17 | 17/17 |
| helix |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 10/10 | 55/56 | 55/56 |
| history |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4/4 | 16/16 | 16/16 |
| interaction | 629/800 | 680/800 | 680/800 | 680/800 | 692/800 | 700/800 | 717/800 | 717/800 | 717/800 | 718/800 | 719/800 | 720/800 | 720/800 | 720/800 | 720/800 | 727/800 | 730/800 | 730/800 | 730/800 | 732/800 | 732/800 |
| intersection | 1049/1369 | 1097/1369 | 1097/1369 | 1113/1369 | 1115/1369 | 1196/1369 | 1196/1369 | 1196/1369 | 1184/1369 | 1184/1369 | 1184/1369 | 1189/1369 | 1189/1369 | 1260/1369 | 1260/1369 | 1293/1369 | 1308/1369 | 1309/1369 | 1327/1369 | 1425/1449 | 1425/1449 |
| lattice |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| link |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| many |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 2/3 | 6/20 | 6/20 |
| mass | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 13/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 |
| mold |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| offset | 144/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 148/192 | 178/192 | 178/192 | 178/192 | 178/192 | 178/192 | 178/192 | 179/192 | 179/192 | 228/240 | 228/240 |
| pattern | 148/188 | 159/188 | 159/188 | 168/188 | 168/188 | 168/188 | 169/188 | 169/188 | 169/188 | 169/188 | 169/188 | 176/188 | 176/188 | 176/188 | 176/188 | 176/188 | 176/188 | 176/188 | 176/188 | 200/212 | 200/212 |
| pipe |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3/3 | 20/20 | 20/20 |
| primitive | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 120/123 | 120/123 |
| query |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 19/25 | 51/57 | 51/57 |
| seam | 368/428 | 372/428 | 372/428 | 372/428 | 376/428 | 376/428 | 376/428 | 376/428 | 376/428 | 376/428 | 376/428 | 380/428 | 380/428 | 380/428 | 380/428 | 380/428 | 382/428 | 387/428 | 388/428 | 400/428 | 400/428 |
| sheet |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4/4 | 16/16 | 16/16 |
| sketch | 264/365 | 263/365 | 263/365 | 264/365 | 264/365 | 267/365 | 270/365 | 270/365 | 270/365 | 270/365 | 270/365 | 270/365 | 270/365 | 270/365 | 270/365 | 313/365 | 315/365 | 324/365 | 341/375 | 417/451 | 418/451 |
| state |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3/3 | 20/20 | 20/20 |
| subdivision |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| surface |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 198/208 | 253/265 | 254/265 |
| topology |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 13/13 | 92/92 | 92/92 |
| validation |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

In the 0.64.0 column the subsystems that only corpus 0.6.0 has are new, and six that
were there before also count new items: assembly 176/205 (171/200 on the items of corpus
0.5.0), blend 303/318 (301/316), edit 191/206 (186/201), exchange 93/96 (88/91), feature
46/52 (42/48) and sketch 341/375 (333/365). The 0.65.0 and 0.66.0 columns are over corpus
0.7.0: every subsystem but chain, contact, draft, interaction, mass and seam counts items
that 0.6.0 or 0.7.0 added, and blend and intersection no longer count the 32 that 0.7.0
removed. On the items of corpus 0.5.0 that 0.7.0 keeps, 0.65.0 reads assembly 184/200,
blend 300/312, boolean 33/33, edit 197/201, exchange 88/91, feature 43/48, intersection
1317/1341, offset 180/192, pattern 176/188, primitive 69/69 and sketch 333/365, and the
other six as in the table; 0.66.0 reads the same but edit 201/201 and sketch 334/365. The
check, lattice, link, mold and subdivision items are all skipped: the adapter has no
command for them.

Paired changes from one release to the next, on the items both were asked. Exact changes
are on must-build items, defects on all items; gained and lost are given apart because a
net change near zero can hide both. The last two pairs are judged with corpus 0.7.0, the
others with corpus 0.6.0:

| from | to | items both were asked | exact gained | exact lost | defects fixed | new defects |
|---|---|---|---|---|---|---|
| 0.50.0 | 0.51.0 | 9,764 | 381 | 83 | 50 | 8 |
| 0.51.0 | 0.51.1 | 9,764 | 0 | 0 | 0 | 0 |
| 0.51.1 | 0.51.2 | 9,764 | 36 | 0 | 0 | 2 |
| 0.51.2 | 0.52.0 | 9,764 | 21 | 0 | 2 | 8 |
| 0.52.0 | 0.53.0 | 9,836 | 139 | 20 | 11 | 4 |
| 0.53.0 | 0.54.0 | 9,836 | 89 | 13 | 4 | 6 |
| 0.54.0 | 0.54.1 | 9,853 | 0 | 0 | 0 | 0 |
| 0.54.1 | 0.55.0 | 9,853 | 28 | 33 | 1 | 12 |
| 0.55.0 | 0.56.0 | 9,853 | 3 | 0 | 4 | 0 |
| 0.56.0 | 0.57.0 | 9,853 | 6 | 5 | 0 | 0 |
| 0.57.0 | 0.58.0 | 9,853 | 160 | 0 | 86 | 1 |
| 0.58.0 | 0.58.3 | 9,853 | 1 | 2 | 1 | 0 |
| 0.58.3 | 0.59.0 | 9,853 | 72 | 2 | 0 | 0 |
| 0.59.0 | 0.60.0 | 9,853 | 3 | 0 | 0 | 2 |
| 0.60.0 | 0.61.0 | 9,853 | 142 | 0 | 3 | 3 |
| 0.61.0 | 0.62.0 | 9,853 | 97 | 0 | 12 | 0 |
| 0.62.0 | 0.63.0 | 9,853 | 51 | 2 | 38 | 0 |
| 0.63.0 | 0.64.0 | 9,853 | 55 | 8 | 0 | 2 |
| 0.64.0 | 0.65.0 | 10,189 | 151 | 2 | 2 | 2 |
| 0.65.0 | 0.66.0 | 11,082 | 23 | 0 | 0 | 0 |

`python -m cadexact.history` lists them by family, with what each item did before and
after. Between 0.54.1 and 0.55.0 the wrong bodies fall from 35 to 5 and the bodies the
program's own check rejects rise from 3 to 52. Between 0.56.0 and 0.57.0 five items
that were built are refused: a draft and a hole together (2), a counterbore as deep as
its through hole (2) and two cubes that overlap along a bar 0.00002 wide (1). Between
0.57.0 and 0.58.0 the moments of inertia come right (75 items), and so do shells of a box
(15) and shells of a sphere (11); one shell of a sphere that was refused is now built as
a body the program cannot measure. Between 0.58.0 and 0.58.3 two `chain.tray` items that
0.58.0 built exactly are refused again, as they were by 0.57.0, and a stretched torus read
back from a STEP file comes right; its volume had been wrong since 0.55.0. Between 0.58.3
and 0.59.0 two cylinders of nearly equal radius crossing (53) and offset cylinders (18)
come right, and two `chain.chamfer_cap` items that were built exactly are refused.
Between 0.59.0 and 0.60.0 the two `chain.tray` items that 0.58.0 built exactly and 0.58.3
refused come right again, and so does one `chain.mirror_tray` item; the same
`chain.mirror_tray` shape turned, refused before, is now built as a body the program
cannot measure (2). Four Villarceau cuts thinner than the tolerance that came back with
no body, which the corpus does not accept, are refused, which it does. Between 0.60.0 and
0.61.0, 142 must-build items that were refused are built exactly and none is lost:
tapered extrusions whose walls meet exactly at the top (36), `chain.chamfer_cap` built
far from the origin (21), two cylinders of radius 5000 crossing at an angle (16), blocks
with every edge rounded, far from the origin (12), and 57 in fifteen other families. The
sphere against a torus that got no answer in 120 s is refused, in 35 s, and two rim
rounds of 9.99999 on a radius of 10 (`subtol`), built before as bodies the program
cannot measure, are built exactly. Three blocks first hollowed and then rounded on every
outer edge, far from the origin, were refused and are now built without their cavity
(`combo.fillet_shell`, 3 wrong bodies). Between 0.61.0 and 0.62.0, 97 must-build items are
built exactly that were not, and none is lost: cylinders chamfered at the top rim and then
hollowed (`chain.chamfer_cap`, 60), Viviani cuts (15), blocks drafted until the top face
closes to a point (11), a ball 0.00002 larger than the spherical void it sits in, whose
interference check left the pair unchecked (4), the three `combo.fillet_shell` blocks that
0.61.0 built without their cavity, and four bodies, turned and far from the origin, that
the program built and could not measure: a disc swept round a bend 0.00002 wider than its
radius (2), a notch at a sphere's pole (1) and a torus cut by a plane 0.00002 from its
axis (1). Of the 12 defects fixed, nine are among those; the other three are thinner than
the tolerance (`subtol`): two Viviani cuts the program could not measure are built
exactly, and a cone's apex 0.00001 inside a block, which it could not measure either, is
refused. No defect is new.
Where more than one answer is right, 60 items that were refused are built exactly
(`chain.chamfer_cap` 40, Viviani cuts 19, the ball in its void 1) and three of those apex
joins that were built exactly are refused. Between 0.62.0 and 0.63.0, 51 must-build items
are built exactly that were not, and 2 are lost. Every body that 0.62.0 built and could
not measure, or that failed its own check, is built exactly (33, two of them thinner than
the tolerance): profiles turned about an axis they nearly touch (9), a cone's apex just
inside a block (7), `chain.tray` (4), `chain.mirror_tray` (4) and 9 in seven other
families. Five numbers come right: three balls larger than their socket by 1, 0.01 and
0.0001, each reported that far clear of it, and an overlapping pair each of `asm.balls`
and `asm.ball_plate` that were reported apart. Cylinders chamfered at the top rim and then
hollowed (`chain.chamfer_cap`, 9), a torus cut by a plane 0.00002 from its axis (5) and a
profile turned about an axis 0.00002 from it (1), refused before, are built exactly. The
38 defects fixed are those 33 bodies and 5 numbers; no defect is new. The two items lost
are refused with the message 0.62.0 gave for six other Villarceau cuts, that the merge in
a boolean "put a face in the wrong sector": a torus of centre-circle radius 20000 halved
0.00002 past its doubly tangent plane, far from the origin, and a rod 0.00002 into a block
at size 60000 (`asm.rod_plate`), whose interference check leaves the pair unchecked.
Where more than one answer is right, 8 items that were refused are built exactly
(profiles turned about an axis 0.000001 or 0.00001 from them, 7, and a ball cut from a
cone it comes 0.000001 out of, 1), and the same torus halved 0.00001 past that plane is
refused, with the same message. Three half discs turned about an axis they cross by
0.00001, which the corpus does not score (`convention`), were refused and are now built.
Between 0.63.0 and 0.64.0, 55 must-build items are built exactly that were not, and 8 are
lost. Of the 55, 54 were refused and one, a sphere of radius 10000 bored by a cylinder
0.00002 narrower, came back empty: a tapered boss drilled down its axis and then rounded
at its foot and its top rim, the hole's rim 0 or 0.00002 from the top round
(`chain.cone_boss`, 20), two cylinders of radius 5 crossing far from the origin, one
0.00001 or 0.00002 wider or narrower than the other (6), Viviani cuts whose hole breaks
out through the sphere by 0.00002 (5), tapered extrusions whose top is 0.0001 or 0.00002
wide (5), a torus of centre-circle radius 20000 halved 0.00002 past its doubly tangent
plane (4, among them the one 0.63.0 lost), profiles turned about an axis 0.0001 or
0.00002 from them, far from the origin (4), a cone and a sphere on its apex that dips
0.00002 through the cone's base (3), a ball 0.00002 out through a cone's side (2), and one
each in six other families, among them the rod 0.00002 into a block at size 60000 that
0.63.0 lost (`asm.rod_plate`). Five Viviani cuts in a sphere of radius 10000 whose hole
stays 0.00002 inside the sphere, built exactly since 0.53.0, are refused: SMLib's check
rejects the cut. So are two cylinders of radius 5000 that overlap by 0.00002, whose
interference check leaves the pair unchecked (`asm.rods`), and a cup far from the origin,
hollowed and then rounded at its outer bottom rim, whose round SMLib's check rejects
(`chain.cup`); both had been built exactly since 0.51.0. The eighth, two of those
cylinders touching along a line, turned and far from the origin, is built and reported
2.03 apart where they touch, the error two other pairs of that size already showed; it
and the same pair overlapping by 0.00001 (`subtol`) are the two new defects, and no
defect is fixed. Where more than one answer is right, 53 items are built exactly that
were refused or had a sliver merged away (`chain.cone_boss` 24, coaxial cuts 6, a sphere
and a cylinder slightly narrower than it, joined or one cut from the other, 6, and 17 in
seven other families), and 9 that were built exactly are refused: six cups whose bottom
rim is rounded to 0.000001 more than the wall they are then hollowed to, where the shell
now reports that the wall does not fit (`chain.cup`), and three coaxial cuts 0.00001
narrower than a cylinder of radius 0.1 (`contact.coaxial`).
Between 0.64.0 and 0.65.0, on the 10,189 items both were asked, 151 must-build items are
built exactly that were not, and 2 are lost. Of the 151, 149 were refused: a block hollowed
and then drafted on its four outer sides until its walls close at the top (`chain.draft_tub`,
48: the 12 `degenerate` items, where they close exactly there, and 36 where the wall left
at the top is 0.00002 thick or the outer faces pass the inner ones by 0.0001 or 0.01;
where they pass by 0.00002 they are still refused), blocks drafted on all four sides until
the top face is 0.00002 wide or, in one, closes to a line (`draft.box`, 13), two linked
rings that touch along a curve, whose interference check left the pair unchecked
(`asm.links`, 12, all `degenerate`), cylinders chamfered at the top rim and then hollowed,
far from the origin (`chain.chamfer_cap`, 12), Viviani cuts in a sphere of radius 10000
whose hole breaks out through it by 0.0001 or 0.00002 (12), a torus of centre-circle
radius 30000 cut by a plane parallel to its axis, 0.0001 or 0.00002 from the axis on one
side or 0.00002 on the other (`seam.torus_meridian`, 12), two cubes of side 20000 that
overlap along an edge by 0.0001 or 0.00002 (`contact.edge`, 8), a hole's wall moved until
it breaks 2 or 0.01 through the block's side, leaving a slot (`edit.move_face`, 8), and 24
in eleven other families, among them five bodies rounded and then hollowed far from the
origin, whose shell 0.64.0 called "not supported yet" (`chain.crown` 2, `chain.cup` 2,
`chain.cone_cap` 1), and the cup far from the origin, hollowed and then rounded at its
outer bottom rim, that 0.64.0 lost (`chain.cup`). The other two are the faces a projected
outline splits from a cylinder's round face, which 0.64.0 gave 0.07% and 0.09% short
(`sketch.project`): the two defects fixed. One item lost is a block drilled with a hole
whose axis is 50000.01 from the face X = 0 and then drafted on the face X = 60000, which
cuts 0.01 into the hole at the top, at size 1000 far from the origin
(`combo.draft_hole`): built exactly by every release since 0.58.0, it is refused with the
message 0.57.0 gave for it, that the draft's offset loops "cross in a way the offset cannot
resolve". The other is a plate with one hole patterned 2,500 times (`many.features`),
which 0.64.0 built exactly in 114.7 s, and the file this one replaced in 114.6 s, and
which gets no answer in 120 s here.
The new defects are that plate and a cone cut by a cylinder 0.00002 narrower than its
base, turned and far from the origin (`isect.cone_cyl`): 0.64.0 refused it, and 0.65.0
builds it and cannot measure it, SMLib's mass properties rejecting the body once it is
moved ("nonpositive mass or volume"); the same cone and cylinder joined, turned, and kept
where they share, far from the origin, are among the 151. Where more than one answer is
right, 64 items that were refused are built exactly (`chain.draft_tub` 35, Viviani cuts
10, `chain.chamfer_cap` 8, `edit.move_face` 8 and one each of `asm.socket`,
`combo.draft_hole` and `draft.box`), and none that was built is refused.
Between 0.65.0 and 0.66.0, on the 11,082 items both were asked, 23 must-build items that
were refused are built exactly, and none is lost: a block hollowed and then drafted on
its four outer sides until the outer faces pass the inner ones by 0.00002 at the top,
the last of the family's must-build items that 0.65.0 refused (`chain.draft_tub`, 9), a
pocket whose four vertical edges are rounded to a radius 0.00002 larger than the eight
edges around its floor, then drilled through (`chain.pocket`, 8: "the fillet is larger
than the faces beside its edges allow" before), a hole's wall moved until its side is
0.00002 inside the block's face, at size 1000 (`edit.move_face`, 4), a rectangle extruded
with its walls leaning in until the top is 0.00002 wide, far from the origin
(`sketch.taper`, 1), and a cone lofted up to a circle of radius 0.00002 and thickened
outward, at size 1000 far from the origin (`surface.loft_tip`, 1). No defect is fixed
and none is new. Where more than one answer is right, 18 items that were refused are
built exactly (`chain.draft_tub` 12, where the outer faces pass the inner ones by
0.00001, `edit.move_face` 4, where the hole breaks 0.00001 through the face, and
`surface.loft_tip` 2), and one that was built exactly is refused: a cylinder far from the
origin whose bottom rim is rounded to 3000.000001 and which is then hollowed to walls
3000 thick (`chain.cup`), where the shell now reports that the offset's profile "is not
proved off the axis".

In every file but the present ones of 0.65.0 and 0.66.0, each item that got no answer in
120 s was run again, two processes at a time, and the second observation replaced the
first. The
first pass ran with more processes on a machine that was also building, and many of its
timeouts were the load: 0.50.0 went from 51 to 26, 0.56.0 from 13 to 4. 0.57.0, 0.58.0,
0.58.3, 0.59.0 and 0.60.0 were run three at a time; their 4 timeouts, the same 4 items in
each, timed out again. 0.61.0 was run three at a time until 6,645 items were done and
then, when the machine ran short of
memory, two at a time; its 3 timeouts, three of those four, timed out again. 0.62.0 was
run three at a time throughout; its 3 timeouts, the same three items, timed out again.
0.63.0 was run three at a time until 6,923 items were done and then, when the machine ran
short of memory, two at a time (one at a time for two minutes); its 3 timeouts, the same
three items, timed out again. 0.64.0 was run four at a time throughout; of its 5
timeouts, the same three items timed out again, and the other two were refused in 46 s
and 10 s, with the message 0.63.0 gave for them. Its 421 items of corpus 0.6.0 were run
later, two at a time; the one with no answer in 120 s, the plate with 1,000 holes cut one
step at a time, was run again and timed out again. The file of 0.65.0 that the present
one replaced was run on the whole of corpus 0.6.0 at once; its 4 timeouts, the same three
`chain.crown` items and the plate with 1,000 holes, timed out again, and each of the 217
items whose verdict differed from 0.64.0's gave the same verdict and the same numbers when
run a second time. The present file of 0.65.0 is one run of the whole of corpus 0.7.0
with the adapter as 0.7.0 leaves it, four items at a time until 11,173 were done and then,
when the machine's free memory fell under 8 GB with other work on it, the other 296 two
at a time, 56 minutes in all. On the 10,189 scored items both files asked it gives every
verdict the replaced file gave but one, the plate with 2,500 holes. Its 16 timeouts, the
three `chain.crown` items, the plates with 1,000 and 2,500 holes and 11 of the 17 plates
with many features that 0.7.0 adds, were not run again. The file of 0.66.0 was run the
same way with the same adapter, four items at a time until 11,184 were done and then,
when free memory fell under 8 GB again, the other 285 two at a time, 54 minutes in all;
its 16 timeouts are the same 16 items, and were not run again either. The hang column
counts the scored items that were left.

## Eleven MitCad releases

Each row is the judge's output on that release's file when the row was written, newest
first: the 0.91.0 and 0.85.0 rows judged with corpus 0.7.0, the others with corpus 0.6.0.
Releases before 0.81.0 have no `check_geometry` query, and there `valid` says only that
every body is a solid (see the notes on the adapters). The 0.91.0 and 0.85.0 rows are over
corpus 0.7.0: they count the 421 items added in 0.6.0 and the 1,088 added in 0.7.0, which
no release before 0.85.0 was asked (1,214 must-build items asked, 19 must-refuse, 68 with
more than one right answer, 165 skipped for want of a command and 43 unscored
conventions), and not the 32 items of corpus 0.5.0 that 0.7.0 removed, which the other
rows count and every release built exactly. On the items of corpus 0.5.0 that 0.7.0
keeps, 0.91.0 reads 7,129 must build, 6,752 exact (94.7%; 96.2% by family), 242 gaps
(3.4%), 135 defects there, 30 of 32 refused, 190 defects of all asked (1.94%: 172 wrong,
6 invalid bodies, 12 mismeasured), 17 skipped; 0.85.0, judged the same way, reads 6,692
exact (93.9%; 96.1% by family), 298 gaps (4.2%), 139 defects there and 194 of all asked
(1.98%: 176 wrong, 6 invalid bodies, 12 mismeasured). On those items, from 0.76.0 to
0.91.0 the must-build items built exactly rise from 6,488 (91.0%) to 6,752 (94.7%), the
gaps fall from 493 to 242 and the defects from 213 to 190. Defects rise once, by 6 at
0.81.0, only because that release adds the check; 33 must-build items built exactly by
one release are not by the next, 5 of them for the same reason, and each is listed below,
with 11 `subtol` items that a later release refuses and 8 for which 0.91.0 returns no
body, which the corpus allows.

| version | must build | exact | | by family | gaps | | defects there | must refuse | defects, all asked | | wrong | invalid-body | mismeasured | hang | crash | skipped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.91.0 | 8,343 | 7,943 | 95.2% | 96.5% | 250 | 3.0% | 150 | 48 of 51 | 209 | 1.88% | 173 | 6 | 22 | 8 | 0 | 182 |
| 0.85.0 | 8,343 | 7,884 | 94.5% | 96.5% | 306 | 3.7% | 153 | 48 of 51 | 212 | 1.91% | 177 | 6 | 22 | 7 | 0 | 182 |
| 0.84.0 | 7,161 | 6,724 | 93.9% | 96.1% | 298 | 4.2% | 139 | 30 of 32 | 195 | 1.98% | 177 | 6 | 12 | 0 | 0 | 17 |
| 0.83.0 | 7,161 | 6,724 | 93.9% | 96.1% | 298 | 4.2% | 139 | 30 of 32 | 195 | 1.98% | 177 | 6 | 12 | 0 | 0 | 17 |
| 0.82.0 | 7,161 | 6,692 | 93.5% | 95.9% | 324 | 4.5% | 145 | 30 of 32 | 207 | 2.10% | 189 | 6 | 12 | 0 | 0 | 17 |
| 0.81.0 | 7,161 | 6,692 | 93.5% | 95.9% | 324 | 4.5% | 145 | 30 of 32 | 207 | 2.10% | 189 | 6 | 12 | 0 | 0 | 17 |
| 0.80.0 | 7,161 | 6,697 | 93.5% | 95.9% | 324 | 4.5% | 140 | 30 of 32 | 201 | 2.04% | 189 | 0 | 12 | 0 | 0 | 17 |
| 0.79.0 | 7,161 | 6,593 | 92.1% | 95.0% | 424 | 5.9% | 144 | 30 of 32 | 209 | 2.12% | 197 | 0 | 12 | 0 | 0 | 17 |
| 0.78.0 | 7,161 | 6,524 | 91.1% | 94.5% | 493 | 6.9% | 144 | 30 of 32 | 209 | 2.12% | 197 | 0 | 12 | 0 | 0 | 17 |
| 0.77.0 | 7,161 | 6,520 | 91.0% | 94.5% | 493 | 6.9% | 148 | 30 of 32 | 213 | 2.17% | 197 | 4 | 12 | 0 | 0 | 17 |
| 0.76.0 | 7,161 | 6,520 | 91.0% | 94.5% | 493 | 6.9% | 148 | 30 of 32 | 213 | 2.17% | 197 | 4 | 12 | 0 | 0 | 17 |

Must-build items built exactly, by subsystem:

| subsystem | 0.76.0 | 0.77.0 | 0.78.0 | 0.79.0 | 0.80.0 | 0.81.0 | 0.82.0 | 0.83.0 | 0.84.0 | 0.85.0 | 0.91.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| assembly | 194/200 | 194/200 | 194/200 | 194/200 | 194/200 | 194/200 | 194/200 | 194/200 | 194/200 | 214/220 | 214/220 |
| blend | 316/316 | 316/316 | 316/316 | 316/316 | 316/316 | 316/316 | 316/316 | 316/316 | 316/316 | 414/414 | 414/414 |
| boolean | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 | 72/72 | 72/72 |
| chain | 2072/2220 | 2072/2220 | 2076/2220 | 2076/2220 | 2124/2220 | 2124/2220 | 2124/2220 | 2124/2220 | 2124/2220 | 2124/2220 | 2196/2220 |
| check |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| compare |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| configuration |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| contact | 499/502 | 499/502 | 499/502 | 499/502 | 501/502 | 501/502 | 501/502 | 501/502 | 501/502 | 501/502 | 501/502 |
| draft | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 | 40/64 |
| edit | 188/188 | 188/188 | 188/188 | 188/188 | 188/188 | 188/188 | 188/188 | 188/188 | 188/188 | 208/208 | 208/208 |
| exchange | 90/91 | 90/91 | 90/91 | 90/91 | 90/91 | 90/91 | 90/91 | 90/91 | 90/91 | 170/171 | 170/171 |
| feature | 45/48 | 45/48 | 45/48 | 45/48 | 45/48 | 45/48 | 45/48 | 45/48 | 45/48 | 68/71 | 68/71 |
| frame |  |  |  |  |  |  |  |  |  |  |  |
| helix |  |  |  |  |  |  |  |  |  | 56/56 | 56/56 |
| history |  |  |  |  |  |  |  |  |  | 16/16 | 16/16 |
| interaction | 715/800 | 715/800 | 715/800 | 715/800 | 760/800 | 760/800 | 760/800 | 792/800 | 792/800 | 792/800 | 792/800 |
| intersection | 1095/1369 | 1095/1369 | 1095/1369 | 1113/1369 | 1123/1369 | 1118/1369 | 1118/1369 | 1124/1369 | 1124/1369 | 1204/1449 | 1189/1449 |
| lattice |  |  |  |  |  |  |  |  |  |  |  |
| link |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| many |  |  |  |  |  |  |  |  |  | 12/20 | 11/20 |
| mass | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 | 88/88 |
| mold |  |  |  |  |  |  |  |  |  |  |  |
| offset | 192/192 | 192/192 | 192/192 | 192/192 | 191/192 | 191/192 | 191/192 | 191/192 | 191/192 | 239/240 | 239/240 |
| pattern | 185/188 | 185/188 | 185/188 | 185/188 | 185/188 | 185/188 | 185/188 | 185/188 | 185/188 | 209/212 | 212/212 |
| pipe |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| primitive | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 69/69 | 123/123 | 123/123 |
| query |  |  |  |  |  |  |  |  |  | 90/97 | 90/97 |
| seam | 341/428 | 341/428 | 341/428 | 392/428 | 392/428 | 392/428 | 392/428 | 384/428 | 384/428 | 384/428 | 384/428 |
| sheet |  |  |  |  |  |  |  |  |  | 16/16 | 16/16 |
| sketch | 358/365 | 358/365 | 358/365 | 358/365 | 358/365 | 358/365 | 358/365 | 360/365 | 360/365 | 446/451 | 446/451 |
| state |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| subdivision |  |  |  |  |  |  |  |  |  | 20/20 | 20/20 |
| surface |  |  |  |  |  |  |  |  |  | 258/265 | 258/265 |
| topology |  |  |  |  |  |  |  |  |  |  |  |
| validation |  |  |  |  |  |  |  |  |  |  |  |

The 0.85.0 and 0.91.0 columns are over corpus 0.7.0: the subsystems that only corpus
0.6.0 has are new, every subsystem but chain, contact, draft, interaction, mass and seam
counts items that 0.6.0 or 0.7.0 added, and blend and intersection no longer count the 32
that 0.7.0 removed. On the items of corpus 0.5.0 that 0.7.0 keeps, 0.85.0 reads assembly
194/200, blend 312/312, boolean 33/33, edit 188/188, exchange 90/91, feature 45/48,
intersection 1096/1341, offset 191/192, pattern 185/188, primitive 69/69 and sketch
360/365, and the other six as in the table; 0.91.0 reads the same but intersection
1081/1341 and pattern 188/188. The frame, lattice, mold and topology items are all
skipped: the adapter has no command for them.

Paired changes from one release to the next, on the items both were asked, counted as in
the SolidCraft table above; the last two pairs are judged with corpus 0.7.0, the others
with corpus 0.6.0:

| from | to | items both were asked | exact gained | exact lost | defects fixed | new defects |
|---|---|---|---|---|---|---|
| 0.76.0 | 0.77.0 | 9,836 | 0 | 0 | 0 | 0 |
| 0.77.0 | 0.78.0 | 9,836 | 4 | 0 | 4 | 0 |
| 0.78.0 | 0.79.0 | 9,836 | 69 | 0 | 0 | 0 |
| 0.79.0 | 0.80.0 | 9,836 | 109 | 5 | 8 | 0 |
| 0.80.0 | 0.81.0 | 9,836 | 0 | 5 | 0 | 6 |
| 0.81.0 | 0.82.0 | 9,836 | 0 | 0 | 0 | 0 |
| 0.82.0 | 0.83.0 | 9,836 | 40 | 8 | 12 | 0 |
| 0.83.0 | 0.84.0 | 9,836 | 0 | 0 | 0 | 0 |
| 0.84.0 | 0.85.0 | 9,804 | 0 | 0 | 1 | 0 |
| 0.85.0 | 0.91.0 | 11,105 | 75 | 16 | 7 | 4 |

- 0.76.0 to 0.77.0: no verdict changes.
- 0.77.0 to 0.78.0: 4 defects fixed and built exactly, all `chain.crown` (3899b6260f,
  7c812f8d7b, d12026c6a6, d621f848e0): 0.77.0 builds them and its own `properties`
  query then fails on them ("GeomAdaptor_Surface::EvalD1: evaluation failed"), which the
  adapter records as a body that is not valid. Nothing lost.
- 0.78.0 to 0.79.0: 69 must-build items built exactly that 0.78.0 refused, saying that the
  tool "does not cut into any participant body" where it does: `seam.torus_meridian`
  (24), `seam.slot_cyl` (18), `isect.viviani` (17), `seam.pole_notch` (9) and
  `isect.villarceau` (1). Nothing lost, no change in defects.
- 0.79.0 to 0.80.0: 109 must-build items built exactly that were not: `chain.draft_tub`
  (48) and `combo.draft_hole` (45), whose draft 0.79.0 refused ("the draft produced an
  invalid shape"), `bool.cap` (12), and one each of `contact.cyl_parallel`,
  `contact.torus_stack`, `isect.sphere_torus` and `isect.torus_cyl`; 8 defects fixed, now
  refused: `sketch.taper` (5), where the taper shrinks the circle to a point at the top
  or to a radius of 0.00001 or less there, and `isect.sphere_torus` (3, `nonmanifold`).
  5 items built exactly are now refused:
  `isect.torus_plane` 5b01e066f7, 8a2f25c550, 9ab4e1de23 and fbc43afcb0 ("the box does
  not cut into any participant body") and `offset.shell_cylinder` 3922bdebfb ("the shell
  produced an invalid shape"), and one `subtol` item built exactly is now refused, which
  the corpus allows: `contact.apex` 725bc34ab4.
- 0.80.0 to 0.81.0: 5 items built exactly are lost and 6 defects are new, all from the
  check that 0.81.0 adds, not from a change in what MitCad builds: the same 6 bodies,
  the same in every measure, which 0.80.0 had no query to check and 0.81.0's check
  rejects (an unorientable face): `isect.cyl_offset` 037edd73c3, 3bdea5322d, 809857e362,
  b3e48ed6ea, fd549d5ac2 and `isect.cone_ball` 61df48993a (`subtol`).
- 0.81.0 to 0.82.0: no verdict changes.
- 0.82.0 to 0.83.0: 40 must-build items built exactly that were not: `combo.hole_shell`
  (32), whose shell 0.82.0 refused ("the offset faces do not close up"),
  `isect.cyl_offset` (6) and `sketch.sweep_bend` (2), whose path returns to its start
  and which 0.82.0 refused ("path: c3 closes on itself"); 12 defects fixed, all
  `isect.cyl_offset`. 8 items built exactly are now refused, all `seam.pole_notch`, with
  a new message that the cut "produced an invalid shape" where the tool meets a curved
  face on its seam: 1a6e4598dd, 2ac649a386, 524fb63111, 7c734fe0b1, ba1fc0a87e,
  c1b2499bb8, c6d024d1e2, cdc3bbbba7.
- 0.83.0 to 0.84.0: nothing that is counted changes; two `subtol` items built exactly
  are now refused, which the corpus allows: `combo.hole_shell` d23d049db9 and
  `isect.viviani` c33dc19821.
- 0.84.0 to 0.85.0: one defect fixed, `pattern.ring_touch.9f2c467749` (`subtol`), where
  0.84.0 leaves 3 of the 6 overlapping holes uncut. Each release gives its own answer
  again when the item is run again.
- 0.85.0 to 0.91.0: 75 must-build items built exactly that were not: trays and mirrored
  trays whose vertical edges are rounded to 0.00002 or 0.0001 more than the wall they are
  then hollowed to (`chain.tray` 48, `chain.mirror_tray` 24), whose shell 0.85.0 refused
  ("the offset faces do not close up"), and three discs whose six holes overlap their
  neighbours by 0.0001 and cut the middle free (`pattern.ring_touch` 0d98dc5aab,
  4c3b859162 and bbe99cfbce), which 0.85.0 gave as one body; 36 trays rounded to 0.00001
  more than the wall, whose tolerance lets them be refused (`subtol`), are built exactly
  too. 7 defects fixed: those three discs; two more whose holes overlap by less than the
  tolerance (2ba14713fe and b6a5898612), where 0.85.0 left 3 of the 6 holes uncut; a
  coaxial cut 0.00001 wider than its cylinder (`contact.coaxial.9f368ee3c6`, `subtol`),
  whose cut-away part 0.85.0 left as a second body; and a cone cut by a cylinder 0.00002
  narrower than its base, turned and far from the origin (`isect.cone_cyl.14b5f6ea6b`),
  now refused. 16 items built exactly are lost. 15 are cuts that leave only a thin ring,
  0.00002 to 0.001 thick, which 0.91.0 returns with no body or, where a later step turns
  the result, refuses ("no bodies selected"): `isect.ball_bore` 0a518f9b5f, 22b4de0029,
  56fafc07d2, 8a5479f24b and a523d8a700, `isect.sphere_torus` 23734c7918, 76fe20d9b0,
  e92c5b82e3 and edc5d37be7, `isect.torus_cyl` 0508bbaa96, 6191d06512, 732ba2ea24 and
  fb032cee47, and `isect.cone_cyl` 6cd8ee7252 and fc5bc6209c; 16 `subtol` cuts of the same
  kind are refused (8) or come back with no body (8), which the corpus allows. The 16th,
  of corpus 0.7.0, is 100 blocks on a plate with their 400 vertical edges rounded in one
  step (`many.features.b9421bcb53`), exact in 83.3 s before and with no answer in 120 s
  now. It and three trays rounded to 0.000001 more than the wall (`chain.tray` 398058c73e,
  beb6ed8fd5 and e4dcca7ed2, `subtol`), which the shell now leaves unhollowed, are the 4
  new defects. On 33 results built exactly with a wall or floor 0.00001 or 0.00002 thick
  (`contact.flush` 12, `contact.coaxial` 11, `feature.hole_limit` 6, `sketch.pocket_floor`
  3, `bool.blind` 1), the area 0.91.0 reports leaves out the faces on both sides of that
  wall, where 0.85.0's agreed with the corpus; its volume moves by less than the judge's
  band, and the verdicts stay.

Each MitCad release before 0.85.0 was run three items at a time; no item of corpus 0.5.0
took more than 16 s. The file of 0.85.0 that the present one replaced was run twice on
corpus 0.5.0, before and after the adapter's picks were corrected (see "A margin wider
than the gap" below), and on the 9,920 items the correction did not touch the two
observations were the same in every field but the time; its 421 items of corpus 0.6.0
were run later, and its helical sweeps, sheet-metal flanges, variable rounds and tapped
hole later still, after the adapter was changed for them. The present file of 0.85.0 is
one run of the whole of corpus 0.7.0 with the adapter as 0.7.0 leaves it, four items at a
time until 5,444 were done, then two at a time when the machine's free memory fell under
8 GB with other work on it; stopped at 8,242 items when free memory was about 4.5 GB, it
was resumed with the items left, two at a time. On the 10,176 scored items both files
asked, no verdict changes. No item of corpus 0.5.0 took more than 19.2 s (a
`chain.cone_boss`), and none of 0.6.0 or 0.7.0 but the plates with many features more
than 31.7 s (a thread); the plate with 1,000 holes cut one step at a time took 87.7 s and
is exact, and the 7 plates that got no answer in 120 s were not run again. The file of
0.91.0 is one run of the whole of corpus 0.7.0 with the same adapter, four items at a
time until 11,183 were done and the other 286 two at a time, when free memory fell under
8 GB, 18 minutes in all. No item of corpus 0.5.0 took more than 19.1 s (again a
`chain.cone_boss`), and none of 0.6.0 or 0.7.0 but the plates more than 33.1 s (the same
thread); the plates take longer than with 0.85.0, the one with 1,000 holes 111.4 s, and
the 8 that got no answer in 120 s were not run again.

## Two FreeCAD releases

Each row is the judge's output on that release's file when the row was written, newest
first: the 26.3 row judged with corpus 0.7.0, the 1.1.4 row with corpus 0.6.0. 26.3, the
release after 1.1.4, is numbered by year and moves from Open CASCADE 7.8.1 to 8.0.2;
`cadexact.history` labels it 26.3.0, the version the program reports. The two files were
not made through the same adapter: 1.1.4's through the adapter as it was before 0.7.0,
which made most steps with Part's shape methods, and 26.3's through the adapter as 0.7.0
leaves it, which makes each step with a FreeCAD command's own feature and makes no mesh
(see the notes on the adapters). The 26.3 row is over corpus 0.7.0: it counts the 421
items added in 0.6.0 and the 1,088 added in 0.7.0, which 1.1.4 was not asked (1,187
must-build items asked, 15 must-refuse, 76 with more than one right answer, 188 skipped
for want of a command and 43 unscored conventions), and not the 32 items of corpus 0.5.0
that 0.7.0 removed, which the 1.1.4 row counts and 1.1.4 built exactly. On the items of
corpus 0.5.0 that 0.7.0 keeps, 26.3 reads 7,045 must build, 5,239 exact (74.4%; 84.4% by
family), 784 gaps (11.1%), 1,022 defects there, 23 of 31 refused, 1,368 defects of all
asked (14.16%: 948 wrong, 404 invalid bodies, 16 mismeasured), 157 skipped; 1.1.4, judged
the same way, reads 5,306 exact (75.3%; 87.3% by family), 655 gaps (9.3%), 1,084 defects
there, 15 of 31 refused and 1,459 defects of all asked (15.10%: 668 wrong, 575 invalid
bodies, 216 mismeasured), 157 skipped.

| version | must build | exact | | by family | gaps | | defects there | must refuse | defects, all asked | | wrong | invalid-body | mismeasured | hang | crash | skipped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 26.3 | 8,232 | 6,352 | 77.2% | 87.0% | 826 | 10.0% | 1,054 | 31 of 46 | 1,416 | 12.94% | 963 | 419 | 18 | 16 | 0 | 345 |
| 1.1.4 | 7,077 | 5,338 | 75.4% | 87.3% | 655 | 9.3% | 1,084 | 15 of 31 | 1,459 | 15.05% | 668 | 575 | 216 | 0 | 0 | 157 |

Must-build items built exactly, by subsystem:

| subsystem | 1.1.4 | 26.3 |
|---|---|---|
| assembly | 194/200 | 214/220 |
| blend | 268/316 | 346/394 |
| boolean | 33/33 | 72/72 |
| chain | 1537/2220 | 1542/2220 |
| check |  |  |
| compare |  |  |
| configuration |  | 20/20 |
| contact | 501/502 | 436/502 |
| draft | 40/64 | 30/64 |
| edit | 96/156 | 104/164 |
| exchange | 79/91 | 158/171 |
| feature | 45/48 | 68/71 |
| frame |  |  |
| helix |  | 45/56 |
| history |  | 16/16 |
| interaction | 613/800 | 597/800 |
| intersection | 854/1369 | 877/1449 |
| lattice |  |  |
| link |  | 20/20 |
| many |  | 4/20 |
| mass | 84/88 | 84/88 |
| mold |  |  |
| offset | 136/140 | 172/188 |
| pattern | 159/188 | 183/212 |
| pipe |  | 20/20 |
| primitive | 69/69 | 123/123 |
| query |  | 85/86 |
| seam | 317/428 | 396/428 |
| sheet |  |  |
| sketch | 313/365 | 403/451 |
| state |  | 20/20 |
| subdivision |  |  |
| surface |  | 227/265 |
| topology |  | 90/92 |
| validation |  |  |

The 26.3 column is over corpus 0.7.0: the subsystems that only corpus 0.6.0 has are new,
every subsystem but chain, contact, draft, interaction, mass and seam counts items that
0.6.0 or 0.7.0 added, and blend and intersection no longer count the 32 that 0.7.0
removed (judged the same way, 1.1.4 reads blend 264/312 and intersection 826/1341). On
the items of corpus 0.5.0 that 0.7.0 keeps, 26.3 reads assembly 194/200, blend 264/312,
boolean 33/33, edit 96/156, exchange 78/91, feature 45/48, intersection 769/1341, offset
130/140, pattern 159/188, primitive 69/69 and sketch 317/365, and the other six as in the
table. The check, compare, frame, lattice, mold, sheet and subdivision items are all
skipped: the adapter has no command for them.

Paired changes on the items both were asked, counted as in the SolidCraft table above and
judged with corpus 0.7.0:

| from | to | items both were asked | exact gained | exact lost | defects fixed | new defects |
|---|---|---|---|---|---|---|
| 1.1.4 | 26.3 | 9,664 | 150 | 217 | 313 | 222 |

The two files were made through different adapters, so these are the program's changes and
the adapter's together. The file of 26.3 that the present one replaced was made through
the same adapter as 1.1.4's, and tells them apart: 9 of the gains, 3 of the losses and 6
of the defects fixed are in it already, and are the program's; the other 141 gains, 214
losses, 307 defects fixed and 222 new defects are on items it counts as 1.1.4's file does,
and come with the adapter's commands. Those differ from the calls they replace as
adapters/README.md sets out: Part's Union, Cut and Intersection treat what is nearer than
a millionth of the two bodies' bounding-box diagonal as touching, refuse a result that is
not valid, and refine the result; and Part's primitives are built at the origin and
placed, the torus with its tube's seam on the inner equator.

- The program's change, as this page gave it for the replaced file: discs extruded with
  their wall leaning in until the top is 0.00002 wide (`sketch.taper`, 4), which 1.1.4
  refused ("Extrusion: end face of tapered extrusion is empty"), tapered bosses on a plate
  at size 1000, rounded at the foot and the top and cut through by a hole
  (`chain.cone_boss`, 4), which 1.1.4's PartDesign Hole leaves 9.5 parts in 10^8 short, and
  a chamfered cap (`chain.chamfer_cap.b53479808c`) whose body 1.1.4's check rejected are
  built exactly; the four bosses and two chamfered caps are the 6 defects fixed. The 3
  lost are one pair of cylinders of radius 5000 and length 300,000 crossing at 4.3°, as
  built, turned, and turned and moved far from the origin (`isect.cyl_angle`), for which
  26.3 gives no body, with `common` then and with Part's Intersection now. The one new
  defect the replaced file had, `chain.chamfer_cap.431515d719` (`subtol`), is built
  exactly here.
- 214 lost with the adapter's commands. 46 drafts on blocks far from the origin
  (`combo.draft_hole` 24, `chain.draft_tub` 12, `draft.box` 10) are built wrong:
  PartDesign's Draft on a body whose base feature is placed puts the neutral plane off by
  the placement (`draft.box.1370174ce0` is 10,045,048,333.33 for 48,333.33). 81 bodies
  that touch or overlap a little (`contact.apex` 27, `bool.lens` 16, `contact.edge` 16,
  `contact.flush` 8, `contact.torus_stack` 6, `contact.ball` 4, `contact.cyl_parallel` 4):
  45 come back as two bodies with the right volume, 28 with no body, and 8 blocks whose
  pocket stops 0.01 short of a side face or runs 0.01 past it, at size 1000, as one body of
  a wrong volume. 38 crossings of a cylinder with a cylinder, a cone or a ball
  (`isect.cyl_angle` 24, `isect.cyl_offset` 6, `isect.cone_cyl` 4, `isect.ball_bore` 4):
  30 wrong and 8 with no body. 33 near-tangent cuts of a torus by a cylinder, a sphere or a
  plane, and Villarceau cuts (`isect.torus_cyl` 13, `isect.sphere_torus` 12,
  `isect.villarceau` 7, `isect.torus_plane` 1): 17 wrong, 10 with no body, 3 refused
  ("Resulting shape is invalid") and 3 failing the check. Six spheres far from the origin
  given a sealed void (`offset.shell_sphere`) are refused, the inward 3D Offset of Part's
  Sphere placed there being "not done" ("BRepOffsetAPI_MakeOffsetShape not done"), as is
  one STEP round trip (`io.step.e54828a394`). The other 9, cuts at a sphere's pole and
  across a torus's meridian at size 1000 (`seam.pole_notch` 4, `seam.torus_meridian` 4) and
  one STEP round trip, are wrong.
- 141 gained with them: cuts across a seam (`seam.pole_notch` 38, `seam.torus_meridian` 31,
  `seam.slot_cyl` 18), Viviani cuts (`isect.viviani` 17), crossings of offset cylinders
  (`isect.cyl_offset` 12), chamfered caps (`chain.chamfer_cap` 12), crossed holes
  (`combo.cross_holes` 7), a cone and a ball (`isect.cone_ball` 4), and one each of
  `combo.draft_hole` and `io.step`. 1.1.4 gives 64 of them a body its check rejects, 63 a
  wrong body and 14 none.
- 307 defects fixed with them: 156 now built exactly (127 of the 141 gains, the other 14
  having had no body, and 29 items with more than one right answer), 143 refused, 7 with
  no body and 1 snapped. Of the refusals, 124 are Part's Cut or Intersection rejecting its
  result ("Resulting shape is invalid": `isect.villarceau` 48, `chain.tray` 37,
  `isect.viviani` 33 and 6 others), 12 are rounds that do not build (`combo.fillet_hole`,
  `degenerate`), 3 inward offsets of spheres with a wall as thick as the radius, and 4
  requests with no solid that Part's Cylinder, Sphere and Torus refuse ("Radius of
  cylinder too small" and the like). 95 of the 307, 90 refused and 5 with no body, are
  must-build items, which the counts above take as gaps.
- 222 new defects with them: 158 of the losses above (155 wrong, 3 failing the check), and
  64 items with more than one right answer, or none, or that must be refused: 24 hollowed
  caps and trays (`chain.chamfer_cap` and `chain.tray`, 12 each, `subtol`) that 1.1.4
  refused and Part's Thickness builds as bodies that fail the check; 21 more drafts on
  blocks far from the origin, now wrong (`combo.draft_hole` 12 and `draft.box` 3,
  `subtol`, which 1.1.4 built exactly, and `draft.box` 6, `degenerate`, which it refused);
  6 Viviani cuts, now wrong; 11 other intersections, now wrong or failing the check; and 2
  requests that must be refused: a cone with radius 0 at both ends, which Part's Cone
  builds (volume 0, failing the check), and a block hollowed to walls 0 thick, which
  Part's Thickness hands back whole (60,000).
- 200 of the 216 items that 1.1.4's file has as mismeasured, on which its mesh shows the
  right body, are wrong in 26.3's, which has no mesh and is judged by the volume reported
  (`isect.cyl_ratio` 164, `combo.cross_holes` 27, `edit.scale` 6, `io.step` 3); the other
  16, assemblies whose interference is reported wrong, are mismeasured in both.

26.3's file is one run of the whole of corpus 0.7.0, four items at a time, in 56 minutes,
with no mesh made. No item of corpus 0.5.0 took more than 8.9 s (a Villarceau cut), and
none of 0.6.0 or 0.7.0 more than 3.8 s (a thread) but the plates with many features and a
short-edge question, skipped for want of a command after 46.3 s; the 16 plates with many
features that got no answer in 120 s, 2 of corpus 0.6.0 and 14 of 0.7.0, were not run
again. The file it replaced was run three items at a time, a second time with a mesh on
517 of the items it first judged wrong, and again in parts as the adapter changed; 1.1.4
took no more than 0.4 s on any of the 1,439 items of its last run but the 22 with a mesh.

## What the runs say about the corpus

- **Disputes.** Judged with corpus 0.7.0, the five files give 47. There is no scored item
  on which SolidCraft 0.66.0 and another program give the same volume and the corpus calls
  it wrong. FreeCAD 26.3 and MitCad 0.91.0, both built on Open CASCADE, agree with each
  other against the corpus on 12 items, 12 of the 13 on which FreeCAD 1.1.4 did. On all
  12 the volume is right and both report the same wrong interference: a ball that
  overlaps its socket by 0.00002 shares the whole ball with it (10), and two linked rings
  that touch along a curve share a whole ring (2). On the thirteenth, a cylinder cut by a
  coaxial one 0.00001 wider, FreeCAD 1.1.4 and MitCad 0.85.0 kept the half that should go
  as a second body; FreeCAD 26.3 builds it exactly, as it does every scored item of its
  family, and so does MitCad 0.91.0. The expected
  values were derived again by hand and stand: the ball and the block share a shell
  0.00002 thick, the rings' centre circles come no closer than 30, the sum of the tube
  radii, and the wider cylinder covers the half it cuts. Fusion 2707.1.23 and SOLIDWORKS
  2027 SP0.0 give the expected answer on all 13.
  FreeCAD 26.3 and SOLIDWORKS, on different kernels, agree with each other against the
  corpus on 26 items, none of them disputed before. Two cubes of side 20 that overlap by
  0.00002 along an edge (`contact.edge`, 16), and a cone whose apex is 0.00002 inside a
  block (`contact.apex`, 8), joined, both keep as two bodies with the right volume; two
  blocks, each with two holes on one axis, one from the top and one from the bottom
  (`topo.membrane`, 2), both give the volume of the block with one hole through it. The
  expected values stand: the cubes share a prism 0.00002 by 0.00002 by 20 and the cone's
  tip lies inside the block, so each pair joins into one solid, and 25 − 2 × 12.49999 and
  16 − 2 × 7.99999 leave 0.00002 between the holes. MitCad and Fusion give the expected
  answer on all 24 joins and SolidCraft on the 16 cubes (it refuses the 8 cones);
  SolidCraft and Fusion give it on both blocks, and MitCad skips them.
  Fusion and SOLIDWORKS, on different kernels, agree with each other against the corpus
  on 7 items: two spheres joined where the small one comes 0.00001 out through the large
  one's skin, which both keep as two bodies (`subtol`), and six parts 20 to 80 metres
  across, Viviani cuts (2), Villarceau cuts (2) and a torus cut along a meridian (2),
  where both are 1 to 2 parts in 10^8 low and within 1 part in 10^9 of each other.
  SolidCraft and MitCad give the expected answer on all 7, and the Viviani and
  Villarceau volumes and the two spheres' are closed forms, so these stand too. The judge
  also pairs programs on two items of corpus 0.6.0 whose volume both give right and whose
  measure the corpus calls wrong, though the two do not give the same measure: a point
  0.00002 inside a block's face or a ball's skin, which SolidCraft calls on the boundary
  and MitCad outside, where FreeCAD and Fusion answer inside, as the corpus does
  (`query.contains`, 2). With SolidCraft 0.64.0 it paired two more, the faces a projected
  outline splits from a cylinder's round face, whose areas SolidCraft 0.64.0 and the file
  of FreeCAD 26.3 that the present one replaced gave differently, and MitCad, Fusion,
  SolidCraft 0.66.0 and FreeCAD 26.3 give as the corpus does (`sketch.project`, 2). These
  stand too.
- **Area and centre of mass.** These closed forms are derived by hand and not otherwise
  cross-checked (DESIGN.md §11). SolidCraft reproduces the area on all but 4 of 6,271
  exact results and the centre of mass on all but 5 of 1,977 (on the items of corpus
  0.5.0 that 0.7.0 keeps, all but 4 of 5,247 and all but 4 of 1,571). On those items,
  judged with corpus 0.7.0 as in the tables above, FreeCAD reproduces the area on all but
  65 of 4,504: 19 discs and plates whose patterned holes overlap, which it gives the area
  they would have if the holes did not, and 46 bodies in which two faces come within
  0.0001 of each other, most of which it gives the area they would have if those faces
  met, where the file it replaced had all 46 right; MitCad 0.91.0 the area on all but 37
  of 5,198, 33 of them bodies with a wall or floor 0.00001 or 0.00002 thick whose faces on
  both sides it leaves out of the area, where 0.85.0 missed 4 of 5,210 (see "Eleven MitCad
  releases"), and the centre of mass on all but 2 of 1,648; Fusion the area on all but 15
  of 5,258 and the centre of mass on all but 55 of 1,497, most of those 55 small bodies
  whose centre Fusion gives as the origin (see below); SOLIDWORKS the area on all but 45
  of 5,198, most of those walls it leaves out (see below), and the centre of mass on all
  but 7 of 1,541. On the 421 items of corpus 0.6.0, SolidCraft and FreeCAD reproduce every
  area of an exact result, and MitCad and Fusion every one but a tapped hole each, which
  corpus 0.7.0 accepts at the bore each cuts while the area it gives is the tap drill's
  (see "A tapped hole at the basic minor diameter" and "A tapped hole at the middle of the
  6H minor diameter"), and four of MitCad's, cylinder walls thickened past their axis
  (`convention`), 0.00075 above 800π; the four reproduce every centre of mass but one of
  SolidCraft's (below) and seven of Fusion's (see "Fusion 2707.1.23 on corpus 0.7.0"). On
  the 1,088 items of corpus 0.7.0, the four reproduce every area of an exact result but
  five each of MitCad's and Fusion's, tapped holes again, and every centre of mass but two
  of FreeCAD's, of three cylinders joined at size 0.01, up to 3e-7 from the origin, where
  the centre is, and twelve of Fusion's, of bodies smaller than 0.001 mm³ whose centre it
  gives as the origin. SOLIDWORKS reproduces every area on the 421 but three of surfaces
  it extends, 5 parts in 10^6 to 9 in 10^4 high, and every centre of mass but that of the
  stitched cylinder below, which it closes across the gap, its centre 0.00001 above the
  0.3 cylinder's and 0.000004 off the axis; on the 1,088, every area but one more extended
  surface's, and every centre of mass. That is evidence, not proof.
- **Earlier runs corrected the corpus five times**, each for a reason that holds whatever
  any program does: the `far` placement no longer scales with the part; "small feature"
  cases are not built where they shrink to one tolerance while classed `regular`; a round
  larger than its face and a block with a negative height are `convention`, not
  `invalid`; area is not compared inside tolerance, where it is discontinuous; in eight
  families the ladder's gap is an absolute length, as DESIGN.md §6 says, not one scaled
  with the part.
- **This run added one.** A taper whose walls meet below the asked height closes to a
  pyramid, which is a solid; whether it answers the request is a judgement. A disc swept
  along a path that bends tighter than its radius passes over a set of points that is a
  solid, with no closed-form volume here. Both were classed `invalid`, which is for
  requests with no solid at all. The 4 items are now `convention` and are not scored.
  No expected value was changed.
- **A margin wider than the gap.** A pick's margin is meant as a lower bound on the
  distance from the point to every other entity of its kind. In every `chain.pocket`
  item the round of the pocket's floor picks its two long edges with a margin of 0.15 or
  0.18 (at size 1) where the hole's rim is 0.03 to 0.13 away. A program that picks the
  nearest edge is not misled. The MitCad adapter at first took every edge within a
  quarter of the margin, so it rounded the rim as well, and 72 items failed; it was
  changed to take the nearest before the runs published here. The SOLIDWORKS adapter did
  the same at first, and SOLIDWORKS refused 72 items for it; it was changed the same way
  and those items run again. The margins are unchanged.
- **A bounding box.** `seam.pole_notch` gives the uncut sphere's box, reaching R on every
  side (`cadexact/fam_isect.py`, `bbox=((-R, -R, -R), (R, R, R))`). When the second plane
  is on the far side of the axis (g < 0), the notch takes the whole pole on its side, and
  the part reaches only sqrt(R^2 - g^2) there. On 30 of the 32 such items with a box the
  difference is inside the check's tolerance; on the two with R = 0.1 and g = -0.01 it is
  0.0005, and all five programs give 0.0994987 where the corpus says 0.1 (FreeCAD
  0.0995113). The box decides no verdict, and the corpus is not changed here.
- **An area in corpus 0.6.0.** `blend.chamfer_angle` gives the block's area less the
  strips the chamfer takes from the top and front faces (60 d and 60 d tan a) plus the
  bevel (60 √(d² + d² tan² a)) (`cadexact/fam_round.py`). The chamfer also cuts a right
  triangle of legs d and d tan a from each end face, x = 0 and x = 60, and the area leaves
  those two out: it is d² tan a too large, 12 for tan a = 3/4 and 38.4 for 12/5.
  SolidCraft gives 9668 and 9569.6, the block's area less the triangles as well, where the
  corpus said 9680 and 9608; these were two of its six area misses as first judged (four
  after the correction). The volumes were right and the area decides no verdict.
  Corrected after that run: the two items now carry 9668 and 9569.6 (`- d * e` in the
  area). MitCad, Fusion and FreeCAD (PartDesign's Chamfer, by distance and angle) give the
  same two areas. One of the five centre-of-mass misses is a `subtol` item,
  `surface.stitch_gap` with its top disc 0.00001 above the wall: SolidCraft stitches
  across the gap, and the volume and centre of mass it reports are a cylinder's 0.30001
  tall (its area and box, one's 0.3 tall), so the centre is 0.000005 above the expected
  one, the 0.3 cylinder's. Fusion does the same, with the same volume
  and centre; MitCad and FreeCAD leave that gap open, with no body. The area is not
  compared on `subtol` items; the centre of mass is.

## What they say about the programs

Families are named as in `corpus/manifest.json`.

**SolidCraft 0.66.0**, on the items of corpus 0.5.0 that 0.7.0 keeps, and then on those
0.6.0 and 0.7.0 added

- **Moments of inertia: 88 of 88**, where 0.57.0 had 13. Every moment and product of
  inertia is inside its band, in the far placements too, and no moment is negative.
- **Two bodies: 269 of 296.** The distance between two bodies that touch along a line (a
  cylinder on a plate, two parallel cylinders) comes back as about 0.002 for a part of
  size 20, measured on the meshes, where it is 0 or the gap (24). The interference check
  leaves 3 pairs unchecked, where 0.64.0 left 16.
- **One body it builds cannot be measured**: a cone cut by a cylinder 0.00002 narrower
  than its base, turned and far from the origin (`isect.cone_cyl`). 0.64.0 and 0.63.0 had
  none, 0.62.0 33.
- **A wrong body (1)**: one coaxial cut.
- **No answer in 120 s (3)**: `chain.crown`.
- **Capability gaps (386)**, the largest groups: `chain.crown` (35); `chain.tray` (32); a
  notch at a sphere's pole (28); holes in a shell (28); a tapered extrusion (24); a draft
  and a hole together (21); a cone's apex just inside a block (21); `chain.cup` (15);
  `chain.cone_cap` (15); `chain.pocket` (13); `chain.mirror_tray` (13).
  `chain.draft_tub`, the largest with 60 in 0.64.0, has 3.
- Every non-manifold contact (205), every empty result (66), every request with no solid
  answer (32), every primitive (69) and all but 12 of 2,376 sub-tolerance items pass.
- **The 421 items of corpus 0.6.0**: 296 of 313 must-build items built exactly; 9 gaps,
  all in the surface families; 8 defects: six points 0.00002 from a surface classed as on
  it (`query.contains`) and the plates with 1,000 and 2,500 holes, with no answer in 120 s
  (`many.features`); 31 items with no command in the adapter; every must-refuse, `subtol`
  and `empty` item passes.
- **The 1,088 items of corpus 0.7.0**: 833 of 853 must-build items built exactly; 7 gaps;
  15 defects: 11 more plates with many features, with no answer in 120 s
  (`many.features`), the two pieces of a face split by a projected outline each given the
  whole face's area (`sketch.project`, 2), and two requests with no solid built (a
  triangle with no area extruded, and a flange shorter than its bend's setback); 174 items
  with no command in the adapter; 13 of the 15 must-refuse items refused, and every
  `subtol` and `empty` item passes. See
  [SolidCraft 0.66.0 on corpus 0.7.0](#solidcraft-0660-on-corpus-070).

**FreeCAD 26.3**, on the items of corpus 0.5.0 that 0.7.0 keeps, and then on those 0.6.0
and 0.7.0 added

- **Wrong bodies (948)**, judged by the volume FreeCAD reports, with no mesh to confirm
  the body: two cylinders of nearly equal radius crossing (184), Viviani cuts (140),
  offset cylinders (138), crossed holes (104), Villarceau cuts (91), bodies stretched by
  unequal factors (60), drafts on blocks far from the origin (67: a draft and a hole
  together, 36; `draft.box`, 19; `chain.draft_tub`, 12), where PartDesign's Draft puts the
  neutral plane off by the base feature's placement, and smaller groups. The file this one
  replaced had 207 of them as the right body with a wrong volume reported, its mesh of the
  body having the expected volume: 164 of the crossing cylinders, 28 crossed holes, 12
  stretched bodies and 3 bodies read back from a STEP file. 73 have the right volume in
  the wrong number of bodies: discs with holes patterned round them a hair apart (20),
  cubes that overlap along an edge and cones whose apex is just inside a block, kept as
  two bodies (32), and 21 more bodies that touch or nearly do (see "Two FreeCAD
  releases").
- **Invalid bodies (404)**: `chain.chamfer_cap` (72), `chain.draft_tub` (72), `chain.tray`
  (69), a draft and a hole together (68), a round and a shell together (24), holes
  patterned round a disc (18), holes in a shell (17), shelled boxes (15), and smaller
  groups. One is a request with no solid, a cone with radius 0 at both ends, which Part's
  Cone builds with volume 0 (`refuse.input`).
- **The right body with a wrong number reported (16)**: a ball that overlaps its socket
  by a hair is reported as sharing the whole ball with it (14), and linked rings that
  touch as sharing a volume (2).
- **No answer in 120 s**: none. The three `chain.cone_boss` items that got none from
  1.1.4 while the adapter cut the hole as a cylinder are built exactly by both releases
  with PartDesign's Hole.
- **Capability gaps (784)**, the largest groups: `chain.tray` (99), `chain.mirror_tray`
  (96), `chain.crown` (84), `chain.cone_cap` (72), `chain.cup` (60), `chain.pocket` (48),
  a tapered extrusion (48), `chain.boss` (40), holes in a shell (36). Five crossings of two
  cylinders come back with no body: one pair of radius 5000 crossing at 4.3°, in three
  placements, as in the file this one replaced, and two pairs of radius 5 crossing at
  53.1° and 36.9° far from the origin, which that file built exactly (see "Two FreeCAD
  releases").
- **Two bodies: 280 of 296**, the 16 others the socket and the rings above.
- Booleans and primitives are clean, and so are all but 3 of 60 features (countersinks as
  wide as their hole, which PartDesign's Hole refuses), all but 38 of 320 patterns (holes
  patterned round a disc whose neighbours nearly touch or overlap: 20 cut into two bodies
  and 18 failing the check), all but 66 of 915 contacts (49 defects, the cubes and cones
  above among them, and 17 gaps) and all but 2 of 13 validation items (the cone above, and
  a block hollowed to walls 0 thick, which Part's Thickness hands back whole).
- Bounding boxes disagree on 342 exact bodies: the box it reports is not tight.
- **The 421 items of corpus 0.6.0**: 280 of 316 must-build items built exactly; 27 gaps
  (a sphere's skin thickened, which Part's 3D Offset with Fill answers with a closed shell
  and no solid, 12; cylinder and cone walls extended with Extend and stitched to their end
  discs, with no body, 6; tubes thickened out to their bend's axis, with no body, 5; walls
  thickened to their axis, whose offset fails, 3; a ball's curvature at its pole); 14
  defects: helical sweeps whose turns overlap, touch or nearly do (5: one with the overlap
  counted twice, four failing the check), a cone lofted nearly to a point and a wall
  thickened nearly to its axis, both failing the check (2, `subtol`), a quarter of a
  cylinder's wall extended with Extend, up to 0.28% short (3), a history edit with no
  solid answer built as the whole box (`history.edit`), a block whose two holes stop
  0.00002 apart given genus 1 (`topo.membrane`), and two plates with many features, with
  no answer in 120 s (`many.features`); 29 items with no command; 2 of the 3 must-refuse
  items refused, every `empty` item and all but 4 `subtol` items answered in a way the
  corpus accepts.
- **The 1,088 items of corpus 0.7.0**: 833 of 871 must-build items built exactly; 15 gaps
  (balls far from the origin hollowed with no face removed, whose inward offset is "not
  done", 6; walls extended with Extend and stitched, with no body, 6; tubes thickened out
  to their bend's axis, 3); 34 defects: 14 plates with many features, with no answer in
  120 s, 10 helical sweeps whose turns overlap, touch or nearly do (2 of them `subtol`), 3
  cones lofted nearly to a point and thickened, failing the check (`subtol`), 6 requests
  with no solid built, and another block whose two holes stop 0.00002 apart given genus
  1; 159 items with no command; 6 of the 12 must-refuse items refused. See
  [FreeCAD 26.3 on corpus 0.7.0](#freecad-263-on-corpus-070).

**MitCad 0.91.0**, on the items of corpus 0.5.0 that 0.7.0 keeps, and then on those 0.6.0
and 0.7.0 added

- **Every defect of 0.85.0 was built again by hand** before its results on corpus 0.5.0
  were published: 36 items, two or three from each of its 17 groups of defects, written
  out as MitCad features from the recipe with none of the adapter's code, gave the
  adapter's volume, body count, check and interference to the last digit. Where a control
  could tell the program from the adapter it was run too, and each points at the program;
  they are given below, and were made with 0.85.0. The defects 0.91.0 adds were not built
  by hand.
- **Wrong bodies (172)**, judged by the volume MitCad reports, with no mesh to confirm
  the body: two cylinders of nearly equal radius crossing (71) and Viviani cuts (65),
  off by between 1 part in 10^8 and 6.5 in 10^4, more than the band allows (turning both
  cylinders about their axes, which changes only where their seams lie, moves one such
  intersection from 2 parts in 10^8 above the band to 1.4 parts in 10^8 below it); offset
  cylinders (18), where the cut drops the bridge, 0.00002 or 0.0001 thick, that holds
  the two halves together and leaves two bodies; a cylinder joined over a cone that lies
  inside it (6), where MitCad warns that the shape "touches the bodies at most along an
  edge or at a point", keeps the cone and makes the cylinder a second body (a box joined
  over a smaller box inside it does the same); every edge of a cube rounded almost to a
  ball (4); a hole through a shell's floor that leaves the shell's volume in two bodies
  (3); trays whose vertical edges are rounded to 0.000001 more than the wall, which the
  shell leaves unhollowed (3, `subtol`, new in 0.91.0); and a round too large for the part
  (2), built where the request has no solid. The shell's hole is exact when the same
  features are built at the origin. 0.85.0's other wrong bodies, a disc cut by a ring of
  holes that overlap (5), a cylinder cut by a coaxial one (1) and a cone cut by a
  cylinder almost its width (1), are exact in 0.91.0 but the cone, which it refuses.
- **Bodies its own check rejects (6)**: offset cylinders (5) and a cone's apex just
  inside a ball (1), each with a face the check calls unorientable. Each passes the check
  where it is built and fails it after the rigid move that ends the recipe.
- **A wrong number for the right body (12)**: the interference of a ball that overlaps
  its socket by a hair is the whole ball (10), and MitCad's own intersection of the two
  gives the whole ball as well; that of linked rings that touch along a curve is a whole
  ring (2), where at size 30 and at the origin it is 0 as it should be. FreeCAD reports
  both the same way. Moments of inertia: 88 of 88. Two bodies: 284 of 296.
- **Capability gaps (242)**, the largest groups: a box that touches the top of a torus or
  misses it by up to 0.01 (64), refused on purpose (MitCad refuses a cut, join or
  intersection that reaches no body; the corpus asks for the torus unchanged); Viviani
  cuts (48); notches at a sphere's pole (41); drafts of a box whose walls meet at the top
  (24); cuts that leave only a thin ring, 0.00002 to 0.001 thick, all 16 new in 0.91.0
  (`isect.ball_bore` 5, `isect.sphere_torus` 4, `isect.torus_cyl` 4 and `isect.cone_cyl`
  3), which it returns with no body or, after a turn, refuses ("no bodies selected");
  `chain.chamfer_cap` (12); `chain.crown` (12). The trays and mirrored trays whose shells
  0.85.0 could not make, where a round's radius is 0.00002 or 0.0001 more than the wall's
  thickness (72), are built exactly. One gap, in every release, depends on where the
  adapter draws a sketch: `sketch.loft_top.469ec2f616` lofts to a square 0.00002 wide that
  the recipe puts 15,000 from its plane's origin, and in a sketch with that origin MitCad
  finds no region, so the adapter refuses it. Built by hand with the sketch's origin on
  the square, MitCad finds the region, and the loft has the expected volume
  (6,000,000,004,000) and area.
- No answer on the items of corpus 0.5.0 took more than 19.1 s, and nothing crashed. Every
  must-build primitive, blend, boolean, edit and mass item is built exactly, and every
  non-manifold contact is answered in a way the corpus accepts.
- **The 421 items of corpus 0.6.0**: 314 of 321 must-build items built exactly, every
  helical sweep among them, and the tapped hole bored at the thread's basic minor
  diameter, 6.6468, where ISO 2306's tap drill is 6.8 (`feature.std_hole`), which corpus
  0.7.0 accepts; 4 gaps (walls thickened to their axis, and a cone lofted up to a circle
  of radius 0.00002 and thickened, at size 1000); 7 defects: five points just inside a
  block's face or a ball's skin answered outside (`query.contains`), a wall's least
  thickness given as 2.9855 where it is 3 (`query.analysis`), and a triangle offset past
  its inradius, built where the request has no solid (`sketch.offset`); 27 items with no
  command; the plate with 1,000 holes cut one step at a time exact in 111.4 s (87.7 s with
  0.85.0).
- **The 1,088 items of corpus 0.7.0**: 877 of 893 must-build items built exactly; 4 gaps
  (a cylinder's wall extended past its top circle, 3, and 1,024 edges rounded in one step,
  more than MitCad takes); 12 defects: 8 plates with many features, with no answer in
  120 s (`many.features`), one of them 100 blocks with 400 edges rounded in one step that
  0.85.0 built exactly in 83.3 s, and 4 tubes given a least thickness 0.2% to 3% short of
  their wall (`query.analysis`); 138 items with no command; all 15 must-refuse items
  refused. See [MitCad 0.91.0 on corpus 0.7.0](#mitcad-0910-on-corpus-070).

**Fusion 2707.1.23**, on the items of corpus 0.5.0 that 0.7.0 keeps, and then on those
0.6.0 and 0.7.0 added

- **Every item first judged wrong was run again with a mesh**: Fusion's own triangulation
  of the body, asked for a surface tolerance of 1e-5 of the part's size. Where the mesh
  has the expected volume and the reported volume is off, the body is right and the
  number wrong; elsewhere the verdict is the reported volume's.
- **The right body with a wrong number (41).** After the rigid move that ends the recipe,
  a box with a ball-shaped void 0.00001 inside its wall measures 64,000, the box without
  its void, in every volume Fusion gives (the body's own, and its physical properties at
  each accuracy it offers), while its area counts the void; before the move it measures
  59,811.2098, as it should. Moved the same way, a ball joined to a box it overlaps by
  0.00001 measures as the box alone, and a cylinder whose rim is rounded 0.00001 short of
  its radius as less than half of itself. A triangle turned about an axis 0.00001 away
  (8) is given a volume of 0 and the area of its base alone. Two cylinders of nearly
  equal radius crossing (23) are off by 0.09% to 0.67%, and 7 more items in five families.
- **Wrong bodies (668)**: Viviani cuts (147), two cylinders of nearly equal radius
  crossing (145), offset cylinders (104) and Villarceau cuts (98), off by a median of 1
  part in 10^5. Made finer and finer, Fusion's mesh of four such bodies settled 2.4 to 3.1
  parts in 10^4 below the expected volume rather than on it, so there the mesh confirms
  neither the body nor the number. A torus cut along a meridian (36). Parts 20 to 80
  metres across (66: `chain.boss` 32, `chain.flange` 8, `chain.cup` 8, `chain.cone_boss`
  4, `bool.torus_half` 4, `sketch.sweep_bend` 4 and 6 more), off by 5 parts in 10^9 to 8
  in 10^7 where the band allows 3 to 13 in 10^9, their area within 1 part in 10^9.
  Profiles turned about an axis they nearly touch (14). Spheres scaled by unequal factors
  (9), off by 1 part in 10^5 to 3 in 10^3, with the area right to 10 digits. Cuts, joins
  and intersections in which two faces pass within 0.00001 of each other, which Fusion
  leaves undone or makes larger than the solid it cuts (26): a ball cut by a smaller ball
  that reaches 0.00001 through its skin (9), a cone intersected with a ball or a cylinder
  that passes 0.00001 from its base rim (8), a sphere notched to 0.00001 from its axis
  (3), a torus intersected with a ball 0.00001 short of its outer radius (3), two stacked
  tori joined where they overlap by 0.00001 (2), and a countersink 0.00001 wider in
  radius than its hole (1). The rest (23): the STEP round trip (5), crossed holes (4), a
  row of holes 0.00001 apart with a hole missing (4), balls bored or intersected by a
  cylinder just narrower than they are (3), a revolve through 0.00001 degrees built as a
  full turn (2), and 5 more in the feature chains.
- **No answer in 120 s (4)**: a cone intersected with a ball whose surface passes
  0.00001 outside its base rim (`isect.cone_ball`, `subtol`), each run twice. Two more of
  them took 76 and 80 s; no other item of corpus 0.5.0 took more than 8 s.
- **Capability gaps (37)**: tapered extrusions whose top is 0.00002 or 0.0001 wide, or
  whose walls meet exactly at the top (15: "Cannot complete extrusion"); every edge of a
  cube rounded at half its width, which leaves a ball (12: "The fillet/chamfer could not
  be created at the requested size"); a revolve through 0.001 or 0.0001 degrees (4:
  "Collinear points"); a countersink as wide as its hole (3); shells in `chain.cone_cap`
  (2) and one `chain.cone_boss`.
- **A request with no solid (31 of 32 refused)**: a box of height 0 comes back as a body
  that is not closed, the one body Fusion's own check rejects.
- **Centre of mass.** Fusion gives the centre of many small bodies, of about 0.002 mm^3
  or less, as the origin, at every accuracy it offers: a cube 0.1 wide has its centre at
  (0, 0, 0), a cube 0.3 wide where it is. Of the 55 exact results whose centre disagrees,
  32 are such bodies and 7 are splits whose pieces include a slice 0.00002 thick; in 16
  the centre is off by 4 parts in 10^7 to 3 in 10^4 of the part's size. The 12 that
  disagree on the items 0.7.0 added are all such bodies, each smaller than 0.001 mm³.
- **Bounding boxes (18)**: tapered extrusions, whose box reaches past the top face (10);
  profiles turned about an axis they nearly touch, boxed about the axis alone (3);
  notched spheres (2); 3 `subtol` cuts given the box of the uncut body. **Area (15)**:
  crossing cylinders and holes (10), off by 3 to 40 parts in 10^6; two Viviani cuts and
  two shells; and two tori stacked 0.00002 into each other, whose intersection is given
  half its area.
- **The API's torus.** A torus made with the API's primitive is made about the world
  origin whatever centre it is given; the adapter makes it there and moves it into place
  (see the notes). Made instead as Fusion's Revolve of a circle, the 831 scored items with
  a torus come out the same (built exactly, a gap or a defect) except 3 `subtol`
  Villarceau cuts, exact as revolves and wrong with the API's torus (two of them uncut).
- Every must-build assembly (200), boolean, contact (502), draft, mass, offset, pattern
  and primitive item is built exactly; two bodies: 296 of 296, moments of inertia 88 of
  88. Nothing crashed. Every non-manifold contact but 14 Viviani cuts is kept as one body,
  which the corpus accepts, and every empty result is answered in a way it accepts.
- **The 421 items of corpus 0.6.0**: 291 of 298 must-build items built exactly, the tapped
  M8 hole among them, bored 6.7795, the middle of the 6H minor diameter, where ISO 2306's
  tap drill is 6.8 (`feature.std_hole`), which corpus 0.7.0 accepts; 2 gaps, walls offset
  to 0.00002 from their axis that come back with no body; 10 defects: a quarter of a
  cylinder's wall extended 4.64 along its circle where 5 is asked (`surface.extend`, 3),
  two sheets at size 1000 off by 8.9 parts in 10^8 and 2.7 in 10^6 and a third with a
  volume of 0, and four stitched sheets whose gap leaves nothing enclosed, built as bodies
  (`surface.stitch_gap`); 48 items with no command, IGES and configurations among them for
  want of a licence; all 4 must-refuse items refused. The plate with 2,500 patterned holes
  took 47 s and the one with 1,000 holes 17 s, both exact; no other item of 0.6.0 took
  more than 5 s.
- **The 1,088 items of corpus 0.7.0**: 778 of 787 must-build items built exactly, the 5
  tapped holes among them, bored as the M8 is; 3 gaps, a cone with radius 0 at its base,
  which the API's cone primitive does not make; 10 defects: 3 parts with many features,
  with no answer in 120 s (`many.features`), two torus halves 85 metres across, 3.9 parts
  in 10^8 over (`bool.torus_half`), four tubes thickened out to their bend's axis or to
  0.00001 short of it, given a volume of 0 (`surface.sweep_bend`; one `degenerate`, three
  `subtol`, one of these with a mesh of the expected volume), and a triangle with no area
  extruded where the request has no solid (`sketch.constrained`); 242 items with no
  command, IGES and configurations among them for want of a licence; 14 of the 15
  must-refuse items refused. Of the items built, the slowest, a plate with 2,400 holes cut
  one step at a time, took 93 s. See
  [Fusion 2707.1.23 on corpus 0.7.0](#fusion-2707123-on-corpus-070).

**SOLIDWORKS 2027 SP0.0**

- **Every kind of defect, gap and area disagreement was built again by hand** before
  these results were published: 45 items from every group below, built one feature at a
  time through SOLIDWORKS' own commands by scripts that share no code with the adapter.
  43 gave the adapter's body count, check, message and volume, the volume to 15 digits
  (one invalid body to 10); five of them only with the spheres or cones drawn as the
  adapter draws them. The other two are a round of radius 0 and the clearance of two
  balls that overlap. Controls are given below; two show the adapter's choice of command
  deciding the answer: the round's definition, and how a sphere or a cone is drawn.
- **Parts 20 to 80 metres across (217 wrong).** Every volume off by a few parts in 10^8
  is at size 1000: 6 parts in 10^9 to 9 in 10^7 (median 4 in 10^8), where the band allows
  3 parts in 10^9 to 4 in 10^8 (median 7 in 10^9). They are spread over every pose, the
  origin unturned included (45), and the area is off as well: by a median of 6 parts in
  10^8 on the 82 that have one, and by no less than 7 in 10^9. Two cylinders of nearly
  equal radius crossing (40), offset cylinders (43), Viviani cuts (49), Villarceau cuts
  (19), a torus cut along a meridian (28), cylinders crossing at an angle (12), two or
  three cylinders crossing at right angles, joined or intersected (8), the STEP round
  trip (6), coaxial cuts (4, `subtol`), stretched spheres (4), lofts that make a cone or
  an oblique cylinder (3) and one cone cut by a cylinder. Six of them built by hand give
  the same volumes to 15 digits; at SOLIDWORKS' two lower accuracy levels the same six are
  5 parts in 10^7 to 5 in 10^5 off. Of the 2,055 must-build items at size 1000, 1,804 are
  exact.
- **Two bodies where the request makes one (45).** Two cubes joined where they overlap by
  0.00002 along an edge (28), a cone joined to a block its apex reaches 0.00002 into (12)
  and a cylinder cut by another whose axis passes 0.000001 from its own, leaving a wall
  0.000001 thick (4, `subtol`), are kept as two bodies with the right total volume; two
  spheres joined where the small one comes 0.00001 out through the large one's skin (1,
  `subtol`) are kept as both whole balls, 1.2 times the volume. Built by hand they come
  out the same. Joined with Combine instead of a merging feature, the two cubes are
  refused ("Unable to create single body that is the sum of the input bodies"), the cone
  and the block make one body, and the two spheres the large ball alone.
- **Wrong bodies (27 more).** Hole Wizard holes whose countersink is as wide as the hole
  or up to 0.00004 wider, or whose counterbore stops 0.00001 or 0.00002 short of the far
  face (9). SOLIDWORKS stores the sizes asked, but the profile the wizard draws would need
  a segment that short and does not solve, and the cut is not the one asked: at size 1
  the countersink is cut with the wizard's template profile (a hole of radius 12.7 with a
  120° countersink of radius 15.875), 18.9% of the volume short (4); at size 1000 it cuts
  nothing (3); and the counterbore leaves the hole's core standing as a post, 3.6% over
  (2). Two thin cylinders crossing at right angles and joined (4, size 0.01) keep half of
  each, half the volume; joined with Combine instead they are within 5 parts in 10^8. Two
  spheres that overlap by 0.00001 (`subtol`) keep the small ball alone when joined (82%
  short) and the whole large ball when intersected, 3.6 x 10^8 times the lens they share.
  A block rounded twice and shelled to walls 0.00001 thinner than its top round (2,
  `subtol`, size 1000) comes out 1.8 million times too large, with a negative area. Two
  cylinders 0.0001 into each other, intersected (1), are a third short, with the right
  area; a torus intersected with a cylinder that reaches 0.00002 into it (1) is 7.3 times
  the volume; the STEP round trip at size 1 (3) is off by 3 parts in 10^6 to 3 in 10^5. A
  loft between two equal circles, one moved sideways (1), is 3 parts in 10^6 short, where
  the same oblique cylinder extruded along a slanted line is 2 parts in 10^8 short; a
  square lofted to a square 0.01 wide (1) is 3.3 parts in 10^4 short, its sides twisted,
  each corner joined to the next one round. Built by hand that loft twists the same with
  the corners picked by name, and with the small square picked on screen it is refused
  as self-intersecting. Three requests with no solid are built: a cylinder of radius -5
  as one of radius 5, and a round of radius 0 or -2 as one of radius 10. The round's
  definition (`IFeatureManager.CreateDefinition`, the adapter's command) starts at
  SOLIDWORKS' default radius of 10 and keeps it, without a message, when it is given 0 or
  -2; built by hand with the older `FeatureFillet3`, a radius of 0 makes SOLIDWORKS throw
  an exception, and no round is made. Corpus 0.7.0's run refuses all three (see
  [SOLIDWORKS 2027 SP0.0 on corpus 0.7.0](#solidworks-2027-sp00-on-corpus-070)).
- **Bodies its own check rejects (131)**: in `regular` items, a ball and a cylinder just
  narrower than it, cut, joined or intersected (3), a sphere with a hole through its
  centre (2), a tapered extrusion whose top is 0.00002 wide (2), one notched sphere and
  one torus cut along a meridian; three blocks hollowed to walls that close the cavity, a
  request with no solid, built with a cavity of zero height; and 119 `subtol` items, most
  of them profiles turned about an axis 0.00001 away (18), pocket chains (17), tapered
  extrusions (10) and rows of holes with walls 0.00001 thick between them (9).
- **A wrong number for the right body (1)**: the interference of two balls that overlap
  by 0.00001 is the whole large ball (`subtol`), where FreeCAD and MitCad give the lens;
  Combine's intersection of the two keeps a whole ball too. The adapter's clearance for an
  overlapping pair is 0, as the corpus asks; SOLIDWORKS' Measure tool and
  `ClosestDistance` give 0.00001 for this pair, the depth of the overlap. Moments of
  inertia: 88 of 88. Two bodies: 288 of 296; of the other 8, 7 are `subtol` pairs whose
  intersection SOLIDWORKS cannot make, recorded as refused.
- **Capability gaps (110)**: a box that touches the top of a torus or misses it by up to
  0.01 (48: "The intended cut does not intersect the model"), and one more in the STEP
  round trip; Villarceau cuts that leave a face of zero thickness (24: "it would result in
  zero-thickness geometry"); intersections that SOLIDWORKS' Combine cannot make, a cone's
  apex 0.00002 into a block (12) and offset cylinders (5: "Unable to create single body
  common to the input bodies"); shells in `chain.chamfer_cap` (12); a ring of holes that
  overlap by 0.0001 (3: "Operation failed due to geometric condition"); a loft to a
  square 0.00002 wide (3: "would result in invalid geometry (such as a zero-length
  line)"); and a countersink at size 0.01 (2: "The resulting model is empty").
- **Thin walls left out (area, 45).** On 45 results judged exact by volume, the area
  shows that a wall the request keeps is gone: a pocket that stops 0.0001 short of a side
  face is cut through it (24), a coaxial cut 0.00002 inside a cylinder's wall takes the
  wall (12), and floors 0.00002 thick and a blind hole 0.00001 short of the bottom are
  cut through (5). Where a cylinder cut from a ball, a cone or a torus leaves only a
  sliver 0.00002 thick, the sliver has a quarter of its area (2) or a volume and an area
  of 0 (2), as SOLIDWORKS gives them for the body and in Mass Properties. The volume moves
  by less than its band, so the verdict stands; the area is 1.5% to 100% low. Built by
  hand, the wall and the floor go however they are drawn (a pocket sketched on a plane or
  on the face, or cut up from below; a floor's depth typed or measured from the bottom);
  a wall 0.01 thick and a floor 0.001 thick stay, a wall 0.001 thick goes.
- **Centre of mass (7)**: two crossing-cylinder families (5) and a taper (2), all at size
  0.01, off by 1 to 11 parts in 10^6 of the part's size. **Bounding boxes (10)**: a cone
  intersected with a ball far from the origin, whose box reaches down to the bottom of the
  ball, a quarter of the part's height below it (3); the two notched spheres where the
  corpus is wrong (above); and five at size 0.01, off by 1e-5 or less.
- **How a sphere or a cone is drawn.** On contacts of 0.00001, SOLIDWORKS' answer can
  depend on how the shape was drawn, with the geometry the same. The adapter draws a
  sphere or a cone as a closed profile with a centerline for its axis. Built by hand as a
  closed profile turned about its own edge, the items checked come out otherwise: the
  intersected spheres keep the small ball, the two spheres joined make one body with the
  small one's cap lost, the cone joined to the block makes one body, and the cone
  intersected with it a tip of half the expected volume where the adapter's is refused;
  drawn as an arc against a centerline, the notched sphere that fails the check here
  passes it. The verdicts above are for the adapter's construction.
- **Two crashes.** SOLIDWORKS quit twice during the full run, both times while making the
  item's new part, before any of its steps: after 4,909 items (`chain.cup.ea1615018d`) and
  later at `asm.balls.3e875436ac`. The adapter started it again and went on; both items
  were run again and are built exactly, so no crash is counted. No item took more than
  4.3 s, and none timed out.
- Every must-build item in the assembly (200), blend (316), boolean (33), draft (64),
  interaction (800), mass (88), offset (192) and primitive (69) subsystems is built
  exactly, and so is every must-build pattern item but the ring of holes and every
  feature chain but `chain.chamfer_cap`. Every non-manifold contact is split into bodies
  (94) or refused (111), and every empty result is refused (66): answers the corpus
  accepts.

## Notes on the adapters

- `adapters/solidcraft.py` drives the command-line tool, one process per item, and also
  records stage volumes and an OBJ mesh at a chord of 1e-4 of the body's size. A round
  trip is `run --out part.step`, then `eval part.step`. Inertia is read from
  `assembly.mass_properties` and converted to density 1 and to the corpus's sign for the
  products; interference and clearance from `inspect.interference` and
  `inspect.clearance`. A pair the program leaves unchecked is reported as refused, with
  its reason. A command a version does not have is recorded as unsupported, and the item
  is skipped for that version. A body the tool builds and then reports it cannot measure
  ("1 body(s) could not be measured") is recorded as built and not valid; any other error
  is a refusal, whatever its words. The adapter once took every error that said "could
  not be measured" for that report, so a shell refused with "its length across the side
  could not be measured to the kernel's stop" was recorded as a body it cannot measure:
  15 items (`chain.cup`, `chain.cone_cap`, `chain.crown`) in each release from 0.54.0. The
  files now record them as refused, with the messages they had; one item of each family,
  run again on each release's tool, exits with that error and nothing else. Two 0.55.0
  items recorded as refused, whose message is the report itself, are now built and not
  valid, which is what the adapter records when they are run again.

  The steps and questions corpus 0.6.0 added are SolidCraft's own commands: sheets are
  `surface.extrude`, `surface.revolve`, `surface.loft`, `surface.sweep` or
  `surface.patch` of a sketch, then `surface.trim`, `surface.extend`, `surface.offset`,
  `surface.stitch` (tolerance 1e-5) and `surface.thicken`; which way a thicken or an
  offset goes is read from the sheet's normal at the recipe's point
  (`inspect.classify_points`), and a point the program does not class as on the sheet is
  a refusal. Parts placed by mates are components with `assembly.constraint.create`
  between them, each pick on a part an earlier rule moved carried by that part's
  placement (`occurrence.properties`); a configuration table is user parameters with
  `config.configure`, `config.row` and `config.activate`; a history edit is
  `timeline.edit`; undo and redo are `edit.undo` and `edit.redo`; a save and reopen is
  `run --save` and `eval` of the design. A standard hole is `solid.hole` with its own
  clearance (ISO 273) and tap-drill (ISO 2306) tables, a pipe `solid.pipe` along sketch
  lines filleted at the bend radius, a frame `frame.member`, a projected outline
  `solid.split_face`, a mesh `file.insert_mesh` and `mesh.convert`, a sheet-metal part
  `sheet.manage_rules` and `sheet.flange`, a helical sweep `solid.coil`, a variable round
  and an angle chamfer `solid.fillet` and `solid.chamfer`. After a STEP round trip the
  file is read into a new design (`file.insert_step`) and the steps that follow act on
  it; a hole's new radius is a face offset of its wall by the radius `inspect.measure`
  reads less the new one. The questions are `inspect.classify_points`, `inspect.measure`
  (an edge's length, a face's area), `inspect.compare` (the regions it finds, each
  measured by an exact cut, summed by side), `inspect.thickness`, `inspect.minimum_radius`,
  `sheet.flat_pattern` (the outline's area by the shoelace formula on the program's own
  points), an STL at the chord asked (`run --out`), and for the topology counts the
  kernel's counts of each body with each face's loops (`inspect.face_kernel_info`), from
  which Euler–Poincaré gives the genus (adapters/README.md). A step or question with no
  command is unsupported, and the item is skipped.
- `adapters/freecad.py` runs `freecadcmd`, one process per item, each with a preferences
  file of its own that starts empty (`-u`), so that every preference is FreeCAD's default
  and the user's own are neither read nor written. Each step is a FreeCAD command's own
  feature at the settings its dialog starts with, a setting the recipe fixes set once
  (adapters/README.md): the Part workbench's Box, Cylinder, Cone, Sphere and Torus; its
  Union, Cut and Intersection, Refine on as FreeCAD starts; Fillet and Chamfer; Thickness
  for a shell with faces removed, and 3D Offset with Cut for a sealed one; 3D Offset for a
  thickening (with Fill) and for a sheet offset; 2D Offset for an offset outline;
  Mirroring; Scale; Defeaturing, as its command runs it, for a deleted face; Slice apart
  for a split, by Part's Plane laid in the recipe's plane; Projection on surface, Explode
  compound and Slice to compound for a projected outline; and Extrude, Revolve, Loft,
  Sweep and Make face from wires for sketched solids and sheets. Where Part has no command
  it uses another built-in workbench's own feature: PartDesign's Draft; PartDesign's
  LinearPattern and PolarPattern for `pattern_*`, the patterned feature made again as a
  PartDesign subtractive or additive cylinder or box in a Body whose base feature is the
  body before it; PartDesign's Hole for every hole, in a Body whose base feature is the
  body, placed by a sketch at the recipe's point: a standard hole from its table (ISO 273
  clearance, ISO 2306 tap drill with the thread not modelled), any other at the recipe's
  diameter, through all or to its depth with a flat bottom or a 90° point below the
  depth, and with a counterbore or a 90° countersink; PartDesign's Chamfer, by distance
  and angle, for an angle chamfer, its FlipDirection set before it is built where FreeCAD
  would lay the distance on the edge's other face; the Surface workbench's Extend, at its
  default sampling and tolerance, for a sheet extended past an edge; the Assembly
  workbench's joints, solved by the assembly, for parts placed by mates; BIM's Pipe along
  a Draft Wire; the Mesh workbench's import with Part's shape from mesh and Convert to
  solid for a mesh made solid; and an `App::Link` for a linked copy. A recipe that edits
  its history, sets up configurations, undoes or redoes, or saves and reopens is built as
  PartDesign features in one document, each step a transaction of its own: a Body's
  additive and subtractive boxes and cylinders, Fillet, Hole, Thickness and patterns. An
  edit sets the feature's property and recomputes; a configuration table is
  Spreadsheet's, made from the console as its dialog makes it; undo and redo are the
  document's own; a save and reopen writes an FCStd file, closes the document and opens
  the file. A shape FreeCAD makes without an error is kept as it is made, also when it
  fails FreeCAD's own check (`Shape.isValid`) or is not a solid: it is built, and its row
  says it is not valid, or holds no solid (adapters/README.md). So a cone whose radii are
  0, a sketched feature, a thickening or a helix that is not one valid solid, and a
  thickening FreeCAD answers with a closed shell, are not refused, and a size FreeCAD
  takes (a shell's wall of 0) is not refused by the adapter. Where no command does a step
  whole the adapter composes it, and those rows test the commands named here, not a
  feature of their own:
  - `shell` with no face removed: Part's Cut of the body by its inward 3D Offset (Part's
    Thickness with no face removed refuses);
  - `scale` about a point: the body moved so that the point is at the origin, Part's
    Scale, which has no centre, and the body moved back;
  - `sweep` of a ring section: Part's Cut of the outer circle's Sweep by the inner one's;
  - `thicken` to both sides: Part's 3D Offset of the sheet by half the thickness, then
    the Fill offset of that by the whole thickness;
  - `stitch`: `sewShape` of the sheets (no command sews sheets) and Part's Convert to
    solid of the closed shell; `sheet_trim`: `generalFuse` of the sheet with each tool's
    surface made larger than the sheet, and the piece at the point kept;
  - inertia from `MatrixOfInertia`, interference from the volume of `common`, clearance
    from `distToShape`;
  - a plane section's area: the wires `Shape.slice` gives at the plane made a face
    (`FaceMakerBullseye`), and its area.

  results/freecad-26.3.jsonl is recorded with the adapter described here, on every item
  of corpus 0.7.0 (11,469) in one run, with no meshes. The file it replaced was recorded
  with the adapter as it was before 0.7.0, which made most of these steps with Part's
  shape methods (`makeBox` and its kin, `Shape.fuse`, `cut` and `common`, `makeFillet`,
  `makeChamfer`, `makeThickness`, `makeOffsetShape`, `makeOffset2D`, `Shape.mirror`,
  `transformGeometry`, `extrude`, `revolve`, `makeLoft`, `makePipeShell`) and a split
  with two intersections with half-spaces; the adapter's history in git gives each
  change. The figures and notes this page gives for FreeCAD 26.3 are the present file's,
  judged with corpus 0.7.0, but where they name the file it replaced, which git keeps.

  It has no command to move one face or to cut a corner by a plane, so `offset_face`,
  `move_face` and `vertex_chamfer` are skipped (157 items of corpus 0.5.0, 2 of 0.6.0 and
  9 of 0.7.0).

  The other questions corpus 0.6.0 added are Part's own: `Shape.isInside` for where a
  point is (with and without the faces counted), `distToShape`, `Edge.Length`,
  `Face.Area`, `Face.curvatureAt`, and each solid's shells, faces, wires, edges and
  vertices for the topology counts, from which Euler–Poincaré gives the genus. A
  helical sweep is PartDesign's Additive Helix, a variable round Part's Fillet with two
  radii, a constrained profile a Sketcher sketch solved by its own solver, and sheets are
  Part faces and shells made by Part's Make face from wires, Extrude, Revolve, Loft and
  Sweep, thickened and offset with Part's 3D Offset and stitched with `sewShape`. A round
  trip writes STEP, or IGES with the writer in its B-rep mode, in inches where the recipe
  asks, through the export preferences, and reads the file back. FreeCAD has no command
  for a mold's core and cavity, frame members with mitred or butted corners and a cut
  list, a lattice, a subdivision body, or the draft, thickness, undercut, compare and
  short-edge questions, and the adapter none for a full round, a resized hole or sheet
  metal; those items are skipped (27 more of corpus 0.6.0, and 150 of 0.7.0).

  1.1.4's file was made with the adapter as it was before 0.7.0: the one of its full run;
  for the 487 items with a pattern step, run again, the one that makes patterns with
  PartDesign's pattern features; and for the 1,439 items of the 18 families with a hole
  or a sketched solid among their steps, or a request with no solid, run again, the one
  that makes every hole with PartDesign's Hole and keeps the shapes that fail FreeCAD's
  check. The file of 26.3 that the present one replaced was made with the same adapter,
  item for item, and gave 1.1.4's verdict on 9,961 of the 9,992 items both held, judged
  with corpus 0.6.0; the present file was made with the adapter described above. 1.1.4
  runs Python 3.11 on Open CASCADE 7.8.1, and 26.3 Python 3.13 on Open CASCADE 8.0.2, as
  `Part.OCC_VERSION` gives them. Before the first full runs, the adapter's main calls were
  tried in both on small shapes and gave the same numbers, and `doc.recompute()` returned
  with the draft and the tapered extrusion already built; 248 items, two or three from
  every family, got the same verdicts from both releases, and 1.1.4 gave again what its
  file then recorded. The adapter sets a feature's properties by name, and a property or a
  choice a release does not have makes the step unsupported: both files skip the same 157
  items of corpus 0.5.0. Neither file records a crash, which is what a call missing from
  26.3 would have given. 26.3 calls itself 26.3.0 (`freecadcmd --version`): that is the
  version its observations record and the label `cadexact.history` prints, and the file
  is named for the release.
- FreeCAD's meshes are the program's own `tessellate`, at a chord of 1e-5 of the body's
  size, with 90 s allowed. 1.1.4's file keeps the meshes of its earlier passes, on 1,137
  items and none in the feature chains, and they give its mesh rows; 23 of them, of items
  with a pattern step, differ since those items were run again, and the 22 of items in
  the 18 families run again with PartDesign's Hole were made again with the item, two of
  them now different. 26.3's file has no meshes: it is one run with no mesh pass, so each
  of its items is judged by the volume FreeCAD reports, and the 207 items of corpus 0.5.0
  that the file it replaced had as the right body with a wrong volume reported, by its
  mesh (`isect.cyl_ratio` 164, `combo.cross_holes` 28, `edit.scale` 12, `io.step` 3), are
  wrong in it. The file it replaced kept 514 meshes, 13 of them unfinished, from a second
  pass over 517 of the 849 items its first pass judged wrong.
- `adapters/mitcad.py` drives MitCad's MCP server (`mitcad-cli mcp`, no window), one
  process for each item, with the program's own JSON features and queries: one feature
  per step, and a sketch before each sketched one, as a person would add them. An edge
  or a face is picked by measuring, with the `measure` query, from each candidate to a
  cube 0.0002 wide put at the recipe's point and taken away again; the nearest within a
  quarter of the pick's margin is taken (for an edge, with any piece of it split at the
  point), and a point that finds none is refused in the adapter's words ("no edge at
  the picked point"; no item came to that). A sketch is drawn in the recipe's plane
  with the plane's origin, and one in which MitCad finds no region is refused in the
  adapter's words ("the sketch of the profile has 0 regions": 7 `sketch.loft_top`
  items in every release, 6 of them `subtol`). Some steps are composed, and those rows
  test the commands named here:
  - `sweep` of a disc or a ring: MitCad's Pipe along a sketch of the path; of a
    rectangle: its Sweep of a rectangle sketched square to the path at its start;
  - `hole`: its Hole, placed on a plane through the point, square to the direction;
  - `roundtrip`: `model_export` to STEP, the model closed, `mitcad-cli import
    --structure base --save` in another process, and the design it saves opened and
    measured;
  - inertia: the `properties` query's tensor at density 1, converted with the body's
    volume over its mass and to the corpus's sign for the products; interference: the
    `interference` query; clearance: `minimum_distance`.

  `valid` is MitCad's `check_geometry` query (the geometry kernel's checker) together
  with every body being a solid; releases before 0.81.0 have no such query, and there
  `valid` says only that every body is a solid. A body MitCad builds and then cannot
  measure is recorded as built and not valid. `bodies` counts the solid bodies as MitCad
  lists and divides them. Each MitCad process may use 8 GB, and MitCad stops a command
  that would pass 85% of it with an error, recorded as a refusal. The time limit is
  120 s for the build, and 120 s again for the file round trip and for the measures.
  MitCad refuses on purpose a cut, join or intersection that reaches no body (`the box
  does not cut into any participant body`); where the corpus asks for the body
  unchanged, that is a gap. MitCad's only corner chamfer is for sheet metal, and it has
  no feature that cuts a solid's corner off by a plane, so `vertex_chamfer` is skipped
  (17 items of corpus 0.5.0, and 3 of 0.7.0).

  The steps corpus 0.6.0 added are MitCad's own features. Sheets are its surface
  features (extrude, revolve, sweep and loft as surfaces, Patch, Thicken, Stitch at 1e-5,
  Trim Surface, Extend Surface and Offset Surface), the side a thicken or an offset goes
  read from a construction axis normal to the face at the recipe's point. A helical sweep
  is its Helix, the profile sketched in the plane through the axis carried round it in a
  screw motion, the turns' union where they overlap; parts placed by mates are
  components, the fixed ones grounded, with one constraint set of Align and Angle rows; a
  history edit is `edit_feature`; a configuration table is `set_configurations` and
  `apply_configuration`; undo, redo and a save and reopen in MitCad's own format are its
  own commands. Sheet metal is its Sheet Rules (the recipe's thickness, bend radius and
  K-factor, with the bend and corner reliefs of the reference's example, which the recipe
  does not give) and a base Face of the sketched profile; a flange is its Flange on the
  boundary the `sheet_reference` query gives for the picked edge, placed and measured from
  the outer virtual sharp (position `inside`, length mode `outer`), and the flat area is
  the `flat_pattern` query's after `set_flat_pattern` at its defaults. A variable round is
  its variable Fillet with the `natural` law, which runs straight from the start radius to
  the end one where no radius is given between them (its default law, `level`, is level
  at both ends), the start vertex named as MitCad names vertices, by the faces that meet
  there. A pipe is its Pipe along a sketch whose corners are filleted at the bend radius,
  a projected outline Split Face, a mesh an STL file read in and made a faceted solid by
  Convert Mesh, a subdivision cage its Form, a linked copy its Derive and a combine its
  Combine; an angle chamfer and a full round are its chamfer and round of those kinds, and
  a hole resized after a round trip an Offset Face of its wall. A clearance hole has the
  diameter the `hole_sizes` query gives for ISO 273; a tapped hole is MitCad's own, for
  the size's ISO metric coarse thread with the thread cosmetic, which MitCad bores at the
  thread's basic minor diameter, not at ISO 2306's tap drill, and the row records what it
  builds. A round trip writes IGES as well as STEP, and in inches through `mitcad-cli
  export --unit in`. The questions are its `measure` query (an edge's length, a face's
  area, the distance from a point), `section`, `thickness_analysis`, `min_radius_analysis`
  (the curvature is 1 over its smallest radius), `check_geometry` for short edges and
  `mitcad-cli compare-step`. MitCad has no command that classes a point: the adapter
  answers inside where `measure` puts the point inside the body, on the boundary within
  1e-6 of it (MitCad's touching distance) and outside otherwise. MitCad has no command
  for frame members of a section drawn in the design, a mold's core and cavity, a strut
  lattice, a face's draft angle or the faces in undercut, and reports no shells, vertices
  or face loops of a body for the topology counts; a surface loft takes no point. Those
  items are skipped (27 scored items of corpus 0.6.0 and 6 conventions, and 135 scored
  items of 0.7.0 and 3 conventions).
- `adapters/fusion.py` drives Autodesk Fusion through its MCP server, which Fusion runs
  inside the program on 127.0.0.1 when it is turned on in Fusion's preferences: one Fusion
  process, one item at a time, each in a new document closed without saving; nothing is
  saved to Autodesk's cloud. The document is set to direct modelling (no timeline) unless
  the recipe needs a timeline, and then it keeps Fusion's default, a design with history:
  an edit, a link, mates, a subdivision cage, sheet metal, configurations, a pipe
  (Fusion's Pipe ends the Fusion process in direct modelling) or a constrained sketch.
  `adapters/fusion_worker.py` is loaded into Fusion's own Python and builds each recipe
  with Fusion's API; it is given the id and the recipe and nothing else. Every length and
  angle is passed to a feature as text with its unit ("0.05 mm", "2.86 deg"): given as a
  bare number, Fusion rounds it to the precision it displays. Primitives are the API's
  primitive bodies (its temporary B-rep manager: box, cylinder or cone, sphere, torus)
  added to the design, since Fusion's own Box, Cylinder, Sphere and Torus features cannot
  be made from its API. The API's torus is made about the world origin whatever centre it
  is given (its surface, box and centre of mass are all there), so the adapter makes it at
  the origin and moves it into place with the same manager's transform; until that was
  found, the full run made every torus as a Revolve of a circle, and that run is the
  comparison given above. Join, cut and intersect are Combine. Extrude, revolve, sweep and
  loft are Fusion's features on a sketch drawn on a construction plane in the recipe's
  plane, with the feature's own join, cut or intersect on the target body; fillet,
  chamfer, shell, draft, offset face (Press Pull of faces), delete face, hole, mirror,
  split, scale and move are Fusion's features of those names, with tangent chains off.
  An edge or a face is picked with Fusion's search for entities near the recipe's point
  and Measure's minimum distance from each to it: the nearest within a quarter of the
  pick's margin (for an edge, with any piece of it split at the point). A chamfer with
  two distances is built unflipped and, if its edge on the `d1_face` is not `d1` from the
  picked edge, built again flipped from the body as it was. A sketch in which Fusion
  finds other than one region is refused in the adapter's words ("the sketch of the
  profile has 0 regions": 14 items, all `subtol`, 10 `sketch.loft_top` and 4
  `surface.loft_tip`). Some steps are composed, and those rows test the commands named
  here:
  - `pattern_*`: Fusion's Rectangular or Circular Pattern of a copy of the patterned
    step's tool body, then Combine of the copies with the target;
  - `roundtrip`: STEP export of the design, the document closed, and the file imported
    into a new document;
  - inertia: the physical properties at very high accuracy, which give the moments about
    the world origin for the body's material, with the products as tensor entries; moved
    to the centre of mass with Fusion's own mass and centre, converted to density 1 with
    the body's volume over its mass, and to the corpus's sign for the products;
    interference: the volumes of the bodies Fusion's Interference finds, coincident faces
    left out; clearance: Measure's minimum distance.

  `valid` says every body is a solid (`isSolid`, closed): Fusion's API has no other check
  of a body. `bodies` counts the lumps of the solid bodies; Fusion puts pieces that do not
  touch in bodies of their own, so it is also Fusion's body count. Volume, area, centre of
  mass and box are Fusion's physical properties at very high accuracy and its tight box. A
  feature Fusion cannot make raises an error from the API call, recorded as refused with
  Fusion's words, including its "InternalValidationError" (27 items: a mirror joined to
  a body it does not touch, 16, primitives with a zero or negative size, 8, and a cone
  with radius 0 at its base, 3); only its "UnexpectedError", an exception inside Fusion,
  is a crash. Fusion's Move takes faces in its API, but it fails ("featVec.size() > 0")
  in a parametric design and ends the Fusion process in direct modelling, on a plain box
  face too, so `move_face` is skipped (72 items of corpus 0.5.0, 1 of 0.6.0 and 3 of
  0.7.0); it has no feature that cuts a solid's corner off by a plane, so
  `vertex_chamfer` is skipped (17 items of corpus 0.5.0 and 3 of 0.7.0). Fusion's MCP
  server wraps the script's output in a new writer on every call and never takes it off;
  after some 400 calls the output is lost without an error, so each call first shortens
  that chain, and the worker writes each observation to a file that the adapter reads.

  The steps corpus 0.6.0 added are Fusion's own features. Sheets are its surface features
  (Extrude, Revolve, Loft and Sweep as surfaces, Patch, Thicken, Stitch at 1e-5, Trim,
  Extend and Offset), the side of a thicken or an offset the face's normal at the recipe's
  point. A variable round, a full round and an angle chamfer are its fillets and chamfer
  of those kinds; a constrained profile is a sketch driven by its own dimensions and
  constraints, and an offset profile the sketch's Offset; a projected outline is Split
  Face; a tapped hole is its hole command's ISO metric tapped hole, the thread not
  modelled; a pipe is Pipe along sketch lines filleted at the bends; a mesh is a mesh body
  made a faceted solid by Mesh Convert; a sheet-metal part is a sheet metal component with
  its base and edge flanges, its flat area the top face of its flat pattern; a history
  edit sets the parameters of Fusion's parametric box or cylinder; a linked copy is
  another occurrence of the part's component, and a combine keeps its tools; a
  subdivision cage is its Form, every edge creased; parts placed by mates are its assembly
  constraints, the fixed parts grounded; a save and reopen is Fusion's own archive (.f3d,
  a local file) imported into a new document. A round trip writes IGES as well as STEP.
  The questions are the body's own point containment, Measure's minimum distance from a
  point, the picked face's area and edge's length, the face's larger principal curvature,
  and for the topology counts the shells, faces, loops, edges and vertices of each body,
  from which Euler–Poincaré gives the genus. Fusion has no command for frame members or
  a mold's core and cavity, no thickness analysis and no check that counts short edges;
  its helical sweep (Coil), undo, lattice and compare are in its UI only; its STEP export
  writes no file in inches, its API cuts a clearance hole at the input's diameter rather
  than the table's, and its section, draft and accessibility analyses give no area, angle
  or count of faces. IGES export and configurations are not allowed by this Fusion user's
  licence. Those items are skipped (47 more of corpus 0.6.0, and 236 of 0.7.0).
- Fusion's meshes (`--mesh`) are its mesh calculator's, asked for a surface tolerance of
  1e-5 of the part's size, which is the chord recorded, and measured with
  `cadexact.mesh`; they were made only for the items first judged wrong. On a cylinder of
  radius 0.05 or 50 the calculator keeps to the tolerance asked for. On five of six
  wrong bodies tried whose edges include curves where two surfaces cross, the mesh's
  volume settled between 8 parts in 10^6 and 3 in 10^4 away from the expected one as the
  tolerance shrank to 1e-7 of the size, so on such bodies it settles little.
- `adapters/solidworks.py` drives SOLIDWORKS through its COM API, from one worker process
  (`adapters/solidworks_worker.py`, under a Python with pywin32) that is given the id and
  the recipe and nothing else; each item is built in a new part document, closed without
  saving. During a run the window is minimized and SOLIDWORKS is told a command is in
  progress; both are put back afterwards. The few SOLIDWORKS options the worker sets for a
  command (STL export and import, Input dimension value) are put back as soon as the
  command is done. One feature is made per step, with the command a person would use: a
  sketch on a principal plane or on a plane offset from one, then Extruded or Revolved
  Boss/Base or Cut (a cone, a sphere and a torus are revolved profiles, closed, with a
  centerline for the axis; a radius below 0, which the drawing cannot carry, is set on a
  sphere's arc or a cylinder's circle as a driving dimension too), with Merge result and
  Feature Scope set to the target for `join` and `cut`; Fillet (from a feature definition:
  constant radius, tangent propagation off, the radius read back, as the definition keeps
  its own when given 0 or less), Chamfer (distance-distance), Shell, Draft (neutral
  plane), Move Face (Offset; Translate), Delete Face (Delete and Patch), Hole Wizard,
  Linear and Circular Pattern of the step's feature, Mirror and Split of bodies, Scale,
  Chamfer (vertex), Swept and Lofted Boss/Base. A Revolved Cut is made with Merge result
  on: without it the API refuses the cut ("The intended cut does not intersect the
  model"). An edge, a face or a vertex is picked as the nearest within a quarter of the
  pick's margin (for an edge, with any other no more than 0.0001 farther: the pieces of an
  edge split at the point), and a point that finds none is refused in the adapter's words
  ("no edge at the picked point"). Some steps are composed, and those rows test the
  commands named here:
  - `intersect` (846 items): the shape made as a body of its own, then Combine (Common)
    with the target;
  - `move` (4,995 items): Move/Copy Body, turning about the origin; one feature holds a
    turn or a translation, not both, so the 2,496 items that have both get two;
  - `cylinder` on an oblique axis (240 items): sketched on a reference plane square to a
    3D-sketch line along the axis; `pattern_circular` (411): about a reference axis on a
    3D-sketch line; `scale` about a point other than the origin (20): about a coordinate
    system whose origin is put at that point;
  - `chamfer` with two distances (264 items): SOLIDWORKS puts the first distance on the
    second of the two faces `IEdge.GetTwoAdjacentFaces2` gives for the edge, the one whose
    coedge runs against the edge, so the two are given in the order that puts `d1` on the
    `d1_face` (the Flip direction option of `InsertFeatureChamfer` does not move a
    distance-distance chamfer's distances). That convention was measured on solids of the
    adapter's own: every edge of boxes (one far from the origin), cylinders, a cone, a cup,
    and a block with a hole, a pocket or a boss;
  - `hole`: Hole Wizard (Hole, Counterbore or Countersink: an ANSI Metric row with the
    corpus's diameters typed in; a flat bottom is a 180° drill angle, `tip: cone` 90°),
    placed by picking the face with a ray along the hole's direction; the hole's point is
    moved onto the pick if the wizard put it elsewhere;
  - `vertex_chamfer`: the three distances go in the order of the vertex's edges, the
    order SOLIDWORKS takes them in;
  - `sweep`: the section is sketched on a plane square to the path at its start; `loft`:
    each profile is picked at its first point, and an apex is a sketch point;
  - `roundtrip` (91 items): Save As STEP with SOLIDWORKS' own export settings, the part
    closed, and the STEP file opened;
  - inertia (88 items): Mass Properties about the centre of mass, converted to density 1
    with the volume over the mass (SOLIDWORKS' products of inertia already have the
    corpus's sign); interference (296): Mass Properties of the intersection of temporary
    copies of the two bodies (`IBody2.Operations2`), 0 when SOLIDWORKS finds none;
    clearance (296): `IModelDoc2.ClosestDistance`, the distance the Measure tool shows, or
    0 when that intersection has volume. `ClosestDistance` measures between the bodies'
    faces, and those do not meet when one body lies inside the other and overfills it: a
    ball 0.01 too large for its socket measures 0.01 clear of it.

  For the 421 items of corpus 0.6.0 the worker adds: Planar Surface; Extruded, Revolved,
  Lofted, Swept and Offset Surface; Knit Surface (tolerance and largest gap the recipe's
  0.00001 mm, which the API takes though the help gives 0.0001 mm as the least; a solid
  where the knit closes); Thicken (`both`: Thicken Both Sides with half the thickness,
  which it puts on each side); Extend Surface (same surface, by distance); Helix/Spiral,
  then Swept Boss/Base or Swept Cut along it (twist Follow Path); Offset Entities, and
  relations with driving dimensions, for the offset and constrained profiles; Save As
  IGES, and STEP in inches with the part's length unit set to inches first; Hole Wizard,
  ISO, with no diameter given, so that the diameter is SOLIDWORKS' table's: a Hole of the
  Screw Clearances type (fit Close, Normal and Loose for `fine`, `medium` and `coarse`),
  and for ISO 2306 a Straight Tap of the Tapped hole type as its dialog starts for the
  size (`IWizardHoleFeatureData2.InitializeHole`), its bore the tap drill of SOLIDWORKS'
  thread table and its thread cosmetic; Chamfer (angle-distance: the distance and the
  angle from the face that takes it, with Flip direction, which moves both to the other
  face, when SOLIDWORKS' convention would put them on the face not picked); Fillet
  (variable size, straight transition, the radii given in the order of the edge's start
  and end vertices, the order SOLIDWORKS takes them in; full round); Split Line (projection, one direction); Linear Pattern
  in two directions for a grid; Base Flange/Tab with a K-factor bend allowance and Edge
  Flange (Bend from Virtual Sharp); and for a mesh, an ASCII STL file of its triangles
  opened with SOLIDWORKS' STL import set to a solid body. A face that `delete_face` or
  `resize_hole` picks is taken whole, with every face it shares an edge and a surface
  with: SOLIDWORKS' STEP import keeps a hole's wall as two half cylinders, and Delete Face
  patches one half back as it was. Composed, and those rows test the commands named here:
  - `edit` (7 items) and `configurations` (3): the step's own sketch is given driving
    dimensions, with the relations that keep its shape (a box's sides horizontal and
    vertical and its least corner fixed, a cylinder's centre fixed), and the depth is its
    extrusion's; an edit sets them in every configuration and rebuilds, and a table is
    Add Configuration for each row with its values set in that configuration alone, then
    the rows made active in turn (a Design Table is an Excel sheet);
  - `sheet_trim` (39 items): for each tool, the tool's face copied (Offset Surface at a
    distance of 0) and continued as itself (Extend Surface, same surface, every edge by
    the diagonal of the box round the target and the tool); Trim Surface (standard) by
    the copy, the piece kept selected with the keep point as its selection point
    (SOLIDWORKS keeps the piece that holds the selection's point, the origin when none is
    given); then the copy removed (Delete/Keep Body);
  - `undo` (2): Edit > Undo, each recipe step recorded as one undo object; SOLIDWORKS'
    Redo does not redo such an object, so the item with a `redo` is skipped;
  - `resize_hole` (1): Move Face (Offset) of the picked wall by its old radius, its
    cylinder's, less `r`;
  - `sheet_flange` (5): SOLIDWORKS takes an edge flange's length from its profile sketch,
    so the profile is drawn on the edge and the flange's length (from the Outer Virtual
    Sharp) and position are then set on the feature; Material Inside puts the flange's
    outer face through the picked edge, which is the corpus's flange only at 90°;
  - topology (17): solids, voids (shells whose faces SOLIDWORKS calls inner) and the
    genus from the bodies' own counts of vertices, edges (a closed edge has no vertex and
    is counted with one), faces and loops (a sphere's or a torus's face has none) by
    Euler-Poincaré; section (6): an Intersection Curve sketch of the plane with the
    solids, then Section Properties of the sketch (of a plane through a solid, Section
    Properties gives no answer); distance (6): Measure from a sketch point, with
    Arc/Circle Measurements at Minimum Distance (at its default, Center to Center, it
    measures to a hole's axis); edge length (3): Measure; curvature (2):
    `ISurface.EvaluateAtPoint`; mesh (2): Save As STL at the chord asked, its other
    settings as its dialog starts (binary, millimetres, moved to positive space), the selection
    cleared first (with bodies selected SOLIDWORKS writes an empty file); flat area (5):
    the largest planar face of the body that the Flat-Pattern feature flattens.

  Corpus 0.7.0 adds one step that the worker builds a new way: a linear pattern along an
  oblique direction (1 item), whose direction is the normal of a reference plane square to
  a 3D-sketch line along it, with Reverse Direction where that normal points the other
  way, as for a principal plane (measured on solids of the adapter's own: a hole patterned
  along 13 oblique directions, and on a grid, goes the way given). For its rules
  (adapters/README.md), the order of a chamfer's two distances, an angle-distance
  chamfer's Flip direction and a variable round's order of radii are set from SOLIDWORKS'
  convention before the feature is built, where the adapter used to check the built
  feature and flip or reset it; the ISO 2306 hole is the Straight Tap, where it was a hole
  of the Tap Drills type; and a `resize_hole` to the radius the hole already has goes to
  Move Face as an offset of 0, where the step was passed over. A variable round's radius
  at each end is read back from the round once it is made: given one below 0, SOLIDWORKS
  makes the round with another there (the other end's, where tried), without a message,
  and the step is refused; no item of the corpus asks for one.

  Skipped for want of a command: where a point lies (`contains`, `volume_at`: the API has
  no point classification), `compare` and the least wall thickness (SOLIDWORKS Utilities,
  which Design Standard does not have), undercuts and draft angles (the analyses colour
  faces and give the API nothing), short edges, lattices, subdivision surfaces and routed
  pipes (SOLIDWORKS Premium); and not driven by the worker: weldment frames and their cut
  lengths, the mold tools, assemblies and mates, and derived parts.

  Two items are refused in the adapter's words: a loft's profiles are picked at their
  first points, and of two coaxial circles of radius 15.01 and 0.01
  (`surface.loft_tip.cc513dace5`), or 30000.5 and 0.5 turned
  (`surface.loft_tip.5022c94c8d`, of 0.7.0), SOLIDWORKS takes the pick on the small one a
  quarter turn round, so the loft twists and the point the thicken is given lies 0.004
  (0.2) from the sheet. The squares lofted to a square 0.05 or 0.01 wide
  (`sketch.loft_top`) twist so too. SOLIDWORKS resolves such a pick by the view: zoomed
  onto the small profile, the circles loft to the exact cone, and of two of the squares one
  lofts straight and one is refused; selected with no point, the circles loft to the exact
  cone too.

  Volume, area and centre of mass are Mass Properties at the higher of its three accuracy
  levels, the box is `IBody2.GetExtremePoint` along each axis, `valid` is `IBody2.Check3`
  finding no fault in any body, and `bodies` counts the solid bodies. A feature
  SOLIDWORKS does not make, or makes with an error, is refused with its own message (or
  the `swFeatureError_e` name); SOLIDWORKS quitting during an item is a crash, and the
  adapter starts it again and goes on; an item with no answer in 120 s is a timeout, and
  SOLIDWORKS is killed and started again. The version is SOLIDWORKS' `RevisionNumber`
  (35.0.0 is 2027 SP0.0). Messages are kept as SOLIDWORKS gives them, with any file path
  cut to its last part and the user's and the machine's names replaced.
- Four adapter errors were found after the full run, and every item whose path through
  the adapter they touch was run again with the corrected adapter: edge picks took every
  edge within a quarter of the margin, not the nearest, as the MitCad adapter once did,
  so a `chain.pocket` floor round also took the hole's rim (all 3,510 items with an edge
  pick were run again); a scale about a point put its coordinate system at the origin
  (20); an apex was picked by its position, which finds nothing in a window that is not
  drawn (9 lofts, refused in the adapter's words); and clearance was `ClosestDistance`
  alone (296).
- Each file up to SolidCraft 0.56.0, and FreeCAD 1.1.4's, joins two runs of one program:
  the items kept from corpus 0.4.0, and the feature chains added in 0.5.0. SolidCraft
  0.57.0 to 0.64.0, every MitCad release before 0.85.0, Fusion and SOLIDWORKS were run on
  the whole of corpus 0.5.0 at once, and SolidCraft 0.65.0 and 0.66.0, MitCad 0.85.0 and
  0.91.0 and FreeCAD 26.3 on the whole of corpus 0.7.0 at once, with the adapters as 0.7.0
  leaves them; the files that 0.65.0, 0.85.0 and 26.3 replaced were made the earlier way.
  The files of SolidCraft 0.64.0,
  Fusion and SOLIDWORKS add a second run: the 421 items that 0.6.0 added, run later on the
  same release with the adapter extended for them. Fusion's adds a third, the 1,088 items
  that 0.7.0 added, run with the adapter as 0.7.0 leaves it, and drops the 32 items 0.7.0
  removed; its other rows are the first two runs', unchanged (see "Fusion 2707.1.23 on
  corpus 0.7.0"). SolidCraft's adapter,
  as 0.6.0 left it, writes, for every item of 0.5.0, the same commands as the one the
  first run used (all 9,992 scripts compared), and 899 of those items run again with it,
  every item of the eleven families whose steps go through code it changed and four of
  each other family, gave every verdict and every number as recorded. SOLIDWORKS' adapter,
  run again with its extension on 1,292 of the earlier items (all 85 that delete a face
  and all 76 linear patterns, whose commands it changed, up to 36 of each family with a
  fillet, a chamfer, a hole, a round trip or a measure, and at least 4 of every family),
  gave every verdict as recorded but one, and numbers that moved no more than SOLIDWORKS'
  own do from one run to the next: volumes by up to 11 units in the last place (a volume
  after one step, 60), the interference volumes of its temporary bodies by up to 9 parts
  in 10^7. The one is `asm.pin.71c7546941` (`subtol`), refused in the full run: SOLIDWORKS
  lists the part's two solids in either order from one build to the next, the adapter
  intersects copies of them in that order, and the intersection fails with the block as
  the target and succeeds with the pin. In FreeCAD 1.1.4's file the 487 items with a
  pattern step are from a later run still, made with PartDesign's pattern features, and
  the 1,439 items of the 18 families of corpus 0.5.0 with a hole or a sketched solid among
  their steps, or a request with no solid (3 of them with a pattern step), from a later
  one again (see the notes on the FreeCAD adapter). All
  were run on Windows 11 with a limit of 120 s per item,
  on a machine that other work shared: SolidCraft, FreeCAD and MitCad several processes at
  a time, Fusion one item at a time in one Fusion process, started again every 1,000 items
  and after any item that got no answer, and SOLIDWORKS one item at a time in one
  SOLIDWORKS session, started again whenever its private memory passed 4,096 MB. Fusion's
  861 items with a torus were then run again with the torus placed as above, the items
  judged wrong again with a mesh, and the 4 that got no answer once more, with no answer
  again; of its third run, the 11 items first judged wrong were run again with a mesh, and
  the 3 that got no answer were not run again. Its version is the one its API reports.
  SOLIDWORKS quit twice in its full run, each time while making the item's new part,
  before any step (`chain.cup.ea1615018d`, after 4,909 items, and `asm.balls.3e875436ac`);
  the adapter started it again and went on, and both items, run again, are built exactly.
  No item of that run got no answer; of the 421 added items one did,
  `many.features.1f901c7287`, a plate cut by 1,000 holes one step at a time, at about 4 s
  a cut by the 200th. SOLIDWORKS' file adds a third run, on corpus 0.7.0 with the adapter
  as 0.7.0 leaves it, one item at a time: the 1,088 added items; the 939 earlier ones
  whose steps go through code the adapter changed for it, every item with a chamfer, a
  Hole Wizard hole, a standard hole, a variable round or a `resize_hole`, which gave every
  verdict as recorded and volumes that moved by no more than 3 parts in 10^11; and 758
  others, of 142 of the 150 families, as a check, which gave every verdict as recorded and
  566 of them every number (their rows are the earlier runs'). Ten plates with many
  features got no answer in 120 s, the plate with 1,000 holes again among them; run again
  without the volume after each step, they got none either. The plate with 1,800 holes on
  a slanted lattice, whose pattern the adapter could not yet express, was run last, alone.
  After the hand check, the 20 items written to STL and the sphere of radius −5 were run
  again with the adapter put right (see the section on SOLIDWORKS on corpus 0.7.0). Then
  the rounds of radius 0 and −2 and the cylinder of radius −5 were run again, with the
  round's radius read back and the cylinder's set as a dimension, and 153 other items as a
  check: the 83 other items with a round that the earlier runs had not built exactly, 44
  that they had, 10 cylinders and the rest of the 20 `refuse.input` items, which gave
  every verdict and message as recorded (their rows are the earlier runs'). The 20
  variable rounds were then run again with their radii read back, which gave every verdict
  and message as recorded and volumes within 2 parts in 10^16; their rows are kept too.
