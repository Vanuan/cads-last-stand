"""Mesh to solid: a closed triangle mesh given in the recipe, made a solid, then one boolean.

The recipe carries the mesh itself (`mesh_solid`: vertices and triangles, each triangle
counter-clockwise seen from outside). Its solid is the polyhedron the triangles bound, so
the volume is rational in the vertices. The program reads the mesh with its own mesh
import (an adapter may write the triangles to a mesh file, such as STL, which only changes
the format) and makes it a solid with its own conversion command; a boolean with a
primitive then shows the solid is a solid. A block, a triangular prism and a corner
tetrahedron. One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, sqrt, enclose
from .fam_base import family, box_step, cyl_step, box_area
from .item import Core, P

SUB = "exchange"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


def _box_mesh(a, b, c):
    v = [(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0), (0, 0, c), (a, 0, c), (a, b, c), (0, b, c)]
    t = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
         (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v, t


def _prism_mesh(a, b, h):
    """The triangle (0, 0), (a, 0), (0, b) from z = 0 to h."""
    v = [(0, 0, 0), (a, 0, 0), (0, b, 0), (0, 0, h), (a, 0, h), (0, b, h)]
    t = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]
    return v, t


def _tet_mesh(a):
    v = [(0, 0, 0), (a, 0, 0), (0, a, 0), (0, 0, a)]
    t = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
    return v, t


def mesh_volume(v, t):
    """The signed volume the triangles bound: the sum of the tetrahedra on the origin."""
    tot = Q(0)
    for i, j, k in t:
        a, b, c = (tuple(Q(x) for x in v[n]) for n in (i, j, k))
        tot += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return tot


def _step(name, v, t):
    return {"op": "mesh_solid", "name": name, "mode": "new", "vertices": [P(*p) for p in v],
            "triangles": [list(tri) for tri in t]}


CASES = ["box", "prism", "tetrahedron"]
# 0.7.0: polyhedra of other shapes, each meshed from its convex faces, and one boolean each
ADDED = ["octahedron", "square_pyramid", "roof", "frustum", "l_block", "tall_tet", "notched_box", "cube_subdivided",
         "thin_plate", "bipyramid", "trapezoid_prism", "house", "skew_prism", "u_channel", "sliver_wedge", "polygon_20",
         "ziggurat"]


@family("mesh.solid", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A closed triangle mesh given in the recipe (a block, a triangular prism, a corner "
        "tetrahedron) made a solid by the program's own mesh conversion, then a hole cut, a "
        "cylinder joined or a cube cut from a corner.", label=LABEL)
def mesh_solid(case):
    if case in ADDED:
        return _added(case)
    if case == "box":
        v, t = _box_mesh(60, 40, 25)
        build = [_step("A", v, t), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A")]
        ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(5, 25, base=(30, 20, 0)))
        vol = q(mesh_volume(v, t)) - PI * 625
        area = q(box_area(60, 40, 25)) + PI * 200
        traps = {"no hole": q(60000)}
        text = ("A closed triangle mesh of the 60 x 40 x 25 block with a corner at the origin (8 vertices, 12 "
                "triangles, given in the recipe), made a solid with the program's own mesh conversion; then a hole of "
                "radius 5 cut through it along Z at (30, 20).")
    elif case == "prism":
        v, t = _prism_mesh(40, 30, 50)
        build = [_step("A", v, t), cyl_step("B", (10, 8, 0), 5, 60, mode="join", target="A")]
        ref = S.union(S.inter(S.box((0, 0, 0), (40, 30, 50)), S.half((3, 4, 0), 120)), S.cyl(5, 60, base=(10, 8, 0)))
        vol = q(mesh_volume(v, t)) + PI * 250
        area = q(7200) + PI * 100
        traps = {"no cylinder": q(30000)}
        text = ("A closed triangle mesh of the prism over the triangle (0, 0), (40, 0), (0, 30) from z = 0 to 50 (6 "
                "vertices, 8 triangles, given in the recipe), made a solid with the program's own mesh conversion; "
                "then a cylinder of radius 5 and height 60 along Z on (10, 8, 0) joined to it.")
    else:
        v, t = _tet_mesh(60)
        build = [_step("A", v, t), box_step("B", (0, 0, 0), (10, 10, 10), mode="cut", target="A")]
        ref = S.diff(S.inter(S.box((0, 0, 0), (60, 60, 60)), S.half((1, 1, 1), 60)), S.box((0, 0, 0), (10, 10, 10)))
        vol = q(mesh_volume(v, t) - 1000)
        traps = {"no cut": q(36000)}
        text = ("A closed triangle mesh of the tetrahedron (0, 0, 0), (60, 0, 0), (0, 60, 0), (0, 0, 60) (4 vertices, "
                "4 triangles, given in the recipe), made a solid with the program's own mesh conversion; then the "
                "10 x 10 x 10 cube at the origin cut from its corner.")
        return Core("mesh.solid", SUB, dict(case=case), text, build, ref=ref, volume=vol, area_hi=q(8520),
                    traps=traps)
    return Core("mesh.solid", SUB, dict(case=case), text, build, ref=ref, volume=vol, area=area, traps=traps)


def _fan(faces):
    """Convex faces, counter-clockwise seen from outside, each cut into a fan of triangles."""
    return [(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)]


def _prism_faces(outline, pieces, h):
    """A prism over a polygon (counter-clockwise) cut into convex pieces: the vertices (the
    bottom ring, then the top) and the faces (each piece below and above, one side per edge)."""
    n = len(outline)
    v = [(x, y, 0) for x, y in outline] + [(x, y, h) for x, y in outline]
    f = [list(reversed(p)) for p in pieces] + [[i + n for i in p] for p in pieces]
    f += [[k, (k + 1) % n, (k + 1) % n + n, k + n] for k in range(n)]
    return v, f


HEX = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
# the points of the circle of radius 25 about the origin with whole coordinates, in turn
RING = [(25, 0), (24, 7), (20, 15), (15, 20), (7, 24), (0, 25), (-7, 24), (-15, 20), (-20, 15), (-24, 7), (-25, 0),
        (-24, -7), (-20, -15), (-15, -20), (-7, -24), (0, -25), (7, -24), (15, -20), (20, -15), (24, -7)]


def _octahedron(a):
    v = [(a, 0, 0), (-a, 0, 0), (0, a, 0), (0, -a, 0), (0, 0, a), (0, 0, -a)]
    f = []
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                x, y, z = (0 if sx > 0 else 1), (2 if sy > 0 else 3), (4 if sz > 0 else 5)
                f.append([x, y, z] if sx * sy * sz > 0 else [x, z, y])
    return v, f


def _triangle_area_sum(v, tris):
    tot = 0.0
    for i, j, k in tris:
        a, b, c = v[i], v[j], v[k]
        u = [float(b[t]) - float(a[t]) for t in range(3)]
        w = [float(c[t]) - float(a[t]) for t in range(3)]
        x = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        tot += 0.5 * (x[0] ** 2 + x[1] ** 2 + x[2] ** 2) ** 0.5
    return tot


def _shape(case):
    """(vertices, convex faces, reference solid, words, volume, area) of the polyhedron."""
    B, H = S.box, S.half
    if case == "octahedron":
        v, f = _octahedron(30)
        ref = S.inter(B((-30, -30, -30), (30, 30, 30)),
                      *[H((sx, sy, sz), 30) for sx in (1, -1) for sy in (1, -1) for sz in (1, -1)])
        return (v, f, ref, "the regular octahedron with its vertices 30 from the origin on the axes", Q(36000),
                sqrt(3) * 3600)
    if case == "square_pyramid":
        v = [(0, 0, 0), (40, 0, 0), (40, 40, 0), (0, 40, 0), (20, 20, 30)]
        f = [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
        ref = S.inter(B((0, 0, 0), (40, 40, 30)), H((0, -3, 2), 0), H((-3, 0, 2), 0), H((3, 0, 2), 120),
                      H((0, 3, 2), 120))
        return (v, f, ref, "the square pyramid on the square (0, 0, 0) to (40, 40, 0) with its apex at (20, 20, 30)",
                Q(16000), 1600 + sqrt(13) * 800)
    if case == "roof":
        v = [(0, 0, 0), (60, 0, 0), (30, 0, 20), (0, 50, 0), (60, 50, 0), (30, 50, 20)]
        f = [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [0, 2, 5, 3], [1, 4, 5, 2]]
        ref = S.inter(B((0, 0, 0), (60, 50, 20)), H((-2, 0, 3), 0), H((2, 0, 3), 120))
        return (v, f, ref, "the prism over the triangle (0, 0, 0), (60, 0, 0), (30, 0, 20) from y = 0 to 50 (a roof)",
                Q(30000), 4200 + sqrt(13) * 1000)
    if case == "frustum":
        v = [(0, 0, 0), (60, 0, 0), (60, 40, 0), (0, 40, 0), (15, 10, 20), (45, 10, 20), (45, 30, 20), (15, 30, 20)]
        ref = S.inter(B((0, 0, 0), (60, 40, 20)), H((-4, 0, 3), 0), H((4, 0, 3), 240), H((0, -2, 1), 0),
                      H((0, 2, 1), 80))
        return (v, HEX, ref, "the frustum of a rectangular pyramid, the 60 x 40 rectangle (0, 0, 0) to (60, 40, 0) "
                "below and the 30 x 20 rectangle (15, 10, 20) to (45, 30, 20) above", Q(28000), 4500 + sqrt(5) * 900)
    if case == "l_block":
        v, f = _prism_faces([(0, 0), (50, 0), (50, 20), (20, 20), (20, 40), (0, 40)], [[0, 1, 2, 3], [0, 3, 4, 5]], 15)
        ref = S.union(B((0, 0, 0), (50, 20, 15)), B((0, 0, 0), (20, 40, 15)))
        return (v, f, ref, "the L-shaped prism over (0, 0), (50, 0), (50, 20), (20, 20), (20, 40), (0, 40) from z = 0 "
                "to 15", Q(21000), q(5500))
    if case == "tall_tet":
        v = [(0, 0, 0), (40, 0, 0), (0, 30, 0), (0, 0, 80)]
        f = [[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]
        ref = S.inter(B((0, 0, 0), (40, 30, 80)), H((6, 8, 3), 240))
        return (v, f, ref, "the tetrahedron (0, 0, 0), (40, 0, 0), (0, 30, 0), (0, 0, 80)", Q(16000),
                3400 + sqrt(109) * 200)
    if case == "notched_box":
        # pieces: a fan about the notch's floor (30, 30)
        v, f = _prism_faces([(0, 0), (60, 0), (60, 40), (35, 40), (30, 30), (25, 40), (0, 40)],
                            [[4, 5, 6], [4, 6, 0], [4, 0, 1], [4, 1, 2], [4, 2, 3]], 20)
        mid = B((25, 0, 0), (35, 40, 20))
        ref = S.union(B((0, 0, 0), (25, 40, 20)), B((35, 0, 0), (60, 40, 20)), S.inter(mid, H((2, 1, 0), 90)),
                      S.inter(mid, H((-2, 1, 0), -30)))
        return (v, f, ref, "the prism over (0, 0), (60, 0), (60, 40), (35, 40), (30, 30), (25, 40), (0, 40) from z = 0 "
                "to 20 (a 60 x 40 block with a V notch in one side)", Q(47000), 8500 + sqrt(5) * 200)
    if case == "cube_subdivided":
        v = [(0, 0, 0), (30, 0, 0), (30, 30, 0), (0, 30, 0), (0, 0, 30), (30, 0, 30), (30, 30, 30), (0, 30, 30)]
        f = []
        for quad in HEX:
            c = len(v)
            v.append(tuple(sum(Q(v[i][t]) for i in quad) / 4 for t in range(3)))
            f += [[c, quad[k], quad[(k + 1) % 4]] for k in range(4)]
        ref = B((0, 0, 0), (30, 30, 30))
        return (v, f, ref, "the cube from (0, 0, 0) to (30, 30, 30), each face cut into four triangles about its "
                "centre", Q(27000), q(5400))
    if case == "thin_plate":
        v, t = _box_mesh(100, 60, 1)
        return (v, [list(x) for x in t], B((0, 0, 0), (100, 60, 1)), "the plate from (0, 0, 0) to (100, 60, 1)",
                Q(6000), q(12320))
    if case == "bipyramid":
        v = [(0, 0, 0), (40, 0, 0), (40, 40, 0), (0, 40, 0), (20, 20, 15), (20, 20, -15)]
        f = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
        ref = S.inter(B((0, 0, -15), (40, 40, 15)), H((0, -3, 4), 0), H((3, 0, 4), 120), H((0, 3, 4), 120),
                      H((-3, 0, 4), 0), H((0, -3, -4), 0), H((3, 0, -4), 120), H((0, 3, -4), 120), H((-3, 0, -4), 0))
        return (v, f, ref, "the square bipyramid on the square (0, 0, 0) to (40, 40, 0) with its apexes at (20, 20, 15) "
                "and (20, 20, -15)", Q(16000), q(4000))
    if case == "trapezoid_prism":
        v, f = _prism_faces([(0, 0), (60, 0), (45, 20), (15, 20)], [[0, 1, 2, 3]], 30)
        ref = S.inter(B((0, 0, 0), (60, 20, 30)), H((-4, 3, 0), 0), H((4, 3, 0), 240))
        return (v, f, ref, "the prism over the trapezoid (0, 0), (60, 0), (45, 20), (15, 20) from z = 0 to 30",
                Q(27000), q(6000))
    if case == "house":
        v, f = _prism_faces([(0, 0), (40, 0), (40, 30), (20, 45), (0, 30)], [[0, 1, 2, 3, 4]], 50)
        ref = S.inter(B((0, 0, 0), (40, 45, 50)), H((3, 4, 0), 240), H((-3, 4, 0), 120))
        return (v, f, ref, "the prism over the pentagon (0, 0), (40, 0), (40, 30), (20, 45), (0, 30) from z = 0 to 50",
                Q(75000), q(10500))
    if case == "skew_prism":
        v = [(0, 0, 0), (40, 0, 0), (40, 30, 0), (0, 30, 0), (20, 0, 30), (60, 0, 30), (60, 30, 30), (20, 30, 30)]
        ref = S.inter(B((0, 0, 0), (60, 30, 30)), H((-3, 0, 2), 0), H((3, 0, -2), 120))
        return (v, HEX, ref, "the parallelepiped on the rectangle (0, 0, 0) to (40, 30, 0) whose top, 30 up, is moved "
                "20 along X", Q(36000), 4800 + sqrt(13) * 600)
    if case == "u_channel":
        v, f = _prism_faces([(0, 0), (50, 0), (50, 30), (40, 30), (40, 10), (10, 10), (10, 30), (0, 30)],
                            [[0, 1, 4, 5], [1, 2, 3, 4], [0, 5, 6, 7]], 25)
        ref = S.union(B((0, 0, 0), (50, 10, 25)), B((0, 0, 0), (10, 30, 25)), B((40, 0, 0), (50, 30, 25)))
        return (v, f, ref, "the U-shaped prism over (0, 0), (50, 0), (50, 30), (40, 30), (40, 10), (10, 10), (10, 30), "
                "(0, 30) from z = 0 to 25", Q(22500), q(6800))
    if case == "sliver_wedge":
        v, f = _prism_faces([(0, 0), (100, 0), (100, 2)], [[0, 1, 2]], 10)
        ref = S.inter(B((0, 0, 0), (100, 2, 10)), H((-1, 50, 0), 0))
        return (v, f, ref, "the prism over the thin triangle (0, 0), (100, 0), (100, 2) from z = 0 to 10", Q(1000),
                1220 + sqrt(2501) * 20)
    if case == "polygon_20":
        n = len(RING)
        v, f = _prism_faces(RING, [list(range(n))], 20)
        halves = []
        for k in range(n):
            (x1, y1), (x2, y2) = RING[k], RING[(k + 1) % n]
            halves.append(H((y2 - y1, x1 - x2, 0), (y2 - y1) * x1 + (x1 - x2) * y1))
        ref = S.inter(B((-25, -25, 0), (25, 25, 20)), *halves)
        return (v, f, ref, "the prism over the 20-gon through the points of the circle of radius 25 about the origin "
                "with whole coordinates ((25, 0), (24, 7), (20, 15), (15, 20), (7, 24), (0, 25) and their mirror images "
                "in the axes) from z = 0 to 20", Q(38600), 3860 + sqrt(2) * 1200 + sqrt(5) * 640)
    if case == "ziggurat":
        v = [(0, 0, 0), (50, 0, 0), (50, 30, 0), (0, 30, 0), (0, 0, 8), (50, 0, 8), (50, 30, 8), (0, 30, 8),
             (10, 10, 8), (40, 10, 8), (40, 20, 8), (10, 20, 8), (10, 10, 20), (40, 10, 20), (40, 20, 20), (10, 20, 20)]
        f = [[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 9, 8], [5, 6, 10, 9],
             [6, 7, 11, 10], [7, 4, 8, 11], [8, 9, 13, 12], [9, 10, 14, 13], [10, 11, 15, 14], [11, 8, 12, 15],
             [12, 13, 14, 15]]
        ref = S.union(B((0, 0, 0), (50, 30, 8)), B((10, 10, 8), (40, 20, 20)))
        return (v, f, ref, "the 50 x 30 x 8 block from the origin with the block from (10, 10, 8) to (40, 20, 20) "
                "standing on it, as one mesh", Q(15600), q(5240))
    raise KeyError(case)


# the boolean of each: ("cut" | "join", base, r, h, axis) a cylinder, or ("box", lo, hi) a box
# cut; the volume and area after it (docs/DERIVATIONS.md, "Mesh to solid"), and its words
BOOLEANS = {
    "octahedron": (("cut", (0, 0, -40), 10, 80, "+z"), Q(124000, 3) - PI * 6000,
                   sqrt(3) * 3600 - sqrt(3) * PI * 200 + PI * 1200 - 1600,
                   "a cylinder of radius 10 along Z from (0, 0, -40), 80 long, cut through it (through both apexes)"),
    "square_pyramid": (("box", (0, 0, 0), (10, 10, 20)), q(15500), 1650 + sqrt(13) * 750,
                       "the box from (0, 0, 0) to (10, 10, 20) cut from a corner of its base"),
    "roof": (("cut", (30, 0, 6), 4, 50, "+y"), 30000 - PI * 800, 4200 + sqrt(13) * 1000 + PI * 368,
             "a cylinder of radius 4 along +Y from (30, 0, 6), 50 long, cut through it"),
    "frustum": (("join", (30, 20, 20), 8, 12, "+z"), 28000 + PI * 768, 4500 + sqrt(5) * 900 + PI * 192,
                "a cylinder of radius 8 and height 12 along Z on (30, 20, 20) joined to its top"),
    "l_block": (("cut", (0, 10, "7.5"), 4, 50, "+x"), 21000 - PI * 800, 5500 + PI * 368,
                "a cylinder of radius 4 along +X from (0, 10, 7.5), 50 long, cut through its long arm"),
    "tall_tet": (("join", (10, 8, -20), 5, 20, "+z"), 16000 + PI * 500, 3400 + sqrt(109) * 200 + PI * 200,
                 "a cylinder of radius 5 and height 20 along Z on (10, 8, -20) joined to its base from below"),
    "notched_box": (("cut", (15, 15, 0), 6, 20, "+z"), 47000 - PI * 720, 8500 + sqrt(5) * 200 + PI * 168,
                    "a hole of radius 6 cut through it along Z at (15, 15)"),
    "cube_subdivided": (("cut", (0, 15, 15), 8, 30, "+x"), 27000 - PI * 1920, 5400 + PI * 352,
                        "a cylinder of radius 8 along +X from (0, 15, 15), 30 long, cut through it"),
    "thin_plate": (("box", (-5, -5, -1), (20, 20, 2)), q(5600), q(11520),
                   "the box from (-5, -5, -1) to (20, 20, 2) cut from its corner"),
    "bipyramid": (("cut", (20, 7, -20), 5, 40, "+z"), 16000 - PI * Q(525, 2), 4000 + PI * Q(85, 2),
                  "a cylinder of radius 5 along Z from (20, 7, -20), 40 long, cut through it"),
    "trapezoid_prism": (("box", (-5, -5, 20), (65, 10, 35)), q(21750), q(5600),
                        "the box from (-5, -5, 20) to (65, 10, 35) cut from it (a rebate along its long top edge)"),
    "house": (("join", (20, 20, 50), 8, 10, "+z"), 75000 + PI * 640, 10500 + PI * 160,
              "a cylinder of radius 8 and height 10 along Z on (20, 20, 50) joined to its end"),
    "skew_prism": (("cut", (30, 0, 15), 6, 30, "+y"), 36000 - PI * 1080, 4800 + sqrt(13) * 600 + PI * 288,
                   "a cylinder of radius 6 along +Y from (30, 0, 15), 30 long, cut through it"),
    "u_channel": (("box", (-5, -5, -5), (5, 5, 30)), q(21875), q(6750),
                  "the box from (-5, -5, -5) to (5, 5, 30) cut from an outer corner"),
    "sliver_wedge": (("box", (90, -5, -5), (110, 5, 15)), q(810), 1080 + sqrt(2501) * 18,
                     "the box from (90, -5, -5) to (110, 5, 15) cut from its thick end"),
    "polygon_20": (("cut", (0, 0, 0), 10, 20, "+z"), 38600 - PI * 2000,
                   3860 + sqrt(2) * 1200 + sqrt(5) * 640 + PI * 200,
                   "a hole of radius 10 cut through it along Z on its axis"),
    "ziggurat": (("box", (42, 22, -5), (55, 35, 13)), q(15088), q(5112),
                 "the box from (42, 22, -5) to (55, 35, 13) cut from a corner of the lower block"),
}
THIN = ("thin_plate", "sliver_wedge")       # too thin for the sampled cross-check


def _added(case):
    v, faces, body, said, vb, ab = _shape(case)
    t = _fan(faces)
    if mesh_volume(v, t) != vb:
        raise ValueError("%s: the mesh holds %s, not %s" % (case, mesh_volume(v, t), vb))
    lo, hi = enclose(q(ab), 60)
    if abs(_triangle_area_sum(v, t) - float(lo)) > 1e-9 * float(hi):
        raise ValueError("%s: the mesh's area is not %s" % (case, ab))
    (kind, *spec), vol, area, words = BOOLEANS[case]
    if kind == "box":
        lo3, hi3 = spec
        size = tuple(Q(b) - Q(a) for a, b in zip(lo3, hi3))
        step = box_step("B", lo3, size, mode="cut", target="A")
        ref, trap = S.diff(body, S.box(lo3, hi3)), "no cut"
    else:
        base, r, h, axis = spec
        step = cyl_step("B", base, r, h, axis=axis, mode=kind, target="A")
        prim = S.cyl(r, h, base=base, axis=axis)
        ref, trap = (S.diff(body, prim), "no hole") if kind == "cut" else (S.union(body, prim), "no cylinder")
    text = ("A closed triangle mesh of %s (%d vertices, %d triangles, given in the recipe), made a solid with the "
            "program's own mesh conversion; then %s." % (said, len(v), len(t), words))
    return Core("mesh.solid", SUB, dict(case=case), text, [_step("A", v, t), step], ref=ref, volume=q(vol),
                area=q(area), traps={trap: q(vb)}, numeric=case not in THIN)
