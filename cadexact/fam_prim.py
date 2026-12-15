"""Primitives and booleans in general position."""
from . import solid as S
from .exact import PI, sqrt, enclose
from .item import Core, TAU
from .fam_base import (family, box_step, cyl_step, cone_step, sphere_step, torus_step,
                       box_area, cap, fmt, ladder)


@family("prim.box", "primitive", ["a", "b", "c"],
        [dict(a="60", b="40", c="25"), dict(a="10", b="10", c="10"),
         dict(a="400", b="0.4", c="0.4"), dict(a="0.3", b="80", c="125"),
         # 0.7.0: a wafer thin along Z, a square column, and sides with many decimals
         dict(a="90", b="70", c="0.05", _since="0.7.0"), dict(a="25", b="25", c="150", _since="0.7.0"),
         dict(a="12.345", b="6.789", c="31.4159", _since="0.7.0")],
        "The baseline: if a block is wrong, nothing else can be trusted.")
def prim_box(a, b, c):
    return Core("prim.box", "primitive", dict(a=a, b=b, c=c),
                "A %s x %s x %s block with one corner at the origin." % (fmt(a), fmt(b), fmt(c)),
                [box_step("A", (0, 0, 0), (a, b, c))],
                ref=S.box((0, 0, 0), (a, b, c)), volume=a * b * c, area=box_area(a, b, c),
                centroid=(a / 2, b / 2, c / 2), bbox=((0, 0, 0), (a, b, c)), stages=[a * b * c])


@family("prim.cylinder", "primitive", ["r", "h"],
        [dict(r="5", h="20", axis="+z"), dict(r="5", h="20", axis="+x"), dict(r="5", h="20", axis="+y"),
         dict(r="0.5", h="500", axis="+z"), dict(r="200", h="0.4", axis="+z"),
         # 0.7.0: a disc standing on its rim along X, a rod along Y
         dict(r="30", h="2.5", axis="+x", _since="0.7.0"), dict(r="1.5", h="60", axis="+y", _since="0.7.0")],
        "One periodic face with a seam; needle and coin proportions.")
def prim_cylinder(r, h, axis):
    v = PI * r * r * h
    cen = {"+z": (0, 0, h / 2), "+x": (h / 2, 0, 0), "+y": (0, h / 2, 0)}[axis]
    bb = {"+z": ((-r, -r, 0), (r, r, h)), "+x": ((0, -r, -r), (h, r, r)),
          "+y": ((-r, 0, -r), (r, h, r))}[axis]
    return Core("prim.cylinder", "primitive", dict(r=r, h=h, axis=axis),
                "A cylinder of radius %s and height %s standing on the origin along %s."
                % (fmt(r), fmt(h), axis),
                [cyl_step("A", (0, 0, 0), r, h, axis)],
                ref=S.cyl(r, h, axis=axis), volume=v, area=2 * PI * r * r + 2 * PI * r * h,
                centroid=cen, bbox=bb, stages=[v])


@family("prim.sphere", "primitive", ["r", "cx", "cy", "cz"],
        [dict(r="10"), dict(r="0.75"),
         # 0.7.0: balls away from the origin (one through it, one resting on the XY plane at
         # it, a small one five radii from it), and at the origin a radius with no round
         # digits, a large one and a tiny one (0.0012 at size 0.01, 120 tolerances)
         dict(r="13", cx="3", cy="-4", cz="12", _since="0.7.0"),
         dict(r="7", cx="0", cy="0", cz="7", _since="0.7.0"),
         dict(r="0.2", cx="0.6", cy="0.8", cz="0", _since="0.7.0"),
         dict(r="12.345", _since="0.7.0"), dict(r="250", _since="0.7.0"), dict(r="0.12", _since="0.7.0")],
        "Two poles and a seam on one face; a ball away from the origin, whose centre of mass "
        "is its centre.")
def prim_sphere(r, cx=None, cy=None, cz=None):
    v = PI * r ** 3 * 4 / 3
    if cx is None:
        c, params, text = (0, 0, 0), dict(r=r), "A sphere of radius %s at the origin." % fmt(r)
    else:
        c, params = (cx, cy, cz), dict(r=r, cx=cx, cy=cy, cz=cz)
        text = "A sphere of radius %s at (%s, %s, %s)." % (fmt(r), fmt(cx), fmt(cy), fmt(cz))
    return Core("prim.sphere", "primitive", params, text,
                [sphere_step("A", c, r)], ref=S.sphere(r, c), volume=v, area=4 * PI * r * r,
                centroid=c, bbox=(tuple(x - r for x in c), tuple(x + r for x in c)), stages=[v])


