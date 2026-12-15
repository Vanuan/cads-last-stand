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
from .fam_base import family, fmt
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


# 0.7.0: other parts (w, d, h, slope), stocks (lo, hi) and parting planes zp; None asks the draft angle
SPLITS = {
    "top": ((40, 30, 20, "1/10"), ((-10, -10, -20), (50, 40, 40)), 20),
    "steep": ((50, 50, 20, "1/2"), ((-10, -10, -15), (60, 60, 35)), 10),
    "sliver_top": ((40, 20, 19, "1/2"), ((-5, -5, -10), (45, 25, 30)), 12),
    "shallow": ((80, 60, 25, "1/100"), ((-10, -10, -10), (90, 70, 40)), 5),
    "tall": ((20, 20, 60, "1/40"), ((-10, -10, -10), (30, 30, 80)), 30),
    "flat": ((100, 80, 5, "1/5"), ((-20, -20, -10), (120, 100, 15)), "2.5"),
    "tight_stock": ((40, 30, 20, "1/10"), ((-1, -1, -1), (41, 31, 21)), 10),
    "off_stock": ((30, 40, 15, "1/8"), ((-30, -5, -10), (45, 60, 50)), 6),
    "low_parting": ((60, 40, 30, "1/20"), ((-10, -10, -20), (70, 50, 40)), 1),
    "high_parting": ((36, 24, 12, "1/4"), ((-6, -6, -6), (42, 30, 18)), 11),
    "long": ((200, 20, 10, "1/4"), ((-10, -10, -10), (210, 30, 20)), 5),
    "quarter": ((60, 40, 30, "1/20"), ((-10, -10, -10), (70, 50, 50)), "7.5"),
    "deep_stock": ((25, 25, 10, "1/5"), ((-25, -25, -50), (50, 50, 30)), 4),
}
ANGLES = {"angle_45": (60, 60, 20, "1"), "angle_half": (50, 40, 10, "1/2"),
          "angle_shallow": (80, 60, 25, "1/100"), "angle_34": (40, 40, 16, "3/4")}
ADDED = list(SPLITS) + list(ANGLES)


def _drafted(w, d, h, k):
    """The block w x d at z = 0, h high, each side moving in by k z."""
    if not (w - 2 * k * h > 0 and d - 2 * k * h > 0):
        raise ValueError("the drafted sides meet below the top")
    return S.inter(S.box((0, 0, 0), (w, d, h)), S.half((-1, 0, k), 0), S.half((1, 0, k), w),
                   S.half((0, -1, k), 0), S.half((0, 1, k), d))


def _slab(w, d, k, z0, z1):
    """The drafted part's volume between heights z0 and z1 (the prismatoid rule)."""
    def area(z):
        return (w - 2 * k * z) * (d - 2 * k * z)
    return (z1 - z0) * (area(z0) + area(z1) + 4 * area((z0 + z1) / 2)) / 6


def _part_area_hi(w, d, h, k):
    """The bottom, the top and the four sides, each side's slant height h sqrt(1 + k^2) taken
    as h (1 + k)."""
    w1, d1 = w - 2 * k * h, d - 2 * k * h
    return w * d + w1 * d1 + (w + w1 + d + d1) * h * (1 + k)


def _words(w, d, h, k):
    return ("A part: the rectangle (0, 0) to (%s, %s) in the plane z = 0 extruded %s along +Z with every wall moving "
            "inward by %s of the height (a draft of slope %s for a pull along +Z)" % (fmt(w), fmt(d), fmt(h), k, k))


