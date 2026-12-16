# Derivations

Where each closed form comes from. The code in `cadexact/fam_*.py` is the definition; this
page is the argument a reader can check by hand. Three rules are used throughout, and
`lean/CadExact/Laws.lean` proves them:

- **join**: V(A ∪ B) = V(A) + V(B) − V(A ∩ B)
- **cut**: V(A \ B) = V(A) − V(A ∩ B)
- **contact**: if A and B meet only in a face, an edge or a point, V(A ∪ B) = V(A) + V(B)

together with: moving or turning a solid keeps its volume, and scaling it by s multiplies
the volume by s³.

Every formula below is also compared with its reference solid by `python -m cadexact.verify`
(a numerical integration and a proven bracket). Areas and centres of mass are derived
here by hand and are **not** covered by that comparison; see "What is not cross-checked"
at the end.

## Building blocks

| solid | volume | area |
|---|---|---|
| block a × b × c | abc | 2(ab + bc + ca) |
| cylinder r, h | π r² h | 2π r (r + h) |
| sphere R | 4/3 π R³ | 4π R² |
| frustum r0, r1, h | π h (r0² + r0 r1 + r1²) / 3 | π (r0² + r1²) + π (r0 + r1) √(h² + (r0 − r1)²) |
| torus R, r | 2π² R r² (Pappus: disc area π r² times path 2π R) | 4π² R r |
| spherical cap, height h of sphere R | π h² (3R − h) / 3 | 2π R h (curved part) |
| circular segment, chord at distance d from the centre of radius r | r² acos(d/r) − d √(r² − d²) | |
| lens of two circles of radius r, centres p apart | 2 r² acos(p / 2r) − (p/2) √(4r² − p²) | |

The primitives added in 0.7.0 are these formulas at new proportions: blocks 90 × 70 × 0.05,
25 × 25 × 150 and 12.345 × 6.789 × 31.4159; cylinders of radius 30 and height 2.5 along X
and of radius 1.5 and height 60 along Y; frustums 2 to 7 over 5 (wider at the top), 0 to 5
over 12 (the apex at the base: the frustum formula with r0 = 0) and 10 to 9.99 over 20; tori
(R, r) = (12, 6), (6, 5), (50, 2) and (1.4, 0.9). The spheres added are the ball formulas
about a centre c, whose centre of mass is c and whose bounding box is c ± r: radius 13 at
(3, −4, 12) (through the origin, as 3² + 4² + 12² = 13²), radius 7 at (0, 0, 7) (resting on
the XY plane at the origin) and radius 0.2 at (0.6, 0.8, 0) (five radii from it); and at the
origin radii 12.345, 250 and 0.12 (0.0012 at size 0.01, 120 τ). A ball has one length, so
every sphere is another at another size and place: prim.sphere is the one family where a
design may be the same solid at another size.

## Booleans

- **bool.hole, bool.blind, bool.boss**: a cylinder wholly inside (or on) a block; cut
  subtracts π r² × depth, join adds π r² h by the contact rule. The area is the block's
  2(ab + bc + ca), less the two discs a through hole takes from the top and bottom faces and
  plus its wall 2π r c; a blind hole's floor replaces the disc it takes from the top face, so
  it adds only its wall 2π r d; a boss's top replaces the disc it covers, so it adds 2π r h.
  Each needs only the tool's circle inside the face, r ≤ x ≤ a − r and r ≤ y ≤ b − r, and a
  blind hole shallower than the block. 0.7.0 adds holes whose walls are 0.5 thick at a
  corner and on four sides, and one whose tool is forty times longer than the plate; blind
  holes 0.5 deep and 12 wide, 90 deep and 2 wide, a pin hole leaving a floor 0.5 thick, and
  two 0.5 from the sides; bosses 60 high on a plate 2 thick, 0.5 high and 24 wide, and 0.5
  from two sides. One boss's base circle is inscribed in the top face (r = x = a − x = y =
  b − y): the face left over is four pieces, each touching the circle at one point, and the
  formulas hold unchanged (class `degenerate`).
- **bool.steinmetz** (two cylinders of radius r at right angles): a horizontal slice at
  height z of the common part is a square of side 2√(r² − z²), so
  V = ∫ 4 (r² − z²) dz over [−r, r] = 16 r³ / 3. The surface is four cylinder patches;
  unrolled, each is bounded by a sine arch: A = 16 r². Join and cut follow from the rules.
- **bool.steinmetz3** (three cylinders): the common part is 8 (2 − √2) r³ (the classical result),
  with surface 24 (2 − √2) r², a third of it on each cylinder. What they share does not
  depend on L (the cylinders are longer than 2r), so 0.7.0 grows the family with the three
  **joined**, whose shape does: arms 6, 2.4, 20 and 3.5 times the radius long. By
  inclusion and exclusion, V = 3 π r² L − 3 · 16 r³/3 + 8 (2 − √2) r³ = 3 π r² L − 8√2 r³.
  For the area, each cylinder keeps its side and ends less the part of its side inside the
  other two: inside one other it is 8 r² (half the 16 r² of the two-cylinder solid), inside
  both it is 8 (2 − √2) r², so inside either it is 8 r² + 8 r² − 8 (2 − √2) r² = 8√2 r².
  An end disc lies at |x| = L/2 > r, outside the other two. A = 3 (2π r L + 2π r²) − 24√2 r².
- **bool.napkin** (a sphere R bored by a cylinder r through the centre): with half-height
  k = √(R² − r²), the washer at height z has area π ((R² − z²) − r²) = π (k² − z²), so
  V = 4/3 π k³. R and r do not appear on their own: the corpus picks pairs with the same k
  and expects equal volumes. The area is the band of sphere between z = ±k, 2π R · 2k, and
  the bore's wall, 2π r · 2k: 4π k (R + r). 0.7.0 adds R = 10, r = 8 (k = 6): a bore four
  fifths of the radius; and R = 6.8, r = 3.2 (k = 6 again, the 8-15-17 triangle at 0.4), in
  place of R = 6.5, r = 2.5, which was R = 13, r = 5 at half the size (Removed in 0.7.0,
  below).
- **bool.torus_half**: by symmetry, half of 2π² R r²; the area is half the torus,
  2π² R r, and the cut, a ring from R − r to R + r of area 4π R r. 0.7.0 adds R/r = 1.5,
  16 and 7 (R, r = 9, 6; 40, 2.5; 7, 1).
- **bool.cap**: the sphere less the cap formula.
- **bool.lens** (spheres R1, R2, centres d apart, |R1 − R2| < d < R1 + R2): two caps that
  share the circle where the spheres meet,
  V = π (R1 + R2 − d)² (d² + 2d (R1 + R2) − 3 (R1 − R2)²) / (12 d). (The lens of 10, 6
  and −4 at a hundredth and a thousand times the size, each built as a design of its own,
  were removed in 0.7.0: the same question asked again.)

## Contact

In each of these the gap g (or e) runs through zero. The expected volume is continuous
in the gap. Whether the result is a solid is not, and that is the point.

- **contact.wall**: a hole whose side is g from a wall. For g ≥ 0 the removed volume is
  the whole cylinder; for g < 0 it is the cylinder less the circular segment that lies
  outside the block, times the thickness. At g = 0 the remaining wall has zero thickness
  along one line: the regularised result is still a solid (class `degenerate`).
- **contact.boss**: the boss's base stays on the face for every g ≥ 0, so the volume is
  constant; at g = 0 its base circle is tangent to the face's edge.
- **contact.flush**: a box pocket; e only changes how far the tool passes the side face.
- **contact.edge**: two cubes; for e > 0 the overlap is a square bar e × e × side. At
  e = 0 they share one edge. The union's point set exists, but no neighbourhood of a point
  on that edge is a half-space or a ball: it is not a manifold solid (class
  `nonmanifold`). Two bodies of the right total volume, or a refusal, are both accepted.
- **contact.void**: a sphere cut from inside a cube. g > 0 leaves a sealed void (one body
  with two shells); g < 0 opens it through the face, and the removed volume is the sphere
  less a cap of height |g|.
- **contact.coaxial**: coincident cylindrical faces; the formulas are differences of
  cylinder volumes.
- **contact.ball**: a sphere resting on a face; for g < 0 the sunk cap is not counted twice.
- **contact.torus_stack** (two equal tori on one axis, 2r + g apart): in a half-plane
  through the axis the tubes are two discs of radius r whose centres are 2r + g apart, one
  above the other. For g < 0 they share a lens, which is symmetric about the line at
  distance R from the axis, so by Pappus the shared ring is 2π R · lens(r, 2r + g). Each
  torus has inside the other the arc within an angle α = acos((2r + g) / 2r) of its crest;
  that arc revolves into an area 4π R r α.
- **contact.cyl_parallel** (two equal upright cylinders, axes 2r + g apart): the shared
  part is a prism on the lens, lens(r, 2r + g) · h. The ends of the two cylinders are
  coplanar: a join keeps the shared lens once on each end, and a cut loses it.
