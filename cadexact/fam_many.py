"""Many features: a plate with 1,000 holes cut one by one, a 50 x 50 pattern of holes,
and 200 edges rounded in one step.

Each answer is a trivial closed form (the plate less n cylinders; the bosses less 200
corner prisms of (1 - pi/4) r^2 h); the point is the count. A program that does not
finish within the adapter's time limit reports a timeout, which reads as a hang.
0.7.0 adds seventeen more: up to 10,000 holes in one pattern and 2,400 cut one step at a
time, a slanted lattice, blind holes, two radii, pockets, slots, studs, pins, 1,024 edges
rounded in one step and two radii in two, a disc for a plate, and holes and studs in turn.
One placement and one size per design.
"""
from fractions import Fraction as Q
from math import isqrt

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, box_area
from .item import Core, D, P, pick

SUB = "many"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


def _holes(build, ref, centres, r, h, tag):
    cyls = []
    for k, (x, y) in enumerate(centres):
        build.append(cyl_step("%s%d" % (tag, k), (x, y, 0), r, h, mode="cut", target="A"))
        cyls.append(S.cyl(r, h, base=(x, y, 0)))
    return S.diff(ref, S.union(*cyls))


# 0.7.0: seventeen more parts with many features, each answer a closed form by count
# (docs/DERIVATIONS.md). No two features touch, every cut lies inside the plate (or disc)
# with room to spare and runs from its top, every boss stands on its top inside its edges,
# and every round is on a vertical edge of a block, narrower than half of either face
# beside it: so the volume is the plate's, less each cut, plus each boss, less each round's
# corner (1 - pi/4) r^2 h, and the area likewise.
ADDED = ("holes_staggered", "pattern_row", "pattern_100x100", "pattern_skewed", "blind_holes", "two_radii",
         "pockets", "slots", "studs", "pins", "fillets_400", "fillets_1024", "fillets_two_radii",
         "disc_holes", "disc_pattern", "holes_and_studs", "pattern_blind")


def _plate(a, b, t):
    return [box_step("A", (0, 0, 0), (a, b, t))], S.box((0, 0, 0), (a, b, t))


def _cut(build, k, x, y, r, z0, h):
    build.append(cyl_step("H%d" % k, (x, y, z0), r, h, mode="cut", target="A"))
    return S.cyl(r, h, base=(x, y, z0))


def _pattern(build, seed, r, z0, h, d1, n1, p1, d2=None, n2=1, p2=0):
    """A cut of radius r at the seed, patterned along d1 (and d2): its steps, and the
    cylinders of every copy."""
    build.append(cyl_step("H", (seed[0], seed[1], z0), r, h, mode="cut", target="A"))
    st = {"op": "pattern_linear", "feature": "H", "dir": P(*d1), "count": n1, "pitch": D(p1)}
    if d2 is not None:
        st.update({"dir2": P(*d2), "count2": n2, "pitch2": D(p2)})
    build.append(st)
    d1 = [Q(x) for x in d1]
    d2 = [Q(x) for x in (d2 or (0, 0, 0))]
    return [S.cyl(r, h, base=(seed[0] + i * p1 * d1[0] + j * p2 * d2[0], seed[1] + i * p1 * d1[1] + j * p2 * d2[1], z0))
            for j in range(n2) for i in range(n1)]


def _round_block(x0, y0, z0, w, l, h, r):
    """A block with its four vertical edges rounded with radius r."""
    x1, y1, z1 = x0 + w, y0 + l, z0 + h
    parts = [S.box((x0 + r, y0, z0), (x1 - r, y1, z1)), S.box((x0, y0 + r, z0), (x1, y1 - r, z1))]
    parts += [S.cyl(r, h, base=(cx, cy, z0)) for cx in (x0 + r, x1 - r) for cy in (y0 + r, y1 - r)]
    return S.union(*parts)


