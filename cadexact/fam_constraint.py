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
from fractions import Fraction as Q

from . import solid as S
from .exact import q, sqrt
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


def _perp(i, j):
    return _pair("perpendicular", i, j)


# 0.7.0: (rough start, constraints, what they say, the solved polygon or None when no polygon
# has them). Each set fixes a simple polygon up to a rigid motion and a mirror image: the
# other ways to close it cross themselves (docs/DERIVATIONS.md goes through each).
ADDED = {
    "rectangle": ([(0, 0), (48, 1), (51, 19), (1, 21)], [_perp(0, 1), _perp(1, 2), _perp(2, 3), _length(0, 50), _length(1, 20)],
                  "lines 0 and 1, 1 and 2, 2 and 3 perpendicular, line 0 50 long and line 1 20 (a rectangle)",
                  [(0, 0), (50, 0), (50, 20), (0, 20)]),
    "isosceles": ([(0, 0), (58, 2), (29, 38)], [_length(0, 60), _pair("equal", 1, 2), _length(1, 50)],
                  "line 0 60 long, lines 1 and 2 equal and line 1 50 long (an isosceles triangle)",
                  [(0, 0), (60, 0), (30, 40)]),
    "scalene": ([(0, 0), (27, 1), (11, 23)], [_length(0, 28), _length(1, 30), _length(2, 26)],
                "three sides: line 0 28 long, line 1 30 and line 2 26", [(0, 0), (28, 0), (10, 24)]),
    "right_legs": ([(0, 0), (23, 1), (25, 8)], [_perp(0, 1), _length(0, 24), _length(1, 7)],
                   "lines 0 and 1 perpendicular, line 0 24 long and line 1 7 (a right triangle by its legs)",
                   [(0, 0), (24, 0), (24, 7)]),
    "obtuse": ([(0, 0), (44, 25), (19, 23)], [_length(0, 51), _length(1, 27), _length(2, 30)],
               "three sides: line 0 51 long, line 1 27 and line 2 30 (an obtuse triangle)",
               [(0, 0), (45, 24), (18, 24)]),
    "right_trapezoid": ([(0, 0), (49, 1), (27, 31), (1, 33)],
                        [_pair("parallel", 0, 2), _perp(3, 0), _length(0, 50), _length(2, 26), _length(3, 32)],
                        "lines 0 and 2 parallel, line 3 perpendicular to line 0, and lines 0, 2 and 3 50, 26 and 32 long",
                        [(0, 0), (50, 0), (26, 32), (0, 32)]),
    "isosceles_trapezoid": ([(0, 0), (59, 1), (41, 14), (21, 16)],
                            [_pair("parallel", 0, 2), _pair("equal", 1, 3), _length(0, 60), _length(2, 20), _length(1, 25)],
                            "lines 0 and 2 parallel, lines 1 and 3 equal, and lines 0, 2 and 1 60, 20 and 25 long "
                            "(an isosceles trapezoid)", [(0, 0), (60, 0), (40, 15), (20, 15)]),
    "right_isosceles": ([(0, 0), (19, 1), (18, 21)], [_perp(0, 1), _pair("equal", 0, 1), _length(0, 20)],
                        "lines 0 and 1 perpendicular and equal, and line 0 20 long (a right isosceles triangle)",
                        [(0, 0), (20, 0), (20, 20)]),
    "parallelogram_right": ([(0, 0), (69, 1), (71, 16), (1, 14)],
                            [_pair("parallel", 0, 2), _pair("parallel", 1, 3), _perp(0, 1), _length(0, 70), _length(1, 15)],
                            "lines 0 and 2 parallel, lines 1 and 3 parallel, lines 0 and 1 perpendicular, line 0 70 "
                            "long and line 1 15 (a rectangle)", [(0, 0), (70, 0), (70, 15), (0, 15)]),
    "right_hypotenuse": ([(0, 0), (19, 1), (21, 20)], [_perp(0, 1), _length(0, 20), _length(2, 29)],
                         "lines 0 and 1 perpendicular, line 0 20 long and line 2 29 (a right triangle by a leg and "
                         "its hypotenuse)", [(0, 0), (20, 0), (20, 21)]),
    "right_sss": ([(0, 0), (14, 1), (16, 9)], [_length(0, 15), _length(1, 8), _length(2, 17)],
                  "three sides: line 0 15 long, line 1 8 and line 2 17", [(0, 0), (15, 0), (15, 8)]),
    "cut_corner": ([(0, 0), (39, 1), (41, 21), (24, 39), (1, 41)],
                   [_perp(0, 1), _perp(3, 4), _perp(4, 0), _length(0, 40), _length(1, 20), _length(3, 25), _length(4, 40)],
                   "lines 0 and 1, 3 and 4, 4 and 0 perpendicular, and lines 0, 1, 3 and 4 40, 20, 25 and 40 long "
                   "(a square with one corner cut off)", [(0, 0), (40, 0), (40, 20), (25, 40), (0, 40)]),
    "rectangle_unequal": ([(0, 0), (48, 1), (45, 21), (1, 19)],
                          [_perp(0, 1), _perp(1, 2), _perp(2, 3), _length(0, 50), _length(1, 20), _length(2, 40)],
                          "three right angles, line 1 20 long, but the opposite lines 0 and 2 50 and 40 long: no "
                          "quadrilateral has them", None),
    "flat_triangle": ([(0, 0), (38, 2), (1, 28)], [_length(0, 40), _length(1, 70), _length(2, 30)],
                      "three sides 40, 70 and 30: the only triangle with them is flat, with no area", None),
    "square_conflict": ([(0, 0), (38, 1), (41, 37), (2, 40)],
                        [_pair("equal", 0, 1), _pair("equal", 1, 2), _pair("equal", 2, 3), _perp(0, 1), _length(0, 40),
                         _length(1, 30)],
                        "all four sides equal, but line 0 40 long and line 1 30", None),
    "short_hypotenuse": ([(0, 0), (29, 1), (31, 15)], [_perp(0, 1), _length(0, 30), _length(2, 20)],
                         "lines 0 and 1 perpendicular, line 0 30 long and line 2 20: a hypotenuse shorter than a leg",
                         None),
}


