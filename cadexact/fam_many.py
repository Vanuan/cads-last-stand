"""Many features: a plate with 1,000 holes cut one by one, a 50 x 50 pattern of holes,
and 200 edges rounded in one step.

Each answer is a trivial closed form (the plate less n cylinders; the bosses less 200
corner prisms of (1 - pi/4) r^2 h); the point is the count. A program that does not
finish within the adapter's time limit reports a timeout, which reads as a hang.
One placement and one size per design.
"""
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


@family("many.features", SUB, [], [dict(ONE, case=c) for c in ("holes_1000", "pattern_50x50", "fillets_200")],
        "A plate with 1,000 holes cut one step at a time, a 50 x 50 pattern of holes, and 200 "
        "vertical edges of 50 bosses rounded in one step.", label=LABEL)
def many_features(case):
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
