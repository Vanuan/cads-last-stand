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


@family("sketch.offset", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A triangle and an L-shape offset outward and inward with sharp corners, then "
        "extruded; a triangle offset inward past its inradius has no profile.", label=LABEL)
def sketch_offset(case):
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