@family("prim.cone", "primitive", ["r0", "r1", "h"],
        [dict(r0="6", r1="3", h="4"), dict(r0="3", r1="0", h="4"), dict(r0="8", r1="2", h="30"),
         dict(r0="0.9", r1="0.15", h="300"),
         # 0.7.0: wider at the top, an apex at the base, and a taper of 1 in 2000
         dict(r0="2", r1="7", h="5", _since="0.7.0"), dict(r0="0", r1="5", h="12", _since="0.7.0"),
         dict(r0="10", r1="9.99", h="20", _since="0.7.0")],
        "A frustum, a cone with an apex, and a needle cone.")
def prim_cone(r0, r1, h):
    v = PI * h * (r0 * r0 + r0 * r1 + r1 * r1) / 3
    slant = sqrt(h * h + (r0 - r1) ** 2)
    area = PI * (r0 * r0 + r1 * r1) + PI * (r0 + r1) * slant
    zc = h * (r0 * r0 + 2 * r0 * r1 + 3 * r1 * r1) / (4 * (r0 * r0 + r0 * r1 + r1 * r1))
    rm = max(r0, r1)
    return Core("prim.cone", "primitive", dict(r0=r0, r1=r1, h=h),
                "A cone along +Z from the origin: radius %s at the base, %s at the top, height %s."
                % (fmt(r0), fmt(r1), fmt(h)),
                [cone_step("A", (0, 0, 0), r0, r1, h)], ref=S.cone(r0, r1, h), volume=v, area=area,
                centroid=(0, 0, zc), bbox=((-rm, -rm, 0), (rm, rm, h)), stages=[v])


@family("prim.torus", "primitive", ["R", "r"],
        [dict(R="30", r="8"), dict(R="10", r="9.5"), dict(R="200", r="0.2"),
         # 0.7.0: the hole as wide as the tube, the hole a fifth of the tube, a thin ring, and
         # a small one whose hole is 1 across
         dict(R="12", r="6", _since="0.7.0"), dict(R="6", r="5", _since="0.7.0"),
         dict(R="50", r="2", _since="0.7.0"), dict(R="1.4", r="0.9", _since="0.7.0")],
        "A doubly periodic face; a fat torus whose hole nearly closes, and a wire ring.")
def prim_torus(R, r):
    v = 2 * PI * PI * R * r * r
    return Core("prim.torus", "primitive", dict(R=R, r=r),
                "A torus about Z at the origin: centre-circle radius %s, tube radius %s."
                % (fmt(R), fmt(r)),
                [torus_step("A", (0, 0, 0), R, r)], ref=S.torus(R, r), volume=v,
                area=4 * PI * PI * R * r, centroid=(0, 0, 0),
                bbox=((-R - r, -R - r, -r), (R + r, R + r, r)), stages=[v], numeric=R < 100 * r)


# --- booleans in general position ----------------------------------------------------

@family("bool.hole", "boolean", ["a", "b", "c", "r", "x", "y", "over"],
        [dict(a="60", b="40", c="25", r="5", x="20", y="20", over="0"),
         dict(a="60", b="40", c="25", r="5", x="20", y="20", over="1"),
         dict(a="60", b="40", c="2", r="15", x="30", y="20", over="0"),
         dict(a="20", b="20", c="400", r="1", x="7", y="13", over="0"),
         # 0.7.0: walls 0.5 thick at a corner; a tool forty times longer than the plate; a
         # hole that leaves walls 0.5 thick on four sides of a cube
         dict(a="30", b="30", c="10", r="4", x="4.5", y="25.5", over="0.5", _since="0.7.0"),
         dict(a="50", b="20", c="5", r="6", x="12", y="10", over="100", _since="0.7.0"),
         dict(a="12", b="12", c="12", r="5.5", x="6", y="6", over="0.25", _since="0.7.0")],
        "A through hole. With over = 0 the tool's ends lie in the block's faces (coincident "
        "planes); with over > 0 they pass through. Both must give the same body.")
