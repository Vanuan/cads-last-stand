"""Subdivision forms: a fully creased cage converted to a solid is the cage itself.

A `subdiv` step gives a control cage of planar quads (counter-clockwise seen from outside)
with every edge fully creased (infinitely sharp). Every vertex then has three or more
sharp edges, so it is a corner; a sharp edge between two corners stays the straight
segment between them; and a planar quad bounded by straight sharp edges stays itself, the
scheme being affine. So the limit surface is the cage, and the solid it converts to is
the cage's polyhedron: its volume is rational in the vertices. A cube, and an L-shaped
prism whose sides are split so that every face is a quad. One placement and one size per
design.
"""
from fractions import Fraction as Q
from math import isqrt

from . import solid as S
from .exact import q, sqrt
from .fam_base import family
from .fam_mesh import mesh_volume
from .item import Core, P

SUB = "subdivision"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


def _prism(outline, quads, h):
    """A prism over a polygon cut into quads: the vertices (bottom ring, then top) and the
    faces (bottom quads, top quads, then one side quad per outline edge)."""
    n = len(outline)
    v = [(x, y, 0) for x, y in outline] + [(x, y, h) for x, y in outline]
    f = [[a, d, c, b] for a, b, c, d in quads] + [[a + n, b + n, c + n, d + n] for a, b, c, d in quads]
    f += [[k, (k + 1) % n, (k + 1) % n + n, k + n] for k in range(n)]
    return v, f


def _tris(f):
    return [(a, b, c) for a, b, c, d in f] + [(a, c, d) for a, b, c, d in f]


CASES = {
    "cube": ([(0, 0), (30, 0), (30, 30), (0, 30)], [(0, 1, 2, 3)], 30),
    # the L (0, 0) (40, 0) (40, 10) (10, 10) (10, 30) (0, 30), its outline split at (10, 0) and (0, 10)
    "l_prism": ([(0, 0), (10, 0), (40, 0), (40, 10), (10, 10), (10, 30), (0, 30), (0, 10)],
                [(0, 1, 4, 7), (1, 2, 3, 4), (7, 4, 5, 6)], 20),
}


