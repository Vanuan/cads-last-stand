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
from .fam_base import family, box_step, fmt
from .item import Core, D

SUB = "lattice"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = {"cube_2": ((2, 2, 2), 20, 4), "block_3x2x1": ((3, 2, 1), 10, 2)}
# 0.7.0: other cell counts and struts from 1/20 to 9/10 of the pitch (cells, pitch, strut)
ADDED = {
    "one_cell": ((1, 1, 1), 30, 3), "four_cubed": ((4, 4, 4), 10, 1), "row_of_five": ((5, 1, 1), 8, 2),
    "slab_3x3": ((3, 3, 1), 12, 6), "nearly_solid": ((2, 2, 2), 10, 9), "wire_cell": ((1, 1, 1), 10, "0.5"),
    "strip_6x2": ((6, 2, 1), 5, 1), "pair_heavy": ((2, 1, 1), 25, 10), "block_3x2x2": ((3, 2, 2), 15, 4),
    "stair_1x2x3": ((1, 2, 3), 20, 7), "beam_4": ((4, 1, 1), 50, 15), "plate_2x2": ((2, 2, 1), 40, 30),
    "three_cubed": ((3, 3, 3), 7, 2), "tower_5": ((1, 1, 5), 6, 1), "grid_5x5": ((5, 5, 1), 4, "1.5"),
    "block_2x3x4": ((2, 3, 4), 9, 4), "ladder_10": ((10, 1, 1), 3, 1), "big_cell": ((1, 1, 1), 100, 60),
}


@family("lattice.cubic", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A block filled with a cubic lattice of square struts: two cells each way with struts "
        "4 wide, and three by two by one cells with struts 2 wide; inclusion and exclusion of "
        "the bars.", label=LABEL)
def lattice_cubic(case):
    n, a, w = CASES[case] if case in CASES else ADDED[case]
    a, w = Q(a), Q(w)
    if not 0 < w < a:
        raise ValueError("the strut must be narrower than the pitch")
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
    f = fmt
    text = ("A %s x %s x %s block with a corner at the origin, filled with a cubic lattice of cell %s: square struts %s "
            "wide along every line of the grid of pitch %s from the origin (the bars along X fill y from %s j to %s j + %s "
            "and z from %s k to %s k + %s, the whole length, and likewise along Y and Z), the block itself removed."
            % (f(L[0]), f(L[1]), f(L[2]), f(a), f(w), f(a), f(a), f(a), f(w), f(a), f(a), f(w)))
    # every bar's four long faces, an upper bound
    area_hi = q(sum((n[(i + 1) % 3] + 1) * (n[(i + 2) % 3] + 1) * 4 * w * L[i] for i in range(3)))
    # a strut under 1/20 of the block is too thin for the sampled cross-check
    return Core("lattice.cubic", SUB, dict(case=case), text, build, ref=S.union(*bars), volume=q(vol),
                area_hi=area_hi, traps={"the block left solid": q(L[0] * L[1] * L[2])}, numeric=20 * w >= max(L))