def bool_hole(a, b, c, r, x, y, over):
    v0 = a * b * c
    v = v0 - PI * r * r * c
    area = box_area(a, b, c) - 2 * PI * r * r + 2 * PI * r * c
    cen = ((v0 * a / 2 - PI * r * r * c * x) / v, (v0 * b / 2 - PI * r * r * c * y) / v, c / 2)
    blk = S.box((0, 0, 0), (a, b, c))
    return Core("bool.hole", "boolean", dict(a=a, b=b, c=c, r=r, x=x, y=y, over=over),
                "A %s x %s x %s block with a through hole of radius %s along Z at (%s, %s); the "
                "cutting cylinder passes %s beyond each face."
                % (fmt(a), fmt(b), fmt(c), fmt(r), fmt(x), fmt(y), fmt(over)),
                [box_step("A", (0, 0, 0), (a, b, c)),
                 cyl_step("H", (x, y, -over), r, c + 2 * over, mode="cut", target="A")],
                ref=S.diff(blk, S.cyl(r, c + 2 * over, base=(x, y, -over))),
                volume=v, area=area, centroid=cen, bbox=((0, 0, 0), (a, b, c)), stages=[v0, v],
                deltas=[("hole", S.inter(blk, S.cyl(r, c, base=(x, y, 0))), PI * r * r * c)])


@family("bool.blind", "boolean", ["a", "b", "c", "r", "x", "y", "d"],
        [dict(a="60", b="40", c="25", r="5", x="20", y="20", d="10"),
         dict(a="60", b="40", c="25", r="5", x="20", y="20", d="24.999"),
         # 0.7.0: a wide shallow recess, a deep narrow bore, walls 0.5 on two sides, a pin
         # hole that leaves a floor 0.5 thick, and a hole 0.5 from one side
         dict(a="40", b="40", c="10", r="12", x="20", y="20", d="0.5", _since="0.7.0"),
         dict(a="10", b="10", c="100", r="1", x="5", y="5", d="90", _since="0.7.0"),
         dict(a="8", b="50", c="6", r="3.5", x="4", y="40", d="3", _since="0.7.0"),
         dict(a="100", b="80", c="40", r="0.25", x="50", y="40", d="39.5", _since="0.7.0"),
         dict(a="30", b="20", c="15", r="6", x="6.5", y="10", d="7.5", _since="0.7.0")],
        "A blind hole from the top face; the second leaves a floor 0.001 thick.")
def bool_blind(a, b, c, r, x, y, d):
    v0 = a * b * c
    v = v0 - PI * r * r * d
    return Core("bool.blind", "boolean", dict(a=a, b=b, c=c, r=r, x=x, y=y, d=d),
                "A %s x %s x %s block with a blind hole of radius %s, %s deep from the top face, "
                "at (%s, %s)." % (fmt(a), fmt(b), fmt(c), fmt(r), fmt(d), fmt(x), fmt(y)),
                [box_step("A", (0, 0, 0), (a, b, c)),
                 cyl_step("H", (x, y, c - d), r, d, mode="cut", target="A")],
                ref=S.diff(S.box((0, 0, 0), (a, b, c)), S.cyl(r, d, base=(x, y, c - d))),
                volume=v, area=box_area(a, b, c) + 2 * PI * r * d, bbox=((0, 0, 0), (a, b, c)),
                stages=[v0, v],
                centroid=((v0 * a / 2 - PI * r * r * d * x) / v, (v0 * b / 2 - PI * r * r * d * y) / v,
                          (v0 * c / 2 - PI * r * r * d * (c - d / 2)) / v))


@family("bool.boss", "boolean", ["a", "b", "c", "r", "x", "y", "h"],
        [dict(a="60", b="40", c="25", r="5", x="20", y="20", h="10"),
         dict(a="60", b="40", c="25", r="0.05", x="20", y="20", h="30"),
         # 0.7.0: a base circle inscribed in the top face, touching its four edges; a tall pin on
         # a thin plate; a low wide disc; a boss 0.5 from two sides; a button on a cube
         dict(a="40", b="40", c="10", r="20", x="20", y="20", h="5", _since="0.7.0"),
         dict(a="30", b="20", c="2", r="1", x="15", y="10", h="60", _since="0.7.0"),
         dict(a="50", b="50", c="30", r="12", x="25", y="25", h="0.5", _since="0.7.0"),
         dict(a="20", b="60", c="10", r="3", x="3.5", y="56.5", h="8", _since="0.7.0"),
         dict(a="8", b="8", c="8", r="2.5", x="4", y="4", h="2.5", _since="0.7.0")],
        "A boss joined onto a face: the tool's base lies in the face. Where the base circle "
        "touches the face's edges (class degenerate) the face it leaves is in four pieces "
        "that meet the circle at one point each.")