def _side(a, b):
    """A side's length: rational where it can be, else its square root."""
    from .fam_base import rational_sqrt
    v = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    try:
        return rational_sqrt(v)
    except ValueError:
        return sqrt(v)


def _solved(pts):
    """(reference solid, area, perimeter) of a solved convex polygon extruded 10: the box
    about it cut by each side's half plane."""
    pts = [(Q(x), Q(y)) for x, y in pts]
    area = sum(pts[k - 1][0] * pts[k][1] - pts[k][0] * pts[k - 1][1] for k in range(len(pts))) / 2
    per = q(0)
    for k in range(len(pts)):
        per = per + _side(pts[k - 1], pts[k])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    halves = []
    for k in range(len(pts)):
        (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % len(pts)]
        if x1 == x2 or y1 == y2:
            continue                        # a side along X or Y: the box has it
        n = (y2 - y1, x1 - x2, 0)
        halves.append(S.half(n, n[0] * x1 + n[1] * y1))
    box = S.box((min(xs), min(ys), 0), (max(xs), max(ys), 10))
    return (S.inter(box, *halves) if halves else box), area, per


@family("sketch.constrained", SUB, [], [dict(ONE, shape=s) for s in SHAPES]
        + [dict(ONE, shape=s, _since="0.7.0") for s in ADDED],
        "A profile given by constraints instead of coordinates (lengths, equal sides, right "
        "angles, parallels), solved by the program's sketch solver from a rough start and "
        "extruded 10; an inconsistent set of lengths must be refused.", label=LABEL)
def sketch_constrained(shape):
    if shape in ADDED:
        start, cons, said, solved = ADDED[shape]
    else:
        start, cons, said = SHAPES[shape]
    prof = {"kind": "constrained", "points": [P(*p) for p in start], "constraints": cons}
    build = [{"op": "extrude", "name": "A", "mode": "new", "plane": PLANE, "profile": prof, "d1": D(10), "d2": D(0)}]
    text = ("A profile in the plane z = 0 drawn roughly through %s, closed, and constrained by %s; solve it and "
            "extrude it 10 along +Z." % (", ".join("(%s, %s)" % p for p in start), said))
    if shape == "inconsistent" or (shape in ADDED and solved is None):
        return Core("sketch.constrained", SUB, dict(shape=shape), text, build, "invalid")
    rough = sum(start[k - 1][0] * start[k][1] - start[k][0] * start[k - 1][1] for k in range(len(start)))
    if shape in ADDED:
        ref, area, per = _solved(solved)
        return Core("sketch.constrained", SUB, dict(shape=shape), text, build, ref=ref, volume=q(10 * area),
                    area=q(2 * area) + per * 10, traps={"unsolved": q(5 * rough)})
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
