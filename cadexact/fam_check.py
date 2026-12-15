"""Model checking: count the edges shorter than a length on a part with a known count.

A model check flags tiny edges, which trouble meshing and machining. `short_edges` asks the
program's own check for how many edges of the body are shorter than `length`. Only
planar faces and straight edges here, so no program has a seam or a split circle to add:
a block with a 0.5 x 0.5 notch along one top edge (four short edges, at the notch's ends)
and a block with one vertical edge chamfered 0.5 (two, the chamfer's ends, 0.5 sqrt 2).
0.7.0 adds eighteen more parts: notches, slots, pockets, holes, a rib, steps and chamfers,
asked about lengths from 0.1 to 4, with counts from none to 720. A tool that cuts reaches
past the faces it opens, and nothing is joined flush with a face, so no face is left split
in two where a program might not merge it.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import q, sqrt
from .fam_base import family, box_step, box_area, fmt
from .item import Core, D, pick

SUB = "check"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


# 0.7.0: other parts, each with its count worked by hand (docs/DERIVATIONS.md). Every cut
# tool reaches past the faces it opens, so no face of a tool lies on a face of the part, and
# no edge of any part is within a tenth of the length asked of it.
ADDED = ("corner_notch", "slot_across", "slot_along", "four_chamfers", "chamfer_unequal", "comb_20",
         "pockets_60", "thin_wall_tray", "small_box", "terrace", "rib", "shallow_pocket", "square_holes",
         "chamfered_bar", "relief_groove", "cross_slots", "top_chamfers", "deep_pockets")

BLOCK = "A 60 x 40 x 25 block with a corner at the origin"


def _q(v):
    return tuple(Q(x) for x in v)


def _tool(name, lo, hi, mode="cut"):
    lo, hi = _q(lo), _q(hi)
    return box_step(name, lo, tuple(b - a for a, b in zip(lo, hi)), mode=mode, target="A")


def _cut_text(boxes):
    return "less " + " and ".join("the box from (%s) to (%s)" % (", ".join(fmt(x) for x in _q(lo)),
                                                                 ", ".join(fmt(x) for x in _q(hi)))
                                  for lo, hi in boxes)


def _cut_part(boxes, base=((0, 0, 0), (60, 40, 25))):
    """The build and reference of a block less boxes, cut one step each."""
    build = [box_step("A", _q(base[0]), tuple(b - a for a, b in zip(_q(base[0]), _q(base[1]))))]
    build += [_tool("C%d" % k, lo, hi) for k, (lo, hi) in enumerate(boxes)]
    ref = S.box(_q(base[0]), _q(base[1]))
    if boxes:
        ref = S.diff(ref, S.union(*[S.box(_q(lo), _q(hi)) for lo, hi in boxes]))
    return build, ref


def _added(case):
    """(what the part is, build, reference, volume, area, the length asked, the count)."""
    if case == "corner_notch":
        boxes = [(("59.6", "39.6", "24.6"), (61, 41, 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": its corner at (60, 40, 25) notched 0.4 each way",
                build, ref, q(60000) - q(Q("0.064")), q(9800), 1, 9)
    if case == "slot_across":
        boxes = [((30, -1, 23), ("30.3", 41, 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": a slot 0.3 wide and 2 deep across its top",
                build, ref, q(59976), q(Q("9958.8")), 1, 2)
    if case == "slot_along":
        boxes = [((-1, 20, 22), (61, "20.2", 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": a slot 0.2 wide and 3 deep along its top",
                build, ref, q(59964), q(Q("10158.8")), 4, 6)
    if case == "four_chamfers":
        d = Q("0.6")
        ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((-1, -1, 0), -d), S.half((1, -1, 0), 60 - d),
                      S.half((1, 1, 0), 100 - d), S.half((-1, 1, 0), 40 - d))
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "chamfer", "body": "A", "edges": [pick((x, y, Q(25, 2)), 10) for x, y in ((0, 0), (60, 0), (60, 40), (0, 40))],
                  "d1": D(d), "d2": D(d)}]
        return (BLOCK + ", its four vertical edges chamfered with setbacks of 0.6",
                build, ref, q(59982), q(Q("9678.56")) + 60 * sqrt(q(2)), 1, 8)
    if case == "chamfer_unequal":
        # the cut plane through (y, z) = (0.9, 25) and (0, 23.8): 0.9 z - 1.2 y = 21.42
        ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((0, Q("-1.2"), Q("0.9")), Q("21.42")))
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "chamfer", "body": "A", "edges": [pick((30, 0, 25), 10)], "d1": D(Q("0.9")), "d2": D(Q("1.2")),
                  "d1_face": pick((30, 20, 25), 10)}]
        return (BLOCK + ", its top edge along X at Y = 0 chamfered: 0.9 back along the top face Z = 25 and 1.2 "
                "down the face Y = 0",
                build, ref, q(Q("59967.6")), q(Q("9762.92")), 2, 2)
    if case == "comb_20":
        boxes = [((Q(6) + Q(5, 2) * k, -1, 23), (Q(6) + Q(5, 2) * k + Q(1, 2), 41, 26)) for k in range(20)]
        build, ref = _cut_part(boxes)
        return (BLOCK + " less 20 boxes, the k-th from (6 + 2.5 k, -1, 23) to (6.5 + 2.5 k, 41, 26) for k = 0..19: "
                "20 slots 0.5 wide and 2 deep across its top, 2 apart",
                build, ref, q(59200), q(12960), 1, 40)
    if case == "pockets_60":
        boxes = [((5 + 5 * i, 5 + 6 * j, "24.2"), (Q("5.6") + 5 * i, Q("5.6") + 6 * j, 26)) for j in range(6) for i in range(10)]
        build, ref = _cut_part(boxes)
        return (BLOCK + " less 60 boxes from (5 + 5 i, 5 + 6 j, 24.2) to (5.6 + 5 i, 5.6 + 6 j, 26) for i = 0..9, "
                "j = 0..5: 60 square pockets 0.6 across and 0.8 deep in its top",
                build, ref, q(Q("59982.72")), q(Q("9915.2")), 1, 720)
    if case == "thin_wall_tray":
        boxes = [(("0.6", "0.6", 1), ("59.4", "39.4", 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": a tray with walls 0.6 thick and a floor 1 thick",
                build, ref, q(Q("5245.44")), q(Q("14484.8")), 1, 0)
    if case == "small_box":
        build = [box_step("A", (0, 0, 0), (Q("0.7"), Q("0.5"), Q("0.3")))]
        return ("A 0.7 x 0.5 x 0.3 block with a corner at the origin",
                build, S.box((0, 0, 0), (Q("0.7"), Q("0.5"), Q("0.3"))), q(Q("0.105")), q(Q("1.42")), Q("0.6"), 8)
    if case == "terrace":
        boxes = [((30, -1, "24.5"), (61, 41, 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": its top stepped down 0.5 beyond X = 30",
                build, ref, q(59400), q(9770), 1, 2)
    if case == "rib":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)), _tool("R", (5, "19.6", 25), (55, "20.4", 27), mode="join")]
        ref = S.union(S.box((0, 0, 0), (60, 40, 25)), S.box((5, Q("19.6"), 25), (55, Q("20.4"), 27)))
        return (BLOCK + " and the box from (5, 19.6, 25) to (55, 20.4, 27) joined on its top: a rib 0.8 thick and 2 high",
                build, ref, q(60080), q(Q("10003.2")), 1, 4)
    if case == "shallow_pocket":
        boxes = [((25, 15, "24.95"), (35, 25, 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": a pocket 10 x 10 and 0.05 deep in its top",
                build, ref, q(59995), q(9802), Q("0.1"), 4)
    if case == "square_holes":
        boxes = [((4 + 6 * i, 4 + 6 * j, -1), (Q("4.8") + 6 * i, Q("4.8") + 6 * j, 3)) for j in range(3) for i in range(4)]
        build, ref = _cut_part(boxes, base=((0, 0, 0), (30, 20, 2)))
        return ("A 30 x 20 x 2 plate with a corner at the origin less 12 boxes from (4 + 6 i, 4 + 6 j, -1) to "
                "(4.8 + 6 i, 4.8 + 6 j, 3) for i = 0..3, j = 0..2: 12 square holes 0.8 across through it",
                build, ref, q(Q("1184.64")), q(Q("1461.44")), 1, 96)
    if case == "chamfered_bar":
        d = Q("0.4")
        ref = S.inter(S.box((0, 0, 0), (50, 3, 3)), S.half((0, -1, -1), -d), S.half((0, 1, -1), 3 - d),
                      S.half((0, 1, 1), 6 - d), S.half((0, -1, 1), 3 - d))
        build = [box_step("A", (0, 0, 0), (50, 3, 3)),
                 {"op": "chamfer", "body": "A", "edges": [pick((25, y, z), 1) for y, z in ((0, 0), (3, 0), (3, 3), (0, 3))],
                  "d1": D(d), "d2": D(d)}]
        return ("A 50 x 3 x 3 bar with a corner at the origin, its four edges along X chamfered with setbacks of 0.4",
                build, ref, q(434), q(Q("457.36")) + 80 * sqrt(q(2)), 1, 8)
    if case == "relief_groove":
        boxes = [((30, -1, 15), (61, 41, 26)), (("29.6", -1, "14.6"), ("30.4", 41, "15.4"))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": a step 10 deep beyond X = 30 with a relief groove 0.8 square "
                "along its inner edge",
                build, ref, q(Q("47980.8")), q(Q("9263.04")), 1, 8)
    if case == "cross_slots":
        boxes = [(("29.8", -1, "23.5"), ("30.2", 41, 26)), ((-1, "19.8", "23.5"), (61, "20.2", 26))]
        build, ref = _cut_part(boxes)
        return (BLOCK + " " + _cut_text(boxes) + ": two slots 0.4 wide and 1.5 deep crossing on its top",
                build, ref, q(Q("59940.24")), q(Q("10095.2")), 2, 16)
    if case == "top_chamfers":
        d = Q(1, 2)
        ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((0, -1, 1), 25 - d), S.half((0, 1, 1), 65 - d),
                      S.half((-1, 0, 1), 25 - d), S.half((1, 0, 1), 85 - d))
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "chamfer", "body": "A", "edges": [pick(p, 10) for p in ((30, 0, 25), (60, 20, 25), (30, 40, 25), (0, 20, 25))],
                  "d1": D(d), "d2": D(d)}]
        return (BLOCK + ", the four edges of its top face chamfered with setbacks of 0.5",
                build, ref, q(Q(359851, 6)), q(9601) + 99 * sqrt(q(2)), 1, 4)
    if case == "deep_pockets":
        boxes = [((10 + 10 * k, 20, 15), (Q("10.5") + 10 * k, Q("20.5"), 26)) for k in range(5)]
        build, ref = _cut_part(boxes)
        return (BLOCK + " less 5 boxes from (10 + 10 k, 20, 15) to (10.5 + 10 k, 20.5, 26) for k = 0..4: five "
                "square pockets 0.5 across and 10 deep in its top",
                build, ref, q(Q("59987.5")), q(9900), 1, 40)
    raise ValueError(case)


@family("check.short_edges", SUB, [], [dict(ONE, case=c) for c in ("notch", "chamfer")]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "The edges shorter than 1 on a block with a 0.5 notch along a top edge (4) and on a "
        "block with a vertical edge chamfered 0.5 (2); and eighteen more parts, each counted by hand.",
        label=LABEL)
def check_short_edges(case):
    if case in ADDED:
        what, build, ref, v, area, length, n = _added(case)
        build = build + [{"op": "measure", "what": ["short_edges"], "body": "A", "length": D(length)}]
        text = "%s. Report how many of its edges are shorter than %s (short_edges)." % (what, fmt(length))
        return Core("check.short_edges", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area,
                    measures={"short_edges": (q(n), Q(1, 2))})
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