def bool_boss(a, b, c, r, x, y, h):
    if not (r <= x <= a - r and r <= y <= b - r):
        raise ValueError("the boss's base must lie in the top face")
    v0 = a * b * c
    v = v0 + PI * r * r * h
    touch = r in (x, a - x, y, b - y)
    return Core("bool.boss", "boolean", dict(a=a, b=b, c=c, r=r, x=x, y=y, h=h),
                "A %s x %s x %s block with a cylindrical boss of radius %s and height %s on its "
                "top face at (%s, %s)." % (fmt(a), fmt(b), fmt(c), fmt(r), fmt(h), fmt(x), fmt(y))
                + (" The boss's base circle touches the edges of the top face." if touch else ""),
                [box_step("A", (0, 0, 0), (a, b, c)),
                 cyl_step("B", (x, y, c), r, h, mode="join", target="A")],
                "degenerate" if touch else "regular",
                ref=S.union(S.box((0, 0, 0), (a, b, c)), S.cyl(r, h, base=(x, y, c))),
                volume=v, area=box_area(a, b, c) + 2 * PI * r * h,
                bbox=((0, 0, 0), (a, b, c + h)), stages=[v0, v],
                centroid=((v0 * a / 2 + PI * r * r * h * x) / v, (v0 * b / 2 + PI * r * r * h * y) / v,
                          (v0 * c / 2 + PI * r * r * h * (c + h / 2)) / v))


@family("bool.steinmetz", "intersection", ["r", "L"],
        [dict(r="5", L="30", mode="intersect"), dict(r="5", L="30", mode="join"),
         dict(r="5", L="30", mode="cut"),
         dict(r="0.5", L="400", mode="intersect"), dict(r="0.5", L="400", mode="join")],
        "Two equal cylinders crossing at right angles. Their surfaces meet in two ellipses that "
        "cross each other at two points, where the surfaces are tangent: a singular "
        "intersection curve, which marching methods lose. The volumes are rational multiples "
        "of r^3.")
def bool_steinmetz(r, L, mode):
    if L <= 2 * r:
        raise ValueError("the cylinders must be longer than their diameter")
    cv = PI * r * r * L
    core = 16 * r ** 3 / 3
    A = S.cyl(r, L, base=(-L / 2, 0, 0), axis="+x")
    B = S.cyl(r, L, base=(0, -L / 2, 0), axis="+y")
    build = [cyl_step("A", (-L / 2, 0, 0), r, L, "+x"),
             cyl_step("B", (0, -L / 2, 0), r, L, "+y", mode=mode, target="A")]
    one = 2 * PI * r * L + 2 * PI * r * r
    text = ("Two cylinders of radius %s and length %s through the origin, one along X and one "
            "along Y; " % (fmt(r), fmt(L)))
    params = dict(r=r, L=L, mode=mode)
    if mode == "intersect":
        return Core("bool.steinmetz", "intersection", params, text + "keep what they share.",
                    build, ref=S.inter(A, B), volume=core, area=16 * r * r, centroid=(0, 0, 0),
                    bbox=((-r, -r, -r), (r, r, r)), stages=[cv, core])
    if mode == "join":
        v = 2 * cv - core
        return Core("bool.steinmetz", "intersection", params, text + "join them.",
                    build, ref=S.union(A, B), volume=v, area=2 * one - 16 * r * r,
                    centroid=(0, 0, 0), bbox=((-L / 2, -L / 2, -r), (L / 2, L / 2, r)),
                    stages=[cv, v], deltas=[("shared", S.inter(A, B), core)])
    v = cv - core
    return Core("bool.steinmetz", "intersection", params,
                text + "cut the second from the first. The hole is as wide as the cylinder, so "
                "the two halves that remain touch only at the points (0, 0, r) and (0, 0, -r).",
                build, "nonmanifold", ref=S.diff(A, B), volume=v, area=one, centroid=(0, 0, 0),
                bodies=1, alts={"split": {"bodies": 2}}, stages=[cv, v])


