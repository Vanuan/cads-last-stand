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
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, sphere_step, torus_step, box_area, fmt
from .item import Core, TAU

SUB = "topology"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
ASK = {"op": "measure", "what": ["topology"]}
HALF = Q(1, 2)


def _counts(solids, voids, genus):
    return {"solids": (q(solids), HALF), "voids": (q(voids), HALF), "genus": (q(genus), HALF)}


def _core(params, text, build, ref, volume, counts, klass="regular", area=None, area_hi=None):
    return Core("topo." + params.pop("_fam"), SUB, params, text, build + [dict(ASK)], klass, ref=ref, volume=volume,
                area=area, area_hi=area_hi, measures=counts)


BLOCK = "a 60 x 40 x 25 block with a corner at the origin"
CAP = "A" + BLOCK[1:]


@family("topo.holes", SUB, [], [dict(ONE, n=str(n)) for n in (1, 2, 3)],
        "A block with n separate through holes: one solid, no void, genus n.")
def topo_holes(n):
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


@family("topo.void", SUB, [], [dict(ONE, kind="shell"), dict(ONE, kind="two_balls")],
        "Sealed voids: a block hollowed with no face removed (one void), and a block with two "
        "separate spherical voids: one solid, genus 0.")
def topo_void(kind):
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


@family("topo.torus", SUB, [], [dict(ONE, R="20", r="5")],
        "A torus: one solid, genus 1, made by one command with no hole cut.")
def topo_torus(R, r):
    text = "A torus about Z at the origin, %s to its tube's centre and %s across the tube. How many solids, " \
           "sealed voids and handles (genus) has it?" % (fmt(R), fmt(r))
    return _core(dict(_fam="torus", R=R, r=r), text, [torus_step("A", (0, 0, 0), R, r)], S.torus(R, r),
                 PI * PI * R * r * r * 2, _counts(1, 0, 1), area=PI * PI * R * r * 4)


@family("topo.cross_holes", SUB, [], [dict(ONE, e="0"), dict(ONE, e="12")],
        "Two through holes at right angles: crossing (e = 0), they make one tunnel system with "
        "four mouths and the genus is 3; passing each other (e = 12), two separate holes, genus 2.")
def topo_cross_holes(e):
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


@family("topo.membrane", SUB, [], [dict(ONE, g=g) for g in MEMBRANE],
        "Two blind holes of radius 8 from the top and the bottom of a block, each (25 + g) / 2 deep: "
        "a membrane -g thick is left between them for g < 0 (genus 0); from g = 0 on they meet in "
        "a through hole (genus 1). Within the tolerance a program may keep the membrane or open "
        "it, and either genus is right. (A plug in a hole, the other way to close one, leaves two "
        "pieces that do not touch for g < 0.)")
def topo_membrane(g):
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
