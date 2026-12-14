"""Mold tools: a drafted part split into core and cavity in a stock block, and a draft angle.

The part is a 40 x 30 block 20 high whose four sides are drafted inward by a slope of 1/10
going up (+Z, the pull): a frustum of rectangles, by the prismatoid rule
V = h (A0 + A1 + 4 Am) / 6. A `mold_split` step puts a stock block round it and splits the
stock less the part by a parting plane square to the pull: the cavity on the pull's side,
the core on the other; the part stays. The three volumes sum to the stock's, and each is
asked by a point inside it (`volume_at`). With the parting plane at the part's bottom the
core is a plain slab; at mid-height each half holds a frustum's worth of hole.
`draft_angle` reads the angle between a drafted face and the pull: atan(1/10).
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import q, atan
from .fam_sketch import extrude_step, sketch_plane, rect
from .fam_base import family
from .item import Core, P, pick, TAU

SUB = "mold"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
SLOPE = Q(1, 10)
STOCK = ((-10, -10, -20), (50, 40, 40))


def _part():
    """The drafted block: [0, 40] x [0, 30] at z = 0, each side moving in by z / 10."""
    return S.inter(S.box((0, 0, 0), (40, 30, 20)), S.half((-1, 0, SLOPE), 0), S.half((1, 0, SLOPE), 40),
                   S.half((0, -1, SLOPE), 0), S.half((0, 1, SLOPE), 30))


def _frustum(z0, z1):
    """The part's volume between heights z0 and z1."""
    def area(z):
        return (40 - 2 * SLOPE * z) * (30 - 2 * SLOPE * z)
    return (z1 - z0) * (area(z0) + area(z1) + 4 * area((z0 + z1) / 2)) / 6


def _part_step():
    return extrude_step("P", sketch_plane(), rect(0, 0, 40, 30), 20, taper=-SLOPE)


PART_TEXT = ("A part: the rectangle (0, 0) to (40, 30) in the plane z = 0 extruded 20 along +Z with every wall moving "
             "inward by 1/10 of the height (a draft of slope 1/10 for a pull along +Z)")
AREA_HI = q(4790)        # 2136 + 264 sqrt(101): the bottom, the top and four drafted sides


@family("mold.split", SUB, [], [dict(ONE, case=c) for c in ("bottom", "middle", "angle")],
        "A drafted block in a stock block split into core and cavity by a parting plane at its "
        "bottom and at mid-height (the volume of each piece and of the three together), and "
        "the draft angle of a drafted side against the pull.", label=LABEL)
def mold_split(case):
    part = _part()
    vp = _frustum(Q(0), Q(20))
    if case == "angle":
        build = [_part_step(), {"op": "measure", "what": ["draft_angle"], "body": "P", "face": pick((1, 15, 10), 5),
                                "pull": P(0, 0, 1)}]
        text = PART_TEXT + (". Report the draft angle of its side at (1, 15, 10) against the pull +Z, in radians "
                            "(draft_angle).")
        # the face moved by TAU at each end turns by at most 2 TAU over its height
        meas = {"draft_angle": (atan(SLOPE), 2 * TAU / 20 + Q(1, 10 ** 9))}
        return Core("mold.split", SUB, dict(case=case), text, build, ref=part, volume=q(vp), area_hi=AREA_HI,
                    measures=meas)
    zp = 0 if case == "bottom" else 10
    lo, hi = STOCK
    stock = S.box(lo, hi)
    below = S.box(lo, (hi[0], hi[1], zp))
    above = S.box((lo[0], lo[1], zp), hi)
    core = S.diff(below, part)
    cavity = S.diff(above, part)
    w, d = hi[0] - lo[0], hi[1] - lo[1]
    vcore = Q(w * d * (zp - lo[2])) - _frustum(Q(0), Q(zp))
    vcav = Q(w * d * (hi[2] - zp)) - _frustum(Q(zp), Q(20))
    vstock = Q(w * d * (hi[2] - lo[2]))
    split = {"op": "mold_split", "part": "P", "stock": {"min": P(*lo), "size": P(w, d, hi[2] - lo[2])},
             "pull": P(0, 0, 1), "parting": {"point": P(0, 0, zp), "normal": P(0, 0, 1)}}
    pts = [(-5, -5, lo[2] + 5), (-5, -5, hi[2] - 5)]
    ask = {"op": "measure", "what": ["volume_at"], "points": [P(*p) for p in pts]}
    area_stock = 2 * (w * d + d * 60 + 60 * w)
    meas = {"volume_at.0": (q(vcore), TAU * (area_stock + 4790) + Q(vcore) / 10 ** 9),
            "volume_at.1": (q(vcav), TAU * (area_stock + 4790) + Q(vcav) / 10 ** 9)}
    text = PART_TEXT + (". Then make its mold: a stock block from (-10, -10, -20) to (50, 40, 40) less the part, "
                        "split by the parting plane z = %d square to the pull +Z into a cavity (above) and a core "
                        "(below); the part stays. Report the volume of the body holding (-5, -5, %d) (volume_at.0) "
                        "and of the body holding (-5, -5, 35) (volume_at.1)." % (zp, lo[2] + 5))
    return Core("mold.split", SUB, dict(case=case), text, [_part_step(), split, ask], ref=stock, volume=q(vstock),
                area_hi=q(area_stock * 2 + 2 * 4790), bodies=3, measures=meas,
                deltas=[("core", core, q(vcore)), ("cavity", cavity, q(vcav)), ("part", part, q(vp))],
                traps={"the part dropped": q(vstock) - q(vp), "the part not taken out": q(vstock) + q(vp)})