@family("bool.steinmetz3", "intersection", ["r", "L"],
        [dict(r="5", L="30"),
         # 0.7.0: the three joined, with arms 6, 2.4, 20 and 3.5 times the radius long. What
         # the three share does not depend on L, so a new length would only scale it.
         dict(r="5", L="30", mode="join", _since="0.7.0"), dict(r="5", L="12", mode="join", _since="0.7.0"),
         dict(r="2", L="40", mode="join", _since="0.7.0"), dict(r="4", L="14", mode="join", _since="0.7.0")],
        "Three equal cylinders along X, Y and Z: six intersection curves meet at each of "
        "eight points. Kept where all three share it, or joined.")
def bool_steinmetz3(r, L, mode="intersect"):
    if L <= 2 * r:
        raise ValueError("the cylinders must be longer than their diameter")
    cv = PI * r * r * L
    k = 2 - sqrt(2)
    A = S.cyl(r, L, base=(-L / 2, 0, 0), axis="+x")
    B = S.cyl(r, L, base=(0, -L / 2, 0), axis="+y")
    C = S.cyl(r, L, base=(0, 0, -L / 2), axis="+z")
    text = "Three cylinders of radius %s and length %s through the origin along X, Y and Z; " % (fmt(r), fmt(L))
    if mode == "join":
        # inclusion and exclusion: three cylinders, less three pairs (16 r^3 / 3 each), plus
        # what all three share; each cylinder loses the part of its side inside the other two
        v2 = 2 * cv - 16 * r ** 3 / 3
        v = 3 * cv - 8 * sqrt(2) * r ** 3
        return Core("bool.steinmetz3", "intersection", dict(r=r, L=L, mode=mode), text + "join all three.",
                    [cyl_step("A", (-L / 2, 0, 0), r, L, "+x"),
                     cyl_step("B", (0, -L / 2, 0), r, L, "+y", mode="join", target="A"),
                     cyl_step("C", (0, 0, -L / 2), r, L, "+z", mode="join", target="A")],
                    ref=S.union(A, B, C), volume=v, area=6 * PI * r * (L + r) - 24 * sqrt(2) * r * r,
                    centroid=(0, 0, 0), bbox=((-L / 2, -L / 2, -L / 2), (L / 2, L / 2, L / 2)),
                    stages=[cv, v2, v], deltas=[("shared", S.inter(A, B, C), 8 * k * r ** 3)])
    return Core("bool.steinmetz3", "intersection", dict(r=r, L=L),
                text + "keep what all three share.",
                [cyl_step("A", (-L / 2, 0, 0), r, L, "+x"),
                 cyl_step("B", (0, -L / 2, 0), r, L, "+y", mode="intersect", target="A"),
                 cyl_step("C", (0, 0, -L / 2), r, L, "+z", mode="intersect", target="A")],
                ref=S.inter(A, B, C), volume=8 * k * r ** 3, area=24 * k * r * r,
                centroid=(0, 0, 0), stages=[cv, 16 * r ** 3 / 3, 8 * k * r ** 3])


@family("bool.napkin", "intersection", ["R", "r"],
        # (R 6.5, r 2.5, R 13, r 5 at half the size, removed in 0.7.0)
        [dict(R="5", r="3"), dict(R="13", r="5"), dict(R="12.5", r="3.5"),
         # 0.7.0: a bore four fifths of the sphere's radius, leaving a band 12 high, and one
         # of 3.2 in a sphere of 6.8 (the 8-15-17 triangle) leaving the same band
         dict(R="10", r="8", _since="0.7.0"), dict(R="6.8", r="3.2", _since="0.7.0")],
        "A sphere bored through its centre. The volume depends only on the height of the ring "
        "that is left: R = 13, r = 5 and R = 12.5, r = 3.5 both leave a ring 24 high, so "
        "their volumes must be equal.")
