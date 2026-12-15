# Plan for corpus 0.7.0: a balanced scored set

A draft, with the measurements it rests on. Nothing here is decided.

The scores quoted below were measured on the result files as they stood at commit
de111ca. FreeCAD's and MitCad's files have changed a little since (results/README.md has
their present figures); the comparisons made here do not depend on the difference.

## Decided

- **Core keeps four items of a design, not three.** The three of the proposal below, and
  as the fourth the part moved far and not turned, at size 1. On the five programs' results
  on corpus 0.6.0 that item finds the most failing designs the first three miss (49 more,
  summed over the five programs; far at size 1000 finds 43, far at size 0.01 finds 40). The
  item counts and scores below were measured with three and are to be measured again with four.
- **The floor of 20 core items holds for every family**, including the 64 must-build
  families every program passes today. No family is left thin because it is easy.
- **The headline is the score with every subsystem weighing the same.** The score over all
  items stays beside it as the smaller figure.
- **A design that is another of its family at another size is removed**, keeping the
  earlier one, and so is an item whose build another item of its family already has; a
  test reads every family's builds for both. prim.sphere is let off: a ball has one
  length. docs/DERIVATIONS.md, Removed in 0.7.0, lists the ids.
- **A variable round accepts each radius law a program documents** for which a closed
  form is derived: quarter circles of the linear law (the expected value), the rolling
  ball of the linear law, and quarter circles of the smooth law.

## The problem

Corpus 0.6.0 has 10,413 items in 150 families and 35 subsystems, and the items are spread
very unevenly:

- chain 27.5%, intersection 19.3%, interaction 11.6%, contact 9.3%: four subsystems are two
  thirds of the corpus.
- The largest families have 360 items (`chain.boss`, `chain.tray`); the median family has 26;
  41 families have fewer than 10; 17 have more than 200.
- The size of a family is a side effect of its generator, not a judgement. 623 designs are
  asked 12 times each (4 poses x 3 sizes), while 502 designs are asked once.

So the headline "built exactly, per item" follows a few generators. FreeCAD 26.3 is 76.3% per
item and 88.8% with every family weighing the same; FerroCAD 0.1.7 is 83.6% and 92.1%.

## What the repeats buy

A design is one part; its items are that part in other poses and sizes. Counted on the newest
run of each of six programs:

| | designs asked more than once | verdict differs inside the design | between poses | between sizes |
|---|---|---|---|---|
| SolidCraft 0.64.0 | 1,222 | 161 (13.2%) | 76 | 109 |
| MitCad 0.85.0 | 1,222 | 85 (7.0%) | 41 | 68 |
| Fusion 2707.1.23 | 1,222 | 157 (12.8%) | 117 | 115 |
| FreeCAD 26.3 | 1,222 | 132 (10.8%) | 50 | 108 |
| SOLIDWORKS 2027 | 1,153 | 149 (12.9%) | 65 | 109 |
| FerroCAD 0.1.7 | 1,153 | 77 (6.7%) | 41 | 63 |

In about nine designs of ten, every pose and size gives the same verdict: those repeats add
weight and no information. In the tenth they are the finding, so they must not be thrown away.

## Proposal

1. **Two sets, one corpus.** Every item stays, with its id. Each is marked `core` or
   `extended`. The headline and the charts are computed on `core`; `extended` is still run,
   still judged, and reported in its own table ("the same designs in other poses and sizes").
   History on earlier corpus versions is untouched.
2. **Core keeps three items of a design, chosen by a fixed rule, not by results.** The part at
   the origin at size 1; turned and far away at size 0.01; turned at size 1000. That covers
   all three sizes and the three kinds of pose. Designs with three items or fewer keep all.
   This takes 10,413 items to 3,717.
3. **A cap per family: 48 core items**, the designs taken in turn from each class so the mix
   of regular, degenerate and sub-tolerance items is kept. This takes 3,717 to 3,136 items
   in 1,455 designs.
4. **A floor per family: 20 core items.** 86 of the 150 families are under it today, most of
   them the 52 families 0.6.0 added (about 8 items each). They grow by new parameter sets,
   that is new designs with their own closed forms, not by more poses. This is the real work
   of 0.7.0: roughly 1,000 new items.
5. **The headline weighs every subsystem the same**, and every family the same inside its
   subsystem. Even after steps 2 and 3, intersection is 19.2% of the core, because it has 18
   families; a cap on items alone does not fix that. The per-item figure stays in the table,
   small.

## What it does to the scores

Built exactly, must-build items, newest run of each program:

| | today, per item | per family | per subsystem | core, per item | per family | per subsystem |
|---|---|---|---|---|---|---|
| SolidCraft 0.64.0 | 92.1 | 92.5 | 93.5 | 92.7 | 92.7 | 93.5 |
| MitCad 0.85.0 | 94.0 | 96.3 | 96.0 | 95.3 | 96.5 | 96.2 |
| Fusion 2707.1.23 | 92.1 | 95.4 | 97.1 | 93.3 | 95.2 | 97.4 |
| FreeCAD 26.3 | 76.3 | 88.8 | 86.3 | 82.6 | 88.8 | 86.9 |
| SOLIDWORKS 2027 | 94.8 | 94.3 | 96.0 | 93.9 | 94.0 | 95.5 |
| FerroCAD 0.1.7 | 83.6 | 92.1 | 91.0 | 88.0 | 92.1 | 91.7 |

(SOLIDWORKS and FerroCAD have only been run on the items of corpus 0.5.0.) The gap between
"per item" and "per family" shrinks from as much as 12.5 points to at most 6.2, before any
family is grown; the floor in step 4 closes more of it. The per-family and per-subsystem
figures barely move, which is the point: the core measures the same thing with a third of the
items.

## What the three kept items miss

Of the must-build designs in which a program fails at least one item, the three kept items
still contain a failure in:

| SolidCraft | MitCad | Fusion | FreeCAD | SOLIDWORKS | FerroCAD |
|---|---|---|---|---|---|
| 115 of 146 (79%) | 68 of 85 (80%) | 87 of 115 (76%) | 211 of 222 (95%) | 76 of 80 (95%) | 117 of 130 (90%) |

So a fifth of SolidCraft's, MitCad's and Fusion's failing designs fail only in a pose or size
the core does not keep. Two ways to deal with that, to be chosen:

- **A. Accept it.** Those failures stay visible in the `extended` table and in the "designs
  right in every pose and size" figure, which is computed over both sets.
- **B. Keep four items.** Add "far, size 1" to the rule. More weight per design, fewer misses;
  to be measured before choosing.

Not proposed: picking the kept items from the results (keeping the poses that fail today).
That would fit the corpus to this year's programs.

## Adapter rules to settle in the same version

Found while running 0.6.0 on four programs; each needs every item run again, so they belong
with a new corpus version:

- FreeCAD's booleans: the adapter calls `Shape.cut`, `fuse` and `common`, which do not refine
  and do not merge near-touching features; FreeCAD's own Cut, Fuse and Common features do
  both. The own-command rule points to the features.
- A body the program hands over but cannot measure (Fusion raises on `volume` for one swept
  tube) should be recorded as an invalid body, by every adapter, the same way.
- A tapped hole to a standard: one rule for every program on whether the bore is the
  standard's tap drill or the program's own thread table.

## Order of work

1. Mark `core` and `extended` in the generator by the fixed rule; the judge and the site read
   the mark. No item changes, so 0.6.0's results carry over and both headlines can be shown
   side by side for one version.
2. Grow the 86 thin families to the floor, family by family, each with its derivation.
3. Settle the adapter rules above, then run every program on the whole of 0.7.0.