def _rounded_blocks(build, plate, corners, z0, w, l, h, rounds, margin):
    """Blocks w x l x h joined on the plate at z0, one step each; then, for each (radius,
    the indices of the blocks) in rounds, one fillet step on their vertical edges."""
    z0, w, l, h = Q(z0), Q(w), Q(l), Q(h)
    for k, (x, y) in enumerate(corners):
        build.append(box_step("B%d" % k, (x, y, z0), (w, l, h), mode="join", target="A"))
    parts = [plate]
    for r, which in rounds:
        edges = []
        for k in which:
            x, y = corners[k]
            edges += [pick((ex, ey, z0 + h / 2), margin) for ex in (x, x + w) for ey in (y, y + l)]
            parts.append(_round_block(x, y, z0, w, l, h, r))
        build.append({"op": "fillet", "body": "A", "r": D(r), "edges": edges})
    return S.union(*parts)


def lattice_disc(n):
    """How many points (i, j) of the integer lattice lie within n of the origin: one column
    of 2 floor(sqrt(n^2 - i^2)) + 1 for each i from -n to n."""
    return sum(2 * isqrt(n * n - i * i) + 1 for i in range(-n, n + 1))


def _added(case):
    """(text, build, reference, volume, area, traps)."""
    Q_ = Q
    if case == "holes_staggered":
        build, plate = _plate(300, 260, 4)
        cyls = [_cut(build, k, 5 + 6 * i + 3 * (j % 2), 5 + 5 * j, Q_(3, 2), 0, 4)
                for k, (i, j) in enumerate((i, j) for j in range(50) for i in range(48))]
        v = q(312000) - PI * 21600
        return ("A 300 x 260 x 4 plate with a corner at the origin, and 2,400 holes of radius 1.5 cut through it one "
                "step at a time along Z, centred at (5 + 6 i + 3 (j mod 2), 5 + 5 j) for i = 0..47, j = 0..49 (j the "
                "outer loop): rows staggered by half the pitch.",
                build, S.diff(plate, S.union(*cyls)), v, q(160480) + PI * 18000, {"one hole missing": v + PI * 9})
    if case == "pattern_row":
        build, plate = _plate(4000, 8, 3)
        cyls = _pattern(build, (2, 4), 1, 0, 3, (1, 0, 0), 1000, 4)
        return ("A 4000 x 8 x 3 bar with a corner at the origin, a hole of radius 1 cut through it along Z at (2, 4), "
                "and that cut patterned 1,000 times 4 apart along +X.",
                build, S.diff(plate, S.union(*cyls)), q(96000) - PI * 3000, q(88048) + PI * 4000,
                {"not patterned": q(96000) - PI * 3})
    if case == "pattern_100x100":
        build, plate = _plate(200, 200, 1)
        cyls = _pattern(build, (1, 1), Q_(1, 2), 0, 1, (1, 0, 0), 100, 2, (0, 1, 0), 100, 2)
        return ("A 200 x 200 x 1 plate with a corner at the origin, a hole of radius 0.5 cut through it along Z at "
                "(1, 1), and that cut patterned 100 times 2 apart along +X and 100 times 2 apart along +Y "
                "(10,000 holes).",
                build, S.diff(plate, S.union(*cyls)), q(40000) - PI * 2500, q(80800) + PI * 5000,
                {"one row only": q(40000) - PI * 25, "not patterned": q(40000) - PI / 4})
    if case == "pattern_skewed":
        build, plate = _plate(350, 200, 3)
        cyls = _pattern(build, (10, 10), 1, 0, 3, (1, 0, 0), 40, 5, (Q_("0.6"), Q_("0.8"), 0), 45, 5)
        return ("A 350 x 200 x 3 plate with a corner at the origin, a hole of radius 1 cut through it along Z at "
                "(10, 10), and that cut patterned 40 times 5 apart along +X and 45 times 5 apart along "
                "(0.6, 0.8, 0) (1,800 holes on a slanted lattice).",
                build, S.diff(plate, S.union(*cyls)), q(210000) - PI * 5400, q(143300) + PI * 7200,
                {"one row only": q(210000) - PI * 120, "not patterned": q(210000) - PI * 3})
    if case == "blind_holes":
        build, plate = _plate(260, 160, 8)
        cyls = [_cut(build, k, 5 + 5 * i, 5 + 5 * j, Q_(3, 2), 3, 5)
                for k, (i, j) in enumerate((i, j) for j in range(31) for i in range(51))]
        v = q(332800) - PI * Q_("17786.25")
        return ("A 260 x 160 x 8 plate with a corner at the origin, and 1,581 blind holes of radius 1.5, 5 deep "
                "from its top face, cut one step at a time at (5 + 5 i, 5 + 5 j) for i = 0..50, j = 0..30.",
                build, S.diff(plate, S.union(*cyls)), v, q(89920) + PI * 23715,
                {"one hole missing": v + PI * Q_("11.25"), "holes through": q(332800) - PI * 28458})
    if case == "two_radii":
        build, plate = _plate(200, 200, 5)
        cyls = [_cut(build, k, Q_(5, 2) + 5 * i, Q_(5, 2) + 5 * j, 2 if (i + j) % 2 == 0 else Q_("0.8"), 0, 5)
                for k, (i, j) in enumerate((i, j) for j in range(40) for i in range(40))]
        return ("A 200 x 200 x 5 plate with a corner at the origin, and 1,600 holes cut through it one step at a "
                "time along Z at (2.5 + 5 i, 2.5 + 5 j) for i, j = 0..39 (j the outer loop): radius 2 where i + j "
                "is even, radius 0.8 where it is odd.",
                build, S.diff(plate, S.union(*cyls)), q(200000) - PI * 18560, q(84000) + PI * 14976,
                {"every hole radius 2": q(200000) - PI * 32000})
    if case == "pockets":
        build, plate = _plate(300, 200, 6)
        boxes = []
        for k, (i, j) in enumerate((i, j) for j in range(49) for i in range(42)):
            build.append(box_step("P%d" % k, (2 + 7 * i, 2 + 4 * j, 4), (5, 2, 3), mode="cut", target="A"))
            boxes.append(S.box((2 + 7 * i, 2 + 4 * j, 4), (7 + 7 * i, 4 + 4 * j, 7)))
        return ("A 300 x 200 x 6 plate with a corner at the origin, and 2,058 pockets cut one step at a time: the "
                "boxes 5 x 2 x 3 with lowest corners at (2 + 7 i, 2 + 4 j, 4) for i = 0..41, j = 0..48 (j the outer "
                "loop), each 2 deep in the plate.",
                build, S.diff(plate, S.union(*boxes)), q(318840), q(183624), {"one pocket missing": q(318860)})
    if case == "slots":
        build, plate = _plate(244, 120, 3)
        boxes = []
        for k, (i, j) in enumerate((i, j) for j in range(10) for i in range(60)):
            build.append(box_step("S%d" % k, (3 + 4 * i, 4 + 11 * j, -1), (1, 10, 5), mode="cut", target="A"))
            boxes.append(S.box((3 + 4 * i, 4 + 11 * j, -1), (4 + 4 * i, 14 + 11 * j, 4)))
        return ("A 244 x 120 x 3 plate with a corner at the origin, and 600 slots cut through it one step at a "
                "time: the boxes 1 x 10 x 5 with lowest corners at (3 + 4 i, 4 + 11 j, -1) for i = 0..59, "
                "j = 0..9 (j the outer loop).",
                build, S.diff(plate, S.union(*boxes)), q(69840), q(88344), {"one slot missing": q(69870)})
    if case == "studs":
        build, plate = _plate(200, 200, 3)
        boxes = []
        for k, (i, j) in enumerate((i, j) for j in range(40) for i in range(40)):
            x, y = Q_(3, 2) + 5 * i, Q_(3, 2) + 5 * j
            build.append(box_step("B%d" % k, (x, y, 3), (2, 2, 3), mode="join", target="A"))
            boxes.append(S.box((x, y, 3), (x + 2, y + 2, 6)))
        return ("A 200 x 200 x 3 plate with a corner at the origin, and 1,600 studs joined on its top one step at "
                "a time: the blocks 2 x 2 x 3 with lowest corners at (1.5 + 5 i, 1.5 + 5 j, 3) for i, j = 0..39 "
                "(j the outer loop).",
                build, S.union(plate, *boxes), q(139200), q(120800), {"one stud missing": q(139188)})
    if case == "pins":
        build, plate = _plate(160, 160, 3)
        pins = []
        for k, (i, j) in enumerate((i, j) for j in range(30) for i in range(30)):
            build.append(cyl_step("N%d" % k, (5 + 5 * i, 5 + 5 * j, 3), 1, 6, mode="join", target="A"))
            pins.append(S.cyl(1, 6, base=(5 + 5 * i, 5 + 5 * j, 3)))
        v = q(76800) + PI * 5400
        return ("A 160 x 160 x 3 plate with a corner at the origin, and 900 pins of radius 1 and height 6 joined on "
                "its top one step at a time, standing along +Z on (5 + 5 i, 5 + 5 j, 3) for i, j = 0..29 (j the "
                "outer loop).",
                build, S.union(plate, *pins), v, q(53120) + PI * 10800, {"one pin missing": v - PI * 6})
    if case == "fillets_400":
        build, plate = _plate(400, 200, 5)
        corners = [(10 + 38 * i, 10 + 18 * j) for j in range(10) for i in range(10)]
        ref = _rounded_blocks(build, plate, corners, 5, 8, 5, 12, [(Q_(3, 2), range(100))], 5)
        return ("A 400 x 200 x 5 plate with a corner at the origin and 100 blocks 8 x 5 x 12 joined on its top, "
                "their lowest corners at (10 + 38 i, 10 + 18 j, 5) for i, j = 0..9; then the 400 vertical edges of "
                "the blocks rounded with radius 1.5 in one step.",
                build, ref, q(437200) + PI * 2700, q(182800) + PI * 3600, {"not rounded": q(448000)})
    if case == "fillets_1024":
        build, plate = _plate(132, 132, 3)
        corners = [(4 + 8 * i, 4 + 8 * j) for j in range(16) for i in range(16)]
        ref = _rounded_blocks(build, plate, corners, 3, 4, 4, 3, [(Q_(1, 2), range(256))], Q_(3, 2))
        return ("A 132 x 132 x 3 plate with a corner at the origin and 256 blocks 4 x 4 x 3 joined on its top, "
                "their lowest corners at (4 + 8 i, 4 + 8 j, 3) for i, j = 0..15; then the 1,024 vertical edges of "
                "the blocks rounded with radius 0.5 in one step.",
                build, ref, q(63792) + PI * 192, q(45648) + PI * 768, {"not rounded": q(64560)})
    if case == "fillets_two_radii":
        build, plate = _plate(200, 100, 4)
        corners = [(5 + 13 * i, y) for y in (10, 30, 55, 75) for i in range(15)]
        ref = _rounded_blocks(build, plate, corners, 4, 6, 6, 8, [(1, range(30)), (2, range(30, 60))], 4)
        return ("A 200 x 100 x 4 plate with a corner at the origin and 60 blocks 6 x 6 x 8 joined on its top, their "
                "lowest corners at (5 + 13 i, y, 4) for i = 0..14 and y = 10, 30, 55, 75; then the 120 vertical "
                "edges of the blocks at y = 10 and 30 rounded with radius 1 in one step, and the 120 of those at "
                "y = 55 and 75 with radius 2 in another.",
                build, ref, q(92480) + PI * 1200, q(48160) + PI * 1440,
                {"not rounded": q(97280), "every edge radius 1": q(97280) - (q(1920) - PI * 480)})
    if case == "disc_holes":
        build = [cyl_step("A", (0, 0, 0), 100, 3)]
        cyls = [_cut(build, k, 4 * i, 4 * j, 1, 0, 3)
                for k, (i, j) in enumerate((i, j) for j in range(-23, 24) for i in range(-23, 24) if i * i + j * j <= 529)]
        n = lattice_disc(23)
        return ("A disc: a cylinder of radius 100 and height 3 standing on the origin along +Z; and %s holes of "
                "radius 1 cut through it one step at a time along Z, centred at (4 i, 4 j) for every pair of "
                "integers with i^2 + j^2 at most 529 (j the outer loop, each from -23 up): the points of a grid 4 "
                "apart within 92 of the axis." % "{:,}".format(n),
                build, S.diff(S.cyl(100, 3), S.union(*cyls)), PI * (30000 - 3 * n), PI * (20600 + 4 * n),
                {"one hole missing": PI * (30003 - 3 * n)})
    if case == "disc_pattern":
        build = [cyl_step("A", (0, 0, 0), 150, 2)]
        cyls = _pattern(build, (Q_("-103.5"), Q_("-103.5")), Q_("0.8"), 0, 2, (1, 0, 0), 70, 3, (0, 1, 0), 70, 3)
        return ("A disc: a cylinder of radius 150 and height 2 standing on the origin along +Z; a hole of radius "
                "0.8 cut through it along Z at (-103.5, -103.5), and that cut patterned 70 times 3 apart along +X "
                "and 70 times 3 apart along +Y (4,900 holes in a square inside the disc).",
                build, S.diff(S.cyl(150, 2), S.union(*cyls)), PI * 38728, PI * 55008,
                {"one row only": PI * Q_("44910.4"), "not patterned": PI * Q_("44998.72")})
    if case == "holes_and_studs":
        build, plate = _plate(200, 150, 4)
        cyls, boxes = [], []
        for k, (i, j) in enumerate((i, j) for j in range(30) for i in range(40)):
            x, y = Q_(5, 2) + 5 * i, Q_(5, 2) + 5 * j
            if (i + j) % 2 == 0:
                cyls.append(_cut(build, k, x, y, 1, 0, 4))
            else:
                build.append(box_step("B%d" % k, (x - 1, y - 1, 4), (2, 2, 2), mode="join", target="A"))
                boxes.append(S.box((x - 1, y - 1, 4), (x + 1, y + 1, 6)))
        return ("A 200 x 150 x 4 plate with a corner at the origin, and 1,200 features one step at a time at "
                "(2.5 + 5 i, 2.5 + 5 j) for i = 0..39, j = 0..29 (j the outer loop): where i + j is even a hole of "
                "radius 1 cut through it along Z, where it is odd a block 2 x 2 x 2 centred there joined on its "
                "top (600 of each).",
                build, S.union(S.diff(plate, S.union(*cyls)), *boxes), q(124800) - PI * 2400, q(72400) + PI * 3600,
                {"no studs": q(120000) - PI * 2400, "no holes": q(124800)})
    if case == "pattern_blind":
        build, plate = _plate(183, 123, 6)
        cyls = _pattern(build, (3, 3), Q_("1.2"), 2, 4, (1, 0, 0), 60, 3, (0, 1, 0), 40, 3)
        return ("A 183 x 123 x 6 plate with a corner at the origin, a blind hole of radius 1.2, 4 deep from its top "
                "face, cut at (3, 3), and that cut patterned 60 times 3 apart along +X and 40 times 3 apart along "
                "+Y (2,400 holes).",
                build, S.diff(plate, S.union(*cyls)), q(135054) - PI * 13824, q(48690) + PI * 23040,
                {"not patterned": q(135054) - PI * Q_("5.76"), "holes through": q(135054) - PI * 20736})
    raise ValueError(case)


