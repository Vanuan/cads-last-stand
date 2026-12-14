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
from .exact import PI, q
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


@family("mesh.solid", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A closed triangle mesh given in the recipe (a block, a triangular prism, a corner "
        "tetrahedron) made a solid by the program's own mesh conversion, then a hole cut, a "
        "cylinder joined or a cube cut from a corner.", label=LABEL)
def mesh_solid(case):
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
