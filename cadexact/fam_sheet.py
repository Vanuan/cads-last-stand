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
import math
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, atan, q
from .fam_base import family, fmt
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
# 0.7.0: (w, lb, t, R, K, tan(a/2), H, flanges): the sheet on (0, 0) to (w, lb), a flange from
# the edge y = lb (1) or from both long edges (2); an H or lb shorter than the setback is refused
ADDED = {
    "square_thick": (80, 50, 3, 2, "0.4", 1, 25, 1),
    "square_thin": (120, 70, 1, 1, "0.3", 1, 15, 1),
    "acute_k25": (100, 60, 2, 4, "0.25", "0.5", 30, 1),
    "obtuse_big_R": (60, 40, "1.5", 10, "0.5", 2, 40, 1),
    "shallow": (100, 60, 2, 3, "0.5", "0.25", 20, 1),
    "steep": (50, 80, 1, 2, "0.5", 4, 30, 1),
    "open_112": (90, 50, 2, 2, "0.4", "1.5", 25, 1),
    "low_23": (70, 45, "2.5", 5, "0.33", "0.2", 18, 1),
    "near_74": (110, 55, "1.2", "1.8", "0.45", "0.75", 22, 1),
    "channel_thin": (150, 80, 1, 1, "0.5", 1, 30, 2),
    "channel_acute": (100, 100, 2, 3, "0.5", "0.5", 25, 2),
    "channel_obtuse": (80, 120, "1.5", "2.5", "0.4", 2, 35, 2),
    "short_obtuse": (100, 60, 2, 3, "0.5", 2, 8, 1),
    "short_thin": (80, 50, 1, 4, "0.5", "0.5", 2, 1),
    "short_base": (100, 4, 2, 3, "0.5", 1, 20, 1),
}


def _angle(th):
    """cos a, sin a, a and words for the bend whose half angle has tangent th."""
    c, sn = (1 - th * th) / (1 + th * th), 2 * th / (1 + th * th)
    if c == 0:
        return c, sn, PI / 2, "90 degrees"
    a = atan(sn / c) if c > 0 else PI - atan(sn / -c)
    deg = math.degrees(2 * math.atan(float(th)))
    return c, sn, a, "the angle whose tangent is %s (about %.2f degrees)" % (sn / c, deg)


def _one_flange(w, lb, t, R, th, c, sn, H):
    """The bend and the flange at the edge y = lb, where the flat sheet ends (y) and the
    flange's flat length."""
    yA, zA = lb - (R + t) * th, R + t
    ls = H - (R + t) * th
    ring = S.diff(S.cyl(R + t, w, base=(0, yA, zA), axis="+x"), S.cyl(R, w, base=(0, yA, zA), axis="+x"))
    bend = S.inter(ring, S.half((0, -1, 0), -yA), S.half((0, c, sn), c * yA + sn * zA))
    M = tuple(tuple(Q(x) for x in row) for row in ((1, 0, 0), (0, sn, c), (0, -c, sn)))
    flange = S.place(S.box((0, R, 0), (w, R + t, ls)), (0, yA, zA), M)
    return S.union(bend, flange), yA, ls


def _added(case):
    w, lb, t, R, K, th, H, n = (Q(x) for x in ADDED[case])
    c, sn, a, said = _angle(th)
    base = {"op": "sheet_base", "name": "A", "plane": PLANE,
            "profile": {"kind": "polygon", "points": [P(0, 0), P(w, 0), P(w, lb), P(0, lb)]},
            "t": D(t), "R": D(R), "k": D(K)}
    head = ("A sheet %s thick on the rectangle (0, 0) to (%s, %s) in the plane z = 0, on its +Z side, with inner bend "
            "radius %s and K-factor %s" % (fmt(t), fmt(w), fmt(lb), fmt(R), fmt(K)))

    def flange(y):
        return {"op": "sheet_flange", "body": "A", "edge": pick((w / 2, y, t), t), "tan_half": D(th), "H": D(H)}

    ask = {"op": "measure", "what": ["flat_area"], "body": "A"}
    setback = (R + t) * th
    edges = [lb] if n == 1 else [lb, Q(0)]
    build = [base] + [flange(y) for y in edges] + [ask]
    where = ("from its edge y = %s" % fmt(lb)) if n == 1 else ("from its edges y = %s and y = 0" % fmt(lb))
    if H <= setback or lb <= n * setback:
        short = ("%s high from the outer virtual sharp (less than its bend's setback of %s)" % (fmt(H), fmt(setback))
                 if H <= setback else "%s high from the outer virtual sharp, on a sheet only %s long (less than the "
                 "bend's setback of %s)" % (fmt(H), fmt(lb), fmt(setback)))
        text = head + "; a flange bent up %s through %s, %s. Then report the flat pattern's area." % (where, said, short)
        return Core("sheet.flange", SUB, dict(case=case), text, build, "invalid")
    one, yA, ls = _one_flange(w, lb, t, R, th, c, sn, H)
    if n == 1:
        ref = S.union(S.box((0, 0, 0), (w, yA, t)), one)
        flat_len = yA + ls
    else:
        other = S.place(one, (w, lb, 0), tuple(tuple(Q(x) for x in row) for row in ((-1, 0, 0), (0, -1, 0), (0, 0, 1))))
        ref = S.union(S.box((0, lb - yA, 0), (w, yA, t)), one, other)
        flat_len = (2 * yA - lb) + 2 * ls
    v = q(t * w * flat_len) + a * ((R + t) ** 2 - R * R) * w * n / 2
    fl = q(w * flat_len) + a * (R + K * t) * w * n
    text = head + ("; %s bent up %s through %s, %s %s high from %s outer virtual sharp (the outer faces, continued, "
                   "meet in the rectangle's edge). Then report the flat pattern's area."
                   % ("a flange" if n == 1 else "flanges", where, said, "" if n == 1 else "each", fmt(H),
                      "its" if n == 1 else "its own"))
    text = text.replace(",  ", ", ")
    per = 2 * (w + lb + 2 * H)
    measures = {"flat_area": (fl, TAU * per + Q(1, 10 ** 9) * 10 ** 4)}
    return Core("sheet.flange", SUB, dict(case=case), text, build, ref=ref, volume=v,
                area_hi=q(2 * (w + 2 * t) * (lb + 2 * H + 2 * t) + 4 * t * (lb + 2 * H) + 1000), measures=measures)


@family("sheet.flange", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A 2 thick sheet on a 100 x 60 rectangle with a flange bent up from one edge at 90 "
        "degrees, at a 3-4-5 angle and at its supplement, and from two opposite edges (a "
        "channel); the volume and the flat pattern's area from the bend allowance a (R + K t). "
        "A flange shorter than its setback must be refused.", label=LABEL)
def sheet_flange(case):
    if case in ADDED:
        return _added(case)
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
