"""Sheet metal: a flat sheet with flanges bent up from its edges, and its flat pattern.

A sheet of thickness t is laid on a 100 x 60 rectangle; a flange is bent up from an edge
through a bend angle a (the turn from the sheet's plane: 90 is square), round a bend of
inner radius R. Where the flange sits is fixed by its outer virtual sharp: the folded
part's outer faces, continued, meet in the edge of the rectangle, and the flange's
height H is measured from there along its outer face to its far edge. The flat parts are
then shortened by the setback (R + t) tan(a / 2) on each side of the bend, and the bend
itself is a sector of a ring of radii R and R + t through the angle a:

    volume    = t w (L_flat) + (a / 2) ((R + t)^2 - R^2) w
    flat area = w (L_flat + a (R + K t))

with L_flat the flat lengths left and K the K-factor: the neutral sheet lies at R + K t
in the bend, and the flat pattern keeps its length (the bend allowance a (R + K t)).
The angles have rational tangents of a half angle (tan(a / 2) = 1, 1/2, 2: a = 90, the
3-4-5 angle and its supplement), so the setbacks are rational and a is an arctangent.
A flange shorter than its setback has no flat part and no solid: it must be refused.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, atan, q
from .fam_base import family
from .item import Core, D, P, pick, TAU

SUB = "sheet"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
W, LB, T, R, K = 100, 60, 2, 3, Q(1, 2)
PLANE = {"point": P(0, 0, 0), "x": P(1, 0, 0), "normal": P(0, 0, 1)}
# bend angle: (tan(a/2), cos a, sin a, the angle as an exact value, the angle in words)
ANGLES = {"square": (Q(1), Q(0), Q(1), PI / 2, "90 degrees"),
          "acute": (Q(1, 2), Q(3, 5), Q(4, 5), atan(Q(4, 3)), "the angle whose tangent is 4/3 (about 53.13 degrees)"),
          "obtuse": (Q(2), Q(-3, 5), Q(4, 5), PI - atan(Q(4, 3)),
                     "the angle whose tangent is -4/3 (about 126.87 degrees)")}


def _flange_ref(angle, H):
    """The bend and the flange at the edge y = 60, and where the flat sheet ends (y)."""
    th, c, s, _, _ = ANGLES[angle]
    yA, zA = LB - (R + T) * th, Q(R + T)
    ls = H - (R + T) * th
    ring = S.diff(S.cyl(R + T, W, base=(0, yA, zA), axis="+x"), S.cyl(R, W, base=(0, yA, zA), axis="+x"))
    bend = S.inter(ring, S.half((0, -1, 0), -yA), S.half((0, c, s), c * yA + s * zA))
    # the flange in its own frame (x, across the sheet, along it), turned to the end of the bend
    M = tuple(tuple(Q(x) for x in row) for row in ((1, 0, 0), (0, s, c), (0, -c, s)))
    flange = S.place(S.box((0, R, 0), (W, R + T, ls)), (0, yA, zA), M)
    return S.union(bend, flange), yA, ls


def _core(case, text, build, ref, v, flat, per):
    measures = {"flat_area": (flat, TAU * per + Q(1, 10 ** 9) * 10 ** 4)}
    return Core("sheet.flange", SUB, dict(case=case), text, build + [{"op": "measure", "what": ["flat_area"], "body": "A"}],
                ref=ref, volume=v, area_hi=q(2 * W * 100 + 2000), measures=measures)


CASES = ["square", "acute", "obtuse", "channel", "short"]


@family("sheet.flange", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A 2 thick sheet on a 100 x 60 rectangle with a flange bent up from one edge at 90 "
        "degrees, at a 3-4-5 angle and at its supplement, and from two opposite edges (a "
        "channel); the volume and the flat pattern's area from the bend allowance a (R + K t). "
        "A flange shorter than its setback must be refused.", label=LABEL)
def sheet_flange(case):
    base = {"op": "sheet_base", "name": "A", "plane": PLANE,
            "profile": {"kind": "polygon", "points": [P(0, 0), P(W, 0), P(W, LB), P(0, LB)]},
            "t": D(T), "R": D(R), "k": D(K)}
    head = ("A sheet 2 thick on the rectangle (0, 0) to (100, 60) in the plane z = 0, on its +Z side, with inner "
            "bend radius 3 and K-factor 0.5")

    def flange(y, angle, H):
        return {"op": "sheet_flange", "body": "A", "edge": pick((50, y, T), 2), "tan_half": D(ANGLES[angle][0]),
                "H": D(H)}

    if case == "short":
        text = head + ("; a flange bent up 90 degrees from its edge y = 60, 4 high from the outer virtual sharp (less "
                       "than its bend's setback of 5). Then report the flat pattern's area.")
        return Core("sheet.flange", SUB, dict(case=case), text, [base, flange(LB, "square", 4),
                                                                {"op": "measure", "what": ["flat_area"], "body": "A"}],
                    "invalid")
    H = 20
    if case == "channel":
        th, _, _, a, _ = ANGLES["square"]
        one, yA, ls = _flange_ref("square", H)
        other = S.place(one, (W, LB, 0), tuple(tuple(Q(x) for x in row) for row in ((-1, 0, 0), (0, -1, 0), (0, 0, 1))))
        ref = S.union(S.box((0, LB - yA, 0), (W, yA, T)), one, other)
        flat = (yA - (LB - yA)) + 2 * ls
        v = q(T * W * flat) + a * ((R + T) ** 2 - R * R) * W
        fl = q(W * flat) + a * (R + K * T) * W * 2
        text = head + ("; flanges bent up 90 degrees from its edges y = 0 and y = 60, each 20 high from its outer virtual "
                       "sharp (the outer faces, continued, meet in the rectangle's edge). Then report the flat "
                       "pattern's area.")
        build = [base, flange(LB, "square", H), flange(0, "square", H)]
        return _core(case, text, build, ref, v, fl, 2 * (W + 100))
    th, _, _, a, said = ANGLES[case]
    one, yA, ls = _flange_ref(case, H)
    ref = S.union(S.box((0, 0, 0), (W, yA, T)), one)
    v = q(T * W * (yA + ls)) + a * ((R + T) ** 2 - R * R) * W / 2
    fl = q(W * (yA + ls)) + a * (R + K * T) * W
    text = head + ("; a flange bent up from its edge y = 60 through %s, 20 high from its outer virtual sharp (the outer "
                   "faces, continued, meet in the rectangle's edge). Then report the flat pattern's area." % said)
    return _core(case, text, [base, flange(LB, case, H)], ref, v, fl, 2 * (W + 100))