- **contact.apex** (a cone's apex against the underside of a block): for g < 0 the shared
  part is the top t = −g of the cone, a similar cone of radius r0 t / h and volume
  π (r0 t / h)² t / 3. It is far smaller than the tolerance band of the joined body, so
  what the join tests is the body count: one body, not two.
- **contact.ball_in_ball** (a sphere of radius R2 inside one of radius R1, centres
  d = R1 − R2 − g apart): for g ≥ 0 the small one is inside. For g < 0 the two surfaces
  cross and the shared part is the lens of two spheres,
  π (R1 + R2 − d)² (d² + 2d (R1 + R2) − 3 (R1 − R2)²) / (12 d), the same formula as for
  two spheres side by side: it holds whenever |R1 − R2| < d < R1 + R2. The cap of the
  large sphere inside the small one has height (R2 − R1 + d)(R2 + R1 − d) / 2d, and the
  cap of the small one inside the large (R1 − R2 + d)(R1 + R2 − d) / 2d, which is more
  than a hemisphere here.

## Blends

- **blend.fillet_edges**: rounding a convex right-angled edge with radius ρ removes a
  prism whose cross-section is a square of side ρ less a quarter disc: (1 − π/4) ρ² per
  unit length. With k edges of length c: V = abc − k (1 − π/4) ρ² c.
- **blend.fillet_all**: the rounded block is the Minkowski sum of the block shrunk by ρ on
  every side and a ball of radius ρ. With A = a − 2ρ, B = b − 2ρ, C = c − 2ρ (Steiner):
  V = ABC + 2ρ (AB + BC + CA) + π ρ² (A + B + C) + 4/3 π ρ³,
  S = 2 (AB + BC + CA) + 2π ρ (A + B + C) + 4π ρ².
  At ρ = half the shortest side, two faces vanish; for a cube the result is a sphere.
- **blend.fillet_rim**: the removed ring is the solid of revolution of the square-less-
  quarter-disc region. Integrating 2π x over that region:
  removed = 2π [ ρ² (r − ρ/2) − π ρ² (r − ρ) / 4 − ρ³ / 3 ].
  This is where the π² terms in the corpus come from.
- **blend.chamfer_edge**: removes a triangular prism d1 d2 c / 2. The centre of mass
  follows from the prism's own centroid, a third of the way in from the edge; swapping d1
  and d2 keeps the volume and moves the centre of mass, which is why the corpus checks it.
- **blend.chamfer_rim**: removed = π d² (r − d/3) (a triangle revolved, by Pappus).

New parameter sets in 0.7.0, by the formulas above: chamfer_edge, a 20 × 80 × 10 block
chamfered 19 and 75 back (leaving 1 of one face and 5 of the other) and a 30 × 30 × 60
column chamfered 0.5 and 7; chamfer_rim, r 30 and h 4 chamfered 3, r 2 and h 50 chamfered
1.5, r 12 and h 5 chamfered 4.8 (0.2 of the side wall left).

## Offsets and draft

- **offset.shell_box**: outer block less the inner block (a − 2t)(b − 2t)(c − 2t), or
  (a − 2t)(b − 2t)(c − t) with the top open. When t reaches half the shortest side the
  cavity closes; beyond that there is no shell (class `invalid`).
- **offset.shell_sphere**, **offset.shell_cylinder**: differences of the primitives. The
  sphere's area is both spheres, 4π (R² + (R − t)²); the cup's is the outside 2π r h + π r²,
  the rim π (r² − (r − t)²), and the cavity's wall and floor 2π (r − t)(h − t) + π (r − t)².
  0.7.0 adds spheres with a wall half the radius (R 8, t 4) and a skin a thousandth of it
  (R 50, t 0.05), a deep narrow cup (r 3, h 60, t 0.5) and a wide dish 2 deep with walls 4
  thick (r 40, h 6, t 4).
- **offset.face**: the block's height becomes c + d.
- **draft.box**: each side leans in by s per unit height, so the section at height z is
  (a − 2sz)(b − 2sz). Integrating from 0 to c:
  V = c [ ab − sc (a + b) + 4/3 s² c² ].
  When 2sc equals the shorter side the top face is a line (or a point for a square base).

## Patterns

- **pattern.linear**: n holes of radius r with gap e between neighbours (pitch 2r + e).
  For e ≥ 0 the removed volume is n cylinders. For e < 0 neighbours overlap in a 2D lens:
  removed area = n π r² − (n − 1) lens(r, 2r + e).
- **pattern.circular**: n separate holes: π R² c − n π r² c, area 2π R² + 2π R c −
  2n π r² + 2n π r c. They are separate when 2 Rc sin(π/n) > 2r and inside the disc when
  Rc + r < R. 0.7.0 adds three holes of radius 6 at 120° (R 30, c 8, Rc 18) and twelve of
  radius 6 on a circle of 24 in a disc of 40, 5 thick, with webs 48 sin 15° − 12 ≈ 0.42
  wide between neighbours. Their centres are not rational, so they have no reference
  solid; tests/test_floor.py builds the pattern from the item's own steps to measure them.
- **pattern.mirror**: two blocks, less their overlap when g < 0.
- **pattern.split**: two bodies whose volumes add to the block's.
- **pattern.ring_touch** (six holes of radius r on a circle of radius 2r + e): with six
  holes the centres of neighbours are as far apart as the circle's radius, 2r + e. For
  e < 0 each of the six neighbouring pairs shares a lens; holes two apart are
  √3 (2r + e) apart and do not meet, so removed area = 6π r² − 6 lens(r, 2r + e). The
  merged holes form a closed ring, and the middle of the disc is a second body. This
  family has no reference solid: the hole centres are not rational.

## Interaction

- **combo.fillet_shell**: the rounded block of side a, b, c and radius ρ is the set of
  points within ρ of the block shrunk by ρ. Its inward offset by t is the set of points
  within ρ − t of the same shrunk block: again a rounded block, of sides a − 2t, b − 2t,
  c − 2t and radius ρ − t. So rounding and then hollowing gives
  V = RB(a, b, c; ρ) − RB(a − 2t, b − 2t, c − 2t; ρ − t) for t < ρ, and a plain block for
  the cavity when t ≥ ρ. Hollowing first leaves the cavity a plain block whatever ρ is:
  V = RB(a, b, c; ρ) − (a − 2t)(b − 2t)(c − 2t). That order is admitted only when the
  corner round clears the cavity's corner, (ρ − t) √3 < ρ.
- **combo.hole_shell** (a vertical through hole of radius r and a hollowing to walls t,
  open at the top). *Hole first*: the body being hollowed has the hole's wall as a face,
  so the hollowing keeps a wall around it: a tube of outer radius r + t stands in the
  cavity. V = block − hole − (cavity − tube), where the tube's part inside the cavity is
  (π (r + t)² − segment(r + t, d)) (c − t) and d is the distance from the hole's axis to
  the side wall's inner face. *Hollowing first*: the hole pierces only the floor, and
  the side wall where it reaches it: V = block − cavity − π r² t − segment(r, d)(c − t).
  The two orders give different solids, and each item lists the other order's volume as
  a trap.
- **combo.draft_hole** (a side face drafted inward by s per unit of height, and a vertical
  hole beside it): the draft removes a wedge s c² b / 2. While the hole clears the
  leaning face the two do not interact. For g < 0 the face crosses the hole near the top:
  at height z the face is s z further in, and it takes from the hole's disc the segment
  beyond a line at distance x from the axis, with x falling from r at the height where
  the face first meets the hole to r + g at the top. The wedge already removed that part
  of the hole, so it is added back: (1/s) ∫ segment(r, x) dx from r + g to r, and
  ∫ segment(r, x) dx = x r² acos(x/r) − r² √(r² − x²) + (r² − x²)^{3/2} / 3 + const.
  Both orders give the same solid.
- **combo.fillet_hole** (a vertical edge rounded to radius ρ, and a horizontal hole in the
  face beside it): the round removes (1 − π/4) ρ² c. For g < 0 the hole's disc crosses the
  line where the round begins; beyond that line the round has already removed material
  to a depth that rises from 0 to at most ρ − √(ρ² − g²). So the two features share at
  most segment(r, r + g) (ρ − √(ρ² − g²)), and the volume lies between the plain value
  and the plain value plus that: a proven enclosure, a fraction of the band wide.
- **combo.cross_holes** (two through holes at right angles in a block): V = block − hole 1
  − hole 2 + what the two holes share, which is the shared part of two cylinders as long
  as it lies inside the block. With the axes crossing that is 16 r³ / 3 for equal radii
  and the elliptic integral of isect.cyl_ratio otherwise; with equal radii and axes d
  apart it is the integral of isect.cyl_offset, which holds for every d below 2r. At
  d = 2r the holes touch at one point, and just below it they open a small window into
  each other. The area is given only for crossing axes (the hole walls less the shared
  surface, by the divergence identity under isect.cyl_ratio); otherwise an upper bound is
  used for the band.

## Feature chains

Each chain.* item applies several features one after another, so every step works on
faces an earlier step made. All the results are built from two shapes
(`cadexact/shapes.py`).

**Turned bodies.** A body of revolution about Z is a stack of pieces, each with radius
r(z) over a height:

- a cylinder, π r² h; a cone frustum, π h (r0² + r0 r1 + r1²) / 3, with side area
  π (r0 + r1) √(h² + (r0 − r1)²);
- a round on an outside corner, a piece of a torus with centre circle rc and tube ρ:
  r(u) = rc + √(ρ² − u²), u the height above the tube's centre. Its volume from u0 to u1
  is π [rc² Δu + 2 rc ∫√(ρ² − u²) du + ∫(ρ² − u²) du], with
  ∫√(ρ² − u²) du = (u √(ρ² − u²) + ρ² asin(u/ρ)) / 2 and ∫(ρ² − u²) du = ρ² u − u³/3;
  its area is 2π [rc ρ (asin(u1/ρ) − asin(u0/ρ)) + ρ Δu];
- a round in an inside corner, r(u) = rc − √(ρ² − u²): the same with the middle term of
  the volume and the last term of the area negated.

For a quarter turn on the rim of a cylinder of radius R this gives what blend.fillet_rim
removes, 2π [p² (R − p/2) − π p² (R − p)/4 − p³/3] (a square corner of side p less a
quarter disc, turned about the axis): call it rim(R, p).

**Pills.** An a × b × c block with its vertical edges rounded to ρ has plan area
a b − (4 − π) ρ². Rounding one end loop of its edges to r2 ≤ ρ removes, along the four
straight edges of total length 2 (a + b − 4ρ), a square corner less a quarter disc,
(1 − π/4) r2² per unit of length; and around the four corner arcs, which together make
one full turn about a corner's axis at radius ρ, exactly rim(ρ, r2). So
pill(a, b, c; ρ, r2) = (a b − (4 − π) ρ²) c − (1 − π/4) r2² · 2 (a + b − 4ρ) − rim(ρ, r2).
At r2 = ρ the corner pieces are eighths of a sphere.

**Hollowing.** A hollowing to walls t moves every kept face inward by t along its normal
and trims the moved faces against each other. For a convex body that is the set of points
at least t from every kept face. A round of radius ρ > t becomes a round of radius ρ − t
with the same centres; at t = ρ it shrinks to an edge, and for t > ρ the faces on either
side of it meet in a sharp edge. A plane moves parallel to itself; a cone of slope s
moves to the parallel cone, t √(1 + s²) further in at the same height.

- **chain.cup** (cylinder R × h; bottom rim rounded to ρ; hollowed to t, top removed).
  Outside: a quarter round with centre circle R − ρ, then a cylinder. Rounding first, the
  cavity is the same shape with ρ − t for ρ and R − t for R, standing on the floor at
  height t; for t ≥ ρ it is a plain cylinder π (R − t)² (h − t). Hollowing first, the
  cavity is always the plain cylinder; that order is admitted when the round clears the
  cavity's bottom corner, (ρ − t) √2 < ρ.
- **chain.chamfer_cap** (cylinder; top rim chamfered d1 on the top face and d2 down the
  side; hollowed to t, bottom removed). In the half plane (r, z) the chamfer is the line
  d2 r + d1 z = d2 (R − d1) + d1 h. Moved inward by t it is
  d2 r + d1 z = d2 (R − d1) + d1 h − t L, L = √(d1² + d2²). It meets the ceiling z = h − t
  at r = R − d1 + t (d1 − L)/d2 and the wall r = R − t at z = h − d2 + t (d2 − L)/d1, so
  the cavity is a cylinder with a smaller chamfer; the two meeting points coincide, and
  the chamfer is gone, at t = d1 d2 / (d1 + d2 − L). Hollowing first leaves a plain
  cylinder, admitted when the chamfer clears the cavity's corner, t (d1 + d2) > d1 d2.
  Only chamfers with a rational L are used (3-4-5 and the like), so the cavity's
  reference solid has rational sizes.
- **chain.cone_cap** (frustum, radius r0 − s z; top rim rounded to ρ; hollowed to t,
  bottom removed). With k = √(1 + s²), the round's tube centre is at height h − ρ and
  radius rc = r0 − s (h − ρ) − ρ k (distance ρ from the cone and from the top). It
  touches the cone at height h − ρ + ρ s/k, where the cone's normal (1, s)/k points, so
  the outside is a frustum up to there and then the round from u = ρ s/k to u = ρ.
  Rounding first, the cavity is the frustum r0 − t k − s z up to h − ρ + (ρ − t) s/k and
  then a round of radius ρ − t about the same centre circle; the two still meet tangent
  because both moved by t along the same normal. For t ≥ ρ, and when hollowing first, the
  cavity is the plain frustum up to z = h − t. Hollowing first is admitted when the
  cavity's corner, at radius r0 − t k − s (h − t), is closer than ρ to the tube's centre.
  Slopes with a rational k are used (0.225, 0.75).
- **chain.boss** (plate R0 × h0, boss r1 × h1; round ρ1 in the corner between them; round
  ρ2 on the boss's top rim; hole of diameter d down the axis; chamfer c on the hole's top
  rim). The corner round is an inside quarter round with centre circle r1 + ρ1 standing
  on the plate; it adds π∫(r1 + ρ1 − √(ρ1² − u²))² du − π r1² ρ1. The top round removes
  rim(r1, ρ2). The hole with its chamfer removes π (d/2)² (H − c) plus the frustum
  d/2 → d/2 + c over the height c, H = h0 + h1. None of the four touches another as
  long as h1 > ρ1 + ρ2, r1 + ρ1 ≤ R0 and d/2 + c ≤ r1 − ρ2, so the order does not matter.
- **chain.tray** (block; vertical edges rounded to ρ; hollowed to t, top removed; hole of
  radius r through the floor's middle). Round, hollow, drill: the cavity has plan area
  (a − 2t)(b − 2t) − (4 − π)(ρ − t)² (sharp corners for t ≥ ρ) and depth c − t, and the
  hole takes π r² t from the floor. Hollow, round, drill: the cavity is the plain block;
  admitted when (ρ − t) √2 < ρ. Drill, round, hollow: the hole's wall is a face of the
  body being hollowed, so a tube of outer radius r + t is left standing (as in
  combo.hole_shell): V = outside − π r² c − (cavity − π (r + t)² (c − t)).
- **chain.crown** (block; vertical edges rounded to ρ; top loop rounded to r2 ≤ ρ;
  hollowed to t, bottom removed). Outside: pill(a, b, c; ρ, r2). The outside is convex, so
  the cavity is its inward offset: pill(a − 2t, b − 2t, c − t; ρ − t, r2 − t), where a
  radius that would be negative is 0. (The pill is the block shrunk by r2 from the sides
  and the top, with corners ρ − r2, grown by a ball of radius r2; shrinking it by t undoes
  t of the growing and, past r2, shrinks the core.) With t ≥ ρ the cavity is the block
  (a − 2t)(b − 2t)(c − t), no round reaches it, and hollowing first gives the same solid;
  hollowing first is admitted only then.
- **chain.draft_tub** (block; four sides drafted by s about the bottom; hollowed to t,
  top removed). Outside: c (a b − s c (a + b) + 4 s² c²/3), as draft.box. Drafting first,
  the side x = s z moves to x = s z + t k, k = √(1 + s²), so the cavity at height z is
  (A − 2 s z)(B − 2 s z) with A = a − 2 t k, B = b − 2 t k, from z = t to c:
  A B (c − t) − s (A + B)(c² − t²) + 4 s² (c³ − t³)/3. Slopes with a rational k are used.
  Hollowing first, the cavity is the block (a − 2t)(b − 2t)(c − t) and the draft thins
  the walls to t − s c at the top. For s c > t the leaning faces are inside the cavity
  above z* = t/s: the walls end in a knife edge there, nothing is left above it, and the
  volume is the outside less (a − 2t)(b − 2t)(z* − t) and less the outside's own part
  above z*.
- **chain.pocket** (block; pocket wx × wy × p cut from the top; its vertical edges rounded
  to ρ; its floor loop rounded to r2 ≤ ρ; hole of radius rh through its floor's middle).
  The rounds are in inside corners, so the empty space is a pill upside down:
  V = a b c − pill(wx, wy, p; ρ, r2) − π rh² (c − p). The hole stays on the flat of the
  floor while rh ≤ min(wx, wy)/2 − r2, and then it does not matter whether it is drilled
  before or after.
- **chain.flange** (plate R0 × h0, boss r1 × h1; round ρ in the corner between them; n
  holes of radius rh through the plate on a circle of radius Rc, one drilled and the rest
  patterned). The corner round adds what it adds in chain.boss; each hole removes
  π rh² h0. The holes stay on the flat of the plate while Rc − rh ≥ r1 + ρ and
  Rc + rh < R0, and apart from each other while Rc sin(π/n) > rh, so neither the order
  nor the count changes the formula. The reference solid is written for n = 4, where the
  hole centres are rational.
- **chain.cone_boss** (plate; a cone frustum on it, radius rb at the plate shrinking by s
  per unit of height; round ρ1 in the corner; round ρ2 on the top rim; hole d down the
  axis). With k = √(1 + s²): the corner round's tube centre is at height ρ1 above the
  plate and at radius rc1 = rb − s ρ1 + ρ1 k, which is ρ1 outside the cone; it touches the
  plate below its centre (u = −ρ1) and the cone at u = −ρ1 s/k, so it is an inside round
  over that range: a quarter turn less the cone's angle atan s. The top round is the one of
  chain.cone_cap: centre circle rc2 = rb − s (h1 − ρ2) − ρ2 k at height ρ2 below the top,
  from u = ρ2 s/k to ρ2. Between them the cone runs from height ρ1 (1 − s/k) above the
  plate to ρ2 (1 − s/k) below the top. The hole removes π (d/2)² (h0 + h1) and stays on
  the top flat while d/2 ≤ rc2.
- **chain.mirror_tray** (an a × b × c block on X ≥ 0; its two vertical edges at X = a
  rounded to ρ; hollowed to t with the top and the face X = 0 removed; mirrored across
  X = 0 and joined). The half's cavity runs out through the face X = 0, so the joined
  body is the tray of chain.tray with length 2a and no hole:
  (2a b − (4 − π) ρ²) c − ((2a − 2t)(b − 2t) − (4 − π)(ρ − t)²)(c − t), sharp cavity
  corners for t ≥ ρ. Mirroring the solid block first, then rounding its four edges and
  hollowing, is the same solid. Hollowing and mirroring before rounding leaves the cavity
  a plain block, admitted when (ρ − t) √2 < ρ.

The chains' areas are exact for the turned bodies and for the drafted tub; the others
carry an upper bound for the band (the skin of the block plus the skin of each convex
hollow inside it), so their area is not scored.

## Intersections swept through a singular case

Each of these takes one surface pair and moves one number through the value at which the
intersection curve changes shape: it crosses itself, pinches, or shrinks to a point.

- **isect.cyl_angle** (two cylinders of radius r whose axes cross at an angle θ): a plane
  parallel to both axes at height z cuts each cylinder in a strip 2√(r² − z²) wide. Two
  strips of width w crossing at θ share a parallelogram of area w² / sin θ, so
  V = ∫ 4 (r² − z²) / sin θ dz over [−r, r] = 16 r³ / (3 sin θ). Every face of the common
  part lies on a cylinder whose axis passes through the origin, so the outward normal at a
  point p satisfies p·n = r, and the divergence theorem gives 3V = r A: A = 16 r² / sin θ.
  The sines and cosines are exact decimals: the real and imaginary parts of (3 + 4i)ⁿ / 5ⁿ.
- **isect.cyl_ratio** (radii a ≥ b, axes at right angles): the slice at height z is a
  rectangle 2√(a² − z²) by 2√(b² − z²), so V = 8 ∫ √((a² − z²)(b² − z²)) dz over [0, b].
  For a ≠ b this is an elliptic integral with no elementary closed form; it is given
  between proven bounds (see "Proven bounds" below). The integrand is concave: with
  u = √(a² − z²) and v = √(b² − z²),
  (uv)″ = (2 z² u² v² − a² v⁴ − b² u⁴) / (u³ v³), and a² v⁴ + b² u⁴ ≥ 2ab u² v² ≥ 2 z² u² v²
  because z ≤ b ≤ a.
  **Area.** The part of the wide cylinder inside the narrow one has area
  W = 8a ∫ √((b² − y²) / (a² − y²)) dy over [0, b]; the integrand is the square root of
  1 − (a² − b²) / (a² − y²), which is concave and positive, so it is concave too. On the
  wide cylinder p·n = a and on the narrow one p·n = b, so 3V = aW + bN and the narrow part
  is N = (3V − aW) / b. The shared surface is W + N; a cut removes from the first cylinder
  the part of it inside the second and adds the part of the second inside it.
- **isect.cyl_offset** (equal radii r, axes at right angles and d apart): measuring w from
  the plane midway between the axes, the slice is 2√(r² − (w + d/2)²) by
  2√(r² − (w − d/2)²), so V = 8 ∫ √((r² − (w + d/2)²)(r² − (w − d/2)²)) dw over
  [0, r − d/2]. Concave: with p = w + d/2, q = w − d/2 and u, v the two roots,
  (uv)″ = (2pq u² v² − r² (u⁴ + v⁴)) / (u³ v³); for q < 0 every term is negative, and for
  q ≥ 0, r² (u⁴ + v⁴) ≥ 2 r² u² v² ≥ 2pq u² v².
- **isect.viviani** (a sphere of radius a and a cylinder of radius a/2 through its axis,
  tangent to it inside at one point): over the disc of the cylinder the sphere's height is
  2√(a² − x² − y²); in polar coordinates about the sphere's centre the disc is
  ρ ≤ a cos φ, and V0 = (2π/3 − 8/9) a³. The two windows the cylinder cuts in the sphere
  have area (2π − 4) a² together, and the cylinder's wall inside the sphere 4 a²: the
  shared part has surface 2π a², and the bored sphere (2π + 8) a².
  **Moved by g.** Write f(x, y) for the sphere's height (zero outside it), ρ = a/2 and
  h = √(ρ² − y²). Moving the cylinder outward by g > 0 adds, for each y, the sliver
  ρ + h ≤ x ≤ ρ + h + g and removes the sliver ρ − h ≤ x ≤ ρ − h + g. On the circle,
  f(ρ ± h, y) = 2√(2ρ (ρ ∓ h)), and ∫ (f(ρ − h, y) − f(ρ + h, y)) dy over [−ρ, ρ] = (4/3) a².
  So to first order V changes by −(4/3) a² g. For x ≥ 0, f falls as x grows. Along the
  near sliver a² − x² − y² ≥ 2ρ², so f changes by at most (10/7) times the distance moved;
  along the far sliver, √P − √(P − δ) ≤ √δ gives a change of at most 2√(2ag + g²). Hence
  for g > 0

      V0 − (4/3) a² g − 2 a g √(2ag + g²)  ≤  V  ≤  V0 − (4/3) a² g + (20/7) g² (a + g),

  and for an inward move by t = −g > 0

      V0 + (4/3) a² t − (10/7) a t² − 2 a t √(2at)  ≤  V  ≤  V0 + (4/3) a² t + (10/7) a t².

- **isect.cone_ball** (a cone of half-angle α, apex at the centre of a sphere of radius R):
  while R is at most the cone's height h the shared part is a spherical sector,
  V = (2π/3) R³ (1 − cos α), with area π R² sin α (cone) + 2π R² (1 − cos α) (sphere). For
  h < R < slant length the base plane removes a cap of the sphere of height R − h:
  V = sector − π (R − h)² (2R + h) / 3. Beyond the slant length the cone is inside the sphere.
  The cones used have rational slant lengths (30, 40, 50).
- **isect.torus_plane** (a torus trimmed by a plane g below its crest): the tube's circle
  loses a segment of height g, whose centre of area stays R from the axis by symmetry, so by
  Pappus V = 2π² R r² − 2π R · segment(r, r − g). The lost arc and the new chord revolve
  into area 4π R r acos((r − g)/r) removed and 4π R √(2rg − g²) added.

## Tangent along a whole circle

Two surfaces of revolution on one axis meet in circles. When they are tangent the circles
come in a coincident pair: the intersection is one circle counted twice, and on either
side of that case it is nothing or two circles a hair apart. In a half-plane through the
axis each body is a plane figure, and every volume here is 2π times the first moment of
a figure about the axis (Pappus).

A fact used throughout: a segment cut from a disc of radius a by a chord with half-length
k has first moment (2/3) k³ about the line through the disc's centre parallel to the
chord. So its moment about the axis is (distance of the disc's centre from the axis)
× (its area) ± (2/3) k³ × (the cosine of the angle between the chord and the axis).

- **isect.sphere_torus** (a torus and a sphere of radius ρ with the same centre): in the
  half-plane the tube is a disc of radius r at distance R and the sphere a disc of
  radius ρ about the origin. Their circles cross on the line x = xc,
  xc = (ρ² − r² + R²) / 2R, with half-chord k = √(ρ² − xc²). The shared lens is a segment
  of the tube's disc (moment R · segment(r, R − xc) − (2/3) k³) and a segment of the
  sphere's disc (moment (2/3) k³, its centre being on the axis). The cubes cancel:
  V(shared) = 2π R · segment(r, R − xc). In the same way the part of the torus outside
  a sphere of radius near R + r is 2π R · segment(r, xc − R). Areas: the arc of the tube
  within the angle α of its inner equator revolves into 4π r (R α − k), within α of its
  outer equator into 4π r (R α + k), and the sphere's zone between the two circles is
  4π ρ k.
- **isect.torus_cyl** (a torus and a coaxial cylinder of radius c): the cylinder is the
  line x = c, at distance d from the tube's centre. The part of the torus beyond it is
  2π (R · segment(r, d) + (2/3) k³) and the part inside a cylinder near the inner equator
  2π (R · segment(r, d) − (2/3) k³), with k = √(r² − d²). At d = 0 the first is
  π² R r² + (4/3) π r³, the outer half of a torus. The cylinder's band inside the tube is
  4π c k.
- **isect.cone_inball** (a sphere centred on a cone's axis, D below the apex): the cone's
  side is a line through the apex at the half-angle α to the axis, and the sphere's
  centre is D sin α from it. A sphere of radius ρ0 = D sin α touches the side along a
  circle. One of radius ρ0 + g crosses it with half-chord k = √(ρ² − ρ0²), and the part
  outside the cone is a segment whose chord makes the angle α with the axis, so
  V(outside) = (4π/3) cos α · k³. The two circles are 2k cos α apart along the axis: the
  sphere's zone between them is 4π ρ k cos α, and the cone's band 4π ρ0 k cos α. Cut from
  the cone, the sphere leaves two bodies once g > 0: the ring it removes goes all the
  way round.
- **isect.ball_bore** (a sphere of radius R and a coaxial cylinder of radius c): the
  sphere stands out of the cylinder in a ring of half-height k = √(R² − c²) whose volume
  is (4/3) π k³ whatever R is (the napkin ring). Its faces are a zone of the sphere,
  4π R k, and a band of the cylinder, 4π c k.
- **isect.cone_cyl** (a cone of base radius r0 and height h, and a coaxial cylinder of
  radius c = r0 − g): the cone's radius is c at height z = h g / r0. The ring outside the
  cylinder has a right triangle for its section, g wide and h g / r0 high, whose centre
  of area is c + g/3 from the axis: V = π g (h g / r0) (r0 + 2c) / 3.
- **isect.villarceau** (a torus cut by a plane through its centre): the half turn about
  the line through the centre perpendicular to the axis and lying in the plane maps the
  torus to itself and swaps the two sides of the plane, so the plane halves the torus:
  V = π² R r², whatever the tilt. A plane tilted from the equator by the angle whose sine
  is r / R touches the torus at two points and meets it in two circles of radius R whose
  centres are r either side of the torus's centre. The cut face is the part of the plane
  inside exactly one of the two discs: 2 (π R² − lens(R, 2r)). Away from that tube radius
  the cut face has no closed form here and an upper bound is used for the band.

## Seams and poles

A program stores a round face with a seam, where its angle wraps, and a sphere with two
poles. Where they lie is the program's choice, so each cut here is made at 0°, 90°, 180°
and 270°, and swept through that direction. All of them are ordinary requests.

- **seam.slot_cyl**: in plan the slot removes the part of the disc with x ≥ 0 between
  y = g and y = g + w, of area strip(R, g + w) − strip(R, g), where
  strip(R, y) = (y √(R² − y²) + R² asin(y/R)) / 2 is ∫ √(R² − Y²) dY from 0 to y. The slot
  runs over half the height. Its surface: the round face loses an arc, and gains two walls,
  a back wall of width w and two flat ends of the plan area.
- **seam.pole_notch**: the notch is half of the cap cut by the plane at distance g from
  the axis (the plane through the axis halves it), so V = 4/3 π R³ − cap(R, R − g) / 2.
- **seam.torus_meridian** (a torus cut by a plane parallel to its axis and c from it,
  c < R − r): writing ρ for distance from the axis, the section's area is
  4 ∫ √(r² − (ρ − R)²) · ρ / √(ρ² − c²) dρ over [R − r, R + r]. The last factor is 1 at
  c = 0, where the section is two discs of area 2π r², and at most 1 / √(1 − c²/(R − r)²)
  ≤ 1 / (1 − c²/(R − r)²). The slab between the planes at 0 and g is the integral of the
  section over c, so 2π r² g ≤ slab ≤ 2π r² g / (1 − g²/(R − r)²), and the kept part is
  half the torus plus or minus the slab.

## Sketched features

A profile lies in a plane given by a point, an x direction and a normal; its y direction
is normal × x. The solids are the ones above, reached through a sketch.

- **sketch.extrude, extrude_on, pocket_floor**: a prism is profile area × height, with
  walls of perimeter × height. A boss or pocket whose wall lies in a side face of the
  block adds no wall there (and a pocket open to a side removes that strip of the side
  face). A pocket as deep as the block, or deeper, is a hole through.
- **sketch.taper** (walls leaning in by a slope s): at height z an A × B rectangle has
  shrunk to (A − 2sz)(B − 2sz), so
  V = A B h − s (A + B) h² + 4 s² h³ / 3 and ∫ z dV = A B h² / 2 − 2 s (A + B) h³ / 3 + s² h⁴.
  A disc gives a frustum. The height is a / 2s, where a profile of width a closes; the
  profile is a + g wide, so the top is g wide. For g < 0 the walls cross below the top
  and no solid has them.
- **sketch.revolve** (Pappus): a profile of area A whose centre is ρ from the axis, turned
  through θ, has volume θ ρ A; the swept faces are θ × (each edge's length × its
  distance), plus the two flat ends when θ is short of a full turn. A turn of θ leaves a
  wedge whose widest chord is at most r θ, and one of 360° − θ leaves a slit that wide:
  that chord against the tolerance decides the class.
- **sketch.revolve_axis** (inner edge g from the axis): rectangle w × h:
  π ((g + w)² − g²) h. Right triangle: π w h (g + w/3), the centre of the triangle being
  g + w/3 out. Half disc of radius w: π² w² g + 4/3 π w³, the half disc's centre being
  g + 4w/3π out. At g = 0 these are the cylinder, the cone and the ball; the edge on the
  axis sweeps no face.
- **sketch.sweep, sweep_bend** (Pappus again): a section kept square to a path of lines
  and tangent arcs sweeps area × path length, with a skin of perimeter × length, provided
  no arc is tighter than the section's half-width. That holds for a disc and for a square
  alike, because the section's centre is on the path. A closed path has no end faces. In
  sweep_bend the inside of the bend has radius g: at g = 0 it is a point, and for g < 0
  the section passes through material it has already swept.
- **sketch.loft** (straight lines between two sections): a rectangle to a smaller one, e
  in on each side, is the tapered block above with s = e/h; a rectangle to itself moved
  sideways is a sheared block (same volume, by Cavalieri); circles give the frustum; a
  circle to itself moved sideways is an oblique cylinder, volume π r² h by Cavalieri, with
  a wall that has no closed-form area here (an upper bound 2π r √(h² + e²) is used for the
  band); a section to a point is a pyramid or a cone, a third of base × height.
- **sketch.loft_top**: the frustum with a top of side g.

New parameter sets in 0.7.0, by the formulas above: sketch.extrude, a right triangle with
legs 80 and 5 extruded 3 up and 7 down (2000; hypotenuse √6425), and an L 10 × 90
extruded 40; sketch.extrude_on, a boss over the whole top 5 high (the block made 30 tall),
a pocket 15 × 10 × 8 at a corner (open to two side faces), a boss 20 × 15 × 15 flush with
two side faces at a corner, and a channel 10 wide and 10 deep across the top (open to both
side faces); sketch.pocket_floor, a 30 × 80 × 6 plate with a floor 0.5 thick under its
pocket (built at size 1 only: g is not scaled, so a smaller copy would be another part);
sketch.sweep, a U of radius 5 whose legs, bent round a radius of 5.5, pass 1 apart, and a
tube of radius 4 and wall 0.5 round a bend of radius 5; sketch.loft, a 10 × 40 rectangle
moved 30 sideways over a height of 8 (3200 by Cavalieri); sketch.loft_top, a frustum 10
across and 40 high with a top 0.05 across, one 50 across and 5 high with a top 0.01
across, and one 20 across and 30 high with a top 0.000005 across: half the tolerance, so
subtol, as the rungs of the ladder below τ are.

## Sheets

A sheet has no volume; every surface.* item ends in a solid made from sheets
(`cadexact/fam_surface.py`).

**Thickening.** The solid made by thickening a sheet S by t is the set the normal
segments sweep, {p + s n(p) : p in S, s0 <= s <= s1}, with s1 - s0 = t (s0 = 0 outward,
s1 = 0 inward, s0 = -t/2 both sides). When the segments do not cross (t below every radius
of curvature on the side they go to), the map (p, s) -> p + s n is one to one and its
Jacobian is (1 - s k1)(1 - s k2) with k1, k2 the principal curvatures (positive where the
surface bends away from n). So V = ∫_S ∫ (1 - s k1)(1 - s k2) ds dA, Steiner's formula,
exact for the surfaces used here:

- **plane**: V = A t. The sides are the normal-swept boundary: perimeter × t, so the
  area is 2A + perimeter × t. A strip swept from an open line, a rectangle and a disc
  filling a loop, a lofted trapezoid (the line (0,0,0)–(a,0,0) to the line
  (e,3k,4k)–(a−e,3k,4k) is a flat trapezoid of height 5k, area (2a − 2e) 5k / 2, its
  slanted sides √(e² + 25k²), rational for e = 15, k = 4) are all this.
- **cylinder** of radius r and length h, offsets s0..s1 away from the axis:
  V = π((r + s1)² − (r + s0)²) h; area 2π(2r + s0 + s1) h + two end rings. A quarter of
  the wall gives a quarter of each. A wall extended by d along the arc spans the angle
  θ = π/2 + d/r, so V = θ/2 ((r + s1)² − (r + s0)²) h: d/r is rational, so V is c0 + c1 π.
- **cone** (Pappus). The meridian of a cone's wall from radius r0 at z = 0 to r1 at
  z = h with (r0 − r1)/h = 3/4 is a segment of length L = 5(r0 − r1)/3 with unit normal
  n = (4/5, 3/5) away from the axis. The thickened section is the rectangle
  {P(u) + s n : 0 <= u <= L, s0 <= s <= s1}, of area L (s1 − s0) and centroid
  (r0 + r1)/2 + (4/5)(s0 + s1)/2 from the axis, so
  V = 2π L (s1 − s0) ((r0 + r1)/2 + 2(s0 + s1)/5).
  Its faces are the two offset cones, π(r0 + r1 + 8s/5) L for s = s0, s1, and at each end
  the normal segment turned about the axis, a cone ring of slant s1 − s0 and mean radius
  r + 2(s0 + s1)/5: π(2r + 4(s0 + s1)/5)(s1 − s0). The same rectangle bounds the
  reference solid (`turned` in fam_surface.py intersects the four regions its edges
  bound, each turned).
- **sphere** cap of radius R, polar angle α (cos α = 0 for half a ball, 4/5 for the
  3-4-5 cap): the normal segments are radial, so the solid is the spherical shell between
  R + s0 and R + s1 inside the cone of half-angle α: V = Ω/3 ((R + s1)³ − (R + s0)³),
  Ω = 2π(1 − cos α). Area: Ω((R + s0)² + (R + s1)²) for the two caps and the swept rim, a
  cone ring π sin α ((R + s1)² − (R + s0)²) (flat for the half ball).
- **torus** pieces and tube walls swept along lines and arcs (Pappus): the section is the
  ring between r + s0 and r + s1 about the path, its centroid on the path, so
  V = π((r + s1)² − (r + s0)²) × path length, valid while the path's tightest arc is at
  least r + s1. surface.sweep_bend sets that arc to r + t + g: at g = 0 the outer surface
  closes to a point on the turn's axis (degenerate).
- **a wall swept from a line and a quarter turn** (sheet_extrude of an open path, or a
  segment swept along it): the straight part is a box l × t × h, the turn a quarter of a
  ring, so V = l t h + π((ro)² − (ri)²) h / 4 with ri, ro = r − t, r toward the turn's
  centre or r, r + t away from it. The two are tangent where they meet.

**thicken_axis.** The corpus's thickening is the union of the sheet's normal segments of
length t on the side asked (adapters/README.md, `thicken`); the three cases below are that
one rule. Inward by t = r − g: V = π(r² − g²) h. At g = 0 the segments end on the axis and
their union is the whole cylinder, π r² h (degenerate: must build). For g < 0 each segment,
r + |g| long, runs from the wall through the axis and ends inside the cylinder, so the
union is still the whole cylinder; but the offset surface passes through itself, and a
program that refuses has a defensible reading too. No item there is `invalid` (a solid
answer exists): every g < 0 is a `convention`, the full cylinder recorded and not scored.

**loft_tip.** Circles r0 = g + 3k at z = 0 and g at z = 4k: the cone wall above with
r1 = g, thickened outward. At g = 0 the top circle is a point (an apex), the section
rectangle touches the axis at one corner, and V = 2π L t (r0/2 + 2t/5) still holds for
the set the normal segments sweep. That set has a conical dent above the apex, where the
wall has no normal; a program may instead fill it with the points within t of the apex
whose direction from it lies in the cone of the wall's normals there (polar angle up to
arccos(3/5)), a ball sector of (2π/3) t³ (1 − 3/5). Both are readings of a thickening at
a point without a normal, so the g = 0 item is `convention` (recorded, not scored), with
the filled value as the trap `rolled apex`.

**Stitching.** Sheets that share their edges bound the solid they enclose: a block
(a b c), a cylinder (π r² h), a frustum (π h (r0² + r0 r1 + r1²)/3, slant 5(r0 − r1)/3),
half a ball (2π R³/3, area 3π R²), a quarter torus with its two end discs (Pappus:
π r² × π R/2). **stitch_gap** lifts the top disc by g: at g = 0 the sheets close;
for 0 < g <= τ the gap is under the tolerance, and a program may sew it (the cylinder) or
leave it open (no solid: `snapped` with no body); for g > τ no sheet meets the wall's top
edge, nothing is enclosed, and the class is `empty`.

**Trimming.** A square cut by a cylinder's wall of radius r about its centre keeps a disc
(π r²); a cylinder's wall cut by z = 0 and z = h, with those planes cut by the wall, closes
a cylinder. With the top plane z = h + 3x/4 instead, the wall's height at angle φ is
h + (3/4) r cos φ, so V = π r² h (the mean height), the wall's area is 2π r h, and the top
is an ellipse of semi-axes r and 5r/4 (the plane's slope is 3/4, its secant 5/4), area
(5/4)π r². Six rectangles grown past their edges and cut by their neighbours' planes keep
a block's faces. **trim_reach**: a square of side a and a circle of radius ρ = a/2 − g
about its centre. For g >= 0 the kept piece is the disc, π ρ²; at g = 0 the circle
touches the four sides. For g < 0 the circle crosses each side, and the piece is the disc
less four segments beyond the lines at distance a/2: π ρ² − 4 seg(ρ, a/2) (seg as in
"Building blocks"); its boundary is four chords 2√(ρ² − a²/4) and four arcs, together
2π ρ − 8 ρ acos(a / 2ρ). Thickened by t: V = area × t.

**Extending.** A plane extended by d past an edge adds d × the edge's length; a cylinder
past its end circle grows to height h + d; a cone's wall past its bottom circle by d
along the slant (3-4-5) reaches radius r0 + 3d/5 at z = −4d/5, a frustum again.

**Offsetting.** The offset of a plane, a cylinder, a cone or a sphere by d is the same
kind of surface, d further out: a plane moved by d; a cylinder of radius r + d; a cone
with the same slope, every point moved d along (4/5, 3/5); a sphere of radius R + d. With
closing sheets along the normal segments of the edges (lofted walls, flat rings, cone
rings), the stitched solid is the thickened solid above with t = d. **offset_axis**: an
inward offset by r − g leaves a wall of radius g, V = π(r² − g²) h. At g = 0 the offset is
a line, not a sheet, and below it the offset passes through the axis; but there the rings
are whole discs, which close the wall into a cylinder (π r² h) with or without the offset
sheet, so the stitched solid cannot tell a refused offset from a sheet left loose. Those
items (g <= 0) are `convention`: recorded, not scored.

**New parameter sets in 0.7.0**, by the formulas above (g, where a family has it, is not
scaled, so each new rung is valid at every size): thicken_axis, r 4, h 60, g 0.02;
stitch_gap, r 30 and h 4 closed (g = 0), r 2 and h 60 with a gap of 0.000005 (subtol), r 15
and h 15 with a gap of 0.05 (empty); loft, a cone's wall from radius 40 to 4 over 48,
thickened 1 half on each side, and the trapezoid a = 50, e = 12, k = 1 (slant
√(144 + 25) = 13) thickened 0.5 inward; loft_tip, k 10 and t 1 to a circle of radius 0.5,
k 2 and t 3 to one of 0.000005 (subtol), k 8 and t 0.5 to the point (convention); sweep, a U
of radius 3 along legs of 10 round a turn of radius 4, thickened 0.5 outward (its legs' outer
walls pass 1 apart and the bend is 0.5 inside), and a band of radius 5 and height 40
thickened 1; sweep_bend, r 10 and t 1 with g 0.01, r 2 and t 4 with g 0.00001 (subtol),
r 8 and t 0.5 with g 0 (degenerate); trim, a disc of radius 30 thickened 0.5 (the square
120 across), a cylinder of radius 4 and height 50 (the wall 1 past each plane), a column
10 × 10 × 80 from sheets grown by 0.5; extend, a 20 × 80 strip extended 60 past x = 20,
a wall of radius 25 and height 5 extended 40, a cone's wall from radius 30 to 6 over 32
extended 10 down the slant (radius 36 at z = −8); offset, a 10 × 90 rectangle offset 2, a
cone's wall from 50 to 2 over 64 offset 1, half a ball of radius 5 offset 20; offset_axis,
r 25 and h 4 with g 0.01, r 2 and h 50 with g 0.000005 (subtol).

**Not used.** Fill patches with tangency or curvature conditions (the surface is not
unique); continuity or fairness (not a volume).

## Holes and direct edits

- **feature.hole**: the removed tool is a cylinder π r² t, plus a 90° drill point
  π r³ / 3 (a cone as deep as its radius), plus for a counterbore the ring
  π (R² − r²) e, or for a 90° countersink the frustum from r to R, R − r deep, less the
  cylinder it replaces: π k (R² + R r + r²) / 3 − π r² k with k = R − r. The area gains
  the bore's wall 2π r t (less the two openings π r² each for a through hole), the drill
  point's cone π r² √2 less the floor π r² it replaces, the counterbore's wall
  2π (R − r) e, or the countersink's cone π (R + r) k √2 less the bore wall 2π r k and the
  ring π (R² − r²) of the top face it takes. 0.7.0 adds a countersink of diameter 16 on a
  bore of 6 through a plate 6 thick: the cone is 5 deep and leaves 1 of straight bore.
- **feature.hole_limit**: the same formulas where one length is g: a floor g thick (at 0
  and below, a through hole), a countersink g wider than the hole in radius (at 0, a
  plain hole), a counterbore that stops g above the bottom (at 0, a wider plain hole).
- **edit.scale**: a stretch by (sx, sy, sz) multiplies every volume by sx sy sz and
  carries the centre of mass with it. Area has a closed form only for some: a block; a
  cylinder or cone stretched equally across its axis; a sphere stretched along one axis
  to a prolate spheroid, 2π a² + 2π a c asin(e)/e with e = √(1 − a²/c²), when e is
  rational. Otherwise the band uses the upper bound (original area) × (the two largest
  factors).
- **edit.vertex_chamfer**: the corner cut off is a tetrahedron with three edges d1, d2, d3
  at right angles: d1 d2 d3 / 6. It removes three right triangles of the faces and adds
  the triangle √(d1² d2² + d2² d3² + d3² d1²) / 2. New in 0.7.0: a 20 × 30 × 80 column with
  d1 19, d2 2 and g 0.5 (d3 = 79.5 at size 1; g is not scaled).
- **edit.delete_face**: the faces of one feature are deleted and the neighbours extended
  to close the gap; the result is the body before the feature. A side of a plain block
  has no neighbours that can close it: there is no answer, and a refusal is right.
- **edit.move_face**: a through hole moved by its wall is the same hole somewhere else;
  the values are those of contact.wall at the same g.

## File round trips

**io.step** takes 38 bodies from the families above with their expected values unchanged.
Writing a body to a file and reading it back is the identity, so nothing new is derived.

## Moments of inertia

For a body of density 1, S is the matrix of second moments about the centre of mass,
S_ij = ∫ x_i x_j dV. The moments of inertia are ixx = S_yy + S_zz, iyy = S_zz + S_xx,
izz = S_xx + S_yy, and the corpus gives the products as the integrals themselves,
pxy = S_xy and so on (the off-diagonal entries of the usual inertia tensor are their
negatives). Each body is a sum or difference of pieces:

| piece | S about its own centre (diagonal unless stated) |
|---|---|
| block a × b × c | V a²/12, V b²/12, V c²/12 |
| cylinder r, h along z | V r²/4, V r²/4, V h²/12 |
| ball r | V r²/5 each |
| ellipsoid a, b, c | V a²/5, V b²/5, V c²/5 |
| half ball r, flat side down | V r²/5, V r²/5, 19 V r²/320, centre 3r/8 up |
| torus R, r about z | V (4R² + 3r²)/8 twice, V r²/4 |
| frustum r0, r1, h along z | across: π h (r0⁴ + r0³ r1 + r0² r1² + r0 r1³ + r1⁴)/20; along: π h³ (r0² + 3 r0 r1 + 6 r1²)/30 about the base, less V zc² |
| prism on a right triangle with legs p, w, height h | V p²/18, V w²/18, V h²/12, and S_xy = −V p w/36 |

Pieces are combined by the parallel-axis rule: about the origin a piece contributes
±(S + V c cᵀ), with c its centre; the sum, less V c cᵀ for the whole body, is S about the
body's own centre. A placement by a rotation M turns S into M S Mᵀ and a translation
leaves it unchanged, so the trace ixx + iyy + izz is the same in every placement.
`cadexact.verify` integrates the second moments of each reference solid numerically and
compares all six numbers in every placement.

## Two bodies

Two bodies that are never joined, g apart. The expected volume is the sum of the two.
For g > 0 they share nothing and the shortest distance between them is g; for g ≤ 0 the
distance is 0 and the shared volume is:

- **asm.balls**: the lens of two spheres (bool.lens).
- **asm.pin** (a pin g smaller in radius than its hole): for g < 0 a sleeve,
  π ((r − g)² − r²) × the block's height.
- **asm.rods** (parallel cylinders, axes 2r + g apart): lens(r, 2r + g) × length.
- **asm.plates**: a b |g|.
- **asm.ball_plate**: the cap of height −g.
- **asm.rod_plate**: the circular segment at distance r + g from the axis × length.
- **asm.socket** (a ball of radius R − g in a spherical void of radius R, same centre):
  the two spheres are g apart at every point; for g < 0 the ball overlaps the block in
  the shell 4/3 π ((R − g)³ − R³).
- **asm.links** (two rings of centre radius R and tube radius r, at right angles, each
  through the other's centre): a point of the second centre circle is
  (R + R cos t, 0, R sin t); it is R(1 + cos t) from the first ring's axis and R sin t
  above its plane, so its distance to the first centre circle is
  √(R² cos² t + R² sin² t) = R, for every t. The tubes are therefore R − 2r apart along a
  whole closed curve. The family only has g = R − 2r ≥ 0.

The shared volume is checked as a solid of its own on the deepest steps; the shortest
distances are derived here by hand only.

## Questions asked of a finished body

The bodies (query.*) are a 60 × 40 × 25 block with a through hole of radius 8 at
(30, 20) (volume 60000 − 1600π, area 9800 + 272π), a cylinder r 10 h 60, a tube r 10
bored to 6, h 30 (1920π, 1088π), a ball r 20 and a torus R 20 r 5 (1000π², 400π²).

- **contains**: each point's place is decided in the generator by the body's own
  equations, in exact arithmetic (min of the six slab inequalities and
  (x − 30)² + (y − 20)² − 64 for the block; 400 − |p|² for the ball;
  25 − ((ρ − 20)² + z²) with ρ² a perfect square for the torus). The ladders put a point
  at signed distance d from a face, the hole's wall (along x from its axis: 38 + d) and
  the ball (along the 3-4-5 direction: (12 − 3d/5, 16 − 4d/5, 0), |p| = 20 − d). The
  corpus's tolerance says points within τ may be treated as one, so for 0 < |d| ≤ τ the
  answer "on" and the true side are both right: the value ±1/2 with a band of 1/2 holds
  exactly those two of {−1, 0, 1}.
- **distance**: to a face, the difference of coordinates (30); to an edge, the point
  (70, 50, 12.5) projects to (60, 40, 12.5), √(10² + 10²) = √200; from the hole's axis,
  the radius 8 (the top and bottom faces are farther: √(8² + 12.5²)); a point at radial
  distance 50 from a cylinder of radius 10, inside its height: 40; (24, 32, 0) from a
  ball of radius 20: 40 − 20; a torus's centre from the torus: R − r = 15, on the whole
  inner equator. Band: one surface moved by τ moves the distance by τ, plus 1e-9 of the
  body's size.
- **section**: the block at z = 10, 2400 − 64π; the block at x = 30 through the hole's
  axis, 40 × 25 less the hole's 16 × 25, in two pieces: 600; the cylinder cut by the plane
  through (0, 0, 30) with unit normal (0, −3/5, 4/5): the section is an ellipse with semi
  axes r and r / cos θ, cos θ = 4/5, so π r² × 5/4 = 125π (z stays in 22.5 … 37.5, inside
  the cylinder's height); the tube at z = 15, π (10² − 6²); the ball at z = 12, a disc of
  radius √(400 − 144) = 16; the torus by y = 0, two discs of radius 5. Band: every face
  moved by τ moves the outline by at most τ / cos 60° in the plane, so the area by at most
  2τ × the outline's length (the ellipse's is bounded by 2π × its semi-major axis), plus
  1e-9 of the size squared. verify.py checks each area by integrating chords across the
  plane, and each distance by rays from the point, to 1% (the torus distance by hand only).
- **edge_length**: a block edge, 60; the hole's rim, 2π 8; the cylinder's rim, 2π 10.
  Band 8τ (a circle's radius moved by τ changes its length by 2πτ) plus 1e-9 of the size.
  An open arc is not asked: a kernel may split it where its surface's seam crosses it
  (SolidCraft 0.64.0 puts a cut cylinder's seam at 35°, so the quarter arc of a corner
  round came back as two edges of 9.58 and 6.13), and one piece's length says nothing
  about the body.

New designs in 0.7.0. More bodies of the same steps: an 80 × 50 × 4 plate with holes of
radius 3 at (20, 25) and 7 at (55, 25) (16000 − 232π; area 9040 − 2π (9 + 49) + 2π (3 + 7)
4 = 9040 − 36π); a disc r 30 h 2 (1800π; 2π 900 + 2π 30 · 2 = 1920π); a rod r 1 h 100
(100π; 202π); a 40 × 40 × 20 block with a through hole of radius 4 and a counterbore of
radius 9, 5 deep (32000 − π (16 · 15 + 81 · 5) = 32000 − 645π; area 6400 less the mouths
16π and 81π, plus the walls 2π 4 · 15 and 2π 9 · 5 and the floor π (81 − 16): 6400 +
178π); a tube r 20 bored to 19.5, h 10 (197.5π; 2π 19.75 + 2π 39.5 · 10 = 829.5π); a
30 × 20 × 10 block with a slot from (10, 0, 4) to (20, 20, 10) (a U of area 240 drawn
20: 4800; 2 · 240 + 92 · 20 = 2320).
- **distance**: to a corner from (62, 43, 31), √(2² + 3² + 6²) = 7; inside the hole 5 from
  its axis, 8 − 5 = 3; from the hole's axis 6 above the top, √(8² + 6²) = 10 to the rim;
  (−8, 20, 31) to the edge x = 0, z = 25, √(8² + 6²) = 10; above the cylinder's end and
  inside its radius, 70 − 60; (10.8, 14.4, 66), 18 from the axis, √(8² + 6²) = 10 to the
  rim; the tube's axis at mid-height, 6 to the bore; 8 above the tube on its axis,
  √(6² + 8²) = 10 to the bore's rim; 25 from the axis, 25 − 10; (30, 40, 120) and
  (12, 16, 15), 130 − 20 and 25 − 20 from the ball; (0, 0, 15), √(20² + 15²) − 5 = 20 from
  the torus (the whole tube circle is nearest); (4.8, 6.4, 9), 8 from the axis,
  √(12² + 9²) − 5 = 10; (36, 0, 12), √(16² + 12²) − 5 = 15.
- **section**: the block at y = 20 through the hole's axis, (60 − 16) × 25 = 1100; at
  x = 25.2, 4.8 from the axis, the hole's chord is 2 √(64 − 23.04) = 12.8: (40 − 12.8) ×
  25 = 680; upright through the axis with normal (3/5, 4/5, 0), the line across the
  60 × 40 rectangle is 200/3 long (it leaves through y = 0 and y = 40): (200/3 − 16) × 25
  = 3800/3; through (30, 20, 12.5) with normal (0, 7/25, 24/25), the plane leaves the block
  through x = 0 and x = 60 only (z runs from 18.3 to 6.7), a rectangle 60 × 40 · 25/24 =
  2500 less the hole's ellipse π 64 · 25/24 = 200π/3; the cylinder through its axis, 20 ×
  60, and 6 off it, 2 √(100 − 36) × 60 = 960; at z = 30, 100π; through (0, 0, 30) with
  normal (0, −7/25, 24/25), the ellipse π 100 · 25/24 = 625π/6 (z within 27.1 … 32.9);
  the tube through its axis, two 4 × 30 strips, 240; with normal (0, −3/5, 4/5) through
  (0, 0, 15), the elliptic annulus π (100 − 36) · 5/4 = 80π (z within 7.5 … 22.5); the
  ball by the plane 12 from its centre with normal (0.36, 0.48, 0.8), a disc of radius 16,
  256π; through its centre, 400π; at z = −18, a disc of radius √(400 − 324), 76π; the
  tube by x = 8, which misses the bore (8 > 6): a strip 2 √(100 − 64) = 12 wide, 12 × 30 =
  360. (A torus is cut only through its axis: verify.py integrates a torus along its axis
  alone.)
- **edge_length**: block edges along Y (40) and Z (25); the plate's rims, 2π 3 and 2π 7,
  an upright edge 4, edges 80 and 50; the disc's rim 2π 30; the rod's 2π 1; the
  counterbore's rim 2π 9 and the circle where the hole meets its floor, 2π 4; the tube's
  inner and outer rims, 2π 6 and 2π 10; the thin tube's, 2π 19.5 and 2π 20 (0.5 apart, so
  their margins are 0.4); the slot's floor edge 20 and its upright edge 6. Each circle is
  picked 216.87° round from +X (cos −4/5, sin −3/5), far from the seams at 0° and 35°.

tests/test_floor.py answers each new question again from the reference solid: a distance
as the nearest of the points where lines along X, Y and Z cross the boundary, over a box
that shrinks about the nearest point; a section's area by a lattice of a million points
on the plane, each tested by the line along the normal; an edge's length by finding the
edge (an axis line along which the points just off it split 1 : 3, followed to where that
ends, or a circle fitted to where lines cross the wall beside the pick and found again on
72 lines out from its centre).

## Topology counts

Every topo.* body is one solid. Voids: the hollowed block (shell, nothing removed) has
one closed inner shell; the block with two balls cut wholly inside it has two.

The genus of a compact orientable surface is fixed by its Euler characteristic,
χ = 2 − 2G, and a solid's boundary surfaces together satisfy Σ χ = 2 (S − G) with S the
number of shells and G the total genus. A solid that is a ball with tunnels drilled along
a properly embedded tree T (edges unknotted, every leaf on the outer surface) is a
handlebody: removing a regular neighbourhood of a tree with k leaves on the boundary
sphere removes k discs from the sphere and adds a tube for each edge of T. The
neighbourhood of T is a ball, glued to the outside along k discs, so the complement is a
ball with k − 1 handles: G = k − 1. (By Euler characteristic: the complement's
boundary is the sphere less k discs, χ = 2 − k, joined along k circles to the boundary of
T's neighbourhood less the same k discs, a sphere less k discs, χ = 2 − k; circles add
nothing, so χ = 4 − 2k = 2 − 2G and G = k − 1.)

- topo.holes: n separate straight holes are n trees with two leaves each; the
  neighbourhoods are disjoint, so the genera add: G = n.
- topo.torus: the boundary is a torus, G = 1 (χ = 0).
- topo.cross_holes, e = 0: the two holes' axes meet at (30, 20, 12.5), so the tunnels
  form one tree with four leaves (the four mouths on the top, bottom, left and right
  faces) and one vertex of degree four: G = 4 − 1 = 3. With e = 12 the holes are 2 apart
  (12 − 5 − 5), two trees of two leaves each: G = 2. A check on an actual cell structure
  (what FreeCAD and SolidCraft report for e = 0): V − E + F − (L − F) = −4 = 2 (1 − 3).
- topo.void: a sealed void's shell is a sphere, G = 0 for each shell, χ = 2 each.
- topo.membrane: two blind holes of depth (25 + g) / 2 from opposite faces leave a disc
  of thickness −g between them for g < 0 (each hole is a dent: G = 0) and meet for g ≥ 0
  (one straight tunnel: G = 1; at g = 0 the floors coincide and vanish). Volume:
  60000 − 64π (25 + g) for g < 0, 60000 − 1600π for g ≥ 0; area
  9800 + 16π (25 + g) and 9800 + 272π.

The counts are integers with a band of 1/2. On the two membrane rungs with −τ ≤ g < 0
either genus is right: the value 1/2 with a band of 1/2.

New designs in 0.7.0, by the same rules:
- topo.holes: blocks a × b × c with separate straight through holes along X, Y or Z, none
  meeting another (parallel ones farther apart than their two radii, crossed ones whose
  axes pass farther apart than their two radii): G = the number of holes; volume
  abc − Σ π r² L, area 2(ab + bc + ca) + Σ (2π r L − 2π r²), L each hole's length.
  Seventeen sets: a hole of radius 0.5; one leaving walls of 1; grids of 4, 9 and 12;
  a row of 6; three along X; two along Y; one along each axis; unequal radii; a web of 1
  between two holes; walls of 0.5 beside one; a bore 200 long; 10 in a plate 2 thick;
  four corner holes and one across; a bore of 15 with two pins of 1.5 that pass it 1
  away; two holes 150 long in a column 12 wide.
- topo.void: every void is a ball or a box cut wholly inside the body, or the inside of
  a shell with no face removed; the voids do not meet. Each void's shell is a sphere,
  G = 0; voids = their number. Volume: the body's less each void's; area: the body's plus
  each void's. A shell of wall t on a × b × c leaves (a − 2t)(b − 2t)(c − 2t) hollow; on
  a ball of radius R, a ball of radius R − t. Eighteen sets: shells of 0.5 (a 50 cube),
  4, 1 (200 long and 100 × 100 × 3) and 2 (a ball of 20); a ball of 10 cut off-centre
  from a ball of 25; a cube of 10 cut from a ball of 10; one, three, four and six balls
  in blocks, one of radius 0.5, one leaving walls of 0.5, two 0.5 apart; box voids, one
  and two; a ball and a box; a ball of 2 in a bar 300 long.
- topo.torus: nineteen more proportions R / r: 1.05, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3,
  3.25, 3.5, 5, 6, 8, 10, 12, 20, 37.5, 80 and 100; volume 2π² R r², area 4π² R r, G = 1.
- topo.cross_holes: holes along X, Y and Z of equal radius r whose axes meet: two of them
  share a Steinmetz solid, 16 r³ / 3; three meeting in one point share pairwise 16 r³ / 3
  each and all together 8 (2 − √2) r³, so their union is π r² (L1 + L2 + L3) − 8√2 r³.
  Each group of holes that meet is one tree, its leaves the mouths: k holes, 2k leaves,
  G = 2k − 1, and the groups add. Two crossings that share a hole are apart (the other two
  holes do not meet), so nothing lies in all three. Holes that do not meet are as in
  topo.holes. The crossing sets keep the family's upper bound on the area (the block's
  area plus every wall uncut); the sets with no crossing have the exact area. Eighteen
  sets: six crossing pairs (on Z and X, Z and Y, X and Y; radius 2 to 12; walls of 1;
  a hole 200 long), four triples (a 60 cube, an 80 × 50 × 40 block, radius 1, a block 20
  thick), five pairs that pass (gaps of 1 to 21, unequal radii), three holes that pass,
  a crossing pair and a hole that passes both (G = 3 + 1), a hole crossed by two (G = 5).
- topo.membrane: a block a × b × c with a hole of radius r1 from the bottom, (c + g) / 2 +
  s deep, and one of radius r2 from the top, (c + g) / 2 − s deep, both on one axis. For
  g < 0: volume abc − π (r1² d1 + r2² d2), area 2(ab + bc + ca) + 2π (r1 d1 + r2 d2) (the
  mouths and the floors cancel), G = 0. For g ≥ 0, with (R, D) the wider hole's radius
  and depth and ρ the narrower one's radius: the narrower runs on through the wider's
  floor, so the hole is the wider to depth D and the narrower for the rest, c − D: volume
  abc − π (R² D + ρ² (c − D)), area 2(ab + bc + ca) + 2π R D + 2π ρ (c − D) − 2π ρ² (the
  mouths π R² and π ρ², the step π (R² − ρ²)), G = 1. Eleven sets: g = ±0.000005,
  −0.000001 and 0.00001 (sub-tolerance), 0 with a stepped hole and 0 with the holes
  meeting off the middle (degenerate), −0.01 stepped, 0.01 stepped and off the middle,
  −2, 5 stepped, and −0.00002 (just past the tolerance).
The counts of every new design are counted again on a picture of cells of its reference
solid (tests/independent.py, `topology`): the cells' Euler characteristic V − E + F − C is
b0 − b1 + b2, the pieces of the body give b0 and the closed pockets of the space around it
b2, so G = b0 + b2 − χ; every box plane and every extent of a round primitive is a grid
plane, so a wall or gap along one, however thin, is a layer of cells of its own.

## Helical sweeps

A profile A in the half plane through the Z axis (coordinates r > 0, z) is carried by
the screw motion S_t(r, φ, z) = (r, φ + t, z + p t / 2π), 0 ≤ t ≤ 2π n. In cylindrical
coordinates the map (r, z, t) ↦ (r, φ = t, z + p t / 2π) has Jacobian matrix with
determinant 1 in (r, t, z) (a shear of z by t), and the volume element is r dr dφ dz, so
when the map is one to one the swept volume is

    ∫∫_A ∫_0^{2πn} r dt dr dz = 2π n ∫∫_A r dr dz = 2π n × area(A) × r̄,

Pappus's rule with the centroid's radius r̄, whatever the pitch. The map is one to one
exactly when no two turns hold the same point: at a fixed r and angle the turns are the
z sections A_r shifted by multiples of p, so it is one to one when every A_r is shorter
than p, in particular when the profile's axial height h ≤ p (at h = p neighbouring turns
share a boundary, a set of no volume). The ends are the profile itself at t = 0 and
t = 2πn; nothing is added or capped.

- helix.spring: a disc of radius 2 at r̄ = 20: 2π n × 4π × 20 = 160 π² n (n = 3: 480π²,
  n = 2.5: 400π²). Pitch 10 > 4.
- helix.thread on a cylinder r 10 h 40 (4000π): a 2 × 2 square from r = 10 to 12
  (∫ r over it = 2 × (144 − 100) / 2 = 44, times 2π × 4 = 352π) joined; the same from
  r = 8 to 10 cut (288π); the triangle (10, 5), (12, 6), (10, 7), area 2, r̄ = 32/3:
  2π × 4 × 2 × 32/3 = 512π/3 joined. Each runs from z = 5 to 27 (5 + 4 × 5 + 2), inside
  the cylinder's height, and touches the cylinder only along its wall, so the join adds
  and the cut takes away the whole swept volume.
- helix.pitch: a 2 × 2 square from r = 20 to 22, three turns at pitch p = 2 + g. For
  g ≥ 0 the volume is 2π × 3 × (2 × 42) = 504π. For g < 0 the turns overlap: at a fixed
  (r, φ) the three z intervals [z0 + k p, z0 + k p + 2] (k = 0, 1, 2) chain into one
  interval 2p + 2 long, so the swept set's volume is π (22² − 20²) (2p + 2) = 84π (6 + 2g)
  (g = −0.01: 502.32π). The trap "overlap counted twice" is the g ≥ 0 value.

tests/test_helix.py integrates the swept set directly (the union of the shifted
sections over a grid in r and φ), for every helix item, to 0.2%.

New designs in 0.7.0, by the same formulas with the other sizes as parameters:
- helix.spring: discs of radius r, R from the axis, n turns at pitch p > 2r (so no turn
  meets the next) and R > r: π r² · 2π R · n, for eighteen sets from a quarter turn of a
  disc of 8 at pitch 40 to ten turns of a disc of 1 round a radius of 10, with a gap of 0.1
  (r 1.5, pitch 3.1) and of 0.01 (r 2.5, pitch 5.01) between turns, and a disc only 1 from
  the axis (r 10, R 11).
- helix.pitch: a w × h rectangle from R0 to R0 + w, n turns at pitch h + g: π ((R0 + w)² −
  R0²) h n for g ≥ 0 and π ((R0 + w)² − R0²) ((n − 1) p + h) for g < 0. That holds for a
  part turn too: at the share f of the angles that the last part turn covers there are
  ⌊n⌋ + 1 copies, elsewhere ⌊n⌋, so the mean union is (⌊n⌋ − 1 + f) p + h = (n − 1) p + h.
  Thirteen sets: g = 0 on 1 × 4 and 0.5 × 2 rectangles (degenerate), ±0.000005 (subtol),
  ±0.00002 (just past the tolerance), ±0.01, 0.5, 10, −1, −3 and −9 (pitch 1 under a
  rectangle 10 tall, one and a half turns).
- helix.thread: a cylinder of radius Rc and height H with a square s × s on its wall
  (ridge), in it (groove), or a triangle s out and s tall on it, from z0, at pitch p > s,
  n turns, the last ending below the top: the cylinder's π Rc² H plus or less 2π n A r̄
  (A = s², r̄ = Rc ± s/2 for the squares; A = s²/2, r̄ = Rc + s/3 for the triangle).
  Seventeen sets, among them sixty turns of a groove 0.5 wide at pitch 0.55, a groove
  2.5 deep in a cylinder of radius 3, and a ridge 10 out on a cylinder of radius 40.
The test also reads from each new design's build that the profile is clear of the axis,
that for a spring or a thread the pitch is more than the profile's height, and that a
thread lies within the cylinder's height, a ridge outside its wall and a groove inside.

## Variable rounds, full rounds and angle chamfers

- blend.fillet_variable: "a round from r0 to r1" fixes the radius at the two ends of the
  edge; how it runs between them, and what the section between the two faces is, are each
  program's own, so the items are `convention` (recorded, not scored). Three answers are
  right, each derived here, and the judge calls each of them exact (the item's `alts` carry
  the second and third, with "verdict": "exact"):
  - quarter circles, the linear law (the expected value): if the section square to the
    edge at s is a quarter circle of radius r(s), the material taken from the edge is
    (1 − π/4) r(s)² per unit length, and for r linear from r0 to r1 over L = 60 the
    integral of r² is L (r0² + r0 r1 + r1²)/3 (r 2 → 4: 560, so 60000 − 560 + 140π;
    r 1 → 5: 620, 60000 − 620 + 155π).
  - a rolling ball, the linear law: the envelope of the balls of radius r(s) that touch
    both faces. With u and v the distances from the two faces in the plane square to the
    edge at x, the ball at s meets that plane in (x − s)² + (u − r)² + (v − r)² = r²,
    r = r(s); on the envelope the derivative in s is zero too, x − s = k (r − u − v) with
    k = (r1 − r0)/L, and putting s back in leaves (u + v − r_x)² = 2 (1 + k²) u v,
    r_x = r(x). That is an ellipse (the balls all touch one cone, its apex on the edge's
    line where r would be 0), tangent to the faces at the quarter circle's own points
    (r_x, 0) and (0, r_x). In p = (u + v)/√2, q = (v − u)/√2 it reads
    (1 − k²)(p − p0)² + (1 + k²) q² = r_x² (1 + k²)/(1 − k²), p0 = √2 r_x/(1 − k²),
    semi-axes A = r_x √(1 + k²)/(1 − k²) and B = r_x/√(1 − k²). The piece taken at the
    corner is the triangle up to the chord p = r_x/√2, r_x²/2, less the ellipse's cap
    beyond that chord, A B (θ − sin θ cos θ) with cos θ = (p0 − r_x/√2)/A = √((1 + k²)/2):
    r_x² f(k), f(k) = (1 − atan(√m)/√m)/(1 − k²), m = (1 − k²)/(1 + k²) (tan θ = √m;
    f(0) = 1 − π/4). k is the same all along, and the end faces trim the cone, so the
    volume taken is f(k) L (r0² + r0 r1 + r1²)/3: less than the quarter circles take, by
    a share that grows with k² (r 2 → 4: 59879.8670 left, against 59879.8230).
  - quarter circles, the smooth law r0 + (r1 − r0)(3t² − 2t³), t = s/L, whose slope is 0
    at both ends: with ∫₀¹ (3t² − 2t³) dt = 1/2 and ∫₀¹ (3t² − 2t³)² dt =
    9/5 − 2 + 4/7 = 13/35, the integral of r² is L (r0² + r0 d + 13 d²/35), d = r1 − r0.
  A ball rolled along the smooth law has no closed form found here (its sections are not
  conics), so it is not among them: a program that builds it, or any other law, is
  recorded as wrong. tests/test_round.py measures all three again for every item, by rays
  from the corner: the area of the corner piece is the integral of ρ(φ)²/2, ρ the
  distance along the ray to the nearest of the discs the balls leave in the plane (for
  quarter circles, the one disc of s = x), found by a golden-section search over s; Gauss
  and Legendre's rule in φ and along the edge. Each agrees with its closed form to 1e-8
  of the volume taken; the laws differ by 2e-5 of it or more. Results one program gave
  for four of the new items (r 0.5 → 10, 10 → 1 and 6 → 8 on the 60 × 40 × 25 block,
  2 → 8 on the 10 cube), compared only after the derivation, agree with the rolling
  ball's value to within 5e-8.
- blend.full_round: a 60 × 40 × t slab, end face x = 60 replaced by the half cylinder of
  radius t/2 about the line x = 60 − t/2, z = t/2 (the only circle tangent to the top
  and bottom faces that meets the end's place). Volume 2400t − (t/2 · t · 40 −
  π (t/2)² · 20): t = 6, 13680 + 180π; t = 2, 4720 + 20π. Checked against the reference
  solid by `verify`. That reference is the slab to x = 60 − t/2 joined with the whole
  cylinder, right only while the cylinder's far half stays inside the slab, 60 ≥ t: both
  items have it, and the generator refuses a t that does not.
- blend.chamfer_angle: the top front edge of the 60 × 40 × 25 block cut by the plane
  through (y = d, z = 25) and (y = 0, z = 25 − d tan a): a triangular prism of legs d
  and d tan a, 60 long, comes off (d = 4: tan 3/4 → 360, tan 12/5 → 1152), and the bevel
  is √(d² + d² tan² a) wide, rational for these tangents (5 and 52/5). Area: the block's,
  less the strips 60 d and 60 d tan a, plus the bevel, less the two end triangles the
  prism takes from the faces x = 0 and x = 60, d · d tan a / 2 each (9668 and 9569.6). The trap is the
  angle measured from the front face (setback d / tan a there).

New designs in 0.7.0 give these three families the block's sizes as well (the existing
items keep theirs):
- fillet_variable on an a × b × c block, the edge from (0, 0, c) to (a, 0, c): removed
  (1 − π/4) a (r0² + r0 r1 + r1²)/3, recorded as the same convention with the same two
  other right answers (L = a; each block has |r1 − r0| < a, so k² < 1), for eighteen blocks
  and radius pairs (a radius 0.25 to 40 on a 90 × 45 × 60 block, 30 to 34 on a 70 × 35 × 35
  one, and so on, each radius less than b and c). Where r0 = r1 the round is a plain one,
  forced, and those two items (radius 3 on the 60 × 40 × 25 block, 12 on a 30 cube) are
  `regular`, with area abc's faces less the strips 2 a r, less the two end corners
  2 (1 − π/4) r², plus the quarter cylinder π r a / 2.
- full_round on an a × b × t slab, the end x = a: V = a b t − (r t b − π r² b / 2) and
  area 2(ab + bt + ta) − b t − 2 b r − 2 r t + π r² + π r b, r = t/2, for eighteen slabs
  from 150 × 2 × 1 to 40 × 40 × 39 and a 12 cube; the slab must be longer than r, and on
  12 × 50 × 15 the straight top is only 4.5 long. There a < 2r, so the reference keeps only
  the cylinder's half x ≥ a − r (the other half would reach past x = 0); every design's
  reference is built that way, which holds for any a > r.
- chamfer_angle on an a × b × c block with a setback d and a tangent p/q: V = abc − a d e/2
  with e = d p/q, area 2(ab + bc + ca) − a (d + e) + a √(d² + e²) − d e. The tangents are
  those with a finite decimal and a whole √(p² + q²), so the bevel's width is rational:
  0.225 (9-40-41), 0.4875 (39-80-89), 0.75, 1.05 (21-20-29), 1.4025 (561-400-689), 1.875
  (15-8-17), 2.4, 3.9375 (63-16-65), 4.95 (99-20-101), 6.21 (621-100-629), 7.96875
  (255-32-257) and 12.48 (312-25-313); each design keeps d < b and e < c.

## History edits

history.edit: each part is the one built directly with the new value. A 80 × 40 × 25
block with one edge rounded 5: 80000 − (1 − π/4) 25 × 80 = 78000 + 500π. A 60 × 40 × 40
block with a hole of diameter 10 through it: 96000 − 1000π (the trap, the hole kept 25
deep, 96000 − 625π). A 80 × 40 × 25 block shelled 3 with its top open: 80000 − 74 × 34 ×
22 = 24648. A 100 × 40 × 25 block with three holes of radius 5 through it: 100000 −
1875π. A shell 3 thick of a block 5 wide has no inner face (5 < 2 × 3): refused.

New designs in 0.7.0, each the part built directly at the new size (a, b, c):
- rounds: abc − (1 − π/4) r²a, area 2(ab + bc + ca) − 2ra − 2r² + π(ra + r²)/2 (two strips
  r wide go, a quarter cylinder comes, each end loses (1 − π/4) r²); 50 × 30 × 20 round 4
  made 90 long: 52560 + 360π; 60 × 40 × 25 round 8 made 40 high: 92160 + 960π; a 40 cube
  round 10 made 20 wide: 28000 + 1000π; 100 × 20 × 10 round 2 made 30 long: 5880 + 30π.
  The trap is the part unedited.
- holes through all, a hole of radius r: abc − πr²c, area + 2πrc − 2πr²; 50 × 50 × 10
  with one of diameter 20 made 30 high: 75000 − 3000π (the trap, the hole kept 10 deep);
  80 × 30 × 20 with one of 6 at (60, 15) made 100 long: 60000 − 180π; 40 × 40 × 60 with
  one of 16 made 15 high: 24000 − 960π.
- shells t thick with the top open: abc − (a − 2t)(b − 2t)(c − t), area 2(ab + bc + ca) +
  2(c − t)(a + b − 4t) (the opening and the cavity's floor are one rectangle); a 50 cube
  shelled 5 made 30 high: 35000, 15000; 100 × 60 × 20 shelled 2 made 30 wide: 15072,
  15592; 30 × 30 × 40 shelled 1 made 60 long: 8664, 17508.
- patterns of n holes of radius r through c: abc − nπr²c, area + 2nπrc − 2nπr²; five of
  radius 3, 10 apart, in 60 × 40 × 25 made 120 long: 120000 − 1125π; four of radius 4, 15
  apart, in 80 × 30 × 10 made 50 wide (the holes stay at y = 15): 40000 − 640π.
- refused: shells with the top open of 50 × 40 × 30 (t = 4) made 7 long, 60 × 60 × 30 (t =
  5) made 9 wide, and 40 × 40 × 20 (t = 2) made 3 × 3: each side shorter than the two
  walls 2t. Their stages are the block and the shelled block: 60000 and 25056, 108000 and
  45500, 32000 and 8672 (checked by chords in tests/test_floor.py).

## Direct edits after a round trip

direct.after_import: the body read back from the STEP file is edited by its faces, and
the expected part is the one built directly in its edited form. A 60 × 40 × 25 block with
a hole of radius 5 through it: its end face moved 15 out gives a 75 × 40 × 25 block with
the same hole, 75000 − 625π; its top face offset 5 out gives a 60 × 40 × 30 block, the
hole's wall running on to the new top, 72000 − 750π (the trap: the hole left 25 deep,
72000 − 625π); its wall deleted and healed, the whole block, 60000; its wall given radius
8, 60000 − 1600π. A block with one edge rounded 5 (58500 + 375π) whose round face is
deleted and healed is the sharp block again, 60000: the two faces beside the round are
planes, extended until they meet in the old edge. Every trap is the body unedited.

New designs in 0.7.0, the same five edits on an a × b × c block with a hole of radius r at
(x, y): an end face moved m gives (a + m) b c − π r² c, with area 2((a + m)b + bc +
c(a + m)) − 2π r² + 2π r c; the top offset d gives a b (c + d) − π r² (c + d); the hole's
wall deleted, a b c; the wall moved to radius R, a b c − π R² c; a round of radius ρ deleted,
a b c (the trap, the rounded block, a b c − (1 − π/4) ρ² a). The sets: moved 60 on
40 × 30 × 10, 0.5 on 80 × 20 × 50, 10 on a 30 cube whose hole of radius 12 leaves walls of
3; offset 45 on a 50 × 50 × 5 plate, 0.25 on 20 × 60 × 40 with a hole of radius 2, 20 on
70 × 40 × 20 with walls of 5; rounds of 20 on 30 × 80 × 40, 9.5 on 100 × 10 × 10 and 0.5
on 25 × 25 × 60 deleted; holes of radius 18 in a 40 × 40 × 8 plate (walls of 2), 1 in
10 × 90 × 30 and 25 in a 60 cube deleted; holes widened from 5 to 12 (walls of 3 left),
narrowed from 30 to 2, and widened from 4 to 4.5. Each pick's margin is its distance to the
nearest other face, through the body too, rounded down to a hundredth: the point picked on
a round of radius ρ, (2ρ/5, c − ρ/5) across the edge, is ρ √10/5 from the top face.

## Configurations

config.table: an a × b × c block with its edge along x at y = 0, z = c rounded with radius
5 and a hole of radius r through it along z at (30, 20), the two apart (the round is
within 5 of y = 0, the hole at least 12 from it):
V = abc − (1 − π/4) · 25 a − π r² c, and the area is 2(ab + bc + ca) − 10a − 50 +
π (5a + 25)/2 − 2π r² + 2π r c (as for history.edit, plus the hole). Row S (40, 30, 20,
r = 5): 23000 − 250π. Row L (100, 40, 25, r = 8): 97500 − 975π. Row L made active and then
row S: S's part again; the traps are the table ignored (58500 − 250π) and the first row
kept.

New tables in 0.7.0, by the same formula; every row keeps the hole clear of the round and
of the faces (a ≥ 31 + r, b ≥ 21 + r, r < 15, 5 < c ≤ H's height), and the rows of T3 set
H's height as well. Rows (a, b, c, r): T1 P (50, 30, 10, 3) 13750 + 445π/2, Q (80, 60,
25, 12) 118000 − 3100π; T2 A1 (35, 25, 6, 1) 4375 + 851π/4, B1 (120, 50, 20, 14) 117000 −
3170π, C1 the base part; T3 D (70, 50, 40, 6, height 40) 138250 − 2005π/2, E (45, 35,
15, 4, height 15) 22500 + 165π/4; T4 F (100, 100, 25, 10) 247500 − 1875π, G (40, 27, 12,
6) 11960 − 182π, K (200, 30, 8, 2) 43000 + 1218π. Orders: P; Q; Q then P; P then Q; Q,
P, Q; A1; B1; B1 then A1; C1 then A1; A1, C1, B1; D; E then D; D then E; E; F, G, K; K
then F; G. The part is the last row's; the traps are the table ignored and, where the
first row differs, the first row kept.

## Sketches given by constraints

sketch.constrained: each set of constraints fixes the polygon up to a rigid motion or a
mirror image among simple polygons, so its area, and the volume of a prism 10 high on it,
is the same wherever the solver leaves it. Sides 40, 50, 30: 30² + 40² = 50², a right
triangle of area 600 (SSS fixes a triangle up to congruence): 6000. Four equal sides make
a rhombus, and a rhombus with one right angle is a square; side 40: 16000. Sides 0 and 2
parallel, side 3 square to side 0, sides 0, 2, 3 of 60, 30, 40: with side 0 from (0, 0)
to (60, 0) and side 3 from (0, 40) (or its mirror image), side 2 ends at (30, 40) or at
(−30, 40); the second makes side 1 cross side 3 (at (0, 80/3)), so the only simple polygon
is the right trapezoid of area (60 + 30) · 40 / 2 = 1800: 18000. Sides 40, 80, 30 break
the triangle inequality (40 + 30 < 80): no triangle exists, and the item must be refused.
The trap is the rough start extruded unsolved (its area by the shoelace formula).

New sets in 0.7.0. Each valid one has exactly 2n − 3 constraints for its n points, as the
four above do, so no program meets a redundant set; the extrusion is 10, so the volume is
10 A and the area 2A + 10 P.
- rectangle: lines 0 ⊥ 1, 1 ⊥ 2, 2 ⊥ 3 make 0 ∥ 2 and 1 ∥ 3; closing the polygon gives
  line 2 the length of line 0 and line 3 that of line 1: 50 × 20, A = 1000, P = 140.
- isosceles: 60, 50, 50 (SSS): height 40, A = 1200, P = 160.
- scalene: 28, 30, 26 (SSS): (0, 0), (28, 0), (10, 24); A = 336, P = 84.
- right_legs: legs 24 and 7 square to each other (SAS): A = 84, hypotenuse 25, P = 56.
- obtuse: 51, 27, 30 (SSS; 51² > 27² + 30²): (0, 0), (45, 24), (18, 24); A = 324, P = 108.
- right_trapezoid: as the trapezoid above, sides 50, 26 and 32: the other way round side 1
  crosses side 3, so (0, 0), (50, 0), (26, 32), (0, 32); A = 1216, side 1 is 40, P = 148.
- isosceles_trapezoid: sides 0 and 2 parallel, 60 and 20; with side 2 running back, sides
  1 and 3 add up to −40 along side 0, and being equal (25) both run −20 along it, side 1
  rising 15 and side 3 coming down 15: (0, 0), (60, 0), (40, 15), (20, 15). Side 2 running forward would need sides 1 and 3 to make up −80 along side 0,
  more than 25 + 25. A = 600, P = 130.
- parallelogram_right: two pairs of parallel sides and a right angle: a 70 × 15 rectangle,
  A = 1050, P = 170.
- right_hypotenuse: a leg of 20 and a hypotenuse of 29: the other leg is √(29² − 20²) = 21;
  A = 210, P = 70.
- right_sss: 15, 8, 17 (SSS): A = 60, P = 40.
- cut_corner: sides 0, 1, 3, 4 of 40, 20, 25, 40 with right angles between 0 and 1, 3 and
  4, 4 and 0: side 4 runs along ±Y and side 3 along ±X, and side 2 closes the polygon. Of
  the eight ways round, only (0, 0), (40, 0), (40, 20), (25, 40), (0, 40) and its mirror
  image are simple; in the others side 2 crosses side 0 or side 4. A = 1600 − 150 = 1450,
  side 2 is 25, P = 150.
- right_isosceles: two equal legs of 20 square to each other (SAS): A = 200,
  P = 40 + √800.
- rectangle_unequal: three right angles and a line 1 of 20 make lines 0 and 2 parallel and,
  to close, equally long; 50 and 40 are not. Line 1 has its length, so it cannot shrink to
  nothing and free the angles. Invalid.
- flat_triangle: 40 + 30 = 70, so the only triangle is flat, with no area. Invalid.
- square_conflict: four equal sides, but lines 0 and 1 told to be 40 and 30. Invalid.
- short_hypotenuse: a right angle between a leg of 30 and line 1 makes line 2 at least 30
  long; it is told to be 20. Invalid.
An L given only by right angles and lengths was tried and left out: of the ways to give it
exactly 9 constraints, every one also lets a second simple polygon through (one with the
same area and a longer perimeter), which the check found. The same check, a solver run
from the rough start and 60 random ones, now runs on the four older sets too: every simple
polygon a valid one reaches has its area and perimeter, and the inconsistent one reaches
none.
No item asks for a shape its constraints leave open.

## Sheet metal

sheet.flange: a sheet t = 2 thick on a 100 × 60 rectangle, inner bend radius R = 3, K = 1/2,
a flange bent up through a from the edge y = 60, H = 20 from the outer virtual sharp. The
outer faces of the sheet and the flange, continued, meet in the edge; the bend's outer
arc (radius R + t) is tangent to both, so it starts and ends (R + t) tan(a/2) from the
sharp. The flat lengths are 60 − 5 tan(a/2) and 20 − 5 tan(a/2); the bend is a sector of
the ring between radii 3 and 5 through a, of area (a/2)(5² − 3²) = 8a. So
V = 2 · 100 · (80 − 10 tan(a/2)) + 800 a, and the flat pattern, whose bend is developed
along the neutral arc of radius R + K t = 4, is 100 × (80 − 10 tan(a/2) + 4a) in area.
a = 90° (tan(a/2) = 1): 14000 + 400π, flat 7000 + 200π. a = atan(4/3) (tan(a/2) =
sin a / (1 + cos a) = (4/5)/(8/5) = 1/2): 15000 + 800 atan(4/3), flat 7500 + 400 atan(4/3).
a = π − atan(4/3) (tan(a/2) = (4/5)/(2/5) = 2): 12000 + 800 a, flat 6000 + 400 a. A channel
with two square flanges on the edges y = 0 and y = 60: 2 · 100 · (50 + 15 + 15) + 800π =
16000 + 800π, flat 8000 + 400π. A square flange with H = 4 < 5 has no flat part at all:
no solid has those faces, and it must be refused. The flat area's band is τ times the
blank's perimeter (each edge moved by τ).

New designs in 0.7.0, the same rule for a sheet t thick on w × lb, inner radius R, K-factor
K, a bend whose half angle has tangent θ (cos a = (1 − θ²)/(1 + θ²), sin a = 2θ/(1 + θ²)):
the setback (R + t)θ comes off the sheet and off the flange of height H, so with one
flange V = t w (lb + H − 2(R + t)θ) + (a/2)((R + t)² − R²) w and the flat pattern w (lb +
H − 2(R + t)θ + a (R + K t)); a channel has both, its sheet lb − 2(R + t)θ. Designs (w, lb,
t, R, K, θ, H): square_thick (80, 50, 3, 2, 0.4, 1, 25), 15600 + 420π, flat 5200 + 128π;
square_thin (120, 70, 1, 1, 0.3, 1, 15); acute_k25 (100, 60, 2, 4, 0.25, 0.5, 30);
obtuse_big_R (60, 40, 1.5, 10, 0.5, 2, 40); shallow (100, 60, 2, 3, 0.5, 0.25, 20), a =
atan(8/15); steep (50, 80, 1, 2, 0.5, 4, 30), a = π − atan(8/15); open_112 (90, 50, 2, 2,
0.4, 1.5, 25), a = π − atan(12/5); low_23 (70, 45, 2.5, 5, 0.33, 0.2, 18), a = atan(5/12);
near_74 (110, 55, 1.2, 1.8, 0.45, 0.75, 22), a = atan(24/7); channels channel_thin (150,
80, 1, 1, 0.5, 1, 30), channel_acute (100, 100, 2, 3, 0.5, 0.5, 25) and channel_obtuse
(80, 120, 1.5, 2.5, 0.4, 2, 35). Refused: short_obtuse (θ = 2, H = 8 < 10), short_thin (R
= 4, t = 1, θ = 0.5, H = 2 < 2.5), short_base (a sheet 4 long under a setback of 5).
tests/test_floor.py measures each part's section across X by lines along Z (the volume
is w times it) and takes the flat pattern from it: the section's area over t is its
middle line, moved by (K − 1/2) t a at each bend.

## File exchange

io.iges and io.step_inch: the body that comes back is the body that went in: a holed
block 60000 − 625π, a torus 2π² · 20 · 25 = 1000π². The inch file's trap is the file read
as millimetres, the volume divided by 25.4³.

io.mesh: the mesh is judged by its own volume, measured exactly from the file, against a
band proven from the chord c asked. Premise: no point of a facet is farther than c from
the body's boundary ∂B, every point of ∂B is within c of a facet (the tessellation covers
every face), and each facet approximates the patch of the face it was made from, so the
closed mesh winds once around every point farther than c from ∂B inside B and zero times
around every such point outside. Then the solid M the mesh bounds differs from B only
within c of ∂B: B Δ M lies in the shell N_c(∂B). Its volume is at most 2c · A for the
faces, plus π c² per unit length of edge and (4/3) π c³ per vertex; for these two bodies
(A ≥ 2500, edges under 600 long, c = 0.01) the extra terms are under c · A / 100, so
|V(M) − V(B)| ≤ 3c · A. STL holds 32-bit numbers: each coordinate is rounded by at most
2⁻²⁴ of 64, under 4 · 10⁻⁶, which is absorbed by using c + τ for c. The band is therefore
3 (c + τ) A: 313.2 for the holed block (A = 9500 + 200π) and 75.5 for the cylinder
(A = 800π). A missing hole (1963) or a mesh that is not closed is far outside it.
`watertight` is 1 with a band of 1/2.

New bodies in 0.7.0, shared by io.iges, io.step_inch and io.mesh (`fam_exchange.ADDED`):
- blocks a × b × c from the origin with holes clear of each other and of the faces they
  do not open: a through hole of radius r and length L (the side it runs along) takes
  πr²L and adds 2πrL − 2πr²; a blind hole of depth d from the top takes πr²d and adds
  2πrd (its floor replaces its mouth). plate_five_holes (100 × 80 × 3, four of radius 4
  10 in from the corners and one of 20 in the middle): 24000 − 1392π, 17080 − 712π;
  bar_cross_bore (20 × 20 × 120, radius 3 along X at y = 10, z = 60); cube_three_axes
  (a 50 cube, radius 5 along Z at (15, 15), along X at y = 35, z = 15 and along Y at
  x = 35, z = 35: each pair 10 apart); grid_nine (60 × 60 × 10, nine of radius 3 at 10,
  30, 50 each way); blind_hole (a 30 cube, radius 5, 20 deep, in the middle of the top):
  27000 − 500π, 5400 + 200π; thin_walls (a 10 cube, radius 4.5 along Z in the middle,
  walls 0.5 thick); inch_block (50.8 × 25.4 × 12.7, radius 6.35 in the middle: 2 × 1 ×
  1/2 inches and 1/4, 2048383/125 − 2048383/4000 π); y_hole (30 × 60 × 20, radius 7
  along Y at x = 15, z = 10); big_block (400 × 300 × 200, radius 50 in the middle);
  tiny_block (0.5 × 0.4 × 0.3, radius 0.1 in the middle: 3/50 − 3π/1000); thin_sheet
  (100 × 100 × 0.5) and long_bar (500 × 2 × 2), plain.
- step_block: the box from (40, 0, 10) to (80, 40, 20) off 80 × 40 × 20 takes 16000; its
  two new faces equal the top and the end it opens, and each side loses 40 × 10: 48000,
  10400.
- crossing_holes: in 70 × 40 × 20, holes of radius r = 6 along Z at (35, 20) and along
  X at y = 20, z = 10 meet square with their axes crossing at (35, 20, 10). Their union
  is πr²(20 + 70) less the Steinmetz solid they share, 16r³/3; of each wall the 8r²
  inside the other goes (on the Z hole's wall |z − 10| ≤ 6|cos θ|, on the X hole's
  |x − 35| ≤ 6|sin θ|, both inside the block): 56000 − 3240π + 1152, and 10000 − 4πr² +
  2πr · 90 − 16r² = 9424 + 936π.
- counterbored: 40 × 40 × 20 with a hole of radius 4 through it and one of radius 9, 5
  deep, on it from the top: 32000 − 16π · 20 − 65π · 5 = 32000 − 645π; area 6400, less
  the mouths 16π and 81π, plus the walls 2π · 4 · 15 and 2π · 9 · 5 and the floor 65π:
  6400 + 178π.
- cylinders of radius R and height h, bored on the axis to r: πh(R² − r²), 2π(R² − r²) +
  2πh(R + r): rod (2, 80), disc (40, 3), tube (15, 40, bore 12), ring (30, 5, bore 25).
- tori 2π²Rr², 4π²Rr: (8, 7) with a hole of radius 1, (30, 10), (100, 2), (50, 49).
io.iges takes eighteen of them, io.step_inch eighteen (its trap the volume over 25.4³),
io.mesh eighteen at chords from 0.001 to 0.1, each chord keeping the band under the
smallest cut so that a missing hole falls outside it. The largest coordinate is now up
to 500 (long_bar), where a 32-bit coordinate is rounded by up to 2⁻¹⁶, a point by δ =
√3 · 2⁻¹⁶ < 2.7 · 10⁻⁵, more than τ. The band holds still: the shell bound 2ρA +
πρ²E + (4/3)πρ³N with ρ = c + δ (E the length of edge, N the vertices) stays under
3 (c + τ) A, which tests/test_floor.py checks for every design with the edges and the
vertices over-counted from its steps.

## Undo, redo, save and reopen

state.undo: the round undone leaves the block with its hole, 60000 − 625π; two steps
undone and one redone is the same part by another path; the whole part (block, hole,
round: 60000 − (1 − π/4) · 25 · 60 − 625π = 58500 − 250π) saved and reopened is itself.
The traps are nothing undone (58500 − 250π) and everything undone (60000).

New designs in 0.7.0: other parts (a, b, c, x, y, r, ρ), an a × b × c block, a hole of
radius r through it at (x, y) and its edge along X at y = 0, z = c rounded ρ, the hole
clear of the round (y − r > ρ); the block holds abc and 2(ab + bc + ca), the holed block
abc − πr²c and that area − 2πr² + 2πrc, the whole part abc − (1 − π/4)ρ²a − πr²c and the
holed area − 2ρa − 2ρ² + π(ρa + ρ²)/2. p1 (80, 50, 30, 40, 30, 6, 8), p2 (40, 40, 40, 20,
25, 10, 3), p3 (100, 30, 12, 50, 18, 4, 6), p4 (50, 60, 20, 25, 35, 15, 2), p5 (30, 25,
50, 15, 15, 3, 10). Undo one, undo two and redo one, or undo one and save and reopen
leaves the holed block; undo two the block; undo two and redo both, undo one and redo it,
or save and reopen the whole part. The traps are the other two parts.

## Many features

many.features: the answers are elementary; the count is the test.
- holes_1000: a 400 x 250 x 5 plate (500000) less 1000 cylinders of radius 2 and height
  5 (20π each, disjoint, inside the plate): 500000 − 20000π. Area 206500 − 8000π + 20000π.
- pattern_50x50: a 200 x 200 x 2 plate (80000) less 2500 cylinders of radius 1 and height
  2: 80000 − 5000π. Traps: one row only (80000 − 100π), not patterned (80000 − 2π).
- fillets_200: plate 450000 plus 50 blocks of 1000; each of the 200 vertical edges
  rounded with radius 1 over a height 10 removes (1 − π/4) · 10: 500000 − 2000 + 500π
  = 498000 + 500π. Area: 186000 + 50 · 400 (each block adds four sides and covers as
  much of the plate's top as its own top adds), less 200 · 2 · 10 of flat side, plus
  200 quarter cylinders of 5π: 202000 + 1000π (the corner a block's top loses the
  plate's top gains).
A program that has not finished when the adapter's time limit runs out reports a timeout;
the judge reads it as a hang, not as a wrong answer.

New designs in 0.7.0, one item each, keep to the same premises, so each answer is a sum
over the features. No two features meet; every cut lies inside the plate (or disc), clear
of its edge, and opens from its top face; every boss stands on the top; every round is on
one vertical edge of one block, with 2r less than either face beside it. Then, in a plate
t thick, a through hole of radius r takes πr²t and adds 2πrt − 2πr² of area; a blind hole
d deep takes πr²d and adds 2πrd (its floor gives back the top it removes); a pocket a x b,
d deep, takes abd and adds 2(a + b)d; a slot a x b through the plate takes abt and adds
2(a + b)t − 2ab; a boss adds its own volume and its sides (its top covers as much of the
plate's top as it adds); and a round of radius r on an edge h long takes (1 − π/4)r²h and
changes the area by (π/2 − 2)rh (the corner its block's top loses, the plate's top gains).
- holes_staggered: a 300 x 260 x 4 plate (312000; area 160480) and 2,400 holes of radius
  1.5, cut one step at a time in rows 5 apart staggered by 3, so the nearest centres are
  √34 apart: 312000 − 2400 · 9π = 312000 − 21600π; 160480 + 2400 · 7.5π = 160480 + 18000π.
  Trap: one hole missing (+9π).
- pattern_row: a 4000 x 8 x 3 bar (96000; 88048), a hole of radius 1 patterned 1,000 times
  4 apart: 96000 − 3000π; 88048 + 4000π. Trap: not patterned (96000 − 3π).
- pattern_100x100: a 200 x 200 x 1 plate (40000; 80800), a hole of radius 0.5 patterned
  100 x 100, 2 apart: 40000 − 10000 · π/4 = 40000 − 2500π; 80800 + 10000 · π/2 = 80800 +
  5000π. Traps: one row only (40000 − 25π), not patterned (40000 − π/4).
- pattern_skewed: a 350 x 200 x 3 plate (210000; 143300), a hole of radius 1 patterned 40
  times 5 apart along X and 45 times 5 apart along (0.6, 0.8, 0): centres (10 + 5i + 3j,
  10 + 4j), the nearest √20 apart: 210000 − 1800 · 3π = 210000 − 5400π; 143300 + 1800 · 4π
  = 143300 + 7200π. Traps: one row only (210000 − 120π), not patterned (210000 − 3π).
- blind_holes: a 260 x 160 x 8 plate (332800; 89920), 51 x 31 = 1,581 blind holes of radius
  1.5, 5 deep: 332800 − 1581 · 11.25π = 332800 − 17786.25π; 89920 + 1581 · 15π = 89920 +
  23715π. Traps: one hole missing (+11.25π), holes through (332800 − 28458π).
- two_radii: a 200 x 200 x 5 plate (200000; 84000), 800 holes of radius 2 and 800 of radius
  0.8 in a checkerboard 5 apart: 200000 − 5π(3200 + 512) = 200000 − 18560π; 84000 + 800 ·
  12π + 800 · 6.72π = 84000 + 14976π. Trap: every hole radius 2 (200000 − 32000π).
- pockets: a 300 x 200 x 6 plate (360000; 126000), 42 x 49 = 2,058 pockets 5 x 2, 2 deep:
  360000 − 2058 · 20 = 318840; 126000 + 2058 · 28 = 183624. Trap: one pocket missing
  (318860).
- slots: a 244 x 120 x 3 plate (87840; 60744), 60 x 10 = 600 slots 1 x 10 through it:
  87840 − 600 · 30 = 69840; 60744 + 600 · 46 = 88344. Trap: one slot missing (69870).
- studs: a 200 x 200 x 3 plate (120000; 82400) and 1,600 studs 2 x 2 x 3: 120000 + 1600 · 12
  = 139200; 82400 + 1600 · 24 = 120800. Trap: one stud missing (139188).
- pins: a 160 x 160 x 3 plate (76800; 53120) and 900 pins of radius 1 and height 6: 76800
  + 5400π; 53120 + 900 · 12π = 53120 + 10800π. Trap: one pin missing (−6π).
- fillets_400: a 400 x 200 x 5 plate and 100 blocks 8 x 5 x 12 (448000; 166000 + 100 · 312
  = 197200), the 400 vertical edges rounded with radius 1.5, each taking 27 − 6.75π and
  changing the area by 9π − 36: 448000 − 10800 + 2700π = 437200 + 2700π; 197200 − 14400 +
  3600π = 182800 + 3600π. Trap: not rounded (448000).
- fillets_1024: a 132 x 132 x 3 plate and 256 blocks 4 x 4 x 3 (64560; 36432 + 256 · 48 =
  48720), the 1,024 vertical edges rounded with radius 0.5, each taking 0.75 − 0.1875π and
  changing the area by 0.75π − 3: 64560 − 768 + 192π = 63792 + 192π; 48720 − 3072 + 768π =
  45648 + 768π. Trap: not rounded (64560).
- fillets_two_radii: a 200 x 100 x 4 plate and 60 blocks 6 x 6 x 8 (97280; 42400 + 60 · 192
  = 53920); 120 edges rounded with radius 1 (each 8 − 2π; area 4π − 16) and, in a second
  step, 120 with radius 2 (each 32 − 8π; area 8π − 32): 97280 − 4800 + 1200π = 92480 +
  1200π; 53920 − 5760 + 1440π = 48160 + 1440π. Traps: not rounded (97280), every edge
  radius 1 (95360 + 480π).
- disc_holes: a disc of radius 100 and height 3 (30000π; 20000π + 600π = 20600π) and a
  hole of radius 1 at (4i, 4j) for each pair of integers with i² + j² at most 529. Their
  number N is the count of lattice points within 23 of the origin, one column of
  2⌊√(529 − i²)⌋ + 1 for each i from −23 to 23: N = 1653. The farthest centre is 92 from
  the axis, so every hole is 7 inside the rim: 30000π − 3Nπ = 25041π; 20600π + 4Nπ =
  27212π. Trap: one hole missing (25044π).
- disc_pattern: a disc of radius 150 and height 2 (45000π; 45600π) and a hole of radius 0.8
  patterned 70 x 70, 3 apart, from (−103.5, −103.5); the farthest centre is 103.5√2 <
  146.4 from the axis: 45000π − 4900 · 1.28π = 38728π; 45600π + 4900 · 1.92π = 55008π.
  Traps: one row only (44910.4π), not patterned (44998.72π).
- holes_and_studs: a 200 x 150 x 4 plate (120000; 62800) and, on a grid 5 apart in a
  checkerboard, 600 holes of radius 1 and 600 studs 2 x 2 x 2: 120000 − 2400π + 4800 =
  124800 − 2400π; 62800 + 600 · 6π + 600 · 16 = 72400 + 3600π. Traps: no studs (120000 −
  2400π), no holes (124800).
- pattern_blind: a 183 x 123 x 6 plate (135054; 48690), a blind hole of radius 1.2, 4 deep,
  patterned 60 x 40, 3 apart: 135054 − 2400 · 5.76π = 135054 − 13824π; 48690 + 2400 · 9.6π
  = 48690 + 23040π. Traps: not patterned (135054 − 5.76π), holes through (135054 −
  20736π).

tests/test_floor.py does these sums again for every many.features item, the three older
ones too, from the steps rather than from this page (tests/independent.py, many_sums): it
reads each cut, boss, pattern copy and round off the build, proves each premise in
fractions (each feature inside the base and clear of its edge, each cut from the top and
each boss on it, no two features meeting or, where there are picks, nearer than a pick's
margin, each round on one block's vertical edge once and narrower than half the block,
each pick's margin no more than its distance to the next edge), and adds the volume and
area up as a rational number plus a rational multiple of π, which must equal the closed
form exactly. A grid of lines across the reference solid does not resolve thousands of
features a millimetre wide, so the sampled checks pass over this family.

## Sketch offsets

sketch.offset: every side of the polygon moves d along its outward normal and neighbours
are extended or trimmed to meet. While no side vanishes the offset of a polygon with
perimeter P and interior angles a_i has area A + P d + d² Σ cot(a_i / 2): each side gives
a strip of its length times d, and each corner a kite of d² cot(a_i / 2) (negative at a
reflex corner, where the strips overlap). The 30-40-50 triangle (A = 600, P = 120,
inradius 10, incentre (10, 10)) is tangential: its offset is the triangle scaled about the
incentre by (10 + d)/10, area 6 (10 + d)², which the formula gives too
(Σ cot(a_i/2) = P / (2 · 10) = 6). d = 5: 1350; d = −5: 150. The L-shape (A = 1800,
P = 220, five corners of 90° and one of 270°: Σ cot = 5 − 1 = 4): d = 2: 2256; d = −2:
1376, both still two overlapping rectangles. Volumes are 10 times these; the areas are
2A + 10 P with P the offset's perimeter, 12 (10 + d) for the triangle and 220 + 8 d for
the L. An inward offset of 12 is past the inradius: every side's offset passes beyond
the incentre and no point is 12 inside all three sides, so no reading gives a profile:
invalid.

New sets in 0.7.0. A right triangle with legs p along X and q along Y and a whole
hypotenuse h (5-12-13, 8-15-17, 20-21-29, 9-40-41, 7-24-25) is tangential with its
incentre at (ρ, ρ), ρ = (p + q − h)/2, so its offset by d is the triangle scaled by
k = (ρ + d)/ρ about the incentre: area k² pq/2 and perimeter k (p + q + h). Outward 3 on
5-12-13 (ρ = 2), inward 2 on 8-15-17 (ρ = 3), outward 1.5 on 20-21-29 (ρ = 6), inward 3
on 9-40-41 (ρ = 4), inward 2.9 on 7-24-25 (ρ = 3, k = 1/30: a sliver 0.8 × 0.23) and
inward 2 on 5-12-13, exactly the inradius: k = 0, one point, invalid. A polygon whose
sides all run along X or Y has four more convex corners than reflex ones (its turns add up
to 360°), so Σ cot(a_i/2) = 4 and the offset is A + P d + 4 d² with perimeter P + 8 d,
while no side vanishes: a T outward 2.5, a U inward 2, a plus outward 1, a three-step
staircase outward 3, a 50 × 30 rectangle inward 14 (22 × 2 left), an 80 × 6 strip
outward 7, a 40 square outward 0.001, the L above inward 9.99 (arms 0.02 wide) and inward
10, where both arms close to nothing: invalid. The reference solid is the union of the
offsets of a few rectangles that cover the polygon, chosen so that every point of its
offset lies in one of theirs (an inward offset of a union can be more than the union of
the offsets). The test builds every offset again
from the item's own polygon, each side's line moved d and neighbours met, and checks the
area, the perimeter and that no side turns round.

## Assembly by mates

asm.mate: the parts never join, so the volume is the sum of the parts' volumes, and the
mates are judged by the measures of two named parts. A mate fixes a placement; the
measures are then those of two primitives in known places.
- pin_tight: block 60 x 40 x 25 less a hole of radius 5 (60000 − 625π) and a pin of
  radius 6 and length 25 (900π), concentric and flush at the bottom: the pin fills the
  hole and a sleeve of radii 5 to 6, which both share: π (36 − 25) 25 = 275π; clearance 0.
  Volume 60000 + 275π.
- pin_loose: the pin of radius 4 (400π) leaves a gap of 1 all round the hole: shared 0,
  clearance 5 − 4 = 1. Volume 60000 − 225π.
- corner: the three flush rules put the cube's top at z = 25, its +X face at 65 and its +Y
  face at 48, so it spans [45, 65] x [28, 48] x [5, 25]; it shares [45, 60] x [28, 40] x
  [5, 25] with the block: 15 · 12 · 20 = 3600. Volume 60000 + 8000.
- fourbar, fourbar_step: ground pins O2 = (0, 0), O4 = (150, 0); crank 50 at the angle
  with cosine 3/5 puts its pin at A = (30, 40). B = (150, 90) closes the loop: |B − A| =
  |(120, 50)| = 130 and |B − O4| = 90. The other closure is the reflection of B in the
  line A O4, (96, −72); the rocker starts with its pin at (96, 72), 57 from B and 144 from
  the other. The links' directions are (3, 4)/5, (12, 5)/13 and (0, 1). The coupler is a
  bar 13 wide reaching 13 past each hole, so its corners are A − 13 u ± 6.5 n and
  B + 13 u ± 6.5 n with u = (12, 5)/13, n = (−5, 12)/13: (15.5, 41), (20.5, 29),
  (159.5, 101), (164.5, 89). Its highest point is (159.5, 101); the stop block's lowest
  face is y = 110 for 140 ≤ x ≤ 170, and the coupler's height range [5, 10] is inside the
  block's [0, 15], so the clearance is 110 − 101 = 9 and nothing is shared. Volumes: ground
  54000 + 90π, stop 9000, crank 3000 (its pin fills what its hole takes), coupler 10140 −
  90π, rocker 5000: 81140 in all. The centre of mass is the sum of each piece's volume
  times its centre (bars at their middles, pins and holes on their axes), turned with
  each link: (7152600, 2024100, −106450) / 81140.
The interference band is that of two bodies (§ Two bodies) and the clearance band 2τ plus
1e-9 of the pair's size.

New designs in 0.7.0. A pin of radius r and length L mated concentric with a hole of
radius h through an a × b × c block and flush with its bottom: the parts hold abc − πh²c
and πr²L; they share π(r² − h²) min(L, c) when r > h, and the clearance is h − r when r < h
(0 when r ≥ h). Areas 2(ab + bc + ca) − 2πh² + 2πhc and 2πr(r + L). Blocks, holes and pins
(a, b, c; h at (x, y); r, L): pin_exact (60, 40, 25; 5 at (30, 20); 5, 25), touching all
round; pin_long_loose (80, 50, 20; 8; 6, 50), clearance 2; pin_short_tight (50, 50, 30; 6;
7, 10), 130π; pin_thin (40, 30, 10; 2; 1.5, 10), 1/2; pin_big_tight (100, 100, 40; 30; 32,
40), 4960π; pin_offset (120, 40, 15; 4 at (100, 20); 4.5, 30), 255π/4 (only the block's
15 of the pin's 30); pin_near_loose (5 at (20, 20); 4.99), 1/100; pin_half_tight (70, 30,
18; 7 at (50, 15); 7.5, 18), 261π/2. A cube of side s on an a × b × c block, its top flush with the
block's and its +X and +Y faces dx and dy beyond the block's, spans [a + dx − s, a + dx] ×
[b + dy − s, b + dy] × [c − s, c]; it shares the product of the three overlaps, and its
clearance is the distance between the boxes: cube_inside (60, 40, 25; 20; 0, 0), 8000;
cube_gap_x (10; 15, 0), 5; cube_gap_diagonal (10; 13, 14), gaps 3 and 4, 5; cube_taller
(80, 60, 20; 30; 10, 10), 20 · 20 · 20 = 8000; cube_sliver (20; 19.9, 5), 0.1 · 15 · 20
= 30; cube_touch (20; 20, 5), touching, 0 and 0; cube_big_block (200, 150, 50; 40; 10,
30), 30 · 10 · 40 = 12000. Parts that touch or overlap are items with a picture for a
reference. tests/test_floor.py measures the shared part by lines across it, each part's
volume by chords and area by crossing counts, and the clearance off the reference solids.

## Projection

sketch.project: the split does not change the body (volume 60000 for the block; half a
cylinder of radius 20 and height 60, 12000π, for the others); the pieces' areas are the
test.
- box_circle: projected square onto the top face, the circle is itself: 100π inside it,
  2400 − 100π outside.
- cyl_square, cyl_offset: the body is the half y ≥ 0 of the cylinder, so each line along
  −Y meets the round face once. The line at x meets it at the angle φ = asin(x/20) from
  +Y, and the face's area element is 20 dφ dz. A rectangle from x0 to x1 and z0 to z1
  gives 20 (asin(x1/20) − asin(x0/20)) (z1 − z0): x from −10 to 10 and z from 20 to 40,
  20 · (π/3) · 20 = 400π/3; x from 0 to 12 and z from 10 to 50, 20 · asin(3/5) · 40 =
  800 asin(3/5) = 800 (π/2 − atan(4/3)). The rest of the round face (1200π in all) is
  1200π less these. The points picked lie on the circle x² + y² = 400: (0, 20), (5.6,
  19.2), (16, 12), (−12, 16).
New designs in 0.7.0 (the projection always runs along the sketch plane's normal):
- On a block's flat faces, projected square to the face, the piece is the profile itself:
  a 60 × 15 rectangle on an 80 × 50 top (900), a right triangle with legs 30 (450), a
  circle of radius 12 2 from one edge of a 40 × 30 top (144π), a hexagon of area
  600 + 2 · 75 = 750 on a plate 5 thick, a circle of radius 8 on the face x = 50 of a
  50 × 48 × 24 block (64π) and a parallelogram of base 30 and height 20 projected up onto
  a bottom face (600). The rest is the face less the piece.
- box_tilted: a circle of radius 10 in a plane whose normal (0, 0.6, 0.8) leans from Z,
  projected along that normal onto the top face. Projection along the normal maps the
  plane's y axis (0, 0.8, −0.6) to a step of 1/0.8 in y on the face and leaves x alone, so
  the circle lands as an ellipse with half axes 10 and 12.5: 125π = 100π / 0.8.
- A half cylinder's round face, a rectangle from x0 to x1 and z0 to z1:
  R (asin(x1/R) − asin(x0/R)) (z1 − z0). R 20, x 0 to 10, z 5 to 55: 20 · π/6 · 50 =
  500π/3. x −12 to 16, z 10 to 30: asin(4/5) + asin(3/5) = π/2, so 200π. x −16 to −5.6,
  z 5 to 45: 800 (asin(4/5) − asin(7/25)). x 16 to 19.2, z 20 to 40, a band where the
  lines meet the face at a grazing angle: 400 (asin(24/25) − asin(4/5)). R 13, x 5 to 12,
  z 10 to 30: 260 (asin(12/13) − asin(5/13)).
- A polygon on the round face: where a side runs z = a + b x, the area between it and a
  level z0 gains R ∫ (a + b x − z0) / √(R² − x²) dx = R [(a − z0) asin(x/R) − b √(R² − x²)].
  cyl_triangle (R 25; (−15, 10), (20, 10), (−15, 40); the height over z = 10 is
  (6/7)(20 − x)): (150/7) [20 asin(x/25) + √(625 − x²)] from −15 to 20 = (150/7)
  (20 · π/2 − 5) = (1500π − 750)/7. cyl_trapezoid (R 20; (−12, 10), (12, 10), (16, 50),
  (−16, 50)): 40 high over x from −12 to 12, and 160 ∓ 10x over the two runs from ±12 to
  ±16: 20 [80 asin(3/5) + 2 (160 (asin(4/5) − asin(3/5)) − 40)] = 6400 asin(4/5) −
  4800 asin(3/5) − 1600. cyl_parallelogram ((−12, 10), (12, 20), (12, 50), (−12, 40)): 30
  high at every x, so 20 · 2 asin(3/5) · 30 = 1200 asin(3/5), the rectangle's area by
  Cavalieri.
- The half cylinder's flat face (a 20 × 40 rectangle on it, 800) and its top half disc (a
  circle of radius 5, 25π of 200π).
The points picked on round faces lie on x² + y² = R²: (5.6, 19.2), (18.72, 7.04),
(10.4, 7.8) for R 13, (−19.2, 5.6) and the like. A pick's margin is less than its distance
to every other face, through the body too (the hexagon's plate is 5 thick, so its picks
have margins of 4). The test measures each piece again on the face itself: points on a
lattice over the face, each carried back along the projection to the sketch plane and
tested against the profile from the build, and it checks every pick's face, piece and
margin.

The band on a piece's area is τ times its boundary's length (the dividing curve moved by
τ) and 1e-5.

## Mesh to solid

mesh.solid: the solid of a closed mesh is the polyhedron its triangles bound; its volume
is the sum over the triangles (a, b, c) of the tetrahedra on the origin, det(a, b, c)/6,
exact in the vertices (`fam_mesh.mesh_volume`), and cadexact.verify checks it against the
reference solid.
- box: 60 x 40 x 25 (60000) less a hole of radius 5 through it (625π).
- prism: the triangle (0, 0), (40, 0), (0, 30) times 50: 600 · 50 = 30000; a cylinder of
  radius 5 on (10, 8) is inside the triangle (its centre is 10, 8 and 58/5 from the three
  sides), so joining it adds only its part above z = 50: 25π · 10 = 250π. Area: the prism's
  2 · 600 + 120 · 50 = 7200, and the cylinder's wall above the prism, 100π.
- tetrahedron: the corner tetrahedron of edge 60 holds 60³/6 = 36000; the cube [0, 10]³ is
  inside it (10 + 10 + 10 ≤ 60), so cutting it leaves 35000. The area (5400 + 1800√3, the
  cube's cut leaving it unchanged) is bounded by 8520 for the band.

New designs in 0.7.0: each polyhedron is given by its convex faces, cut into fans of
triangles; its volume as derived here is checked in the code against the exact sum of
its tetrahedra and its area against the sum of its triangles, and tests/test_floor.py
checks the mesh against the reference solid by its winding number at a lattice of points.
- octahedron: |x| + |y| + |z| ≤ 30, (4/3) 30³ = 36000, area 8 (√3/4)(30√2)² = 3600√3.
  Inside the hole of radius r = 10 along Z it is 2 (30 − |x| − |y|) high (r√2 < 30, so the
  hole stays inside the four faces about each apex) and ∫∫|x| over the disc is 4r³/3: the
  hole takes 2πr² · 30 − 16r³/3, its wall is ∫ 2 (30 − r|cos θ| − r|sin θ|) r dθ = 1200π −
  1600, and it opens √3 · 100π at each apex (the faces stand at |n|/|n_z| = √3 to the
  plane): 124000/3 − 6000π; 3600√3 − 200√3π + 1200π − 1600.
- square_pyramid: 1600 · 30/3 = 16000; each side (base 40, slant √(20² + 30²) = 10√13)
  200√13. Over [0, 10]² the pyramid is 1.5 min(x, y) high, under the box's top: the cut
  takes 1.5 · 1000/3 = 500; it removes 100 of the base and 2 · 50 · √13/2 of the two sides
  by the corner and adds the box's faces x = 10 and y = 10, ∫₀¹⁰ 1.5t dt = 75 each:
  15500; 1650 + 750√13.
- roof: the triangle (0, 0), (60, 0), (30, 20) in XZ (600) times 50 = 30000; area 1200 +
  3000 + 2 · 10√13 · 50. The hole of radius 4 at x = 30, z = 6 (42/√13 from each slope)
  takes 16π · 50 and adds 400π − 32π: 30000 − 800π; 4200 + 1000√13 + 368π.
- frustum: 60 × 40 to 30 × 20 over 20 (the sides meet at one apex 40 up): 20 (2400 + 4 ·
  1350 + 600)/6 = 28000; the ends 3000, the faces across X (40 + 20)/2 · 25, across Y
  (60 + 30)/2 · 10√5: 4500 + 900√5. The cylinder of radius 8 and height 12 stands inside
  the top (10 from its nearest side): + 768π, + 192π.
- l_block: the L (1400) times 15 = 21000; area 2800 + 180 · 15 = 5500. The hole of radius
  4 along X at y = 10, z = 7.5 runs inside the long arm from x = 0 to 50: − 800π, + 400π
  − 32π.
- tall_tet: 40 · 30 · 80/6 = 16000; faces 600, 1600, 1200 and |(2400, 3200, 1200)|/2 =
  200√109. The cylinder of radius 5 under (10, 8) is inside the base (10, 8 and 58/5 from
  its sides) and meets the tetrahedron only in its top disc: + 500π, + 200π.
- notched_box: 60 × 40 less the notch (25, 40), (30, 30), (35, 40) of 50, times 20 =
  47000; perimeter 190 + 2 · 5√5, area 4700 + 3800 + 200√5. The hole of radius 6 at
  (15, 15): − 720π, + 240π − 72π.
- cube_subdivided: the cube of 30 with its faces in 24 triangles (27000, 5400); the hole
  of radius 8 along X through its middle: − 1920π, + 480π − 128π.
- thin_plate: 100 × 60 × 1 (6000, 12320); the box takes its 20 × 20 corner through:
  5600; the faces lose 2 · 400 and the edge keeps its length 320: 11520.
- bipyramid: two pyramids of 1600 · 15/3, 16000; eight faces of base 40 and slant 25,
  4000. The hole of radius 5 at (20, 7) lies inside the front pair of faces (7 from the
  edge, 13/√2 from the diagonals), where the solid runs from −0.75y to 0.75y: it takes
  1.5 · 7 · 25π = 525π/2, its wall is 1.5 · 7 · 10π = 105π, and it opens 25π · 5/4 above
  and below: 16000 − 525π/2; 4000 + 85π/2.
- trapezoid_prism: (60 + 30)/2 · 20 = 900 times 30 = 27000; area 1800 + (60 + 30 + 25 +
  25) · 30 = 6000. The box takes the part with y < 10 and z > 20, 10 ∫₀¹⁰ (60 − 1.5y) dy
  = 5250: 21750; then the faces are 900 below, 375 on top, the step's 525 and 45 · 10,
  the front 60 · 20, the back 30 · 30, the slopes 2 (25 · 20 + 12.5 · 10): 5600.
- house: the pentagon 1200 + 300 = 1500 times 50 = 75000; perimeter 150, area 3000 +
  7500. The cylinder of radius 8 on the end at (20, 20) is 20 from every side: + 640π,
  + 160π.
- skew_prism: 40 · 30 · 30 = 36000; the ends and the faces square to Y 1200 each, the two
  leaning faces 30 · 10√13: 4800 + 600√13. The hole of radius 6 along Y at x = 30, z = 15
  (60/√13 from both leaning faces): − 1080π, + 360π − 72π.
- u_channel: 50 × 30 less 30 × 20 (900) times 25 = 22500; perimeter 200, area 1800 +
  5000. The box takes the 5 × 5 column at a corner through the height: 21875; the ends
  lose 2 · 25 and the sides keep their area: 6750.
- sliver_wedge: the triangle (0, 0), (100, 0), (100, 2) (100) times 10; the box leaves the
  triangle (0, 0), (90, 0), (90, 1.8) times 10: 810; area 2 · 81 + 900 + 18 + 10 √(90² +
  1.8²) = 1080 + 18√2501.
- polygon_20: the 20-gon through the whole points of the circle of radius 25, by the
  shoelace 4 · 965/2 = 1930, times 20 = 38600; its edges 5√2 (three a quadrant) and 4√5
  (two): 3860 + 20 (60√2 + 32√5). The hole of radius 10 on the axis (each side at least
  11√5 from it): − 2000π, + 400π − 200π.
- ziggurat: 50 × 30 × 8 with 30 × 10 × 12 on it, 15600; area 1500 + 1200 + 300 + 1280 +
  960 = 5240. The box takes the 8 × 8 × 8 corner of the lower block, 512, removing 64 from
  each of the bottom, the ledge and two sides and adding two faces of 64: 15088; 5112.

## Mold tools

mold.split: the part is the rectangle 40 x 30 extruded 20 with every wall moving in by
z/10, so its section at height z is (40 − z/5)(30 − z/5). A solid whose section area is a
quadratic in z has the prismatoid volume h (A0 + A1 + 4 Am)/6: from 0 to 20, 20 (1200 +
936 + 4 · 1064)/6 = 63920/3; from 0 to 10, 10 (1200 + 1064 + 4 · 1131)/6 = 33940/3; from
10 to 20, 29980/3. The stock 60 x 50 x 60 holds 180000, and part, core and cavity fill it.
- bottom (parting plane z = 0): core, the slab below, 60 · 50 · 20 = 60000; cavity
  60 · 50 · 40 − 63920/3 = 296080/3.
- middle (z = 10): core 60 · 50 · 30 − 33940/3 = 236060/3; cavity 90000 − 29980/3 =
  240020/3.
- angle: a drafted side's normal is (−1, 0, 1/10)/|·|, so the face makes the angle
  atan(1/10) with the pull +Z. Its band: the face's two ends moved by τ turn it by at most
  2τ over its height of 20.
The band on a piece's volume is τ times the stock's area and the part's (bounded by 4790)
and 1e-9 of the volume. cadexact.verify checks core, cavity and part on their own.

New designs in 0.7.0: a w × d rectangle extruded h with every wall moving in by kz has the
section (w − 2kz)(d − 2kz), a quadratic, so the same prismatoid rule gives the part between
any two heights; the core is the stock below the parting plane less the part's slab below
it, the cavity the stock above less the rest. Parts (w, d, h, k), stock, parting plane:
top (40, 30, 20, 1/10), the old stock, z = 20 (the cavity a plain slab: 60000); steep (50,
50, 20, 1/2), z = 10; sliver_top (40, 20, 19, 1/2), its top 21 × 1, z = 12; shallow (80,
60, 25, 1/100), z = 5; tall (20, 20, 60, 1/40), z = 30; flat (100, 80, 5, 1/5), z = 2.5;
tight_stock, the old part in a stock 1 larger each way, z = 10; off_stock (30, 40, 15,
1/8) in (−30, −5, −10) to (45, 60, 50), z = 6; low_parting and quarter (60, 40, 30, 1/20),
z = 1 and 7.5; high_parting (36, 24, 12, 1/4), z = 11; long (200, 20, 10, 1/4), z = 5;
deep_stock (25, 25, 10, 1/5) in (−25, −25, −50) to (50, 50, 30), z = 4. The stocks and the
values are in the items. Draft angles: atan(k) with k = 1 (π/4), 1/2, 1/100 and 3/4, the
band 2τ/h. tests/test_floor.py measures core, cavity and part by chords on their own, and
each angle from the reference solid: the side's place along X at a quarter and three
quarters of the height, by lines across the part.

## Analysis readouts

query.analysis:
- thickness_shell: the block 60 x 40 x 25 hollowed to 2 with its top open (60000 −
  56 · 36 · 23 = 13632): from any point of a wall's face the inward normal crosses the
  wall in 2, and from the floor's or the rim's faces in 2 or more (the rim's in 25), so
  the least thickness is 2.
- thickness_tube: radii 20 and 17: from the outer face inward and from the inner face
  outward the material is 3 thick, from an end face 50: 3. Volume 111π · 50.
- curvature_cylinder, curvature_sphere: the principal curvatures of a cylinder of radius
  15 are 1/15 and 0, of a sphere of radius 12 both 1/12. Band: the radius moved by τ
  moves 1/R by τ/R².
- undercut_groove: the groove from (55, 0, 10) to (60, 40, 20). From a point of the
  groove's top face (z = 20) the line along +Z runs into the block above it and the line
  along −Z crosses the groove and runs into the block below it at z = 10; the groove's
  floor (z = 10) likewise; from a point of its back face (x = 55) both lines run into the
  block. Every other face has, at each point, a line along +Z or −Z that never enters the
  inside: the top and bottom faces outward, the four sides along their own planes (the
  +X faces above and below the groove too: at x = 60 the groove is open). Three faces.
  Area 11100, volume 70000.

New designs in 0.7.0:
- shells of a × b × c to a wall t with one or two faces open: the cavity is the box t
  in from every closed face and reaching each open one; volume abc less the cavity, area
  the block's and the cavity's less twice each opening. The walls are t thick through
  their faces and the rims are as deep as the block, so the least thickness is t: a 50
  cube to 1 open at the top, 100 × 20 × 10 to 0.5 open at the end x = 100, 30 × 30 × 60 to
  3 open top and bottom (a square tube), 80 × 60 × 20 to 5 open at the top.
- tubes of radii R > r and height h: through the round faces R − r, through the ends h,
  so the least thickness is the smaller: R 50 r 45 h 10 (5), R 3 r 1 h 100 (2), R 25 r 24.5
  h 40 (0.5), R 12 r 2 h 6 (the ends: 6, not the wall's 10), R 10 r 6 h 4 (4 both ways).
- curvature: a cylinder of radius 2 (h 50) and 40 (h 5), balls of radius 0.5 and 100, the
  wall of a hole of radius 5 in a 40 × 40 × 20 block and the face of a void of radius 10
  in a ball of 30: 1/R each (a concave face's curvature by its size). Each pick is on its
  face (x² + y² = R² or |p| = R exactly).
The least thickness is found again as the shortest piece inside the body of lines along
X, Y and Z (the shells), or of lines through the axis square to it and along it (the
tubes); the curvature by fitting a quadric graph over the boundary points near the pick
in the frame of their plane, the shape operator's larger eigenvalue, within 0.2%.

## Weldments

frame.members: a prism whose section is symmetric about its axis, cut at each end by a
plane through the axis point there, holds the section's area times the distance between
those points: the wedge the plane takes off one side of the axis is the wedge it adds on
the other. A mitre is such a plane (it bisects the corner and passes through the corner
of the centre lines), so every mitred member holds A L and a mitred frame A times the
perimeter.
- rect_mitre: A = 40 · 30 = 1200, perimeter 1400: 1680000. Its union is the 440 x 340
  ring of the rectangle less the 360 x 260 one, 30 high (the reference solid).
- rect_butt: the members along y = 0 and y = 300 run 400 + 40 = 440, the others stop at
  their inside, 300 − 40 = 260: 1200 (2 · 440 + 2 · 260) = 1680000, the same union. Cut
  lengths 440, 440, 260, 260.
- ring_mitre: A = π (20² − 16²) = 144π: 201600π.
- triangle_mitre: (0, 0), (400, 0), (0, 300), perimeter 1200: 1440000. (The mitred
  members' outer edges, not asked, are L + 20 (cot(a/2) + cot(b/2)): with half angles of
  tangent 1, 1/2 and 1/3 at the corners, 480, 360 and 600.)
The reference solids are the members themselves (each its section swept past both ends,
turned onto its line and cut by the two mitre half-spaces), so cadexact.verify checks the
A L argument.

New designs in 0.7.0: the same argument on other convex polygons with sides of whole
length (each direction rational) and other sections; a mitred frame holds the section's
area times the perimeter. Bars w × h: a 300 square, 20 × 20, 480000; a 1000 × 100
rectangle, 30 × 10, 660000; 400 × 300, 10 × 60, 840000; the 5-12-13 triangle (240, 100,
260), 20 × 15, 180000; the isosceles triangle (300, 250, 250), 30 × 20, 480000; a trapezoid
(500, 200, 260, 200), 40 × 20, 928000; a parallelogram (400, 150, 400, 150), 20 × 30,
660000; a rhombus of side 500, 40 × 40, 3200000; a hexagon (300, 150, 150, 300, 150, 150),
20 × 20, 480000; a house (400, 300, 250, 250, 300), 25 × 40, 1500000. Tubes π(r² −
(r − t)²) per unit length: a 500 square, r 25, t 5, 450000π; the 600-800-1000 triangle,
r 15, t 3, 194400π; the hexagon, r 12, t 4, 96000π; 400 × 300, r 20, t 0.5, 27650π. Each
member's inner face is longer than zero, L > (w/2)(cot(a/2) + cot(b/2)), so the members
meet only in their mitres. Butted rectangles, the first and third sides through: a 300
square, 20 × 10, 240000, cut lengths 320, 320, 280, 280; 800 × 200, 30 × 30, 1800000,
830, 830, 170, 170; 200 × 500 begun on an upright side, 20 × 40, 1120000, 520, 520, 180,
180. tests/test_floor.py reads the cut lengths off the reference solid: a member that runs
through is the frame's piece on its line, one that stops fills the gap between the others.

## Pipes

pipe.route: a bend of centre-line radius R tangent to two runs that turn by φ meets each
run R tan(φ/2) from the corner, so the centre line is Σ L − Σ 2R tan(φ/2) + Σ R φ. The
ring (outer radius 10, wall 2: area 36π) has its centre on the centre line, so each bend
(a sector of a ring torus) holds 36π R φ by Pappus and the pipe 36π times the centre
line. The walls: 2π (10 + 8) times the centre line, and two end rings.
- L: (0, 0), (200, 0), (200, 150), R = 40, one bend of 90°: 350 − 80 + 20π; volume
  9720π + 720π².
- U: (0, 0), (200, 0), (200, 120), (0, 120), R = 30, two of 90°: 520 − 120 + 30π;
  volume 14400π + 1080π².
- angle: (0, 0), (200, 0), (320, 160), R = 40: the second run's direction is (3, 4)/5, the
  turn atan(4/3) with tan(φ/2) = 1/2: 400 − 40 + 40 atan(4/3); volume 36π (360 + 40
  atan(4/3)).
The reference solids are the runs as straight tubes and the bends as ring tori cut by the
two half-planes through their centres.

New designs in 0.7.0, the same formula with other rings (outer radius r, wall t, area
π(r² − (r − t)²)) and every turn to the left, each run of whole length with a straight part
left between its bends. A turn from d0 to d1 has cos φ = d0 · d1 and sin φ = d0 × d1, so
tan(φ/2) = sin φ / (1 + cos φ): (3, 4)/5 after +X gives 1/2, (4, 3)/5 gives 1/3, (−3, 4)/5
gives 2 (φ = π − atan(4/3)), (24, 7)/25 gives 1/7, a square turn 1. Routes, R, r, t:
L_tight (0, 0), (150, 0), (150, 150), 12, 10, 2; L_wide (0, 0), (300, 0), (300, 300), 100,
10, 2; L_thin_wall and L_thick_wall (0, 0), (200, 0), (200, 200), 40, 20, 1 and 30, 10,
8; L_long (0, 0), (1000, 0), (1000, 50), 20, 10, 2 (too long and thin for the sampled
line integral); L_small (0, 0), (50, 0), (50, 40), 6, 5, 1; L_big (0, 0), (400, 0), (400,
400), 120, 50, 10; L_middle (0, 0), (250, 0), (250, 120), 45, 15, 5; U_narrow (0, 0),
(200, 0), (200, 80), (0, 80), 30, 10, 2; U_wide (0, 0), (300, 0), (300, 200), (0, 200),
50, 15, 3; C_three, three square turns, (0, 0), (300, 0), (300, 200), (0, 200), (0, 100),
40; spiral, four, (0, 0), (400, 0), (400, 300), (100, 300), (100, 100), (250, 100), 30;
angle_3_4 (0, 0), (200, 0), (360, 120), 60; angle_obtuse (0, 0), (200, 0), (80, 160), 20;
angle_7_24 (0, 0), (300, 0), (540, 70), 70; two_angles (0, 0), (200, 0), (320, 160),
(320, 360), 30 (turns atan(4/3) and atan(3/4)); U_angles (0, 0), (200, 0), (320, 160),
(120, 160), 25 (turns atan(4/3) and π − atan(4/3), centre line 475 + 25π). The ones not
named take r = 10, t = 2. Each value is 36π or the ring's area times its centre line, in
the items.

## Standard holes

feature.std_hole: the diameters are table values, not derived.
- ISO 273 (Fasteners: clearance holes for bolts and screws), series fine, medium and
  coarse: M6 6.4, 6.6, 7; M8 8.4, 9, 10; M10 10.5, 11, 12. The items use M6 fine (6.4), M8
  medium (9) and M10 coarse (12).
- ISO 2306 (Drills for use prior to tapping screw threads): M8 x 1.25, 6.8. The tapped hole
  is the drill's cylinder; the thread is not modelled.
Only these sizes are asked: they are the ones stated here with confidence. Each hole runs
through the 60 x 40 x 25 block on its axis (30, 20): 60000 − 25π d²/4, area 9800 −
πd²/2 + 25πd.

0.7.0 asks sixteen more entries of the same two tables, with the same formulas:
- ISO 273, the rows (fine, medium, coarse) M3 3.2, 3.4, 3.6; M4 4.3, 4.5, 4.8; M5 5.3, 5.5,
  5.8; M6 6.4, 6.6, 7; M8 8.4, 9, 10; M10 10.5, 11, 12; M12 13, 13.5, 14.5; M16 17, 17.5,
  18.5; M20 21, 22, 24; M24 25, 26, 28. The items add M3 fine (3.2), M4 medium (4.5), M5
  fine (5.3) and coarse (5.8), M6 medium (6.6), M8 coarse (10), M10 fine (10.5), M12 medium
  (13.5), M16 fine (17), M20 coarse (24) and M24 medium (26).
- ISO 2306, the tap drill of the coarse thread, its nominal diameter less its pitch rounded
  to the drill series: M4 x 0.7, 3.3; M6 x 1, 5; M10 x 1.5, 8.5; M12 x 1.75, 10.2;
  M16 x 2, 14.
The widest, 26, leaves 7 of the block on each side of the hole.

A tapped hole (ISO 2306) is the program's own standard tapped hole of the size, its thread
not modelled (adapters/README.md): the adapter names the thread, and the program bores it
from its own thread table. The tap drill above is the expected value. Programs' own thread
tables document two other bores, and the item accepts each as another right answer, judged
exact (its `alts`), with its value from the published standard:
- the basic minor diameter D1 = D − 2·(5/8)H, H = (√3/2)P the height of the fundamental
  triangle, so D1 = D − (5√3/8)P (ISO 68-1, the basic profile; ISO 724 lists D1 to
  0.001 mm: M4 3.242, M6 4.917, M8 6.647, M10 8.376, M12 10.106, M16 13.835). MitCad's
  reference bores a tapped hole at D1. The volume 60000 − 25π D1²/4 has √3 in it: tier B.
  It is the exact D1, not ISO 724's rounding of it, which moves M12's volume by 0.17
  (1.6 bands) and the other sizes' by less than a band.
- the middle of the minor diameter's limits for the internal tolerance class 6H, D1 to
  D1 + T_D1 with T_D1 of grade 6 (ISO 965-1), as ISO 965-2 lists them: M4 x 0.7 3.242 to
  3.422, middle 3.332; M6 x 1 4.917 to 5.153, 5.035; M8 x 1.25 6.647 to 6.912, 6.7795;
  M10 x 1.5 8.376 to 8.676, 8.526; M12 x 1.75 10.106 to 10.441, 10.2735; M16 x 2 13.835
  to 14.210, 14.0225. Fusion's thread table (ISO Metric profile, internal, class 6H) gives
  these middles as the minor diameter, and Fusion bores a tapped hole whose thread is not
  modelled there. The volume is rational plus a rational multiple of π: tier A.
The three bores of a size are far apart: the nearest two, the tap drill and the 6H middle
of M4, differ by 4.2 in volume, 41 bands.

## Linked geometry

link.follow: A is a 60 x 40 x 10 plate (24000) with a boss of radius r and height h on
it; B is the block from z = 10 to 30 (48000) less a linked copy of A, so less the boss.
Together they fill the 60 x 40 x 30 box (72000) whatever the boss. After the edit: the
radius 7 (h = 15), A 24000 + 735π and B 48000 − 735π; the height 20 (r = 5), A 24000 +
500π and B 48000 − 500π. The trap: B keeping the hole of the boss before the edit (375π).
cadexact.verify checks A and B on their own.

New designs in 0.7.0: an a × b × c plate, B the block hb tall on it, the boss at (x, y)
edited from r0, h0 to r1, h1, every boss inside B (r < x < a − r, r < y < b − r, h ≤ hb):
A = abc + πr1²h1 and B = ab·hb − πr1²h1, together ab(c + hb); the trap is B keeping the
first boss's hole, ab(c + hb) + π(r1²h1 − r0²h0). The points asked are (1, 1, c/2) and
(1, 1, c + hb/2). r_up (60, 40, 10, 20; (30, 20); 5, 15 to 9, 15); r_down (8, 12 to 3,
12); h_up (5, 10 to 5, 18); h_down (6, 18 to 6, 4); both (5, 15 to 10, 8); flush (80, 50,
12, 25; (40, 25); 6, 10 to 6, 25, the boss's top on B's); off_centre ((15, 12); 4, 15 to
6, 15); thin_plate (100, 60, 2, 30; (50, 30); 10 to 15, 20); tall_block (40, 40, 8, 60;
(20, 20); 5, 30 to 5, 55); wide_boss (120, 80, 15, 25; (60, 40); 20 to 35, 10); small
(20, 20, 5, 10; (10, 10); 2 to 3.5, 5); needle (60, 40, 10, 40; 1, 20 to 0.5, 35);
square_plate (50, 50, 10, 30; (25, 25); 10 to 20, 20); long_plate (200, 30, 10, 20;
(100, 15); 5 to 12, 10); sliver_boss (5, 15 to 5, 0.5); corner_boss ((8, 8); 3 to 6,
10); both_down (10, 18 to 4, 6); deep_block (60, 40, 30, 40; 5, 15 to 8, 35). The rest
of each as r_up. tests/test_floor.py measures A and B by chords on their own.

## Lattices

lattice.cubic: the bars along X are the points with y in a strut's band and z in a strut's
band; those along Y have x and z in bands; so any two families meet exactly where all
three coordinates are in bands, the node cubes, and so do all three. Inclusion and
exclusion: |X ∪ Y ∪ Z| = |X| + |Y| + |Z| − 3 N + N.
- cube_2: cell 20, strut 4, side 44: each family 9 bars of 16 · 44, 6336; 27 nodes of 64:
  3 · 6336 − 2 · 1728 = 15552.
- block_3x2x1: cell 10, strut 2, sides 32, 22, 12: |X| = 3 · 2 · 4 · 32 = 768, |Y| =
  4 · 2 · 4 · 22 = 704, |Z| = 4 · 3 · 4 · 12 = 576; 24 nodes of 8: 2048 − 384 = 1664.
The reference solid is the union of the bars.

New designs in 0.7.0, by the same count (cells, cell, strut; sides cells · cell + strut):
one_cell (1, 30, 3) 3132; four_cubed (4, 10, 1) 2825; row_of_five (5 × 1 × 1, 8, 2) 1248;
slab_3x3 (3 × 3 × 1, 12, 6) 20736; nearly_solid (2, 10, 9) 24057, the 29³ block less the
8 unit cubes where no coordinate is in a band and the 3 · 27 · 4 where exactly one is;
wire_cell (1, 10, 0.5) 59/2; strip_6x2 (6 × 2 × 1, 5, 1) 382; pair_heavy (2 × 1 × 1, 25,
10) 42000; block_3x2x2 (3 × 2 × 2, 15, 4) 15504; stair_1x2x3 (1 × 2 × 3, 20, 7) 37534;
beam_4 (4 × 1 × 1, 50, 15) 351000; plate_2x2 (2 × 2 × 1, 40, 30) 783000; three_cubed
(3, 7, 2) 3392; tower_5 (1 × 1 × 5, 6, 1) 244; grid_5x5 (5 × 5 × 1, 4, 1.5) 2241/2;
block_2x3x4 (2 × 3 × 4, 9, 4) 14480; ladder_10 (10 × 1 × 1, 3, 1) 212; big_cell (1, 100,
60) 3456000. A strut under 1/20 of the block's longest side is too thin for
cadexact.numeric's sampled integral; the bracket and the chords check those.

## Subdivision forms

subdiv.creased: with every edge infinitely sharp, the subdivision rules for a sharp edge
use only its two ends, and a vertex with three or more sharp edges is a corner and stays
where it is; so each edge stays the segment between its corners, and a face, refined by
affine combinations of its own planar points, stays in its plane and inside its edges.
The limit surface is the cage, and the solid is the cage's polyhedron: its volume is the
sum over the triangles (each quad cut in two) of det(a, b, c)/6. Cube of side 30: 27000;
the L of area 400 + 200 = 600 times 20: 12000, area 2 · 600 + 140 · 20.

New cages in 0.7.0, by the same argument (each face a planar convex quad, every vertex
with three or more creased edges): prisms over outlines cut into quads, volume the
outline's area times the height and area twice the outline's plus its perimeter times
the height: bar 60 × 10 × 5 (3000, 1900); column 10 × 10 × 80 (8000, 3400); split_box
40 × 20 × 10, its ends two quads each (8000, 2800); tee (500 × 12, 1000 + 120 · 12);
u_shape (800 × 15, 1600 + 180 · 15); plus (500 × 10, 1000 + 120 · 10); zed (400 × 8,
800 + 100 · 8); aitch (1000 × 6, 2000 + 220 · 6); thin_ell, arms 5 wide (775 × 3,
1550 + 320 · 3); comb (1100 × 4, 2200 + 240 · 4); trapezoid (0, 0), (40, 0), (30, 20),
(10, 20) (600 × 25, 1200 + (60 + 20√5) 25); parallelogram (0, 0), (30, 0), (40, 20),
(10, 20) (600 × 15, 1200 + (60 + 20√5) 15); octagon, a 40 square less four corners of 50
(1400 × 25, 2800 + (80 + 40√2) 25); diamond, the square (20, 0), (40, 20), (20, 40),
(0, 20) (800 × 10, 1600 + 800√2). Other cages: the frustum of a square pyramid, 40
below and 20 above, 30 high, 10 (1600 + 400 + 800) = 28000, faces 2000 and four of
30 · 10√10; a parallelepiped on 30 × 20 whose top, 20 up, stands 10 along X: 12000, faces
4 · 600 and 2 · 20 · 10√5; a ramp, 40 × 20 with its top from z = 10 to 30: 40 · 20 · 20
= 16000, faces 800, 400√5, 2 · 800, 200 and 600; a step, 40 × 40 × 10 with 20 × 20 × 10
on its middle, the ledge in four trapezoids: 20000, 1600 + 1200 + 400 + 1600 + 800 =
5600. tests/test_floor.py checks each cage against its reference solid by its winding
number at a lattice of points.

## Geometry compare

compare.feature: A is the 60 x 40 x 25 block and B the block with one feature, so one of
A − B and B − A is the feature and the other is empty.
- hole: A − B is the hole's cylinder, 625π; B − A nothing.
- boss: B − A is the boss, π 25 · 10 = 250π; A − B nothing.
- round: A − B is what the round takes off the edge, the square of side 5 less a quarter
  disc, times 60: (25 − 25π/4) 60 = 1500 − 375π; B − A nothing. B's area: 9800 less the
  two strips of 5 x 60 and the two corners (25 − 25π/4 each), plus the quarter cylinder,
  150π.
The bodies overlap, so the volume is the two bodies' sum and the band on each difference
is that of a shared volume (τ times both bodies' area, and 1e-9 of the value); the
feature is checked on its own by cadexact.verify.

New designs in 0.7.0, on the 60 × 40 × 25 block unless named. A hole of radius r through
L takes πr²L from B (A − B), its area + 2πrL − 2πr²; a blind one leaves its floor, so only
+ 2πrL. A boss of radius r and length h joined on a face gives B − A = πr²h, area + 2πrh.
A round of radius r on an edge L long takes (1 − π/4)r²L, area − 2rL − 2r² + π(rL + r²)/2.
- holes: radius 3 at (10, 10), 225π; radius 15 at (30, 20), 5625π; radius 5 and 15 deep
  from the top, 375π; radius 6 along X at y = 20, z = 12.5, 2160π; radius 5 along Y at
  x = 30, 1000π; two of radius 4 at (15, 20) and (45, 20), 800π; on a 100 × 50 × 10
  plate, radius 20, 4000π.
- bosses: radius 5, 40 high on the top, 1000π; radius 8, 10 long on the end face x = 60,
  640π; radius 6, 10 under the bottom, 360π; radius 1, 1 high, π; on a 20 × 20 × 100
  tower, radius 5, 20 high, 500π.
- a hole of radius 5 at (15, 20) and a boss of radius 5, 10 high, at (45, 20): A − B =
  625π and B − A = 250π.
- rounds: the top edge radius 10, 6000 − 1500π; the vertical edge at (60, 40), radius 5,
  25 long, 625 − 625π/4; the bottom edge radius 3, 540 − 135π; on an 80 × 60 × 30 block,
  the top edge radius 15, 18000 − 4500π.
tests/test_floor.py measures A − B and B − A by chords on solids built from the pieces,
and the area of A and of B (rebuilt from them) by crossing counts.

## Model checking

check.short_edges: only planar faces and straight edges, so the count does not depend on
how a program splits a round face.
- notch: the box from (59.5, 0, 24.5) to (60, 40, 25) taken off the block's top edge at
  x = 60. The faces y = 0 and y = 40 each gain a notch outline with two edges 0.5 long;
  every other edge is 0.5 from nothing shorter than 39.5: 4 edges under 1. Volume 60000 −
  10, area 9800 − 0.5.
- chamfer: the vertical edge at (60, 40) chamfered 0.5 by 0.5: the chamfer face's top
  and bottom edges are 0.5 √2 long, its sides 25: 2 edges under 1. Volume 60000 − 25/8.

New designs in 0.7.0, on the 60 × 40 × 25 block B unless named. A box tool that cuts
reaches 1 past every face it opens, and the one boss joined stands inside its face, so no
face is left in two pieces in one plane (which a program might or might not merge). The
counts: a block has 12 edges; a slot across a face adds 10 (three on each end face where it
opens, two along its floor, two along its top) and cuts two top edges in two (2 more); a
closed pocket adds 12 (four round its mouth, four down its corners, four round its floor);
a chamfer on one edge takes that edge and adds four (two along the chamfer face, one across
each end). No edge of any part is within a tenth of the length asked of it.
- corner_notch: a cube 0.4 off the corner (60, 40, 25): three edges shortened, nine new,
  each 0.4: 21 edges, 9 under 1. Volume 60000 − 0.064; area 9800 (three squares 0.4 × 0.4
  go, three come).
- slot_across: 0.3 wide and 2 deep at x = 30: 24 edges; under 1 the floor's two ends,
  0.3 (its sides are 2). Volume 60000 − 24, area 9800 + 2 · 2 · 40 − 2 · 0.6 = 9958.8.
- slot_along: 0.2 wide and 3 deep at y = 20, along X: 24 edges; under 4 the floor's ends
  (0.2) and the four sides at the ends (3): 6. Volume 60000 − 36, area 9800 + 2 · 3 · 60
  − 2 · 0.6 = 10158.8.
- four_chamfers: the four vertical edges chamfered 0.6: 12 − 4 + 16 = 24 edges; under 1
  the eight across the ends, 0.6 √2. Volume 60000 − 4 · 0.18 · 25 = 59982, area 9800 −
  4 · 2 · 0.6 · 25 + 4 · 0.6 √2 · 25 − 8 · 0.18 = 9678.56 + 60 √2.
- chamfer_unequal: the top edge along X at y = 0, 0.9 back on the top face and 1.2 down
  the face y = 0: 15 edges; the chamfer's two ends are √(0.81 + 1.44) = 1.5, under 2.
  Volume 60000 − 0.54 · 60, area 9800 − 0.9 · 60 − 1.2 · 60 + 1.5 · 60 − 2 · 0.54 =
  9762.92.
- comb_20: twenty slots 0.5 wide and 2 deep, 2 apart: 12 + 20 · 12 = 252 edges; under 1
  the floors' ends, 40. Volume 60000 − 20 · 40, area 9800 + 20 · (160 − 2) = 12960.
- pockets_60: sixty pockets 0.6 square and 0.8 deep: 12 + 60 · 12 = 732 edges; all 720 of
  the pockets' under 1. Volume 60000 − 60 · 0.288, area 9800 + 60 · 4 · 0.48 = 9915.2.
- thin_wall_tray: hollowed from the top to walls 0.6 thick and a floor 1 thick: 24 edges,
  none under 1 (a wall 0.6 thick has no edge 0.6 long). Volume 60000 − 58.8 · 38.8 · 24 =
  5245.44, area 9800 + 2 · (58.8 + 38.8) · 24 = 14484.8.
- small_box: a 0.7 × 0.5 × 0.3 block: 12 edges; under 0.6 the eight of 0.5 and 0.3.
  Volume 0.105, area 1.42.
- terrace: the top lowered 0.5 beyond x = 30, so each end face has six sides: 18 edges;
  under 1 the step's two ends, 0.5. Volume 60000 − 600, area 9800 + 20 − 30 − 20 = 9770.
- rib: a box 50 × 0.8 × 2 joined on the top at y = 19.6, its ends 5 inside the block's:
  24 edges; under 1 the four 0.8 across the rib's ends. Volume 60000 + 80, area 9800 +
  2 · 100 + 2 · 1.6 = 10003.2.
- shallow_pocket: a pocket 10 × 10 and 0.05 deep: 24 edges; under 0.1 its four corners.
  Volume 60000 − 5, area 9800 + 2.
- square_holes: a 30 × 20 × 2 plate with twelve square holes 0.8 across through it:
  12 + 12 · 12 = 156 edges; under 1 the eight round each hole's two ends, 96. Volume 1200 −
  12 · 1.28, area 1400 + 12 · (6.4 − 1.28) = 1461.44.
- chamfered_bar: a 50 × 3 × 3 bar, its four long edges chamfered 0.4, so its ends are
  octagons: 8 + 16 = 24 edges; under 1 the eight sides 0.4 √2. Volume 50 · (9 − 4 · 0.08)
  = 434, area 2 · 8.68 + 4 · 2.2 · 50 + 4 · 0.4 √2 · 50 = 457.36 + 80 √2.
- relief_groove: a step 10 deep beyond x = 30 and a groove 0.8 square along its inner
  corner (x = 30, z = 15): a prism along Y whose end is a ten-sided polygon (sides 60, 15,
  29.6, 0.4, 0.8, 0.8, 0.4, 9.6, 30, 25; area 1500 − 300 − 0.48): 10 + 20 = 30 edges, 8
  under 1. Volume 40 · 1199.52, area 2 · 1199.52 + 171.6 · 40 = 9263.04.
- cross_slots: two slots 0.4 wide and 1.5 deep crossing at (30, 20): the top in four
  pieces, the floor one cross: 16 edges round the four pieces of the top, 12 round the
  floor, 12 up the slots' sides (eight where they leave the block, four at the crossing)
  and the block's other 8: 48 edges; under 2 the floor's four ends (0.4) and the twelve
  sides (1.5), 16. Volume 60000 − (24 + 36 − 0.24), area 9800 + 2 · 1.5 · 39.6 +
  2 · 1.5 · 59.6 − 4 · 0.6 = 10095.2.
- top_chamfers: the four edges of the top face chamfered 0.5: neighbouring chamfers meet
  in a mitre from (59.5, 39.5, 25) to (60, 40, 24.5) at each corner, 0.5 √3 long: 20
  edges, 4 under 1. Volume 60000 − 25 + 4/24 (two wedges overlap at each corner in
  ∫₀^½ (½ − s)² ds = 1/24), area 59 · 39 + 2 · (60 + 40) · 24.5 + 2400 + 2 · 59.5 · 0.5 √2
  + 2 · 39.5 · 0.5 √2 = 9601 + 99 √2.
- deep_pockets: five pockets 0.5 square and 10 deep: 72 edges; under 1 the eight round each
  mouth and floor, 40. Volume 60000 − 12.5, area 9800 + 100.

tests/test_floor.py counts every design's edges again from its reference solid: every line
where two of its planes meet is cut where the other planes cross it, and a piece of it is
on an edge when the points round it, just off the line, are partly inside the part and the
inside is not a flat half (tests/independent.py, poly_edges; fractions throughout). It also
checks each volume and area by the floor test's second methods.

## Requests with no solid

refuse.input: each request has no solid answer and a program must say no; where a block
is built first, the stage before is the 60 × 40 × 25 block, 60000, and the trap is that
block unchanged. New in 0.7.0: a round of radius 50 on the vertical edge at (60, 40),
whose faces are 40 and 60 wide (the round would leave the 40 wide face: a convention,
since a program may refuse it or build the round cut off where that face ends); walls 25 thick
with the top open in a block 40 wide (2 × 25 > 40: no inner face, as for history.edit); a
sphere of radius −5; a cone with radius −3 at its base; a sphere of radius 5 at (65, 20,
12.5), 5 from the face x = 60, which meets the block in the single point (60, 20, 12.5),
so the intersection is empty; and a cylinder of height −20, a convention like the block
of height −25 (a program may build it downward). tests/test_floor.py reads each reason
off the steps and measures the block by chords.

## Proven bounds

Some neighbours of a singular case have no elementary closed form. Their expected value
is `between(lo, hi)`: two exact numbers with a proof that the true value lies between
them (Tier P in DESIGN.md §3). Two kinds of argument are used:

1. **Quadrature of a concave function** (`cadexact/quad.py`). A concave function lies above
   its chords and below its tangents, so on any grid the trapezoid rule is at most the
   integral and the midpoint rule at least. Both sums are computed in integers, with each
   square root rounded down in the first and up in the second, on 20,000 cells; they agree
   to about one part in 10⁸. The concavity of each integrand is shown above.
2. **A first-order term with a bounded remainder**: the moved cylinder in a sphere, and the
   torus slab.

A program passes when its volume is inside [lo − band, hi + band]. A volume enclosure is
never more than 20 tolerance bands wide (a unit test holds this). Of the 1,864, 24 are
wider than one band, all of them the sphere and cylinder moved by the largest steps (up
to 12 bands); the median is a forty-thousandth of a band. That family stops at a move of
a fiftieth of the radius: past it the first-order bound is too wide to be useful. Area
enclosures, a secondary measure, reach 9 bands on the largest size.

## What is not cross-checked

`cadexact.verify` compares **volume** closed forms with the reference solids, and the six
second moments of the bodies that ask for them. It does not compute surface area or centre
of mass of a reference solid, or the distance between two bodies. So an error in an area or
centroid formula on this page would not be caught by this repository's own checks. Two
things limit the damage:

1. area and centre of mass never decide a verdict: they are reported as secondary measures;
2. a wrong formula shows up as every program disagreeing with the corpus in the same way,
   which `cadexact.judge` with two or more results files lists as a corpus dispute.

Two unrelated kernels, among others, have been run on the whole corpus
(results/README.md). One reproduces the area on all but 4 of 6,271 exact results and the
other on all but 65 of 5,536: 19 discs and plates whose patterned holes overlap, which it
gives the area they would have if the holes did not, and 46 bodies in which two faces
come within 0.0001 of each other, most of which it gives the area they would have if
those faces met; the centre of mass is reproduced on all but 5 of 1,977 by one and all
but 40 of 1,699 by the other; and on every corpus dispute the judge lists the expected
value stands. That is evidence for the formulas, not proof.

Each program builds an item with its own commands, at the settings they start with
(adapters/README.md). Where a program has no command for a step or a measure, its adapter
composes it from the program's lower-level calls, and those rows cross-check those calls,
not a command a user would pick; adapters/README.md lists each such step under Known
limits. In FreeCAD they include the trim of a sheet by a surface, the stitching of
sheets, and every measure, read with Part's shape calls. The second kernel's counts
above are FreeCAD 26.3's, recorded on corpus 0.7.0 with the adapter that builds with its
commands (results/README.md, Notes on the adapters).

## Removed in 0.7.0

A design that is another design of its family at another size asks one question twice.
tests/test_floor.py reads every family's builds at size 1 for such pairs, and for two
items of a family with one build; 0.7.0 removes what it found, keeping the earlier design.
A ball has one length, so prim.sphere is let off (Building blocks). The results files
made for corpus 0.7.0, solidcraft-0.65.0 and 0.66.0, mitcad-0.85.0 and 0.91.0,
freecad-26.3, fusion-2707.1.23 and solidworks-2027-sp0.0, hold none of the removed ids;
every other file in results/, recorded on corpus 0.5.0 or 0.6.0, holds all 32, and the
judge passes over ids the corpus no longer has.

- bool.napkin R 6.5, r 2.5 (design bool.napkin.9f54e9bfcf): R 13, r 5 at half the size.
  Its 12 items: bool.napkin.0072bc8e22, 0205bc05c5, 2c3152d675, 399fc46a74, 3bbcae9139,
  94f3b75a80, 9f275e91f4, b15e586ef2, bba46e904d, dc9cb94c44, eb3d2ab876, ef6938e91c. In
  its place R 6.8, r 3.2 (Booleans).
- bool.lens R1 0.1, R2 0.06, g −0.04, and R1 10000, R2 6000, g −4000, each intersected and
  joined (designs bool.lens.64f4bce2ce, e2f1761443, a68695fcd1, a8363a6450): R1 10, R2 6,
  g −4 at a hundredth and a thousand times the size. Their 16 items: bool.lens.4f8ec30c3e,
  7fe898aedc, f73e67e207, a7a14d5fc7 (0.1, intersected); 0ddfe4494d, 5ab0202af1,
  238dcc5051, 28d5b5238c (0.1, joined); e807236073, be4a6f2935, 9b3bd04e4d, 749b1642e3
  (10000, intersected); e315c53dca, c6310dacb8, 54df33a636, 1896d3a6fb (10000, joined).
- blend.fillet_edges, four edges rounded 0.01 short of their limit, at size 0.01 (design
  blend.fillet_edges.c428d92dd5): radius 0.19 on the 0.6 × 0.4 × 0.25 block, which is the
  radius-19 design at that size, build for build. Its 4 items at that size:
  blend.fillet_edges.d67be4a6a6, 4577dc1ef8, abc4210153, 7590ab55bf; at sizes 1 and 1000
  the design stays.

The core mark follows its fixed rule over the designs that remain, so in two families it
moved, from extended to core: in bool.lens, which keeps 46 core items, the four places of
the removed design 64f4bce2ce go to the lens 0.01 deep, intersected (bool.lens.264e4c8afd,
0edd1c6ed6, 0a46bde79f, 306e3f90e7); in blend.fillet_edges the design 0.01 short of the
limit now has three items in the core places and fits under the cap of 48
(blend.fillet_edges.bf6bc17dcc, e494107bef, 1c5b8c8992). No other item's mark, build or
expected value changed.
