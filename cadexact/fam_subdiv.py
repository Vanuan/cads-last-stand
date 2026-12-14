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
from . import solid as S
from .exact import q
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


@family("subdiv.creased", SUB, [], [dict(ONE, case=c) for c in CASES],
        "Fully creased subdivision cages of planar quads (a cube, an L-shaped prism) converted "
        "to solids: the limit is the cage itself.", label=LABEL)
def subdiv_creased(case):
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
