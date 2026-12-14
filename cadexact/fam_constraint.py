"""Sketches given by constraints: the profile is a rough polygon and the lengths, right
angles, equalities and parallels its sides must have; the program's own sketch solver
finds the shape, which is then extruded.

Each set of constraints fixes the shape up to a rigid motion (and a mirror image) among
simple polygons, so the solved area is unique and the volume is the area times the
height wherever the solver leaves the polygon: three sides 30, 40, 50 (a right triangle,
area 600); four equal sides with one right angle (a square); a right trapezoid by two
parallel sides 60 and 30, a side 40 square to the first. Sides 30, 40 and 80 break the
triangle inequality: no triangle has them, so the sketch is inconsistent and must be
refused, not extruded unsolved.

Line i runs from point i to point i + 1 (the last back to the first). One placement and
one size per design.
"""
from . import solid as S
from .exact import q
from .fam_base import family
from .item import Core, D, P

SUB = "sketch"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
PLANE = {"point": P(0, 0, 0), "x": P(1, 0, 0), "normal": P(0, 0, 1)}


def _length(i, v):
    return {"type": "length", "line": i, "value": D(v)}


def _pair(kind, i, j):
    return {"type": kind, "lines": [i, j]}


SHAPES = {
    "triangle": ([(0, 0), (38, 2), (1, 28)], [_length(0, 40), _length(1, 50), _length(2, 30)],
                 "three sides: line 0 is 40 long, line 1 50 and line 2 30 (a right triangle)"),
    "square": ([(0, 0), (38, 1), (41, 37), (2, 40)],
               [_pair("equal", 0, 1), _pair("equal", 1, 2), _pair("equal", 2, 3), _pair("perpendicular", 0, 1),
                _length(0, 40)],
               "all four sides equal, lines 0 and 1 perpendicular and line 0 40 long (a square)"),
    "trapezoid": ([(0, 0), (58, 2), (31, 38), (1, 41)],
                  [_pair("parallel", 0, 2), _pair("perpendicular", 3, 0), _length(0, 60), _length(2, 30),
                   _length(3, 40)],
                  "lines 0 and 2 parallel, line 3 perpendicular to line 0, and lines 0, 2 and 3 60, 30 and 40 "
                  "long (a right trapezoid)"),
    "inconsistent": ([(0, 0), (38, 2), (1, 28)], [_length(0, 40), _length(1, 80), _length(2, 30)],
                     "three sides 40, 80 and 30: no triangle has them"),
}


@family("sketch.constrained", SUB, [], [dict(ONE, shape=s) for s in SHAPES],
        "A profile given by constraints instead of coordinates (lengths, equal sides, right "
        "angles, parallels), solved by the program's sketch solver from a rough start and "
        "extruded 10; an inconsistent set of lengths must be refused.", label=LABEL)
def sketch_constrained(shape):
    start, cons, said = SHAPES[shape]
    prof = {"kind": "constrained", "points": [P(*p) for p in start], "constraints": cons}
    build = [{"op": "extrude", "name": "A", "mode": "new", "plane": PLANE, "profile": prof, "d1": D(10), "d2": D(0)}]
    text = ("A profile in the plane z = 0 drawn roughly through %s, closed, and constrained by %s; solve it and "
            "extrude it 10 along +Z." % (", ".join("(%s, %s)" % p for p in start), said))
    if shape == "inconsistent":
        return Core("sketch.constrained", SUB, dict(shape=shape), text, build, "invalid")
    slab = S.box((0, 0, 0), (60, 40, 10))
    if shape == "triangle":
        ref, area, per = S.inter(S.box((0, 0, 0), (40, 30, 10)), S.half((30, 40, 0), 1200)), 600, 120
    elif shape == "square":
        ref, area, per = S.box((0, 0, 0), (40, 40, 10)), 1600, 160
    else:
        ref, area, per = S.inter(slab, S.half((40, 30, 0), 2400)), 1800, 180
    # the trap: the rough start extruded unsolved (its area by the shoelace formula)
    rough = sum(start[k - 1][0] * start[k][1] - start[k][0] * start[k - 1][1] for k in range(len(start)))
    return Core("sketch.constrained", SUB, dict(shape=shape), text, build, ref=ref, volume=q(10 * area),
                area=q(2 * area + 10 * per), traps={"unsolved": q(5 * rough)})
