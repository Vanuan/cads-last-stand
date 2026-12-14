"""Lattices: a block filled with a cubic lattice of square struts.

A `lattice` step replaces a block by square bars w wide along every line of a cubic grid
of pitch a from the block's least corner: the bars along X fill y in [y0 + j a, y0 + j a + w]
and z in [z0 + k a, z0 + k a + w], the whole length of the block, and likewise along Y and
Z; the block's sides are a whole number of cells plus w (n a + w), so the last bars lie on
its far faces. By inclusion and exclusion, with X, Y and Z the three sets of bars: any two
of them meet exactly in the nodes, the (nx+1)(ny+1)(nz+1) cubes of side w, and so do all
three, so the union holds |X| + |Y| + |Z| - 2 N w^3. One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import q
from .fam_base import family, box_step
from .item import Core, D

SUB = "lattice"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = {"cube_2": ((2, 2, 2), 20, 4), "block_3x2x1": ((3, 2, 1), 10, 2)}


@family("lattice.cubic", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A block filled with a cubic lattice of square struts: two cells each way with struts "
        "4 wide, and three by two by one cells with struts 2 wide; inclusion and exclusion of "
        "the bars.", label=LABEL)
def lattice_cubic(case):
    n, a, w = CASES[case]
    L = [k * a + w for k in n]
    bars = []
    for axis in range(3):
        u, v = [i for i in range(3) if i != axis]
        for j in range(n[u] + 1):
            for k in range(n[v] + 1):
                lo, hi = [0, 0, 0], [0, 0, 0]
                lo[axis], hi[axis] = 0, L[axis]
                lo[u], hi[u] = j * a, j * a + w
                lo[v], hi[v] = k * a, k * a + w
                bars.append(S.box(lo, hi))
    nodes = (n[0] + 1) * (n[1] + 1) * (n[2] + 1)
    vol = sum((n[(i + 1) % 3] + 1) * (n[(i + 2) % 3] + 1) * w * w * L[i] for i in range(3)) - 2 * nodes * w ** 3
    build = [box_step("A", (0, 0, 0), L), {"op": "lattice", "body": "A", "kind": "cubic", "cell": D(a), "strut": D(w)}]
    text = ("A %d x %d x %d block with a corner at the origin, filled with a cubic lattice of cell %d: square struts %d "
            "wide along every line of the grid of pitch %d from the origin (the bars along X fill y from %d j to %d j + %d "
            "and z from %d k to %d k + %d, the whole length, and likewise along Y and Z), the block itself removed."
            % (L[0], L[1], L[2], a, w, a, a, a, w, a, a, w))
    # every bar's four long faces, an upper bound
    area_hi = q(sum((n[(i + 1) % 3] + 1) * (n[(i + 2) % 3] + 1) * 4 * w * L[i] for i in range(3)))
    return Core("lattice.cubic", SUB, dict(case=case), text, build, ref=S.union(*bars), volume=q(vol),
                area_hi=area_hi, traps={"the block left solid": q(L[0] * L[1] * L[2])})