@family("many.features", SUB, [], [dict(ONE, case=c) for c in ("holes_1000", "pattern_50x50", "fillets_200")]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A plate with 1,000 holes cut one step at a time, a 50 x 50 pattern of holes, and 200 "
        "vertical edges of 50 bosses rounded in one step; and seventeen more parts of hundreds "
        "to thousands of features.", label=LABEL)
def many_features(case):
    if case in ADDED:
        text, build, ref, v, area, traps = _added(case)
        return Core("many.features", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area,
                    numeric=False, traps=traps)
    if case == "holes_1000":
        build = [box_step("A", (0, 0, 0), (400, 250, 5))]
        ref = _holes(build, S.box((0, 0, 0), (400, 250, 5)),
                     [(5 + 10 * i, 5 + 10 * j) for j in range(25) for i in range(40)], 2, 5, "H")
        text = ("A 400 x 250 x 5 plate with a corner at the origin, and 1,000 holes of radius 2 cut through it one "
                "step at a time along Z, centred at (5 + 10 i, 5 + 10 j) for i = 0..39, j = 0..24.")
        return Core("many.features", SUB, dict(case=case), text, build, ref=ref, volume=q(500000) - PI * 20000,
                    area=q(box_area(400, 250, 5)) - PI * 8000 + PI * 20 * 1000, numeric=False,
                    traps={"one hole missing": q(500000) - PI * 19980})
    if case == "pattern_50x50":
        build = [box_step("A", (0, 0, 0), (200, 200, 2)), cyl_step("H", (2, 2, 0), 1, 2, mode="cut", target="A"),
                 {"op": "pattern_linear", "feature": "H", "dir": P(1, 0, 0), "count": 50, "pitch": D(4),
                  "dir2": P(0, 1, 0), "count2": 50, "pitch2": D(4)}]
        ref = S.diff(S.box((0, 0, 0), (200, 200, 2)),
                     S.union(*[S.cyl(1, 2, base=(2 + 4 * i, 2 + 4 * j, 0)) for j in range(50) for i in range(50)]))
        text = ("A 200 x 200 x 2 plate with a corner at the origin, a hole of radius 1 cut through it along Z at "
                "(2, 2), and that cut patterned 50 times 4 apart along +X and 50 times 4 apart along +Y (2,500 holes).")
        return Core("many.features", SUB, dict(case=case), text, build, ref=ref, volume=q(80000) - PI * 5000,
                    area=q(box_area(200, 200, 2)) - PI * 5000 + PI * 4 * 2500, numeric=False,
                    traps={"one row only": q(80000) - PI * 100, "not patterned": q(80000) - PI * 2})
    # 50 bosses 10 x 10 x 10 on a plate, their 200 vertical edges rounded with radius 1
    build = [box_step("A", (0, 0, 0), (300, 300, 5))]
    parts = [S.box((0, 0, 0), (300, 300, 5))]
    edges = []
    for j in range(5):
        for i in range(10):
            x0, y0 = 5 + 30 * i, 5 + 60 * j
            build.append(box_step("B%d_%d" % (i, j), (x0, y0, 5), (10, 10, 10), mode="join", target="A"))
            parts.append(_rounded_boss(x0, y0))
            edges += [pick((x, y, 10), 5) for x in (x0, x0 + 10) for y in (y0, y0 + 10)]
    build.append({"op": "fillet", "body": "A", "r": D(1), "edges": edges})
    ref = S.union(*parts)
    text = ("A 300 x 300 x 5 plate with a corner at the origin and 50 blocks 10 x 10 x 10 joined on its top, their "
            "lowest corners at (5 + 30 i, 5 + 60 j, 5) for i = 0..9, j = 0..4; then the 200 vertical edges of the "
            "blocks rounded with radius 1 in one step.")
    v = q(498000) + PI * 500
    # each rounded edge: two flat strips 1 x 10 go, a quarter cylinder (5 pi) comes; the corner
    # the boss's top loses the plate's top gains
    area = q(box_area(300, 300, 5) + 50 * 400 - 200 * 20) + PI * 1000
    return Core("many.features", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area, numeric=False,
                traps={"not rounded": q(500000)})


def _rounded_boss(x0, y0):
    """A 10 x 10 x 10 block on z = 5 with its four vertical edges rounded with radius 1."""
    core = S.union(S.box((x0 + 1, y0, 5), (x0 + 9, y0 + 10, 15)), S.box((x0, y0 + 1, 5), (x0 + 10, y0 + 9, 15)))
    for cx in (x0 + 1, x0 + 9):
        for cy in (y0 + 1, y0 + 9):
            core = S.union(core, S.cyl(1, 10, base=(cx, cy, 5)))
    return core
