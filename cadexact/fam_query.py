"""Questions asked of a finished body: is a point inside it, how far is a point from it,
how large is a plane section of it, how long is one of its edges.

Each item builds one plain body (a block with a through hole, a cylinder, a tube, a ball, a torus) and asks one question in its `measure` step.
The body's volume is the item's volume as usual; the answer is an extra measure, exact
like the volume and scored like the moments of inertia and the clearance: a program that
builds the body and answers wrongly is `mismeasured`, one with no command for the
question is `skipped`.

Where a point is:
    inside 1, on the boundary 0, outside -1. A point further than the tolerance from the
    boundary has one answer. A point within it (0 < |d| <= tau) may be called "on" or the
    side it is on: its expected value is +-1/2 with a band of 1/2. The ladders move a
    point through a plane face, a hole's wall and a ball's surface by d.
How far a point is:
    the shortest distance from a point outside the body to it, to a plane face, an edge,
    a cylinder from outside and from inside its hole (where every point of a circle is
    nearest), a ball, and a torus from its centre (a whole circle nearest again).
A section:
    the area of the part of a plane inside the body: a rectangle with a hole, a rectangle
    in two pieces, an ellipse (a cylinder cut at the 3-4-5 slope: pi r^2 / cos), an
    annulus, a disc of a ball, and two discs of a torus.
An edge's length:
    a straight edge, a hole's rim, a cylinder's rim (closed curves and lines only: an open
    arc may be split where a program puts its surface's seam).

One placement and one size per design (the origin, size 1): the question does not change
with the placement, and these items ask whether a program answers it, and answers it
right, not whether its geometry holds far from the origin (every other family asks that).
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, enclose, sqrt
from .fam_base import family, box_step, cyl_step, sphere_step, torus_step, box_area, fmt
from .item import Core, P, TAU, pick

SUB = "query"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
LABEL = "kernel"


def _body(kind):
    """(build steps, reference, volume, area, description, size) of one plain body."""
    if kind == "block_hole":
        return ([box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 8, 25, mode="cut", target="A")],
                S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(8, 25, base=(30, 20, 0))),
                q(60000) - PI * 1600, q(box_area(60, 40, 25)) + PI * 272,
                "a 60 x 40 x 25 block with a corner at the origin and a through hole of radius 8 along Z at "
                "(30, 20)", 60)
    if kind == "cylinder":
        return ([cyl_step("A", (0, 0, 0), 10, 60)], S.cyl(10, 60), PI * 6000, PI * 1400,
                "a cylinder of radius 10 and height 60 standing on the origin along +Z", 60)
    if kind == "tube":
        return ([cyl_step("A", (0, 0, 0), 10, 30), cyl_step("H", (0, 0, 0), 6, 30, mode="cut", target="A")],
                S.diff(S.cyl(10, 30), S.cyl(6, 30)), PI * 1920, PI * 1088,
                "a tube of radius 10 and height 30 along +Z on the origin, bored through to radius 6", 30)
    if kind == "ball":
        return ([sphere_step("A", (0, 0, 0), 20)], S.sphere(20), PI * Q(32000, 3), PI * 1600,
                "a ball of radius 20 about the origin", 40)
    if kind == "torus":
        return ([torus_step("A", (0, 0, 0), 20, 5)], S.torus(20, 5), PI * PI * 1000, PI * PI * 400,
                "a torus about Z at the origin, 20 from its axis to its tube's centre and 5 across the tube", 50)
    raise ValueError(kind)


def _pt(p):
    return "(%s)" % ", ".join(fmt(c) for c in p)


def _ask(what, **kw):
    return dict({"op": "measure", "what": [what], "body": "A"}, **kw)


def _core(name, params, body, text, ask, measures, klass="regular"):
    steps, ref, v, area, what, _ = _body(body)
    return Core(name, SUB, params, "%s; then: %s" % (what[0].upper() + what[1:], text), steps + [ask], klass,
                ref=ref, volume=v, area=area, measures=measures)


# =====================================================================================
# where a point is
# =====================================================================================

PLACE = {1: "inside", 0: "on", -1: "outside"}
# points clear of the boundary or exactly on it, with their place
POINTS = {
    "block_hole": [((5, 5, 5), 1), ((30, 20, Q(25, 2)), -1), ((70, 20, Q(25, 2)), -1), ((0, 20, Q(25, 2)), 0),
                   ((38, 20, Q(25, 2)), 0), ((60, 0, Q(25, 2)), 0)],
    "ball": [((0, 0, 0), 1), ((10, 10, 10), 1), ((12, 16, 0), 0), ((12, 16, 1), -1), ((13, 13, 13), -1)],
    "torus": [((20, 0, 0), 1), ((0, 0, 0), -1), ((25, 0, 0), 0), ((0, 15, 0), 0), ((20, 0, 5), 0), ((0, 0, 5), -1)],
}


def _level(body, p):
    """The sign of a point's place by the body's own equations: 1 inside, 0 on, -1 outside."""
    x, y, z = p
    if body == "block_hole":
        box = min(x, 60 - x, y, 40 - y, z, 25 - z)
        hole = (x - 30) ** 2 + (y - 20) ** 2 - 64
        s = min(1 if box > 0 else 0 if box == 0 else -1, 1 if hole > 0 else 0 if hole == 0 else -1)
        return s
    if body == "ball":
        f = 400 - (x * x + y * y + z * z)
    elif body == "torus":
        f = 25 - (z * z + (x * x + y * y) - 40 * _root(x * x + y * y) + 400)
        f = Q(f)
    else:
        raise ValueError(body)
    return 1 if f > 0 else 0 if f == 0 else -1


def _root(v):
    from .fam_base import rational_sqrt
    return rational_sqrt(v)


def _contains_cases():
    out = [dict(ONE, body=b) for b in POINTS]
    for ladder in ("face", "hole", "ball"):
        for d in ("-0.01", "-0.00002", "-0.00001", "-0.000001", "0", "0.000001", "0.00001", "0.00002", "0.01"):
            out.append(dict(ONE, body=ladder, d=d))
    return out


# a ladder's point at signed distance d inside the boundary (d < 0: outside), and its body
LADDER = {
    "face": ("block_hole", lambda d: (d, 20, Q(25, 2)), "the block's face x = 0"),
    "hole": ("block_hole", lambda d: (38 + d, 20, Q(25, 2)), "the hole's wall"),
    "ball": ("ball", lambda d: (12 - d * Q(3, 5), 16 - d * Q(4, 5), 0), "the ball's surface"),
}


@family("query.contains", SUB, [], _contains_cases(),
        "Is a point inside the body, on its boundary or outside: points clear of the boundary and "
        "exactly on a face, an edge, a hole's wall, a ball and a torus; and a point moved through a "
        "plane face, a hole's wall and a ball's surface by d, where within the tolerance either "
        "'on' or the side the point is on is right.", label=LABEL)
def query_contains(body, d=None):
    if d is None:
        pts = POINTS[body]
        for p, place in pts:
            if _level(body, p) != place:
                raise ValueError("%s: %s is not %s" % (body, p, PLACE[place]))
        measures = {"contains.%d" % k: (q(place), Q(1, 2)) for k, (_, place) in enumerate(pts)}
        ask = _ask("contains", points=[P(*p) for p, _ in pts])
        text = "for each of the points %s, is it inside the body, on its boundary or outside?" % (
            ", ".join(_pt(p) for p, _ in pts))
        return _core("query.contains", dict(body=body), body, text, ask, measures)
    shape, at, where = LADDER[body]
    p = at(d)
    place = 1 if d > 0 else 0 if d == 0 else -1
    if abs(d) > TAU and _level(shape, p) != place:
        raise ValueError("%s: %s is not %s" % (body, p, PLACE[place]))
    if 0 < abs(d) <= TAU:
        klass, value = "subtol", Q(place, 2)       # "on" or the side it is on
    else:
        klass, value = ("degenerate" if d == 0 else "regular"), q(place)
    measures = {"contains.0": (q(value), Q(1, 2))}
    ask = _ask("contains", points=[P(*p)])
    text = "is the point %s, %s from %s, inside the body, on its boundary or outside?" % (
        _pt(p), fmt(abs(d)) + (" inside" if d > 0 else " outside" if d < 0 else ""), where) if d != 0 else \
        "is the point %s, on %s, inside the body, on its boundary or outside?" % (_pt(p), where)
    return _core("query.contains", dict(body=body, d=d), shape, text, ask, measures, klass)


# =====================================================================================
# how far a point is
# =====================================================================================

DISTANCES = {
    "face": ("block_hole", (90, 20, Q(25, 2)), q(30), "a plane face"),
    "edge": ("block_hole", (70, 50, Q(25, 2)), sqrt(200), "an edge"),
    "in_hole": ("block_hole", (30, 20, Q(25, 2)), q(8), "the hole's wall, from its axis"),
    "cylinder": ("cylinder", (30, 40, 30), q(40), "a cylinder"),
    "ball": ("ball", (24, 32, 0), q(20), "a ball"),
    "torus": ("torus", (0, 0, 0), q(15), "a torus, from its centre"),
}


@family("query.distance", SUB, [], [dict(ONE, case=c) for c in DISTANCES],
        "How far a point outside the body is from it: nearest at a plane face, at an edge, on a "
        "cylinder from outside, on a whole circle of a hole's wall from its axis, on a ball, and on "
        "a whole circle of a torus from its centre.", label=LABEL)
def query_distance(case):
    body, p, dist, what = DISTANCES[case]
    size = _body(body)[5]
    measures = {"distance": (dist, TAU + Q(size, 10 ** 9))}
    text = "how far is the point %s from the body (it is nearest at %s)?" % (_pt(p), what)
    return _core("query.distance", dict(case=case), body, text, _ask("distance", point=P(*p)), measures)


# =====================================================================================
# a plane section
# =====================================================================================

# (body, plane point, plane normal, area, an upper bound on the section's perimeter)
SECTIONS = {
    "holed_rectangle": ("block_hole", (0, 0, 10), (0, 0, 1), q(2400) - PI * 64, q(200) + PI * 16),
    "two_pieces": ("block_hole", (30, 0, 0), (1, 0, 0), q(600), q(148)),
    "ellipse": ("cylinder", (0, 0, 30), (0, Q(-3, 5), Q(4, 5)), PI * 125, PI * 25),
    "annulus": ("tube", (0, 0, 15), (0, 0, 1), PI * 64, PI * 32),
    "ball_disc": ("ball", (0, 0, 12), (0, 0, 1), PI * 256, PI * 32),
    "torus_discs": ("torus", (0, 0, 0), (0, 1, 0), PI * 50, PI * 20),
}


@family("query.section", SUB, [], [dict(ONE, case=c) for c in SECTIONS],
        "The area of a plane section of the body: a rectangle with a hole, a rectangle cut in two "
        "by a hole, an ellipse (a cylinder cut at the 3-4-5 slope), an annulus, a disc of a ball, "
        "and the two discs of a torus cut through its axis.", label=LABEL)
def query_section(case):
    body, pt, n, area, per = SECTIONS[case]
    size = _body(body)[5]
    # the section's outline moves by at most tau / cos (the plane meets every face here at 60
    # degrees or steeper), so the area by at most 2 tau x the perimeter
    measures = {"section": (area, 2 * TAU * enclose(per, 60)[1] + Q(size * size, 10 ** 9))}
    text = "what is the area of its section by the plane through %s square to %s?" % (_pt(pt), _pt(n))
    return _core("query.section", dict(case=case), body, text,
                 _ask("section", plane={"point": P(*pt), "normal": P(*n)}), measures)


# =====================================================================================
# an edge's length
# =====================================================================================

# (body, a point on the edge, the margin to every other edge, length)
EDGES = {
    "line": ("block_hole", (30, 0, 0), 12, q(60)),
    "rim": ("block_hole", (Q(174, 5), Q(132, 5), 25), 5, PI * 16),
    "circle": ("cylinder", (6, 8, 60), 6, PI * 20),
}


@family("query.edge_length", SUB, [], [dict(ONE, case=c) for c in EDGES],
        "The length of one edge picked by a point: a straight edge, a hole's rim and a cylinder's rim "
        "(whole circles). No open arc: a program may split an arc where its surface's seam crosses "
        "it (SolidCraft 0.64.0 puts a cylinder's seam at 35 degrees), and the length of one piece "
        "is then a fact about the program, not the body.", label=LABEL)
def query_edge_length(case):
    body, at, margin, length = EDGES[case]
    size = _body(body)[5]
    # a face moved by tau moves a straight edge's ends by tau and a circle's radius by tau
    measures = {"edge_length": (length, 8 * TAU + Q(size, 10 ** 9))}
    text = "how long is its edge through %s?" % _pt(at)
    return _core("query.edge_length", dict(case=case), body, text, _ask("edge_length", edge=pick(at, margin)), measures)