def bool_napkin(R, r):
    hh = sqrt(R * R - r * r)
    if hh.op != "q":
        raise ValueError("R, r must come from a Pythagorean triple")
    hh = hh.a
    m = R / 4
    v0 = PI * R ** 3 * 4 / 3
    v = PI * hh ** 3 * 4 / 3
    return Core("bool.napkin", "intersection", dict(R=R, r=r),
                "A sphere of radius %s at the origin with a hole of radius %s through its centre "
                "along Z." % (fmt(R), fmt(r)),
                [sphere_step("A", (0, 0, 0), R),
                 cyl_step("H", (0, 0, -R - m), r, 2 * R + 2 * m, mode="cut", target="A")],
                ref=S.diff(S.sphere(R), S.cyl(r, 2 * R + 2 * m, base=(0, 0, -R - m))),
                volume=v, area=4 * PI * hh * (R + r), centroid=(0, 0, 0),
                bbox=((-R, -R, -hh), (R, R, hh)), stages=[v0, v])


@family("bool.torus_half", "intersection", ["R", "r"],
        [dict(R="30", r="8"), dict(R="10", r="9.5"),
         # 0.7.0: R/r = 1.5, 16 and 7
         dict(R="9", r="6", _since="0.7.0"), dict(R="40", r="2.5", _since="0.7.0"), dict(R="7", r="1", _since="0.7.0")],
        "A torus cut through its centre plane: the cut runs along both seams of the tube.")
def bool_torus_half(R, r):
    v0 = 2 * PI * PI * R * r * r
    m = R + 2 * r
    return Core("bool.torus_half", "intersection", dict(R=R, r=r),
                "The half with Z >= 0 of a torus about Z at the origin: centre-circle radius %s, "
                "tube radius %s." % (fmt(R), fmt(r)),
                [torus_step("A", (0, 0, 0), R, r),
                 box_step("K", (-m, -m, -2 * r), (2 * m, 2 * m, 2 * r), mode="cut", target="A")],
                ref=S.inter(S.torus(R, r), S.half((0, 0, -1), 0)), volume=v0 / 2,
                area=2 * PI * PI * R * r + 4 * PI * R * r,
                bbox=((-R - r, -R - r, 0), (R + r, R + r, r)), stages=[v0, v0 / 2])


@family("bool.cap", "intersection", ["R", "h"],
        [dict(R="10", h="10"), dict(R="10", h="4"), dict(R="10", eps="0.01", _scales=["1"]),
         dict(R="10", eps="0.00002"), dict(R="10", eps="0.00001"),
         dict(R="10", eps="0.000001", _scales=["1"])],
        "A sphere with a cap sliced off the top. In the eps cases the cap is eps high: as it "
        "falls to the tolerance the cut circle shrinks to the pole.")
def bool_cap(R, h=None, eps=None):
    params = dict(R=R)
    if eps is None:
        params["h"] = h
    else:
        params["eps"] = eps
        h = eps
    v0 = PI * R ** 3 * 4 / 3
    v = v0 - cap(R, h)
    z0 = R - h
    m = R / 2
    klass = "subtol" if h <= TAU else "regular"
    return Core("bool.cap", "intersection", params,
                "A sphere of radius %s at the origin, cut off flat at Z = %s (a cap %s high "
                "removed)." % (fmt(R), fmt(z0), fmt(h)),
                [sphere_step("A", (0, 0, 0), R),
                 box_step("K", (-R - m, -R - m, z0), (2 * R + 2 * m, 2 * R + 2 * m, h + m),
                          mode="cut", target="A")],
                klass, ref=S.inter(S.sphere(R), S.half((0, 0, 1), z0)), volume=v,
                area=4 * PI * R * R - 2 * PI * R * h + PI * (2 * R * h - h * h),
                bbox=((-R, -R, -R), (R, R, z0)), stages=[v0, v], traps={"noop": v0})


@family("bool.lens", "intersection", ["R1", "R2"],
        [dict(R1="10", R2="10", g="-10", mode="intersect", _scales=["1"]),
         dict(R1="10", R2="6", g="-4", mode="intersect", _scales=["1"]),
         dict(R1="10", R2="6", g="-4", mode="join", _scales=["1"]),
         dict(R1="10", R2="6", g="-4", mode="cut", _scales=["1"])]
        # (R1 0.1, R2 0.06, g -0.04 and R1 10000, R2 6000, g -4000, joined and intersected: the
        # lens of 10, 6, -4 at a hundredth and a thousand times the size, removed in 0.7.0)
        + ladder(dict(R1="10", R2="6", mode="join"), "g",
                 ["-0.01", "-0.0001", "-0.00002", "-0.00001", "-0.000001", "0", "0.01"])
        + ladder(dict(R1="10", R2="6", mode="intersect"), "g",
                 ["-0.01", "-0.00002", "-0.00001", "0", "0.01"]),
        "Two spheres whose centres are R1 + R2 + g apart. For g < 0 they overlap in a lens; at "
        "g = 0 they touch at one point; for g > 0 they are apart.")
