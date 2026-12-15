"""Three more kinds of round and bevel: a radius that varies along the edge, a full round
across a thin face, and a chamfer given by a distance and an angle.

- blend.fillet_variable: a round whose radius runs linearly from r0 to r1 along a straight
  edge of a block. If every section square to the edge is a quarter circle of the local
  radius, the volume taken away is (1 - pi/4) times the integral of r(s)^2 ds. But that
  is a convention, not a consequence: a blend whose sections are circles in the planes
  square to the edge and a rolling ball of changing radius (the envelope of the balls)
  touch the faces along the same two lines and differ in between, by a little that grows
  with the slope of r. Both are tangent to the faces, and programs document either. So
  these items are `convention`: recorded, not scored. Each law a program documents is a
  right answer: the quarter-circle value is the expected one, and the rolling ball of the
  linear law (its envelope is a cone) and the smooth law r0 + (r1 - r0)(3t^2 - 2t^3) with
  quarter-circle sections are alternatives the judge calls exact (docs/DERIVATIONS.md).
- blend.full_round: the thin end face of a slab replaced by a half cylinder tangent to
  both broad faces (`full_round`, a step of its own: the radius is not given, it is
  whatever touches the three faces). Degenerate in the corpus's sense: the middle face
  vanishes by design.
- blend.chamfer_angle: a chamfer by a setback d on one face and an angle from that face
  whose tangent is rational (3/4 and 12/5, with rational secants), so the setback on the other face is d tan a.
  The trap is the angle measured from the other face.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, sqrt, atan
from .fam_base import family, box_step, box_area, fmt
from .item import Core, D, P, pick

SUB = "blend"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
BLOCK = "A 60 x 40 x 25 block with a corner at the origin"


# 0.7.0: other blocks (a x b x c, the edge from (0, 0, c) to (a, 0, c)) and radii; where the
# two ends are equal the round is a plain one and its value is no convention
VARIABLE = [("60", "40", "25", "3", "3"), ("60", "40", "25", "0.5", "10"), ("60", "40", "25", "10", "1"),
            ("60", "40", "25", "6", "8"), ("100", "20", "20", "2", "15"), ("20", "50", "50", "5", "20"),
            ("200", "10", "10", "1", "9"), ("30", "30", "30", "12", "12"), ("50", "12", "40", "4", "11"),
            ("80", "60", "6", "5", "2"), ("15", "25", "25", "1", "3"), ("120", "40", "25", "20", "4"),
            ("40", "8", "30", "7", "0.5"), ("60", "40", "25", "2", "2.5"), ("25", "100", "15", "14", "7"),
            ("70", "35", "35", "30", "34"), ("10", "10", "10", "2", "8"), ("90", "45", "60", "0.25", "40")]


@family("blend.fillet_variable", SUB, [], [dict(ONE, r0="2", r1="4"), dict(ONE, r0="1", r1="5")]
        + [dict(ONE, a=a, b=b, c=c, r0=r0, r1=r1, _since="0.7.0") for a, b, c, r0, r1 in VARIABLE],
        "A round along the block's top front edge whose radius runs linearly from r0 at x = 0 to r1 "
        "at x = 60: the quarter-circle-section value (1 - pi/4) * integral r^2, recorded as a "
        "convention; the rolling ball of the same law (a little less) and the smooth law are "
        "right too.")
def fillet_variable(r0, r1, a=None, b=None, c=None):
    if a is not None:
        return _fillet_variable(a, b, c, r0, r1)
    integral = Q(60) * (r0 * r0 + r0 * r1 + r1 * r1) / 3
    removed = integral - PI * integral / 4
    step = {"op": "fillet_variable", "body": "A", "edge": pick((30, 0, 25), 25), "r0": D(r0), "r1": D(r1),
            "start": {"point": ["0", "0", "25"]}}
    text = ("%s; then round its edge from (0, 0, 25) to (60, 0, 25) with a radius that runs linearly from %s at "
            "(0, 0, 25) to %s at (60, 0, 25)." % (BLOCK, fmt(r0), fmt(r1)))
    return Core("blend.fillet_variable", SUB, dict(r0=r0, r1=r1), text, [box_step("A", (0, 0, 0), (60, 40, 25)), step],
                "convention", volume=q(60000) - removed, area_hi=q(box_area(60, 40, 25)),
                traps={"noop": q(60000)}, alts=_laws(Q(60), r0, r1, q(60000)))


def _laws(a, r0, r1, v0):
    """The other documented laws of a round whose radius runs from r0 to r1 along an edge a
    long, each a right answer the judge calls exact (docs/DERIVATIONS.md):
    - the rolling ball: the envelope of the balls of radius r0 + (r1 - r0) s / a that touch
      both faces, a cone; its section square to the edge is an ellipse arc, and the area
      between it and the corner is r^2 f(k), k = (r1 - r0) / a, with
      f(k) = (1 - atan(sqrt(m)) / sqrt(m)) / (1 - k^2), m = (1 - k^2) / (1 + k^2);
    - the smooth law r0 + (r1 - r0)(3t^2 - 2t^3), t = s / a, with quarter-circle sections:
      the integral of r^2 is a (r0^2 + r0 d + 13 d^2 / 35), d = r1 - r0."""
    k = Q(r1 - r0) / a
    if not k * k < 1:
        raise ValueError("the radius changes faster than the edge is long")
    m = (1 - k * k) / (1 + k * k)
    f = (1 - atan(sqrt(m)) / sqrt(m)) / (1 - k * k)
    rolling = v0 - f * (a * (r0 * r0 + r0 * r1 + r1 * r1) / 3)
    d = r1 - r0
    smooth = a * (r0 * r0 + r0 * d + Q(13, 35) * d * d)
    return {"rolling ball": {"bodies": 1, "volume": rolling, "verdict": "exact"},
            "smooth law": {"bodies": 1, "volume": v0 - (smooth - PI * smooth / 4), "verdict": "exact"}}


def _fillet_variable(a, b, c, r0, r1):
    if max(r0, r1) >= min(b, c):
        raise ValueError("the round does not fit")
    integral = a * (r0 * r0 + r0 * r1 + r1 * r1) / 3
    removed = integral - PI * integral / 4
    step = {"op": "fillet_variable", "body": "A", "edge": pick((a / 2, 0, c), min(a / 2, b, c)), "r0": D(r0),
            "r1": D(r1), "start": {"point": P(0, 0, c)}}
    text = ("A %s x %s x %s block with a corner at the origin; then round its edge from (0, 0, %s) to (%s, 0, %s) with "
            "a radius that runs linearly from %s at (0, 0, %s) to %s at (%s, 0, %s)."
            % (fmt(a), fmt(b), fmt(c), fmt(c), fmt(a), fmt(c), fmt(r0), fmt(c), fmt(r1), fmt(a), fmt(c)))
    build = [box_step("A", (0, 0, 0), (a, b, c)), step]
    params = dict(a=a, b=b, c=c, r0=r0, r1=r1)
    v0 = q(a * b * c)
    if r0 != r1:
        return Core("blend.fillet_variable", SUB, params, text, build, "convention", volume=v0 - removed,
                    area_hi=q(box_area(a, b, c)), traps={"noop": v0}, alts=_laws(a, r0, r1, v0))
    # a plain round: the block less the square corner strip, with a quarter cylinder put back
    r = r0
    ref = S.union(S.box((0, 0, 0), (a, b, c - r)), S.box((0, r, 0), (a, b, c)),
                  S.cyl(r, a, base=(0, r, c - r), axis="+x"))
    area = q(box_area(a, b, c) - 2 * a * r - 2 * r * r) + PI * (a * r / 2 + r * r / 2)
    return Core("blend.fillet_variable", SUB, params, text, build, "regular", ref=ref, volume=v0 - removed, area=area,
                traps={"noop": v0})


# 0.7.0: other slabs (a long, b wide, t thick, the round on the end x = a)
FULL = [("100", "10", "4"), ("20", "80", "10"), ("50", "50", "1"), ("30", "20", "20"), ("80", "5", "3"),
        ("40", "40", "39"), ("10", "60", "8"), ("200", "30", "0.5"), ("12", "12", "12"), ("45", "15", "9"),
        ("70", "25", "14"), ("25", "100", "2.5"), ("90", "60", "30"), ("16", "4", "6"), ("12", "50", "15"),
        ("150", "2", "1"), ("35", "35", "0.1"), ("64", "40", "56")]


@family("blend.full_round", SUB, [], [dict(ONE, t="6"), dict(ONE, t="2")]
        + [dict(ONE, a=a, b=b, t=t, _since="0.7.0") for a, b, t in FULL],
        "The thin end face of a 60 x 40 x t slab replaced by a full round: a half cylinder of radius "
        "t/2 tangent to the top and bottom faces.")
def full_round(t, a=None, b=None):
    if a is not None:
        return _full_round(a, b, t)
    r = t / 2
    # the reference is the whole cylinder: right only while its far half stays in the slab
    if 2 * r > 60:
        raise ValueError("the round is wider than the slab is long")
    middle = pick((60, 20, r), r)
    sides = [pick((30, 20, t), r), pick((30, 20, 0), r)]
    step = {"op": "full_round", "body": "A", "middle": middle, "sides": sides}
    ref = S.union(S.box((0, 0, 0), (60 - r, 40, t)), S.cyl(r, 40, base=(60 - r, 0, r), axis="+y"))
    v = 2400 * t - (r * t * 40 - PI * r * r * 20)
    area = box_area(60, 40, t) - 40 * t - 2 * 40 * r - 2 * r * t + PI * r * r + PI * r * 40
    text = ("A 60 x 40 x %s slab with a corner at the origin; then a full round of its end face x = 60: the face "
            "is replaced by a round tangent to the top and bottom faces." % fmt(t))
    return Core("blend.full_round", SUB, dict(t=t), text, [box_step("A", (0, 0, 0), (60, 40, t)), step], "degenerate",
                ref=ref, volume=v, area=area, traps={"noop": q(2400 * t)})


def _full_round(a, b, t):
    r = t / 2
    if a <= r:
        raise ValueError("the slab is shorter than the round")
    middle = pick((a, b / 2, r), min(r, b / 2))
    m = min((a - r) / 2, b / 2, t)
    sides = [pick(((a - r) / 2, b / 2, t), m), pick(((a - r) / 2, b / 2, 0), m)]
    step = {"op": "full_round", "body": "A", "middle": middle, "sides": sides}
    # the round's half x >= a - r only: on a short slab the whole cylinder would reach past x = 0
    ref = S.union(S.box((0, 0, 0), (a - r, b, t)),
                  S.inter(S.cyl(r, b, base=(a - r, 0, r), axis="+y"), S.half((-1, 0, 0), r - a)))
    v = a * b * t - (r * t * b - PI * r * r * b / 2)
    area = box_area(a, b, t) - b * t - 2 * b * r - 2 * r * t + PI * r * r + PI * r * b
    text = ("A %s x %s x %s slab with a corner at the origin; then a full round of its end face x = %s: the face "
            "is replaced by a round tangent to the top and bottom faces." % (fmt(a), fmt(b), fmt(t), fmt(a)))
    return Core("blend.full_round", SUB, dict(a=a, b=b, t=t), text, [box_step("A", (0, 0, 0), (a, b, t)), step],
                "degenerate", ref=ref, volume=v, area=area, traps={"noop": q(a * b * t)})


# 0.7.0: other blocks (a x b x c, the edge from (0, 0, c) to (a, 0, c)), setbacks d and
# tangents: every tangent p/q here has a whole p^2 + q^2 square and a finite decimal
ANGLE = [("60", "40", "25", "10", "0.225"), ("60", "40", "25", "8", "1.05"), ("60", "40", "25", "4", "1.875"),
         ("60", "40", "25", "5", "3.9375"), ("60", "40", "25", "4", "4.95"), ("60", "40", "25", "20", "0.4875"),
         ("100", "20", "10", "16", "0.4875"), ("30", "30", "30", "2", "12.48"), ("40", "60", "8", "1", "6.21"),
         ("20", "50", "50", "25", "1.4025"), ("80", "10", "40", "1", "7.96875"), ("50", "50", "5", "20", "0.225"),
         ("12", "12", "60", "11", "0.75"), ("25", "25", "25", "0.5", "2.4"), ("90", "30", "15", "12", "1.05"),
         ("45", "80", "20", "3", "4.95"), ("70", "15", "70", "14", "3.9375"), ("36", "48", "12", "40", "0.225")]


@family("blend.chamfer_angle", SUB, [], [dict(ONE, d="4", tan="0.75"), dict(ONE, d="4", tan="2.4")]
        + [dict(ONE, a=a, b=b, c=c, d=d, tan=t, _since="0.7.0") for a, b, c, d, t in ANGLE],
        "A chamfer of the block's top front edge by a setback d on the top face and an angle from "
        "the top face whose tangent is 3/4 or 12/5: the setback on the front face is d tan.")
def chamfer_angle(d, tan, a=None, b=None, c=None):
    if a is not None:
        return _chamfer_angle(a, b, c, d, Q(tan))
    tan = Q(tan)
    e = d * tan                                 # the setback on the front face
    # the bevel's width: sqrt(d^2 + e^2), rational for these tangents (3-4-5 and 5-12-13)
    from .fam_base import rational_sqrt
    hyp = rational_sqrt(d * d + e * e)
    step = {"op": "chamfer_angle", "body": "A", "edges": [pick((30, 0, 25), 25)], "d": D(d), "tan": D(tan),
            "d_face": pick((30, 20, 25), 20)}
    # keep d z - e y <= d (25 - e): below the plane through (y = d, z = 25) and (y = 0, z = 25 - e)
    ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((0, -e, d), d * (25 - e)))
    text = ("%s; then chamfer its edge from (0, 0, 25) to (60, 0, 25) by a setback of %s on the top face and an "
            "angle from the top face whose tangent is %s." % (BLOCK, fmt(d), fmt(tan)))
    removed = d * e / 2 * 60
    other = d / tan                             # the angle measured from the front face instead
    return Core("blend.chamfer_angle", SUB, dict(d=d, tan=tan), text,
                [box_step("A", (0, 0, 0), (60, 40, 25)), step], "regular", ref=ref, volume=q(60000) - removed,
                area=q(box_area(60, 40, 25)) - 60 * (d + e) + 60 * hyp - d * e,   # less the two end triangles, d e / 2 each
                traps={"noop": q(60000), "angle from the other face": q(60000) - d * other / 2 * 60})


def _chamfer_angle(a, b, c, d, tan):
    from .fam_base import rational_sqrt
    e = d * tan
    if d >= b or e >= c:
        raise ValueError("the chamfer does not fit")
    hyp = rational_sqrt(d * d + e * e)
    step = {"op": "chamfer_angle", "body": "A", "edges": [pick((a / 2, 0, c), min(a / 2, b, c))], "d": D(d),
            "tan": D(tan), "d_face": pick((a / 2, b / 2, c), min(a / 2, b / 2, c))}
    ref = S.inter(S.box((0, 0, 0), (a, b, c)), S.half((0, -e, d), d * (c - e)))
    text = ("A %s x %s x %s block with a corner at the origin; then chamfer its edge from (0, 0, %s) to (%s, 0, %s) "
            "by a setback of %s on the top face and an angle from the top face whose tangent is %s."
            % (fmt(a), fmt(b), fmt(c), fmt(c), fmt(a), fmt(c), fmt(d), fmt(tan)))
    v0 = q(a * b * c)
    other = d / tan
    return Core("blend.chamfer_angle", SUB, dict(a=a, b=b, c=c, d=d, tan=tan), text,
                [box_step("A", (0, 0, 0), (a, b, c)), step], "regular", ref=ref, volume=v0 - d * e / 2 * a,
                area=q(box_area(a, b, c)) - a * (d + e) + a * hyp - d * e,
                traps={"noop": v0, "angle from the other face": v0 - d * other / 2 * a})
