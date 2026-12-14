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
from .item import Core, pick, band

SUB = "compare"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = ["hole", "boss", "round"]


@family("compare.feature", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A block compared with the same block with a hole, with a boss and with one edge "
        "rounded: the volume only the first has and only the second has.", label=LABEL)
def compare_feature(case):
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
