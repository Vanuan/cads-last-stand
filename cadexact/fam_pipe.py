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
from math import isqrt

from . import solid as S
from .exact import PI, q, atan
from .fam_base import family, fmt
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


# 0.7.0: (points, bend radius, outer radius, wall); every corner a left turn, every run's
# straight part longer than zero
ADDED = {
    "L_tight": ([(0, 0), (150, 0), (150, 150)], 12, 10, 2),
    "L_wide": ([(0, 0), (300, 0), (300, 300)], 100, 10, 2),
    "L_thin_wall": ([(0, 0), (200, 0), (200, 200)], 40, 20, 1),
    "L_thick_wall": ([(0, 0), (200, 0), (200, 200)], 30, 10, 8),
    "L_long": ([(0, 0), (1000, 0), (1000, 50)], 20, 10, 2),
    "L_small": ([(0, 0), (50, 0), (50, 40)], 6, 5, 1),
    "L_big": ([(0, 0), (400, 0), (400, 400)], 120, 50, 10),
    "L_middle": ([(0, 0), (250, 0), (250, 120)], 45, 15, 5),
    "U_narrow": ([(0, 0), (200, 0), (200, 80), (0, 80)], 30, 10, 2),
    "U_wide": ([(0, 0), (300, 0), (300, 200), (0, 200)], 50, 15, 3),
    "C_three": ([(0, 0), (300, 0), (300, 200), (0, 200), (0, 100)], 40, 10, 2),
    "spiral": ([(0, 0), (400, 0), (400, 300), (100, 300), (100, 100), (250, 100)], 30, 10, 2),
    "angle_3_4": ([(0, 0), (200, 0), (360, 120)], 60, 10, 2),
    "angle_obtuse": ([(0, 0), (200, 0), (80, 160)], 20, 10, 2),
    "angle_7_24": ([(0, 0), (300, 0), (540, 70)], 70, 10, 2),
    "two_angles": ([(0, 0), (200, 0), (320, 160), (320, 360)], 30, 10, 2),
    "U_angles": ([(0, 0), (200, 0), (320, 160), (120, 160)], 25, 10, 2),
}


def _route(pts, R, ro, ri):
    """(the reference solid, the centre line's length) of a ring pipe of radii ro and ri along
    pts, turning left at every corner round a bend of radius R."""
    dirs, lens = [], []
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = isqrt(dx * dx + dy * dy)
        if L * L != dx * dx + dy * dy:
            raise ValueError("a run of irrational length")
        dirs.append((Q(dx, L), Q(dy, L)))
        lens.append(L)
    turns = []
    for d0, d1 in zip(dirs, dirs[1:]):
        c, sn = d0[0] * d1[0] + d0[1] * d1[1], d0[0] * d1[1] - d0[1] * d1[0]
        if sn <= 0:
            raise ValueError("not a left turn")
        phi = PI / 2 if c == 0 else (atan(sn / c) if c > 0 else PI - atan(sn / -c))
        turns.append((sn / (1 + c), phi))             # tan(phi / 2) and phi
    pieces, length = [], q(sum(lens) - sum(2 * R * t for t, _ in turns))

    def tube(a, d, L):
        M = S.rot_axis("z", d[0], d[1])
        local = S.diff(S.cyl(ro, L, axis="+x"), S.cyl(ri, L, axis="+x"))
        return S.place(local, (a[0], a[1], 0), M)

    for k, (a, d, L) in enumerate(zip(pts, dirs, lens)):
        start = Q(0) if k == 0 else R * turns[k - 1][0]
        end = L - (R * turns[k][0] if k < len(turns) else 0)
        if end <= start:
            raise ValueError("a run with no straight part")
        pieces.append(tube((a[0] + d[0] * start, a[1] + d[1] * start), d, end - start))
    for k, (t, phi) in enumerate(turns):
        d0, d1 = dirs[k], dirs[k + 1]
        corner = pts[k + 1]
        p0 = (corner[0] - d0[0] * R * t, corner[1] - d0[1] * R * t)
        c = (p0[0] - d0[1] * R, p0[1] + d0[0] * R)          # left of the run: the bend's centre
        p1 = (corner[0] + d1[0] * R * t, corner[1] + d1[1] * R * t)
        n0, n1 = (p0[0] - c[0], p0[1] - c[1]), (p1[0] - c[0], p1[1] - c[1])
        ring = S.place(S.diff(S.torus(R, ro), S.torus(R, ri)), (c[0], c[1], 0))
        h0 = S.half((n0[1], -n0[0], 0), n0[1] * c[0] - n0[0] * c[1])
        h1 = S.half((-n1[1], n1[0], 0), -n1[1] * c[0] + n1[0] * c[1])
        pieces.append(S.inter(ring, h0, h1))
        length = length + phi * R
    return S.union(*pieces), length


def _added(case):
    pts, R, ro, t = ADDED[case]
    R, ro, t = Q(R), Q(ro), Q(t)
    ri = ro - t
    if not (R > ro and ri > 0):
        raise ValueError("the bend folds over itself or the wall is solid")
    ref, length = _route(pts, R, ro, ri)
    ring = PI * (ro * ro - ri * ri)
    build = [{"op": "pipe", "name": "A", "mode": "new", "plane": PLANE, "points": [P(*p) for p in pts],
              "bend_radius": D(R), "section": {"kind": "ring", "r": D(ro), "t": D(t)}}]
    text = ("A pipe of outer radius %s and wall %s in the plane z = 0 along the runs through %s, each corner bent with "
            "a centre-line radius of %s (the bend tangent to both runs)."
            % (fmt(ro), fmt(t), ", ".join("(%d, %d)" % p for p in pts), fmt(R)))
    area = PI * 2 * (ro + ri) * length + ring * 2
    # a run over 40 outer radii long is too thin for the sampled line integral; the bracket and chords still apply
    longest = max(isqrt((q1[0] - q0[0]) ** 2 + (q1[1] - q0[1]) ** 2) for q0, q1 in zip(pts, pts[1:]))
    return Core("pipe.route", SUB, dict(case=case), text, build, ref=ref, volume=ring * length, area=area,
                numeric=longest <= 40 * ro)


@family("pipe.route", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A tube of outer radius 10 and wall 2 along runs given by points, each corner bent "
        "round a given centre-line radius: an L and a U of 90-degree bends and one bend of the "
        "angle whose tangent is 4/3; the volume by Pappus from the centre line's length.",
        label=LABEL)
def pipe_route(case):
    if case in ADDED:
        return _added(case)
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
