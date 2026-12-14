"""Pipes: a ring section along straight runs and bends given as points and a bend radius.

A `pipe` step lays a tube along the open polyline through `points` (in a sketch plane),
each corner rounded by a bend whose centre line has radius `R`, tangent to both runs.
A corner turning by phi takes 2 R tan(phi / 2) off the runs and puts R phi of arc back,
so the centre line is sum(L) - sum(2 R tan(phi/2)) + sum(R phi). The ring's area centre
lies on the centre line, so by Pappus a bend holds the ring's area times R phi, and the
pipe holds pi (r^2 - (r - t)^2) times the centre line's length.
Bends of 90 degrees (an L and a U) and one of the angle whose tangent is 4/3 (the half
angle's tangent is 1/2). One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, atan
from .fam_base import family
from .item import Core, D, P

SUB = "pipe"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
PLANE = {"point": P(0, 0, 0), "x": P(1, 0, 0), "normal": P(0, 0, 1)}
RO, T = 10, 2
RI = RO - T
AREA = PI * (RO * RO - RI * RI)


def _tube(a, d, L):
    """A straight ring tube from a along the unit direction d (rational), L long."""
    M = S.rot_axis("z", d[0], d[1])
    local = S.diff(S.cyl(RO, L, axis="+x"), S.cyl(RI, L, axis="+x"))
    return S.place(local, (a[0], a[1], 0), M)


def _bend(c, R, n0, n1):
    """The ring torus about the Z axis through c, the part between the half planes from c
    through the directions n0 and n1 (the turn from n0 to n1 is counter-clockwise and less
    than half a turn)."""
    ring = S.place(S.diff(S.torus(R, RO), S.torus(R, RI)), (c[0], c[1], 0))
    # keep the points left of n0 and right of n1 (as seen from +Z): cross(n0, p - c) >= 0, cross(n1, p - c) <= 0
    h0 = S.half((n0[1], -n0[0], 0), n0[1] * c[0] - n0[0] * c[1])
    h1 = S.half((-n1[1], n1[0], 0), -n1[1] * c[0] + n1[0] * c[1])
    return S.inter(ring, h0, h1)


CASES = {
    # points, bend radius, the turns (tan(phi/2), phi), the reference pieces
    "L": ([(0, 0), (200, 0), (200, 150)], 40),
    "U": ([(0, 0), (200, 0), (200, 120), (0, 120)], 30),
    "angle": ([(0, 0), (200, 0), (320, 160)], 40),
}


def _pieces(case):
    """(the reference solid, the centre line's length) of a pipe that turns left at every
    corner."""
    pts, R = CASES[case]
    dirs, lens = [], []
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = {(200, 0): 200, (0, 150): 150, (0, 120): 120, (120, 160): 200}[(abs(dx), abs(dy))]
        dirs.append((Q(dx, L), Q(dy, L)))
        lens.append(L)
    # tan(phi / 2) and phi of each corner: 90 degrees, or the angle of tangent 4/3
    turns = []
    for d0, d1 in zip(dirs, dirs[1:]):
        c = d0[0] * d1[0] + d0[1] * d1[1]
        turns.append((Q(1), PI / 2) if c == 0 else (Q(1, 2), atan(Q(4, 3))))
    cut = [2 * R * t for t, _ in turns]
    pieces, length = [], q(sum(lens) - sum(cut))
    for k, (a, d, L) in enumerate(zip(pts, dirs, lens)):
        start = Q(0) if k == 0 else R * turns[k - 1][0]
        end = L - (R * turns[k][0] if k < len(turns) else 0)
        pieces.append(_tube((a[0] + d[0] * start, a[1] + d[1] * start), d, end - start))
    for k, (t, phi) in enumerate(turns):
        d0, d1 = dirs[k], dirs[k + 1]
        corner = pts[k + 1]
        s = R * t
        p0 = (corner[0] - d0[0] * s, corner[1] - d0[1] * s)
        c = (p0[0] - d0[1] * R, p0[1] + d0[0] * R)          # left of the run: the bend's centre
        n0 = (p0[0] - c[0], p0[1] - c[1])
        p1 = (corner[0] + d1[0] * s, corner[1] + d1[1] * s)
        n1 = (p1[0] - c[0], p1[1] - c[1])
        pieces.append(_bend(c, R, n0, n1))
        length = length + phi * R
    return S.union(*pieces), length


@family("pipe.route", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A tube of outer radius 10 and wall 2 along runs given by points, each corner bent "
        "round a given centre-line radius: an L and a U of 90-degree bends and one bend of the "
        "angle whose tangent is 4/3; the volume by Pappus from the centre line's length.",
        label=LABEL)
def pipe_route(case):
    pts, R = CASES[case]
    ref, length = _pieces(case)
    build = [{"op": "pipe", "name": "A", "mode": "new", "plane": PLANE, "points": [P(*p) for p in pts],
              "bend_radius": D(R), "section": {"kind": "ring", "r": D(RO), "t": D(T)}}]
    text = ("A pipe of outer radius 10 and wall 2 in the plane z = 0 along the runs through %s, each corner bent with "
            "a centre-line radius of %d (the bend tangent to both runs)."
            % (", ".join("(%d, %d)" % p for p in pts), R))
    # the walls (Pappus again: each circle's length times the centre line's) and the two end rings
    area = PI * 2 * (RO + RI) * length + AREA * 2
    return Core("pipe.route", SUB, dict(case=case), text, build, ref=ref, volume=AREA * length, area=area)