def _added(case):
    if case in ANGLES:
        w, d, h, k = (Q(x) for x in ANGLES[case])
        part = _drafted(w, d, h, k)
        step = extrude_step("P", sketch_plane(), rect(0, 0, w, d), h, taper=-k)
        # the point on the side x = k z at mid-height; every other face is at least this far
        margin = min(h / 2, (d - k * h) / 2 / (1 + k))
        at = (k * h / 2, d / 2, h / 2)
        build = [step, {"op": "measure", "what": ["draft_angle"], "body": "P", "face": pick(at, margin),
                        "pull": P(0, 0, 1)}]
        text = _words(w, d, h, ANGLES[case][3]) + (". Report the draft angle of its side at (%s, %s, %s) against the "
                                                   "pull +Z, in radians (draft_angle)." % tuple(fmt(x) for x in at))
        meas = {"draft_angle": (atan(k), 2 * TAU / h + Q(1, 10 ** 9))}
        return Core("mold.split", SUB, dict(case=case), text, build, ref=part, volume=q(_slab(w, d, k, Q(0), h)),
                    area_hi=q(_part_area_hi(w, d, h, k)), measures=meas)
    (w, d, h, k), (lo, hi), zp = SPLITS[case]
    w, d, h, k, zp = Q(w), Q(d), Q(h), Q(k), Q(zp)
    lo, hi = tuple(Q(x) for x in lo), tuple(Q(x) for x in hi)
    if not (lo[0] < 0 and lo[1] < 0 and lo[2] < 0 and hi[0] > w and hi[1] > d and hi[2] > h and 0 <= zp <= h):
        raise ValueError("the stock does not hold the part")
    part = _drafted(w, d, h, k)
    vp = _slab(w, d, k, Q(0), h)
    below = S.box(lo, (hi[0], hi[1], zp))
    above = S.box((lo[0], lo[1], zp), hi)
    W, Dp = hi[0] - lo[0], hi[1] - lo[1]
    vcore = W * Dp * (zp - lo[2]) - _slab(w, d, k, Q(0), zp)
    vcav = W * Dp * (hi[2] - zp) - _slab(w, d, k, zp, h)
    vstock = W * Dp * (hi[2] - lo[2])
    split = {"op": "mold_split", "part": "P", "stock": {"min": P(*lo), "size": P(W, Dp, hi[2] - lo[2])},
             "pull": P(0, 0, 1), "parting": {"point": P(0, 0, zp), "normal": P(0, 0, 1)}}
    # a point in each piece beside the part, off its walls and the parting plane
    e0 = min(Q(5), -lo[0] / 2, -lo[1] / 2, (zp - lo[2]) / 2)
    e1 = min(Q(5), -lo[0] / 2, -lo[1] / 2, (hi[2] - zp) / 2)
    pts = [(lo[0] + e0, lo[1] + e0, lo[2] + e0), (lo[0] + e1, lo[1] + e1, hi[2] - e1)]
    ask = {"op": "measure", "what": ["volume_at"], "points": [P(*p) for p in pts]}
    area_stock = 2 * (W * Dp + Dp * (hi[2] - lo[2]) + (hi[2] - lo[2]) * W)
    pa = _part_area_hi(w, d, h, k)
    meas = {"volume_at.0": (q(vcore), TAU * (area_stock + pa) + vcore / 10 ** 9),
            "volume_at.1": (q(vcav), TAU * (area_stock + pa) + vcav / 10 ** 9)}
    f = lambda v: "(%s)" % ", ".join(fmt(x) for x in v)                       # noqa: E731
    text = _words(w, d, h, SPLITS[case][0][3]) + (
        ". Then make its mold: a stock block from %s to %s less the part, split by the parting plane z = %s square to "
        "the pull +Z into a cavity (above) and a core (below); the part stays. Report the volume of the body holding "
        "%s (volume_at.0) and of the body holding %s (volume_at.1)." % (f(lo), f(hi), fmt(zp), f(pts[0]), f(pts[1])))
    return Core("mold.split", SUB, dict(case=case), text,
                [extrude_step("P", sketch_plane(), rect(0, 0, w, d), h, taper=-k), split, ask],
                ref=S.box(lo, hi), volume=q(vstock), area_hi=q(area_stock * 2 + 2 * pa), bodies=3, measures=meas,
                deltas=[("core", S.diff(below, part), q(vcore)), ("cavity", S.diff(above, part), q(vcav)),
                        ("part", part, q(vp))],
                traps={"the part dropped": q(vstock - vp), "the part not taken out": q(vstock + vp)})


@family("mold.split", SUB, [], [dict(ONE, case=c) for c in ("bottom", "middle", "angle")]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A drafted block in a stock block split into core and cavity by a parting plane at its "
        "bottom and at mid-height (the volume of each piece and of the three together), and "
        "the draft angle of a drafted side against the pull.", label=LABEL)
def mold_split(case):
    if case in ADDED:
        return _added(case)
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