B = S.box
H = S.half
# 0.7.0: prisms over other outlines cut into quads (outline, quads, height, reference, words),
# and cages that are not prisms (vertices, faces, reference, words)
PRISMS = {
    "bar": ([(0, 0), (60, 0), (60, 10), (0, 10)], [(0, 1, 2, 3)], 5, B((0, 0, 0), (60, 10, 5)), "a 60 x 10 x 5 bar"),
    "column": ([(0, 0), (10, 0), (10, 10), (0, 10)], [(0, 1, 2, 3)], 80, B((0, 0, 0), (10, 10, 80)),
               "a 10 x 10 x 80 column"),
    "split_box": ([(0, 0), (20, 0), (40, 0), (40, 20), (20, 20), (0, 20)], [(0, 1, 4, 5), (1, 2, 3, 4)], 10,
                  B((0, 0, 0), (40, 20, 10)), "a 40 x 20 x 10 block, its top and bottom each two quads"),
    "tee": ([(0, 0), (10, 0), (20, 0), (30, 0), (30, 10), (20, 10), (20, 30), (10, 30), (10, 10), (0, 10)],
            [(0, 1, 8, 9), (1, 2, 5, 8), (2, 3, 4, 5), (8, 5, 6, 7)], 12,
            S.union(B((0, 0, 0), (30, 10, 12)), B((10, 10, 0), (20, 30, 12))), "a T-shaped prism"),
    "u_shape": ([(0, 0), (10, 0), (30, 0), (40, 0), (40, 10), (40, 30), (30, 30), (30, 10), (10, 10), (10, 30), (0, 30),
                 (0, 10)], [(0, 1, 8, 11), (1, 2, 7, 8), (2, 3, 4, 7), (7, 4, 5, 6), (11, 8, 9, 10)], 15,
                S.union(B((0, 0, 0), (40, 10, 15)), B((0, 10, 0), (10, 30, 15)), B((30, 10, 0), (40, 30, 15))),
                "a U-shaped prism"),
    "plus": ([(10, 0), (20, 0), (20, 10), (30, 10), (30, 20), (20, 20), (20, 30), (10, 30), (10, 20), (0, 20), (0, 10),
              (10, 10)], [(0, 1, 2, 11), (2, 3, 4, 5), (8, 5, 6, 7), (10, 11, 8, 9), (11, 2, 5, 8)], 10,
             S.union(B((10, 0, 0), (20, 30, 10)), B((0, 10, 0), (30, 20, 10))), "a plus-shaped prism"),
    "zed": ([(0, 0), (10, 0), (20, 0), (20, 10), (30, 10), (30, 20), (20, 20), (10, 20), (10, 10), (0, 10)],
            [(0, 1, 8, 9), (1, 2, 3, 8), (8, 3, 6, 7), (3, 4, 5, 6)], 8,
            S.union(B((0, 0, 0), (20, 10, 8)), B((10, 10, 0), (30, 20, 8))), "a Z-shaped prism"),
    "aitch": ([(0, 0), (10, 0), (10, 15), (30, 15), (30, 0), (40, 0), (40, 15), (40, 25), (40, 40), (30, 40), (30, 25),
               (10, 25), (10, 40), (0, 40), (0, 25), (0, 15)],
              [(0, 1, 2, 15), (15, 2, 11, 14), (14, 11, 12, 13), (4, 5, 6, 3), (3, 6, 7, 10), (10, 7, 8, 9),
               (2, 3, 10, 11)], 6,
              S.union(B((0, 0, 0), (10, 40, 6)), B((30, 0, 0), (40, 40, 6)), B((10, 15, 0), (30, 25, 6))),
              "an H-shaped prism"),
    "thin_ell": ([(0, 0), (5, 0), (100, 0), (100, 5), (5, 5), (5, 60), (0, 60), (0, 5)],
                 [(0, 1, 4, 7), (1, 2, 3, 4), (7, 4, 5, 6)], 3,
                 S.union(B((0, 0, 0), (100, 5, 3)), B((0, 0, 0), (5, 60, 3))), "a thin L-shaped prism, arms 5 wide"),
    "comb": ([(0, 0), (10, 0), (20, 0), (30, 0), (40, 0), (50, 0), (50, 10), (50, 30), (40, 30), (40, 10), (30, 10),
              (30, 30), (20, 30), (20, 10), (10, 10), (10, 30), (0, 30), (0, 10)],
             [(0, 1, 14, 17), (1, 2, 13, 14), (2, 3, 10, 13), (3, 4, 9, 10), (4, 5, 6, 9), (17, 14, 15, 16),
              (13, 10, 11, 12), (9, 6, 7, 8)], 4,
             S.union(B((0, 0, 0), (50, 10, 4)), B((0, 10, 0), (10, 30, 4)), B((20, 10, 0), (30, 30, 4)),
                     B((40, 10, 0), (50, 30, 4))), "a comb-shaped prism with three teeth"),
    "trapezoid": ([(0, 0), (40, 0), (30, 20), (10, 20)], [(0, 1, 2, 3)], 25,
                  S.inter(B((0, 0, 0), (40, 20, 25)), H((-2, 1, 0), 0), H((2, 1, 0), 80)), "a trapezoidal prism"),
    "parallelogram": ([(0, 0), (30, 0), (40, 20), (10, 20)], [(0, 1, 2, 3)], 15,
                      S.inter(B((0, 0, 0), (40, 20, 15)), H((-2, 1, 0), 0), H((2, -1, 0), 60)),
                      "a prism over a parallelogram"),
    "octagon": ([(10, 0), (30, 0), (40, 10), (40, 30), (30, 40), (10, 40), (0, 30), (0, 10)],
                [(0, 1, 4, 5), (1, 2, 3, 4), (5, 6, 7, 0)], 25,
                S.inter(B((0, 0, 0), (40, 40, 25)), H((1, -1, 0), 30), H((1, 1, 0), 70), H((-1, 1, 0), 30),
                        H((-1, -1, 0), -10)), "an octagonal prism (a 40 square with its corners cut 10 each way)"),
    "diamond": ([(20, 0), (40, 20), (20, 40), (0, 20)], [(0, 1, 2, 3)], 10,
                S.inter(B((0, 0, 0), (40, 40, 10)), H((1, -1, 0), 20), H((1, 1, 0), 60), H((-1, 1, 0), 20),
                        H((-1, -1, 0), -20)), "a prism over a square turned 45 degrees"),
}
SIDES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
CAGES = {
    "frustum": ([(0, 0, 0), (40, 0, 0), (40, 40, 0), (0, 40, 0), (10, 10, 30), (30, 10, 30), (30, 30, 30), (10, 30, 30)],
                SIDES, S.inter(B((0, 0, 0), (40, 40, 30)), H((-3, 0, 1), 0), H((3, 0, 1), 120), H((0, -3, 1), 0),
                               H((0, 3, 1), 120)), "the frustum of a square pyramid, 40 square below and 20 above, 30 high"),
    "parallelepiped": ([(0, 0, 0), (30, 0, 0), (30, 20, 0), (0, 20, 0), (10, 0, 20), (40, 0, 20), (40, 20, 20),
                        (10, 20, 20)], SIDES,
                       S.inter(B((0, 0, 0), (40, 20, 20)), H((-2, 0, 1), 0), H((2, 0, -1), 60)),
                       "a 30 x 20 block sheared so that its top, 20 up, stands 10 along X"),
    "ramp": ([(0, 0, 0), (40, 0, 0), (40, 20, 0), (0, 20, 0), (0, 0, 10), (40, 0, 30), (40, 20, 30), (0, 20, 10)], SIDES,
             S.inter(B((0, 0, 0), (40, 20, 30)), H((-1, 0, 2), 20)), "a 40 x 20 block whose top slopes from 10 to 30"),
    "step": ([(0, 0, 0), (40, 0, 0), (40, 40, 0), (0, 40, 0), (0, 0, 10), (40, 0, 10), (40, 40, 10), (0, 40, 10),
              (10, 10, 10), (30, 10, 10), (30, 30, 10), (10, 30, 10), (10, 10, 20), (30, 10, 20), (30, 30, 20),
              (10, 30, 20)],
             [[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 9, 8], [5, 6, 10, 9],
              [6, 7, 11, 10], [7, 4, 8, 11], [8, 9, 13, 12], [9, 10, 14, 13], [10, 11, 15, 14], [11, 8, 12, 15],
              [12, 13, 14, 15]],
             S.union(B((0, 0, 0), (40, 40, 10)), B((10, 10, 10), (30, 30, 20))),
             "a 40 x 40 x 10 block with a 20 x 20 x 10 block on its middle, the lower top cut into four trapezoids"),
}


