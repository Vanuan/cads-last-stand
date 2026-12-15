"""Topology counts: how many solid bodies, how many sealed voids, how many handles.

These are the numbers that do not depend on how a program splits its faces and edges: a
cylinder may have one seam or two, a box may keep a face split by an earlier boolean,
and the body is still one solid with the same voids and the same genus. The genus is the
number of handles of the body's boundary surfaces taken together: a block with n separate
through holes has n, a ball with a sealed void has 0, a torus 1, and a block with two
through holes that cross has 3 (docs/DERIVATIONS.md, "Topology counts").

Each item builds one body and asks `topology` in its `measure` step: `solids`, `voids`
and `genus`, each an integer, with a band of 1/2. The ladder opens a through hole: two blind holes from
opposite faces leave a membrane -g thick for g < 0 (genus 0) and meet from g = 0 on (genus
1); within the tolerance a program may keep the membrane or open it, and either genus is
right.

One placement and one size per design, as for the other questions asked of a body.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, sqrt
from .fam_base import family, box_step, cyl_step, sphere_step, torus_step, box_area, fmt
from .item import Core, TAU

SUB = "topology"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
ASK = {"op": "measure", "what": ["topology"]}
HALF = Q(1, 2)


def _counts(solids, voids, genus):
    return {"solids": (q(solids), HALF), "voids": (q(voids), HALF), "genus": (q(genus), HALF)}


def _core(params, text, build, ref, volume, counts, klass="regular", area=None, area_hi=None, numeric=True):
    return Core("topo." + params.pop("_fam"), SUB, params, text, build + [dict(ASK)], klass, ref=ref, volume=volume,
                area=area, area_hi=area_hi, measures=counts, numeric=numeric)


ASKED = " How many solids, sealed voids and handles (genus) has it?"
AXIS_OF = {"x": "+x", "y": "+y", "z": "+z"}


def _block_text(a, b, c):
    return "A %s x %s x %s block with a corner at the origin" % (fmt(a), fmt(b), fmt(c))


def _hole(block, axis, u, v, r, name):
    """A through hole of radius r along an axis of the block, its axis through (u, v) in the
    other two coordinates (in x, y, z order): (step, solid, length, words)."""
    a, b, c = block
    if axis == "z":
        base, length, at = (u, v, 0), c, "(%s, %s)" % (fmt(u), fmt(v))
        span = [(u, a), (v, b)]
    elif axis == "x":
        base, length, at = (0, u, v), a, "y = %s, z = %s" % (fmt(u), fmt(v))
        span = [(u, b), (v, c)]
    else:
        base, length, at = (u, 0, v), b, "x = %s, z = %s" % (fmt(u), fmt(v))
        span = [(u, a), (v, c)]
    if any(not (r < w < side - r) for w, side in span):
        raise ValueError("the hole is not inside the block")
    step = cyl_step(name, base, r, length, axis=AXIS_OF[axis], mode="cut", target="A")
    return step, S.cyl(r, length, base=base, axis=AXIS_OF[axis]), length, \
        "one of radius %s along %s through %s" % (fmt(r), axis.upper(), at)


def _apart(h1, h2):
    """Two through holes that do not meet: parallel ones farther apart than their radii, and
    crossed ones whose axes pass farther apart than their radii (the gap along the third axis)."""
    (ax1, u1, v1, r1), (ax2, u2, v2, r2) = h1, h2
    pos = lambda ax, u, v: dict(zip([k for k in "xyz" if k != ax], (u, v)))      # noqa: E731
    p1, p2 = pos(ax1, u1, v1), pos(ax2, u2, v2)
    if ax1 == ax2:
        k1, k2 = list(p1)
        return (p1[k1] - p2[k1]) ** 2 + (p1[k2] - p2[k2]) ** 2 > (r1 + r2) ** 2
    third, = [k for k in "xyz" if k not in (ax1, ax2)]
    return abs(p1[third] - p2[third]) > r1 + r2


BLOCK = "a 60 x 40 x 25 block with a corner at the origin"
CAP = "A" + BLOCK[1:]


# 0.7.0: (block, holes), each hole (axis, u, v, r) as _hole takes it; no two meet
HOLES = {
    "one_tiny": ((40, 40, 10), [("z", 20, 20, "0.5")]),
    "one_big": ((30, 30, 5), [("z", 15, 15, 14)]),
    "four_grid": ((60, 60, 10), [("z", x, y, 8) for y in (15, 45) for x in (15, 45)]),
    "nine_grid": ((90, 90, 6), [("z", x, y, 10) for y in (15, 45, 75) for x in (15, 45, 75)]),
    "row_of_six": ((120, 20, 8), [("z", x, 10, 4) for x in (10, 30, 50, 70, 90, 110)]),
    "along_x": ((80, 30, 20), [("x", y, 10, 3) for y in ("7.5", 15, "22.5")]),
    "along_y": ((25, 100, 40), [("y", "12.5", 12, 6), ("y", "12.5", 28, 6)]),
    "three_axes": ((60, 60, 60), [("z", 15, 15, 5), ("x", 45, 15, 5), ("y", 45, 45, 5)]),
    "unequal": ((50, 30, 15), [("z", 8, 15, 2), ("z", 32, 15, 10)]),
    "thin_web": ((40, 20, 10), [("z", "14.5", 10, 5), ("z", "25.5", 10, 5)]),
    "thin_sides": ((30, 20, 12), [("z", 15, 10, "9.5")]),
    "long_bore": ((200, 10, 10), [("x", 5, 5, 3)]),
    "thin_plate": ((100, 50, 2), [("z", x, y, 3) for y in ("12.5", "37.5") for x in (10, 30, 50, 70, 90)]),
    "corners_and_cross": ((50, 50, 50), [("z", x, y, 4) for y in (8, 42) for x in (8, 42)] + [("y", 25, 25, 6)]),
    "bore_and_pins": ((70, 40, 40), [("x", 20, 20, 15), ("z", 10, "2.5", "1.5"), ("z", 60, "2.5", "1.5")]),
    "slender": ((12, 12, 150), [("z", 6, "3.25", 2), ("z", 6, "8.75", 2)]),
    "twelve_deep": ((70, 50, 30), [("z", x, y, 1) for y in (5, 25, 45) for x in (5, 25, 45, 65)]),
}


@family("topo.holes", SUB, [], [dict(ONE, n=str(n)) for n in (1, 2, 3)]
        + [dict(ONE, case=c, _since="0.7.0") for c in HOLES],
        "A block with n separate through holes: one solid, no void, genus n.")
def topo_holes(n=None, case=None):
    if case is not None:
        return _holes_added(case)
    n = int(n)
    xs = [Q(60 * (k + 1), n + 1) for k in range(n)]
    build = [box_step("A", (0, 0, 0), (60, 40, 25))]
    ref = S.box((0, 0, 0), (60, 40, 25))
    for k, x in enumerate(xs):
        build.append(cyl_step("H%d" % k, (x, 20, 0), 5, 25, mode="cut", target="A"))
        ref = S.diff(ref, S.cyl(5, 25, base=(x, 20, 0)))
    text = "%s with %d through hole%s of radius 5 along Z at y = 20, x = %s. How many solids, sealed voids " \
           "and handles (genus) has it?" % (CAP, n, "s" if n > 1 else "",
                                           ", ".join(fmt(x) for x in xs))
    return _core(dict(_fam="holes", n=Q(n)), text, build, ref, q(60000) - PI * 625 * n, _counts(1, 0, n),
                 area=q(box_area(60, 40, 25)) + PI * 200 * n)


# 0.7.0: (body, cuts). The body is ("box", (a, b, c), shell wall or None) or ("ball", R,
# shell wall or None); each cut is ("ball", centre, r) or ("box", lo, hi), inside the body.
VOIDS = {
    "shell_thin": (("box", (50, 50, 50), "0.5"), []),
    "shell_thick": (("box", (30, 20, 10), 4), []),
    "shell_long": (("box", (200, 10, 10), 1), []),
    "shell_flat": (("box", (100, 100, 3), 1), []),
    "shell_ball": (("ball", 20, 2), []),
    "ball_off_centre": (("ball", 25, None), [("ball", (5, 0, 0), 10)]),
    "cube_in_ball": (("ball", 10, None), [("box", (-5, -5, -5), (5, 5, 5))]),
    "one_ball": (("box", (40, 40, 40), None), [("ball", (20, 20, 20), 15)]),
    "three_balls": (("box", (90, 30, 30), None), [("ball", (x, 15, 15), 10) for x in (15, 45, 75)]),
    "tiny_ball": (("box", (20, 20, 20), None), [("ball", (10, 10, 10), "0.5")]),
    "ball_near_walls": (("box", (30, 30, 30), None), [("ball", (15, 15, 15), "14.5")]),
    "box_void": (("box", (50, 40, 30), None), [("box", (10, 10, 10), (40, 30, 20))]),
    "two_box_voids": (("box", (60, 20, 20), None), [("box", (5, 5, 5), (25, 15, 15)), ("box", (35, 5, 5), (55, 15, 15))]),
    "ball_and_box": (("box", (80, 40, 40), None), [("ball", (20, 20, 20), 12), ("box", (50, 10, 10), (70, 30, 30))]),
    "four_balls": (("box", (50, 50, 20), None), [("ball", (x, y, 10), 6) for y in ("12.5", "37.5") for x in ("12.5", "37.5")]),
    "balls_half_apart": (("box", (40, 20, 20), None), [("ball", ("11.75", 10, 10), 8), ("ball", ("28.25", 10, 10), 8)]),
    "six_small": (("box", (60, 40, 20), None), [("ball", (x, y, 10), "2.5") for y in (10, 30) for x in (10, 30, 50)]),
    "ball_in_bar": (("box", (300, 6, 6), None), [("ball", (150, 3, 3), 2)]),
}


@family("topo.void", SUB, [], [dict(ONE, kind="shell"), dict(ONE, kind="two_balls")]
        + [dict(ONE, kind=k, _since="0.7.0") for k in VOIDS],
        "Sealed voids: a block hollowed with no face removed (one void), and a block with two "
        "separate spherical voids: one solid, genus 0.")
def topo_void(kind):
    if kind in VOIDS:
        return _void_added(kind)
    if kind == "shell":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)), {"op": "shell", "body": "A", "open": [], "t": "3"}]
        ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.box((3, 3, 3), (57, 37, 22)))
        v = q(60000 - 54 * 34 * 19)
        area = q(box_area(60, 40, 25) + box_area(54, 34, 19))
        text = "%s, hollowed to a wall 3 thick with no face removed (a sealed void)." % CAP
        counts = _counts(1, 1, 0)
    else:
        build = [box_step("A", (0, 0, 0), (60, 40, 25)), sphere_step("V1", (15, 20, Q(25, 2)), 8, mode="cut", target="A"),
                 sphere_step("V2", (45, 20, Q(25, 2)), 8, mode="cut", target="A")]
        ref = S.diff(S.diff(S.box((0, 0, 0), (60, 40, 25)), S.sphere(8, (15, 20, Q(25, 2)))),
                     S.sphere(8, (45, 20, Q(25, 2))))
        v = q(60000) - PI * Q(4096, 3)
        area = q(box_area(60, 40, 25)) + PI * 512
        text = "%s, with two spherical voids of radius 8 at (15, 20, 12.5) and (45, 20, 12.5)." % (
            CAP)
        counts = _counts(1, 2, 0)
    return _core(dict(_fam="void", kind=kind), text + " How many solids, sealed voids and handles (genus) has it?",
                 build, ref, v, counts, area=area)


# 0.7.0: other proportions R / r, from 1.05 (a hole 0.1 of the tube's width) to 100
TORI = [("2.2", "2"), ("5", "4"), ("15", "10"), ("7", "4"), ("40", "20"), ("25", "10"), ("3", "1"), ("13", "4"),
        ("35", "10"), ("50", "10"), ("6", "1"), ("80", "10"), ("10", "1"), ("60", "5"), ("100", "5"), ("150", "4"),
        ("120", "1.5"), ("100", "1"), ("105", "100")]


@family("topo.torus", SUB, [], [dict(ONE, R="20", r="5")] + [dict(ONE, R=R, r=r, _since="0.7.0") for R, r in TORI],
        "A torus: one solid, genus 1, made by one command with no hole cut.")
def topo_torus(R, r):
    text = "A torus about Z at the origin, %s to its tube's centre and %s across the tube. How many solids, " \
           "sealed voids and handles (genus) has it?" % (fmt(R), fmt(r))
    # a ring 30 or more times as wide as its tube is too thin for the sampled cross-check
    return _core(dict(_fam="torus", R=R, r=r), text, [torus_step("A", (0, 0, 0), R, r)], S.torus(R, r),
                 PI * PI * R * r * r * 2, _counts(1, 0, 1), area=PI * PI * R * r * 4, numeric=R < 30 * r)


# 0.7.0: (block, holes) as for topo.holes; holes that meet do so at right angles with their
# axes meeting and equal radii (two: a Steinmetz solid in common; three: also the solid
# common to all three)
CROSSES = {
    "zx_small": ((40, 30, 20), [("z", 20, 15, 2), ("x", 15, 10, 2)]),
    "zy_cube": ((50, 50, 50), [("z", 25, 25, 12), ("y", 25, 25, 12)]),
    "xy_flat": ((80, 60, 30), [("x", 30, 15, 10), ("y", 40, 15, 10)]),
    "zx_thin_walls": ((22, 30, 22), [("z", 11, 15, 10), ("x", 15, 11, 10)]),
    "zy_long": ((20, 200, 20), [("z", 10, 100, 4), ("y", 10, 10, 4)]),
    "xz_off_centre": ((70, 40, 50), [("x", 12, 30, 6), ("z", 20, 12, 6)]),
    "three_cube": ((60, 60, 60), [("x", 30, 30, 10), ("y", 30, 30, 10), ("z", 30, 30, 10)]),
    "three_block": ((80, 50, 40), [("x", 25, 20, 8), ("y", 40, 20, 8), ("z", 40, 25, 8)]),
    "three_small": ((30, 30, 30), [("x", 12, 15, 1), ("y", 10, 15, 1), ("z", 10, 12, 1)]),
    "three_flat": ((60, 60, 20), [("x", 30, 10, 3), ("y", 30, 10, 3), ("z", 30, 30, 3)]),
    "zx_pass": ((60, 40, 30), [("z", 30, 10, 4), ("x", 30, 15, 4)]),
    "zy_pass_close": ((40, 40, 40), [("z", "14.5", 20, 5), ("y", "25.5", 20, 5)]),
    "xy_pass_unequal": ((60, 50, 40), [("x", 25, 8, 3), ("y", 30, 25, 12)]),
    "zx_pass_far": ((100, 60, 100), [("z", 50, 12, 6), ("x", 45, 70, 6)]),
    "zx_pass_unequal": ((50, 30, 50), [("z", 25, 5, 2), ("x", 18, 25, 10)]),
    "two_x_one_z": ((60, 60, 30), [("x", 10, 15, 4), ("x", 50, 15, 4), ("z", 30, 30, 4)]),
    "cross_and_pass": ((60, 60, 40), [("z", 30, 30, 5), ("x", 30, 20, 5), ("y", 12, 33, 5)]),
    "two_crossings": ((100, 40, 30), [("z", 25, 20, 5), ("z", 75, 20, 5), ("x", 20, 15, 5)]),
}


@family("topo.cross_holes", SUB, [], [dict(ONE, e="0"), dict(ONE, e="12")]
        + [dict(ONE, case=c, _since="0.7.0") for c in CROSSES],
        "Two through holes at right angles: crossing (e = 0), they make one tunnel system with "
        "four mouths and the genus is 3; passing each other (e = 12), two separate holes, genus 2.")
def topo_cross_holes(e=None, case=None):
    if case is not None:
        return _cross_added(case)
    y = 20 + e
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A"),
             cyl_step("K", (0, y, Q(25, 2)), 5, 60, axis="+x", mode="cut", target="A")]
    ref = S.diff(S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(5, 25, base=(30, 20, 0))),
                 S.cyl(5, 60, base=(0, y, Q(25, 2)), axis="+x"))
    text = ("%s, with a through hole of radius 5 along Z at (30, 20) and another along X through (0, %s, 12.5). "
            "How many solids, sealed voids and handles (genus) has it?" % (CAP, fmt(y)))
    if e == 0:
        # the two cylinders cross with their axes meeting: they share a Steinmetz solid, 16 r^3 / 3
        v = q(60000) - PI * 2125 + Q(16 * 125, 3)
        return _core(dict(_fam="cross_holes", e=e), text, build, ref, v, _counts(1, 0, 3),
                     area_hi=q(box_area(60, 40, 25)) + PI * 850)
    if e < 10:
        raise ValueError("the holes cross off their axes: no closed form here")
    return _core(dict(_fam="cross_holes", e=e), text, build, ref, q(60000) - PI * 2125, _counts(1, 0, 2),
                 area=q(box_area(60, 40, 25)) + PI * 750)


MEMBRANE = ["-0.01", "-0.00002", "-0.00001", "-0.000001", "0", "0.000001", "0.00001", "0.00002", "0.01"]


# 0.7.0: (block, (x, y), bottom radius, top radius, shift, g): the bottom hole (c + g) / 2 +
# shift deep, the top one (c + g) / 2 - shift; their radii may differ (a stepped hole)
MEMBRANES = {
    "small_kept": ((30, 30, 10), (15, 15), 6, 6, 0, "-0.000005"),
    "tall_opened": ((80, 20, 40), (40, 10), 4, 4, 0, "0.000005"),
    "stepped_meet": ((50, 50, 6), (25, 25), 10, 4, 0, "0"),
    "low_meet": ((40, 40, 30), (20, 20), 12, 12, 9, "0"),
    "stepped_skin": ((100, 60, 20), (50, 30), 15, 5, 0, "-0.01"),
    "stepped_open": ((20, 20, 50), (10, 10), 3, 6, -10, "0.01"),
    "thick_web": ((70, 30, 12), (35, 15), 10, 10, 0, "-2"),
    "deep_overlap": ((45, 45, 45), ("22.5", "22.5"), 20, 8, 0, "5"),
    "wide_kept": ((60, 60, 8), (30, 30), 25, 25, 0, "-0.000001"),
    "stepped_opened": ((30, 50, 20), (15, 25), 5, 9, 3, "0.00001"),
    "narrow_past": ((90, 40, 16), (45, 20), 2, 2, 0, "-0.00002"),
}


@family("topo.membrane", SUB, [], [dict(ONE, g=g) for g in MEMBRANE]
        + [dict(ONE, case=c, _since="0.7.0") for c in MEMBRANES],
        "Two blind holes of radius 8 from the top and the bottom of a block, each (25 + g) / 2 deep: "
        "a membrane -g thick is left between them for g < 0 (genus 0); from g = 0 on they meet in "
        "a through hole (genus 1). Within the tolerance a program may keep the membrane or open "
        "it, and either genus is right. (A plug in a hole, the other way to close one, leaves two "
        "pieces that do not touch for g < 0.)")
def topo_membrane(g=None, case=None):
    if case is not None:
        return _membrane_added(case)
    d = (25 + g) / 2
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 8, d, mode="cut", target="A"),
             cyl_step("K", (30, 20, 25 - d), 8, d, mode="cut", target="A")]
    ref = S.diff(S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(8, d, base=(30, 20, 0))),
                 S.cyl(8, d, base=(30, 20, 25 - d)))
    text = ("%s, with two holes of radius 8 along Z at (30, 20), each %s deep, one from the bottom face and one "
            "from the top. How many solids, sealed voids and handles (genus) has it?" % (CAP, fmt(d)))
    if g < 0:
        v = q(60000) - PI * 64 * (25 + g)
        area = q(box_area(60, 40, 25)) + PI * 16 * (25 + g)
        genus = 0
    else:
        v, area, genus = q(60000) - PI * 1600, q(box_area(60, 40, 25)) + PI * 272, 1
    if 0 < abs(g) <= TAU:
        klass = "subtol"
        counts = _counts(1, 0, genus)
        if g < 0:
            counts["genus"] = (q(HALF), HALF)     # the membrane kept (0) or opened (1)
    else:
        klass = "degenerate" if g == 0 else "regular"
        counts = _counts(1, 0, genus)
    return _core(dict(_fam="membrane", g=g), text, build, ref, v, counts, klass, area=area)


def _holes_text(holes):
    return "; ".join(h for h in holes)


def _drilled(block, holes):
    a, b, c = (Q(x) for x in block)
    holes = [(ax, Q(u), Q(v), Q(r)) for ax, u, v, r in holes]
    build = [box_step("A", (0, 0, 0), (a, b, c))]
    parts, words, lengths = [], [], []
    for k, h in enumerate(holes):
        step, solid, length, w = _hole((a, b, c), *h, name="H%d" % k)
        build.append(step)
        parts.append(solid)
        lengths.append(length)
        words.append(w)
    ref = S.diff(S.box((0, 0, 0), (a, b, c)), S.union(*parts) if len(parts) > 1 else parts[0])
    text = "%s, with %d through hole%s: %s." % (_block_text(a, b, c), len(holes), "s" if len(holes) > 1 else "",
                                                 _holes_text(words))
    return a, b, c, holes, lengths, build, ref, text


def _holes_added(case):
    block, holes = HOLES[case]
    a, b, c, holes, lengths, build, ref, text = _drilled(block, holes)
    for i in range(len(holes)):
        for j in range(i):
            if not _apart(holes[i], holes[j]):
                raise ValueError("two holes meet")
    v = q(a * b * c) - PI * sum(r * r * L for (_, _, _, r), L in zip(holes, lengths))
    area = q(box_area(a, b, c)) + PI * sum(2 * r * L - 2 * r * r for (_, _, _, r), L in zip(holes, lengths))
    return _core(dict(_fam="holes", case=case), text + ASKED, build, ref, v, _counts(1, 0, len(holes)), area=area)


def _void_added(kind):
    (shape, size, wall), cuts = VOIDS[kind]
    if shape == "box":
        a, b, c = (Q(x) for x in size)
        build = [box_step("A", (0, 0, 0), (a, b, c))]
        ref = S.box((0, 0, 0), (a, b, c))
        v, area = q(a * b * c), q(box_area(a, b, c))
        text = _block_text(a, b, c)
        inside = lambda p, m: all(m < p[k] < (a, b, c)[k] - m for k in range(3))              # noqa: E731
    else:
        R = Q(size)
        build = [sphere_step("A", (0, 0, 0), R)]
        ref = S.sphere(R, (0, 0, 0))
        v, area = PI * R ** 3 * Q(4, 3), PI * 4 * R * R
        text = "A ball of radius %s about the origin" % fmt(R)
        inside = lambda p, m: sum(x * x for x in p) < (R - m) ** 2                             # noqa: E731
    if wall is not None:
        t = Q(wall)
        build.append({"op": "shell", "body": "A", "open": [], "t": fmt(t)})
        if shape == "box":
            ref = S.diff(ref, S.box((t, t, t), (a - t, b - t, c - t)))
            v, area = v - (a - 2 * t) * (b - 2 * t) * (c - 2 * t), area + box_area(a - 2 * t, b - 2 * t, c - 2 * t)
        else:
            ref = S.diff(ref, S.sphere(R - t, (0, 0, 0)))
            v, area = v - PI * (R - t) ** 3 * Q(4, 3), area + PI * 4 * (R - t) ** 2
        text += ", hollowed to a wall %s thick with no face removed (a sealed void)" % fmt(t)
    cut_words, solids = [], []
    for k, cut in enumerate(cuts):
        if cut[0] == "ball":
            ctr, r = tuple(Q(x) for x in cut[1]), Q(cut[2])
            if not inside(ctr, r):
                raise ValueError("the void is not inside the body")
            build.append(sphere_step("V%d" % k, ctr, r, mode="cut", target="A"))
            solids.append(S.sphere(r, ctr))
            v, area = v - PI * r ** 3 * Q(4, 3), area + PI * 4 * r * r
            cut_words.append("a ball of radius %s at (%s)" % (fmt(r), ", ".join(fmt(x) for x in ctr)))
        else:
            lo, hi = tuple(Q(x) for x in cut[1]), tuple(Q(x) for x in cut[2])
            corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
            if not all(inside(p, 0) for p in corners):
                raise ValueError("the void is not inside the body")
            size3 = tuple(h - l for l, h in zip(lo, hi))
            build.append(box_step("V%d" % k, lo, size3, mode="cut", target="A"))
            solids.append(S.box(lo, hi))
            v, area = v - size3[0] * size3[1] * size3[2], area + box_area(*size3)
            cut_words.append("a box from (%s) to (%s)" % (", ".join(fmt(x) for x in lo), ", ".join(fmt(x) for x in hi)))
    for i in range(len(cuts)):
        for j in range(i):
            if not _cuts_apart(cuts[i], cuts[j]):
                raise ValueError("two voids meet")
    if cuts:
        ref = S.diff(ref, S.union(*solids) if len(solids) > 1 else solids[0])
        text += ", with %s cut from inside it (sealed void%s)" % (" and ".join(cut_words), "s" if len(cuts) > 1 else "")
    nvoid = (1 if wall is not None else 0) + len(cuts)
    thin = min([Q(wall)] if wall is not None else [Q(1)]) < 1 or kind in ("ball_near_walls", "balls_half_apart")
    return _core(dict(_fam="void", kind=kind), text + "." + ASKED, build, ref, v, _counts(1, nvoid, 0),
                 area=area, numeric=not thin)


def _cuts_apart(c1, c2):
    if c1[0] == c2[0] == "ball":
        p1, p2 = [Q(x) for x in c1[1]], [Q(x) for x in c2[1]]
        return sum((x - y) ** 2 for x, y in zip(p1, p2)) > (Q(c1[2]) + Q(c2[2])) ** 2
    if c1[0] == c2[0] == "box":
        return any(Q(c1[2][k]) < Q(c2[1][k]) or Q(c2[2][k]) < Q(c1[1][k]) for k in range(3))
    ball, box = (c1, c2) if c1[0] == "ball" else (c2, c1)
    ctr, r = [Q(x) for x in ball[1]], Q(ball[2])
    near = [min(max(ctr[k], Q(box[1][k])), Q(box[2][k])) for k in range(3)]
    return sum((x - y) ** 2 for x, y in zip(ctr, near)) > r * r


def _cross_added(case):
    block, holes = CROSSES[case]
    a, b, c, holes, lengths, build, ref, text = _drilled(block, holes)
    meet = [(i, j) for i in range(len(holes)) for j in range(i) if not _apart(holes[i], holes[j])]
    for i, j in meet:
        (ax1, u1, v1, r1), (ax2, u2, v2, r2) = holes[i], holes[j]
        p1 = dict(zip([k for k in "xyz" if k != ax1], (u1, v1)))
        p2 = dict(zip([k for k in "xyz" if k != ax2], (u2, v2)))
        third, = [k for k in "xyz" if k not in (ax1, ax2)] if ax1 != ax2 else [None]
        if ax1 == ax2 or p1[third] != p2[third] or r1 != r2:
            raise ValueError("the holes meet off their axes, or along them: no closed form here")
    removed = PI * sum(r * r * L for (_, _, _, r), L in zip(holes, lengths))
    removed -= sum(Q(16, 3) * holes[i][3] ** 3 for i, j in meet)
    if len(meet) == 3:
        r = holes[0][3]
        if any(h[3] != r for h in holes) or len({h[0] for h in holes}) != 3:
            raise ValueError("three holes meet: only equal ones along X, Y and Z")
        pts = [dict(zip([k for k in "xyz" if k != h[0]], (h[1], h[2]))) for h in holes]
        point = {k: [p[k] for p in pts if k in p] for k in "xyz"}
        if any(len(set(vs)) != 1 for vs in point.values()):
            raise ValueError("the three axes do not meet in one point")
        removed += (16 - 8 * sqrt(2)) * r ** 3            # the solid common to all three
    elif len(meet) == 3:
        raise ValueError("three holes meet pairwise but not as three equal ones along X, Y and Z")
    # two crossings that share a hole are apart: the two other holes do not meet, so nothing
    # lies in all three
    # the genus: each group of holes that meet is one tunnel system, its handles its mouths less one
    group = list(range(len(holes)))

    def root(i):
        while group[i] != i:
            i = group[i]
        return i
    for i, j in meet:
        group[root(i)] = root(j)
    systems = {}
    for i in range(len(holes)):
        systems.setdefault(root(i), []).append(i)
    genus = sum(2 * len(g) - 1 for g in systems.values())
    v = q(a * b * c) - removed
    walls = PI * sum(2 * r * L for (_, _, _, r), L in zip(holes, lengths))
    if meet:
        return _core(dict(_fam="cross_holes", case=case), text + ASKED, build, ref, v, _counts(1, 0, genus),
                     area_hi=q(box_area(a, b, c)) + walls)
    area = q(box_area(a, b, c)) + walls - PI * sum(2 * r * r for (_, _, _, r) in holes)
    return _core(dict(_fam="cross_holes", case=case), text + ASKED, build, ref, v, _counts(1, 0, genus), area=area)


def _membrane_added(case):
    block, (x, y), r1, r2, shift, g = MEMBRANES[case]
    a, b, c = (Q(t) for t in block)
    x, y, r1, r2, shift, g = Q(x), Q(y), Q(r1), Q(r2), Q(shift), Q(g)
    d1, d2 = (c + g) / 2 + shift, (c + g) / 2 - shift
    if not (0 < d1 < c and 0 < d2 < c) or not all(max(r1, r2) < w < side - max(r1, r2) for w, side in ((x, a), (y, b))):
        raise ValueError("the holes leave the block")
    build = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("H", (x, y, 0), r1, d1, mode="cut", target="A"),
             cyl_step("K", (x, y, c - d2), r2, d2, mode="cut", target="A")]
    ref = S.diff(S.diff(S.box((0, 0, 0), (a, b, c)), S.cyl(r1, d1, base=(x, y, 0))), S.cyl(r2, d2, base=(x, y, c - d2)))
    text = ("%s, with two holes along Z at (%s, %s): one of radius %s, %s deep from the bottom face, and one of "
            "radius %s, %s deep from the top." % (_block_text(a, b, c), fmt(x), fmt(y), fmt(r1), fmt(d1), fmt(r2), fmt(d2)))
    if g < 0:
        v = q(a * b * c) - PI * (r1 * r1 * d1 + r2 * r2 * d2)
        area = q(box_area(a, b, c)) + PI * (2 * r1 * d1 + 2 * r2 * d2)
        genus = 0
    else:
        (rb, db), (rs, ds) = sorted(((r1, d1), (r2, d2)), reverse=True)      # the wider hole, the narrower
        v = q(a * b * c) - PI * (rb * rb * db + rs * rs * (c - db))
        area = q(box_area(a, b, c)) + PI * (2 * rb * db + 2 * rs * (c - db) - 2 * rs * rs)
        genus = 1
    counts = _counts(1, 0, genus)
    if 0 < abs(g) <= TAU:
        klass = "subtol"
        if g < 0:
            counts["genus"] = (q(HALF), HALF)     # the membrane kept (0) or opened (1)
    else:
        klass = "degenerate" if g == 0 else "regular"
    return _core(dict(_fam="membrane", case=case), text + ASKED, build, ref, v, counts, klass, area=area)
