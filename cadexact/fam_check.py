"""Model checking: count the edges shorter than a length on a part with a known count.

A model check flags tiny edges, which trouble meshing and machining. `short_edges` asks the
program's own check for how many edges of the body are shorter than `length`. Only
planar faces and straight edges here, so no program has a seam or a split circle to add:
a block with a 0.5 x 0.5 notch along one top edge (four short edges, at the notch's ends)
and a block with one vertical edge chamfered 0.5 (two, the chamfer's ends, 0.5 sqrt 2).
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import q
from .fam_base import family, box_step, box_area
from .item import Core, D, pick

SUB = "check"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


@family("check.short_edges", SUB, [], [dict(ONE, case=c) for c in ("notch", "chamfer")],
        "The edges shorter than 1 on a block with a 0.5 notch along a top edge (4) and on a "
        "block with a vertical edge chamfered 0.5 (2).", label=LABEL)
def check_short_edges(case):
    ask = {"op": "measure", "what": ["short_edges"], "body": "A", "length": D(1)}
    if case == "notch":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 box_step("N", (Q("59.5"), 0, Q("24.5")), (Q("0.5"), 40, Q("0.5")), mode="cut", target="A"), ask]
        ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.box((Q("59.5"), 0, Q("24.5")), (60, 40, 25)))
        v, area, n = q(60000) - q(Q(1, 4) * 40), q(box_area(60, 40, 25)) - q(Q(1, 2)), 4
        text = ("A 60 x 40 x 25 block with a corner at the origin less the box from (59.5, 0, 24.5) to (60, 40, 25): "
                "a notch 0.5 x 0.5 along its top edge at x = 60. Report how many of its edges are shorter than 1 "
                "(short_edges).")
    else:
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "chamfer", "body": "A", "edges": [pick((60, 40, 12), 10)], "d1": D(Q(1, 2)), "d2": D(Q(1, 2))},
                 ask]
        ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((1, 1, 0), Q("99.5")))
        # the chamfer face (0.5 sqrt 2 x 25) replaces two strips of 0.5 x 25 and two corners of 1/8
        v, area, n = q(60000) - q(Q(1, 8) * 25), None, 2
        text = ("A 60 x 40 x 25 block with a corner at the origin, its vertical edge at (60, 40) chamfered with setbacks "
                "of 0.5. Report how many of its edges are shorter than 1 (short_edges).")
        return Core("check.short_edges", SUB, dict(case=case), text, build, ref=ref, volume=v,
                    area_hi=q(box_area(60, 40, 25)), measures={"short_edges": (q(n), Q(1, 2))})
    return Core("check.short_edges", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area,
                measures={"short_edges": (q(n), Q(1, 2))})
