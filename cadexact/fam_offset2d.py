"""A sketch profile offset in its plane, corners extended, then extruded.

The profile is a polygon; its offset by d moves every side d along its outward normal
(d > 0 outward, d < 0 inward) and extends or trims neighbouring sides until they meet:
sharp corners, as a sketch's offset command makes them. The polygon itself is not part
of the profile. Area of the offset of a polygon with interior angles a_i, while no side
vanishes: A + P d + d^2 sum cot(a_i / 2) (docs/DERIVATIONS.md, "Sketch offsets").

A triangle 30-40-50 is tangential: its offset is the triangle scaled about the incentre
by (10 + d) / 10. An L-shape has a reflex corner (cot 135 deg = -1). An inward offset
past the inradius leaves no profile: invalid.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import q
from .fam_base import family
from .item import Core, D, P

SUB = "sketch"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
PLANE = {"point": P(0, 0, 0), "x": P(1, 0, 0), "normal": P(0, 0, 1)}
TRI = [(0, 0), (40, 0), (0, 30)]
ELL = [(0, 0), (60, 0), (60, 20), (20, 20), (20, 50), (0, 50)]


def _tri(d):
    k = 10 + d                    # the incentre (10, 10), inradius 10, scaled to k
    lo = 10 - k
    ref = S.inter(S.box((lo, lo, 0), (10 + 3 * k, 10 + 2 * k, 10)), S.half((30, 40, 0), 1200 + 50 * d))
    return ref, 6 * k * k, 12 * k


def _ell(d):
    ref = S.union(S.box((-d, -d, 0), (60 + d, 20 + d, 10)), S.box((-d, -d, 0), (20 + d, 50 + d, 10)))
    return ref, 1800 + 220 * d + 4 * d * d, 220 + 8 * d


CASES = {"triangle_out": (TRI, 5), "triangle_in": (TRI, -5), "ell_out": (ELL, 2), "ell_in": (ELL, -2),
         "triangle_past": (TRI, -12)}


# 0.7.0. A right triangle with legs p along X and q along Y from the origin and a rational
# hypotenuse h has its incentre at (rho, rho), rho = (p + q - h) / 2: its offset by d is the
# triangle scaled about the incentre by k = (rho + d) / rho, of area k^2 pq/2 and perimeter
# k (p + q + h). At d = -rho it is one point. A polygon whose sides are all parallel to X or
# Y has four more convex corners than reflex ones, so its offset is A + P d + 4 d^2, of
# perimeter P + 8 d, while no side vanishes; it is the union of the offsets of rectangles
# that make it up (each chosen so that this holds inward too).
def _right(p, q):
    from .fam_base import rational_sqrt
    h = rational_sqrt(p * p + q * q)
    return [(0, 0), (p, 0), (0, q)], ("tri", p, q, h)


def _rects(pts, *rects):
    return pts, ("rects",) + rects


ADDED = {
    "tri_5_12_13_out": (_right(12, 5), 3),
    "tri_8_15_17_in": (_right(15, 8), -2),
    "tri_20_21_29_out": (_right(21, 20), Q(3, 2)),
    "tri_9_40_41_in": (_right(40, 9), -3),
    "tri_7_24_25_near": (_right(24, 7), Q(-29, 10)),
    "tri_5_12_13_point": (_right(12, 5), -2),
    "tee_out": (_rects([(0, 0), (60, 0), (60, 15), (38, 15), (38, 50), (22, 50), (22, 15), (0, 15)],
                       (0, 0, 60, 15), (22, 0, 38, 50)), Q(5, 2)),
    "u_in": (_rects([(0, 0), (50, 0), (50, 40), (40, 40), (40, 10), (10, 10), (10, 40), (0, 40)],
                    (0, 0, 50, 10), (0, 0, 10, 40), (40, 0, 50, 40)), -2),
    "plus_out": (_rects([(10, 0), (20, 0), (20, 10), (30, 10), (30, 20), (20, 20), (20, 30), (10, 30), (10, 20),
                         (0, 20), (0, 10), (10, 10)], (0, 10, 30, 20), (10, 0, 20, 30)), 1),
    "stairs_out": (_rects([(0, 0), (30, 0), (30, 10), (20, 10), (20, 20), (10, 20), (10, 30), (0, 30)],
                          (0, 0, 30, 10), (0, 0, 20, 20), (0, 0, 10, 30)), 3),
    "rect_near": (_rects([(0, 0), (50, 0), (50, 30), (0, 30)], (0, 0, 50, 30)), -14),
    "rect_wide_out": (_rects([(0, 0), (80, 0), (80, 6), (0, 6)], (0, 0, 80, 6)), 7),
    "square_tiny_out": (_rects([(0, 0), (40, 0), (40, 40), (0, 40)], (0, 0, 40, 40)), Q(1, 1000)),
    "ell_near": (_rects(ELL, (0, 0, 60, 20), (0, 0, 20, 50)), Q(-999, 100)),
    "ell_collapse": (_rects(ELL, (0, 0, 60, 20), (0, 0, 20, 50)), -10),
}


def _shoelace(pts):
    a = sum(Q(pts[k - 1][0]) * pts[k][1] - Q(pts[k][0]) * pts[k - 1][1] for k in range(len(pts))) / 2
    return a


def _perimeter(pts):
    # every side of these polygons is parallel to X or Y
    return sum(abs(Q(pts[k][0]) - pts[k - 1][0]) + abs(Q(pts[k][1]) - pts[k - 1][1]) for k in range(len(pts)))


def _added(shape, d):
    """(reference solid or None, area, perimeter) of the offset; None when it has no area."""
    if shape[0] == "tri":
        _, p, q, h = shape
        rho = (p + q - h) / 2
        k = (rho + Q(d)) / rho
        if k <= 0:
            return None, None, None
        lo = rho - k * rho
        ref = S.inter(S.box((lo, lo, 0), (rho + k * (p - rho), rho + k * (q - rho), 10)),
                      S.half((q, p, 0), p * q + Q(d) * h))
        return ref, k * k * p * q / 2, k * (p + q + h)
    rects = shape[1:]
    if any(min(x1 - x0, y1 - y0) + 2 * Q(d) <= 0 for x0, y0, x1, y1 in rects):
        return None, None, None
    ref = S.union(*[S.box((x0 - d, y0 - d, 0), (x1 + d, y1 + d, 10)) for x0, y0, x1, y1 in rects])
    return (ref if len(rects) > 1 else ref[1][0]), None, None


@family("sketch.offset", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A triangle and an L-shape offset outward and inward with sharp corners, then "
        "extruded; a triangle offset inward past its inradius has no profile.", label=LABEL)
def sketch_offset(case):
    if case in ADDED:
        return _sketch_offset_added(case)
    pts, d = CASES[case]
    poly = {"kind": "polygon", "points": [P(*p) for p in pts]}
    prof = {"kind": "offset", "of": poly, "d": D(d)}
    build = [{"op": "extrude", "name": "A", "mode": "new", "plane": PLANE, "profile": prof, "d1": D(10), "d2": D(0)}]
    text = ("A polygon in the plane z = 0 through %s; offset it %s %s, its sides extended or trimmed to meet in "
            "sharp corners, and extrude the offset alone (not the polygon) 10 along +Z."
            % (", ".join("(%s, %s)" % p for p in pts), abs(d), "outward" if d > 0 else "inward"))
    if case == "triangle_past":
        return Core("sketch.offset", SUB, dict(case=case), text, build, "invalid")
    ref, area, per = (_tri if pts is TRI else _ell)(d)
    plain = 600 if pts is TRI else 1800
    return Core("sketch.offset", SUB, dict(case=case), text, build, ref=ref, volume=q(10 * area),
                area=q(2 * area + 10 * per), traps={"other side": q(10 * ((_tri if pts is TRI else _ell)(-d)[1])),
                                                    "not offset": q(10 * plain)})


def _sketch_offset_added(case):
    (pts, shape), d = ADDED[case]
    poly = {"kind": "polygon", "points": [P(*p) for p in pts]}
    prof = {"kind": "offset", "of": poly, "d": D(d)}
    build = [{"op": "extrude", "name": "A", "mode": "new", "plane": PLANE, "profile": prof, "d1": D(10), "d2": D(0)}]
    text = ("A polygon in the plane z = 0 through %s; offset it %s %s, its sides extended or trimmed to meet in "
            "sharp corners, and extrude the offset alone (not the polygon) 10 along +Z."
            % (", ".join("(%s, %s)" % tuple(D(x) for x in p) for p in pts), D(abs(Q(d))),
               "outward" if d > 0 else "inward"))
    ref, area, per = _added(shape, d)
    if ref is None:
        return Core("sketch.offset", SUB, dict(case=case), text + " The offset has no area left.", build, "invalid")
    if shape[0] == "rects":
        A0, P0 = _shoelace(pts), _perimeter(pts)
        area, per = A0 + P0 * Q(d) + 4 * Q(d) ** 2, P0 + 8 * Q(d)
    plain = _shoelace(pts)
    traps = {"not offset": q(10 * plain)}
    other = _added(shape, -Q(d))
    if other[0] is not None:
        oa = other[1] if shape[0] == "tri" else plain - _perimeter(pts) * Q(d) + 4 * Q(d) ** 2
        traps["other side"] = q(10 * oa)
    # a profile left thinner than a hundredth of its size is too thin for the sampling check
    thin = shape[0] == "rects" and min(min(x1 - x0, y1 - y0) + 2 * Q(d) for x0, y0, x1, y1 in shape[1:]) * 100 < \
        max(max(x1, y1) for x0, y0, x1, y1 in shape[1:])
    return Core("sketch.offset", SUB, dict(case=case), text, build, ref=ref, volume=q(10 * area),
                area=q(2 * area + 10 * per), traps=traps, numeric=not thin)
