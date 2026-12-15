"""Geometry compare: two bodies that differ by one known feature, and what each has alone.

Two bodies are built one over the other: a block, and the same block with a hole, with a
boss, or with an edge rounded. `compare` asks the program's own comparison for the volume
only the first body has (`only_a`, the volume of a less b) and only the second has
(`only_b`): the feature's volume on one side and nothing on the other. The bodies overlap,
so the item's volume is the sum of the two, and its reference solid is a picture of them.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, enclose
from .fam_base import family, box_step, cyl_step, box_area
from .item import Core, pick, band, D

SUB = "compare"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = ["hole", "boss", "round"]


def _strip(a, r, z, y=0):
    """What a round of radius r takes from the edge along X at (y, z), y = 0 and z = 0 or the top."""
    zlo = z - r if z else 0
    cz = z - r if z else r
    return S.diff(S.box((0, y, zlo), (a, y + r, zlo + r)), S.cyl(r, a, base=(0, y + r, cz), axis="+x"))


# 0.7.0: (block, features of B). A feature: ("cut", base, r, h, axis, through) a cylinder cut,
# ("join", base, r, h, axis) a cylinder joined outside the block, or ("round", point, r, L,
# what it takes) a round of an edge L long
ADDED = {
    "hole_off": ((60, 40, 25), [("cut", (10, 10, 0), 3, 25, "+z", True)], "less a hole of radius 3 through it along Z at (10, 10)"),
    "hole_big": ((60, 40, 25), [("cut", (30, 20, 0), 15, 25, "+z", True)], "less a hole of radius 15 through it along Z at (30, 20)"),
    "hole_blind": ((60, 40, 25), [("cut", (30, 20, 10), 5, 15, "+z", False)],
                   "less a hole of radius 5 and depth 15 down from its top face at (30, 20)"),
    "hole_x": ((60, 40, 25), [("cut", (0, 20, "12.5"), 6, 60, "+x", True)],
               "less a hole of radius 6 through it along X at y = 20, z = 12.5"),
    "hole_y": ((60, 40, 25), [("cut", (30, 0, "12.5"), 5, 40, "+y", True)],
               "less a hole of radius 5 through it along Y at x = 30, z = 12.5"),
    "boss_tall": ((60, 40, 25), [("join", (30, 20, 25), 5, 40, "+z")],
                  "with a boss of radius 5 and height 40 joined on its top face at (30, 20)"),
    "boss_side": ((60, 40, 25), [("join", (60, 20, "12.5"), 8, 10, "+x")],
                  "with a boss of radius 8 and length 10 along +X joined on its end face x = 60 at y = 20, z = 12.5"),
    "boss_under": ((60, 40, 25), [("join", (30, 20, -10), 6, 10, "+z")],
                   "with a boss of radius 6 and height 10 joined under its bottom face at (30, 20)"),
    "boss_tiny": ((60, 40, 25), [("join", (30, 20, 25), 1, 1, "+z")],
                  "with a boss of radius 1 and height 1 joined on its top face at (30, 20)"),
    "hole_and_boss": ((60, 40, 25), [("cut", (15, 20, 0), 5, 25, "+z", True), ("join", (45, 20, 25), 5, 10, "+z")],
                      "less a hole of radius 5 through it along Z at (15, 20) and with a boss of radius 5 and height 10 "
                      "joined on its top face at (45, 20)"),
    "round_10": ((60, 40, 25), [("round", (30, 0, 25), 10, 60, _strip(60, 10, 25))],
                 "with its edge from (0, 0, 25) to (60, 0, 25) rounded with radius 10"),
    "round_vertical": ((60, 40, 25), [("round", (60, 40, "12.5"), 5, 25,
                                       S.diff(S.box((55, 35, 0), (60, 40, 25)), S.cyl(5, 25, base=(55, 35, 0))))],
                       "with its edge from (60, 40, 0) to (60, 40, 25) rounded with radius 5"),
    "round_bottom": ((60, 40, 25), [("round", (30, 0, 0), 3, 60, _strip(60, 3, 0))],
                     "with its edge from (0, 0, 0) to (60, 0, 0) rounded with radius 3"),
    "plate_hole": ((100, 50, 10), [("cut", (50, 25, 0), 20, 10, "+z", True)],
                   "less a hole of radius 20 through it along Z at (50, 25)"),
    "tower_boss": ((20, 20, 100), [("join", (10, 10, 100), 5, 20, "+z")],
                   "with a boss of radius 5 and height 20 joined on its top face at (10, 10)"),
    "big_round": ((80, 60, 30), [("round", (40, 0, 30), 15, 80, _strip(80, 15, 30))],
                  "with its edge from (0, 0, 30) to (80, 0, 30) rounded with radius 15"),
    "two_holes": ((60, 40, 25), [("cut", (15, 20, 0), 4, 25, "+z", True), ("cut", (45, 20, 0), 4, 25, "+z", True)],
                  "less two holes of radius 4 through it along Z at (15, 20) and (45, 20)"),
}


def _added(case):
    (a, b, c), feats, said = ADDED[case]
    block = S.box((0, 0, 0), (a, b, c))
    build = [box_step("A", (0, 0, 0), (a, b, c)), box_step("B", (0, 0, 0), (a, b, c))]
    body, only_a, only_b, area_b = block, q(0), q(0), q(box_area(a, b, c))
    pieces_a, pieces_b = [], []         # what only A has and what only B has, piece by piece
    for k, ft in enumerate(feats):
        if ft[0] == "round":
            _, point, r, L, strip = ft
            point = tuple(Q(x) for x in point)
            build.append({"op": "fillet", "body": "B", "r": D(r), "edges": [pick(point, r)]})
            body = S.diff(body, strip)
            pieces_a.append(strip)
            only_a = only_a + (1 - PI / 4) * r * r * L
            # two strips r wide go, a quarter cylinder comes, each end loses (1 - pi/4) r^2
            area_b = area_b - 2 * r * L - 2 * r * r + PI * Q(r * L + r * r, 2)
            continue
        kind, base, r, h, axis = ft[:5]
        base = tuple(Q(x) for x in base)
        cyl = S.cyl(r, h, base=base, axis=axis)
        build.append(cyl_step("F%d" % k, base, r, h, axis=axis, mode=kind, target="B"))
        if kind == "cut":
            body, only_a = S.diff(body, cyl), only_a + PI * r * r * h
            pieces_a.append(S.inter(block, cyl))
            area_b = area_b + PI * 2 * r * h - (PI * 2 * r * r if ft[5] else 0)
        else:
            body, only_b = S.union(body, cyl), only_b + PI * r * r * h
            pieces_b.append(S.diff(cyl, block))
            area_b = area_b + PI * 2 * r * h
    build.append({"op": "measure", "what": ["compare"], "bodies": ["A", "B"]})
    area = q(box_area(a, b, c)) + area_b
    hi = enclose(area, 200)[1]
    meas = {"only_a": (only_a, band(enclose(q(only_a), 200)[1], hi)),
            "only_b": (only_b, band(enclose(q(only_b), 200)[1], hi))}
    deltas = [(name, ps[0] if len(ps) == 1 else S.union(*ps), v)
              for name, ps, v in (("only a", pieces_a, only_a), ("only b", pieces_b, only_b)) if ps]
    text = ("Two bodies: A, a %s x %s x %s block with a corner at the origin; B, the same block %s. Compare A with B "
            "and report the volume only A has (only_a, A less B) and only B has (only_b, B less A)." % (a, b, c, said))
    vb = a * b * c - only_a + only_b
    return Core("compare.feature", SUB, dict(case=case), text, build, ref=S.union(block, body),
                volume=q(a * b * c) + vb, area=area, bodies=2, measures=meas, overlap=True, deltas=deltas)


@family("compare.feature", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A block compared with the same block with a hole, with a boss and with one edge "
        "rounded: the volume only the first has and only the second has.", label=LABEL)
def compare_feature(case):
    if case in ADDED:
        return _added(case)
    block = S.box((0, 0, 0), (60, 40, 25))
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), box_step("B", (0, 0, 0), (60, 40, 25))]
    if case == "hole":
        build.append(cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="B"))
        b = S.diff(block, S.cyl(5, 25, base=(30, 20, 0)))
        only_a, only_b, vb = PI * 625, q(0), q(60000) - PI * 625
        area_b = q(9800) + PI * 200
        said = "less a hole of radius 5 through it along Z at (30, 20)"
    elif case == "boss":
        build.append(cyl_step("P", (30, 20, 25), 5, 10, mode="join", target="B"))
        b = S.union(block, S.cyl(5, 10, base=(30, 20, 25)))
        only_a, only_b, vb = q(0), PI * 250, q(60000) + PI * 250
        area_b = q(9800) + PI * 100
        said = "with a boss of radius 5 and height 10 joined on its top face at (30, 20)"
    else:
        build.append({"op": "fillet", "body": "B", "r": "5", "edges": [pick((30, 0, 25), 5)]})
        strip = S.diff(S.box((0, 0, 20), (60, 5, 25)), S.cyl(5, 60, base=(0, 5, 20), axis="+x"))
        b = S.diff(block, strip)
        only_a, only_b = q(1500) - PI * 375, q(0)
        vb = q(60000) - only_a
        area_b = q(9800 - 600 - 50) + PI * 150 + PI * 25 / 2
        said = "with its edge from (0, 0, 25) to (60, 0, 25) rounded with radius 5"
    build.append({"op": "measure", "what": ["compare"], "bodies": ["A", "B"]})
    area = q(9800) + area_b
    hi = enclose(area, 200)[1]
    meas = {"only_a": (only_a, band(enclose(q(only_a), 200)[1], hi)),
            "only_b": (only_b, band(enclose(q(only_b), 200)[1], hi))}
    text = ("Two bodies: A, a 60 x 40 x 25 block with a corner at the origin; B, the same block %s. Compare A with B "
            "and report the volume only A has (only_a, A less B) and only B has (only_b, B less A)." % said)
    deltas = [("only " + ("a" if case != "boss" else "b"), S.diff(block, b) if case != "boss" else S.diff(b, block),
               only_a if case != "boss" else only_b)]
    return Core("compare.feature", SUB, dict(case=case), text, build, ref=S.union(block, b), volume=q(60000) + vb,
                area=area, bodies=2, measures=meas, overlap=True, deltas=deltas)