def bool_lens(R1, R2, g, mode):
    d = R1 + R2 + g
    if d <= abs(R1 - R2):
        raise ValueError("one sphere inside the other")
    v1, v2 = PI * R1 ** 3 * 4 / 3, PI * R2 ** 3 * 4 / 3
    A, B = S.sphere(R1), S.sphere(R2, (d, 0, 0))
    build = [sphere_step("A", (0, 0, 0), R1), sphere_step("B", (d, 0, 0), R2, mode=mode, target="A")]
    params = dict(R1=R1, R2=R2, g=g, mode=mode)
    text = "Spheres of radius %s at the origin and %s at (%s, 0, 0); " % (fmt(R1), fmt(R2), fmt(d))
    text += {"join": "join them.", "intersect": "keep what they share.",
             "cut": "cut the second from the first."}[mode]
    fam, sub = "bool.lens", "intersection"
    both = 4 * PI * (R1 * R1 + R2 * R2)
    if g > 0:
        text += " They are %s apart." % fmt(g)
        if mode == "intersect":
            return Core(fam, sub, params, text, build, "empty", stages=[v1, None])
        if mode == "join":
            return Core(fam, sub, params, text, build, "convention", ref=S.union(A, B),
                        volume=v1 + v2, area=both, bodies=2, stages=[v1, None])
        return Core(fam, sub, params, text, build, "convention", ref=A, volume=v1,
                    area=4 * PI * R1 * R1, stages=[v1, None])
    if g == 0:
        text += " They touch at one point."
        if mode == "intersect":
            return Core(fam, sub, params, text, build, "empty", stages=[v1, None])
        if mode == "join":
            return Core(fam, sub, params, text, build, "nonmanifold", ref=S.union(A, B),
                        volume=v1 + v2, area=both, bodies=1, alts={"split": {"bodies": 2}},
                        stages=[v1, v1 + v2])
        return Core(fam, sub, params, text, build, "convention", ref=A, volume=v1,
                    area=4 * PI * R1 * R1, stages=[v1, None])
    lens = PI * (R1 + R2 - d) ** 2 * (d * d + 2 * d * (R1 + R2) - 3 * (R1 - R2) ** 2) / (12 * d)
    h1 = (R2 - R1 + d) * (R2 + R1 - d) / (2 * d)     # cap of sphere 1 that lies inside sphere 2
    h2 = (R1 - R2 + d) * (R1 + R2 - d) / (2 * d)
    klass = "subtol" if -g <= TAU else "regular"
    if mode == "intersect":
        x1 = (d * d + R1 * R1 - R2 * R2) / (2 * d)          # the plane of the lens's rim
        rim = enclose(sqrt(R1 * R1 - x1 * x1), 80)[1]        # its radius, rounded up
        # a lens no thicker than the tolerance may vanish
        return Core(fam, sub, params, text, build, klass, ref=S.inter(A, B), volume=lens,
                    area=2 * PI * (R1 * h1 + R2 * h2), stages=[v1, lens],
                    alts={"snapped": {"bodies": 0}} if klass == "subtol" else {},
                    root=((d - R2, -rim, -rim), (R1, rim, rim)))
    if mode == "join":
        v = v1 + v2 - lens
        alts = {"snapped": {"bodies": 2, "volume": v1 + v2}} if klass == "subtol" else {}
        return Core(fam, sub, params, text, build, klass, ref=S.union(A, B), volume=v,
                    area=both - 2 * PI * (R1 * h1 + R2 * h2), stages=[v1, v], alts=alts,
                    deltas=[("lens", S.inter(A, B), lens)] if -g * 100 >= R2 else [])
    v = v1 - lens
    return Core(fam, sub, params, text, build, klass, ref=S.diff(A, B), volume=v,
                area=4 * PI * R1 * R1 - 2 * PI * R1 * h1 + 2 * PI * R2 * h2, stages=[v1, v])
