"""Linked geometry: one part's hole follows another part's boss after the boss changes.

Part A is a plate with a round boss; part B is a block resting on the plate, cut by a
linked copy of A (`link`: a body that is A as it stands now, and stays A as A changes,
such as a derived part or a body linked in from A's own document). Then A's boss is
edited (`edit`) and the model rebuilt: B's hole must follow. The expected part is the one
built directly with the boss's new size. The two parts fill the box under B's top
whatever the boss, so each part is asked by a point inside it (`volume_at`).
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, enclose
from .fam_base import family, box_step, cyl_step, box_area, fmt
from .item import Core, D, P, TAU

SUB = "link"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
EDITS = {"radius": ({"r": 7}, 7, 15), "height": ({"h": 20}, 5, 20)}
# 0.7.0: (a, b, c, hb, x, y, r0, h0, r1, h1): an a x b x c plate, B the block hb tall on it, the
# boss at (x, y) of radius r0 and height h0 edited to r1 and h1; every boss stays inside B
ADDED = {
    "r_up": (60, 40, 10, 20, 30, 20, 5, 15, 9, 15), "r_down": (60, 40, 10, 20, 30, 20, 8, 12, 3, 12),
    "h_up": (60, 40, 10, 20, 30, 20, 5, 10, 5, 18), "h_down": (60, 40, 10, 20, 30, 20, 6, 18, 6, 4),
    "both": (60, 40, 10, 20, 30, 20, 5, 15, 10, 8), "flush": (80, 50, 12, 25, 40, 25, 6, 10, 6, 25),
    "off_centre": (60, 40, 10, 20, 15, 12, 4, 15, 6, 15), "thin_plate": (100, 60, 2, 30, 50, 30, 10, 20, 15, 20),
    "tall_block": (40, 40, 8, 60, 20, 20, 5, 30, 5, 55), "wide_boss": (120, 80, 15, 25, 60, 40, 20, 10, 35, 10),
    "small": (20, 20, 5, 10, 10, 10, 2, 5, "3.5", 5), "needle": (60, 40, 10, 40, 30, 20, 1, 20, "0.5", 35),
    "square_plate": (50, 50, 10, 30, 25, 25, 10, 20, 20, 20), "long_plate": (200, 30, 10, 20, 100, 15, 5, 10, 12, 10),
    "sliver_boss": (60, 40, 10, 20, 30, 20, 5, 15, 5, "0.5"), "corner_boss": (60, 40, 10, 20, 8, 8, 3, 10, 6, 10),
    "both_down": (60, 40, 10, 20, 30, 20, 10, 18, 4, 6), "deep_block": (60, 40, 30, 40, 30, 20, 5, 15, 8, 35),
}


def _added(case):
    a, b, c, hb, x, y, r0, h0, r1, h1 = (Q(t) for t in ADDED[case])
    for r, h in ((r0, h0), (r1, h1)):
        if not (r < x < a - r and r < y < b - r and h <= hb and x - r > 1 and y - r > 1):
            raise ValueError("the boss does not stay inside B")
    change = {k: D(v) for k, v, old in (("r", r1, r0), ("h", h1, h0)) if v != old}
    pa, pb = P(1, 1, c / 2), P(1, 1, c + hb / 2)
    build = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("P", (x, y, c), r0, h0, mode="join", target="A"),
             box_step("B", (0, 0, c), (a, b, hb)),
             {"op": "link", "name": "L", "source": "A"},
             {"op": "combine", "target": "B", "tool": "L", "mode": "cut"},
             {"op": "edit", "step": "P", "set": change},
             {"op": "measure", "what": ["volume_at"], "points": [pa, pb]}]
    boss = S.cyl(r1, h1, base=(x, y, c))
    part_a = S.union(S.box((0, 0, 0), (a, b, c)), boss)
    part_b = S.diff(S.box((0, 0, c), (a, b, c + hb)), boss)
    va, vb = a * b * c + PI * r1 * r1 * h1, a * b * hb - PI * r1 * r1 * h1
    wall = PI * 2 * r1 * h1
    area_a, area_b = q(box_area(a, b, c)) + wall, q(box_area(a, b, hb)) + wall
    meas = {"volume_at.0": (va, TAU * enclose(area_a, 60)[1] + Q(1, 10 ** 4)),
            "volume_at.1": (vb, TAU * enclose(area_b, 60)[1] + Q(1, 10 ** 4))}
    said = " and ".join(("radius to %s" if k == "r" else "height to %s") % v for k, v in change.items())
    f = fmt
    text = ("Part A: a %s x %s x %s plate with a corner at the origin and a boss P joined to it, a cylinder of radius %s "
            "and height %s along Z on (%s, %s, %s). Part B: the block from (0, 0, %s) to (%s, %s, %s). Make L, a linked "
            "copy of A (it follows A as A changes), and cut L from B. Then edit P's %s and rebuild: B's hole follows "
            "the boss. Report the volume of the body holding (1, 1, %s) (volume_at.0) and of the body holding (1, 1, "
            "%s) (volume_at.1)." % (f(a), f(b), f(c), f(r0), f(h0), f(x), f(y), f(c), f(c), f(a), f(b), f(c + hb),
                                     said, f(c / 2), f(c + hb / 2)))
    return Core("link.follow", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (a, b, c + hb)),
                volume=q(a * b * (c + hb)), area_hi=area_a + area_b, bodies=2, measures=meas,
                deltas=[("A", part_a, va), ("B", part_b, vb)],
                traps={"the link not followed": q(a * b * (c + hb)) + PI * (r1 * r1 * h1 - r0 * r0 * h0)})


@family("link.follow", SUB, [], [dict(ONE, case=c) for c in EDITS] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A block cut by a linked copy of a plate with a boss; the boss's radius or height is "
        "then edited, and the block's hole must follow it.", label=LABEL)
def link_follow(case):
    if case in ADDED:
        return _added(case)
    change, r, h = EDITS[case]
    build = [box_step("A", (0, 0, 0), (60, 40, 10)), cyl_step("P", (30, 20, 10), 5, 15, mode="join", target="A"),
             box_step("B", (0, 0, 10), (60, 40, 20)),
             {"op": "link", "name": "L", "source": "A"},
             {"op": "combine", "target": "B", "tool": "L", "mode": "cut"},
             {"op": "edit", "step": "P", "set": {k: D(v) for k, v in change.items()}},
             {"op": "measure", "what": ["volume_at"], "points": [P(5, 5, 5), P(5, 5, 25)]}]
    a = S.union(S.box((0, 0, 0), (60, 40, 10)), S.cyl(r, h, base=(30, 20, 10)))
    b = S.diff(S.box((0, 0, 10), (60, 40, 30)), S.cyl(r, h, base=(30, 20, 10)))
    va, vb = q(24000) + PI * r * r * h, q(48000) - PI * r * r * h
    area = q(2 * (2400 + 600 + 400) * 2) + PI * 2 * r * h * 2
    meas = {"volume_at.0": (va, TAU * 8000 + Q(1, 10 ** 4)), "volume_at.1": (vb, TAU * 12000 + Q(1, 10 ** 4))}
    what = "radius to 7" if case == "radius" else "height to 20"
    text = ("Part A: a 60 x 40 x 10 plate with a corner at the origin and a boss P joined to it, a cylinder of radius 5 "
            "and height 15 along Z on (30, 20, 10). Part B: the block from (0, 0, 10) to (60, 40, 30). Make L, a linked "
            "copy of A (it follows A as A changes), and cut L from B. Then edit P's %s and rebuild: B's hole follows "
            "the boss. Report the volume of the body holding (5, 5, 5) (volume_at.0) and of the body holding (5, 5, "
            "25) (volume_at.1)." % what)
    return Core("link.follow", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (60, 40, 30)),
                volume=q(72000), area_hi=area, bodies=2, measures=meas,
                deltas=[("A", a, va), ("B", b, vb)],
                traps={"the link not followed": q(72000) + PI * (r * r * h - 25 * 15)})
