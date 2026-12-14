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
from .exact import PI, q
from .fam_base import family, box_step, cyl_step
from .item import Core, D, P, TAU

SUB = "link"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
EDITS = {"radius": ({"r": 7}, 7, 15), "height": ({"h": 20}, 5, 20)}


@family("link.follow", SUB, [], [dict(ONE, case=c) for c in EDITS],
        "A block cut by a linked copy of a plate with a boss; the boss's radius or height is "
        "then edited, and the block's hole must follow it.", label=LABEL)
def link_follow(case):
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