@family("subdiv.creased", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in list(PRISMS) + list(CAGES)],
        "Fully creased subdivision cages of planar quads (a cube, an L-shaped prism) converted "
        "to solids: the limit is the cage itself.", label=LABEL)
def subdiv_creased(case):
    if case in PRISMS or case in CAGES:
        return _added(case)
    outline, quads, h = CASES[case]
    v, f = _prism(outline, quads, h)
    vol = mesh_volume(v, _tris(f))
    build = [{"op": "subdiv", "name": "A", "mode": "new", "vertices": [P(*p) for p in v], "faces": f,
              "crease": "all"}]
    if case == "cube":
        ref = S.box((0, 0, 0), (30, 30, 30))
        area, said = q(5400), "a cube of side 30 with a corner at the origin (8 vertices, 6 quads)"
    else:
        ref = S.union(S.box((0, 0, 0), (40, 10, 20)), S.box((0, 0, 0), (10, 30, 20)))
        area, said = q(2 * 600 + 140 * 20), ("an L-shaped prism over (0, 0), (40, 0), (40, 10), (10, 10), (10, 30), (0, 30) "
                                             "from z = 0 to 20, its outline split at (10, 0) and (0, 10) so every face "
                                             "is a quad (16 vertices, 14 quads)")
    text = ("A subdivision cage, given in the recipe, of %s, every edge fully creased, converted to a solid with the "
            "program's own conversion." % said)
    return Core("subdiv.creased", SUB, dict(case=case), text, build, ref=ref, volume=q(vol), area=area)


def _root_parts(n):
    """n = k^2 m with m square-free (n a positive integer)."""
    k, m, p = 1, n, 2
    while p * p <= m:
        while m % (p * p) == 0:
            m //= p * p
            k *= p
        p += 1
    return k, m


def _area(v, tris):
    """The cage's area: each triangle's |cross| / 2, gathered by square-free root."""
    by = {}
    for i, j, k in tris:
        a, b, c = (tuple(Q(x) for x in v[n]) for n in (i, j, k))
        u = [b[t] - a[t] for t in range(3)]
        w = [c[t] - a[t] for t in range(3)]
        x = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        n2 = sum(t * t for t in x)                       # rational; area = sqrt(n2) / 2
        num, den = n2.numerator * n2.denominator, n2.denominator
        k, m = _root_parts(num)                          # sqrt(n2) = k sqrt(m) / den
        by[m] = by.get(m, Q(0)) + Q(k, 2 * den)
    total = q(0)
    for m, coef in sorted(by.items()):
        total = total + (q(coef * isqrt(m)) if isqrt(m) ** 2 == m else q(coef) * sqrt(m))
    return total


def _added(case):
    if case in PRISMS:
        outline, quads, h, ref, said = PRISMS[case]
        v, f = _prism(outline, quads, h)
        said += (" over (%s) from z = 0 to %s, every face a quad (%d vertices, %d quads)"
                 % ("), (".join("%s, %s" % (x, y) for x, y in outline), h, len(v), len(f)))
    else:
        v, f, ref, said = CAGES[case]
        said += " (%d vertices, %d quads)" % (len(v), len(f))
    tris = _tris(f)
    vol = mesh_volume(v, tris)
    if vol <= 0:
        raise ValueError("the cage is turned inside out")
    build = [{"op": "subdiv", "name": "A", "mode": "new", "vertices": [P(*p) for p in v], "faces": f, "crease": "all"}]
    text = ("A subdivision cage, given in the recipe, of %s, every edge fully creased, converted to a solid with the "
            "program's own conversion." % said)
    return Core("subdiv.creased", SUB, dict(case=case), text, build, ref=ref, volume=q(vol), area=_area(v, tris))
