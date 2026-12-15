"""Assembly by mates: parts placed by rules between their faces, not by coordinates.

Each part is built where the recipe puts it (its start place), and a `mate` step then
moves every part that is not fixed, rigidly, until each rule holds: two planar faces
against each other (`coincident`), in one plane facing the same way or a set distance
apart (`flush` with an `offset`), two round faces on one axis (`concentric`), or a face's
normal turned from another's by a given angle about an axis (`angle`). Where the rules
leave more than one placement (a linkage closes on two branches), the answer is the one
the program's solver reaches from the start places, and every start here lies next to
the intended answer and far from any other.

The parts never join: the item's volume is the sum of the parts' volumes, and what the
mates did is judged by the volume two named parts share (`interference`) and the shortest
distance between them (`clearance`), which depend on every placement the rules fix, and
by the centre of mass of all the parts (secondary).

The four-bar linkage has a ground with pins at O2 = (0, 0) and O4 = (150, 0), a crank of
50, a coupler of 130 and a rocker of 90, the crank turned by the angle whose cosine is
3/5. The crank pin is then at A = (30, 40); the coupler and the rocker meet at
B = (150, 90), since |B - A| = |(120, 50)| = 130 and |B - O4| = 90. Every link's direction
has rational cosine and sine ((3, 4)/5, (12, 5)/13, (0, 1)), so every corner is rational
and the clearance from the coupler to a stop block is a difference of two coordinates.
The other branch puts B at (96, -72); the rocker starts with its pin at (96, 72), next to
the intended branch. One placement and one size per design.
"""
from fractions import Fraction as Q
from math import isqrt

from . import solid as S
from .exact import PI, q, enclose
from .fam_base import family, box_step, cyl_step, box_area, fmt
from .fam_sketch import extrude_step, sketch_plane, polygon
from .item import Core, D, P, pick, TAU, band

SUB = "assembly"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
ROUNDTRIP = {"op": "roundtrip", "format": "step"}


def _face(body, point, margin):
    return {"body": body, "face": pick(point, margin)}


def _rule(kind, a, b, **kw):
    r = {"type": kind, "a": a, "b": b}
    for k, v in kw.items():
        r[k] = P(*v) if isinstance(v, tuple) else D(v)
    return r


def _ask(bodies=None):
    st = {"op": "measure", "what": ["interference", "clearance"]}
    if bodies:
        st["bodies"] = list(bodies)
    return st


def _measures(shared, gap, area, reach):
    return {"interference": (q(shared), band(enclose(q(shared), 200)[1], enclose(q(area), 200)[1])),
            "clearance": (q(gap), 2 * TAU + Q(reach) / 10 ** 9)}


# --- the pin and the corner: two parts ------------------------------------------------

BLOCK = (60, 40, 25)


def _pin(r):
    """A block with a hole of radius 5 and a pin of radius r mated into it: concentric with
    the hole and flush with the block's bottom face."""
    a, b, c = BLOCK
    build = [box_step("A", (0, 0, 0), BLOCK), cyl_step("H", (30, 20, 0), 5, c, mode="cut", target="A"),
             cyl_step("B", (100, 20, 30), r, c),
             {"op": "mate", "fixed": ["A"], "rules": [
                 _rule("concentric", _face("A", (35, 20, 10), 4), _face("B", (100 + r, 20, 40), 4)),
                 _rule("flush", _face("A", (10, 10, 0), 5), _face("B", (100, 20, 30), r - 1), offset=0)]},
             _ask()]
    block = S.diff(S.box((0, 0, 0), BLOCK), S.cyl(5, c, base=(30, 20, 0)))
    pin = S.cyl(r, c, base=(30, 20, 0))
    shared = PI * (r * r - 25) * c if r > 5 else q(0)
    gap = q(0) if r >= 5 else q(5 - r)
    va = q(a * b * c) - PI * 25 * c
    vb = PI * r * r * c
    area = q(box_area(a, b, c)) - PI * 50 + PI * 10 * c + PI * 2 * r * (r + c)
    text = ("Two parts: A, a 60 x 40 x 25 block with a corner at the origin and a hole of radius 5 through it along Z "
            "at (30, 20); B, a pin of radius %s and length 25 along Z, built standing on (100, 20, 30). Then mate them, "
            "A fixed: B's round face concentric with the hole's wall, and B's bottom face flush with A's bottom face "
            "(in one plane, facing the same way)." % D(r))
    return (build, S.union(block, pin), va + vb, area, shared, gap, block, pin, text)


def _corner():
    """A 20 cube placed by three flush rules so that it overlaps a block's corner."""
    build = [box_step("A", (0, 0, 0), BLOCK), box_step("B", (100, 0, 0), (20, 20, 20)),
             {"op": "mate", "fixed": ["A"], "rules": [
                 _rule("flush", _face("A", (30, 20, 25), 10), _face("B", (110, 10, 20), 5), offset=0),
                 _rule("flush", _face("A", (60, 20, 12), 10), _face("B", (120, 10, 10), 5), offset=5),
                 _rule("flush", _face("A", (30, 40, 12), 10), _face("B", (110, 20, 10), 5), offset=8)]},
             _ask()]
    a = S.box((0, 0, 0), BLOCK)
    b = S.box((45, 28, 5), (65, 48, 25))
    return (build, S.union(a, b), q(60000 + 8000), q(box_area(*BLOCK) + 6 * 400), q(15 * 12 * 20), q(0), a, b)


# --- the four-bar linkage --------------------------------------------------------------

O2, O4, A_PIN, B_PIN = (0, 0), (150, 0), (30, 40), (150, 90)
HOLE, T = 3, 5
# links: (length between pins, end beyond a pin, half width, pin on top at the far end)
CRANK, COUPLER, ROCKER = (50, 5, 5, True), (130, 13, Q(13, 2), False), (90, 5, 5, True)
STOP = ((140, 110, 0), (170, 130, 15))


def _link_local(L, e, w, pin):
    """The link in its own frame: a bar along +X from (-e, -w) to (L + e, w), 5 thick, a hole
    of radius 3 at the origin (and at L when there is no pin there), and a pin of radius 3
    and height 5 on its top face at (L, 0) when `pin`."""
    bar = S.diff(S.box((-e, -w, 0), (L + e, w, T)), S.cyl(HOLE, T))
    if pin:
        return S.union(bar, S.cyl(HOLE, T, base=(L, 0, T)))
    return S.diff(bar, S.cyl(HOLE, T, base=(L, 0, 0)))


def _link_mass(L, e, w, pin):
    """(volume, the first moment along the link's own X): the bar, less the holes, and the pin."""
    hole = PI * HOLE * HOLE * T
    v = q((L + 2 * e) * 2 * w * T)
    mx = v * q(Q(L, 2))                     # the bar's centre is at L / 2
    v, mx = v - hole, mx                    # the hole at the origin moves nothing
    if pin:
        v, mx = v + hole, mx + hole * L
    else:
        v, mx = v - hole, mx - hole * L
    return v, mx


def _turn(c, s):
    return S.rot_axis("z", c, s)


def _corners(at, c, s, L, e, w):
    """The bar's outline turned by (c, s) about `at` (sketch coordinates in the XY plane)."""
    out = []
    for x, y in ((-e, -w), (L + e, -w), (L + e, w), (-e, w)):
        out.append((at[0] + c * x - s * y, at[1] + s * x + c * y))
    return out


def _link_steps(name, at, z, c, s, link):
    """A link built at `at`, its bottom at height z, along the direction (c, s)."""
    L, e, w, pin = link
    pts = _corners(at, c, s, L, e, w)
    steps = [extrude_step(name, sketch_plane((0, 0, z)), polygon(*pts), T),
             cyl_step(name + "h0", (at[0], at[1], z), HOLE, T, mode="cut", target=name)]
    far = (at[0] + c * L, at[1] + s * L)
    if pin:
        steps.append(cyl_step(name + "p", (far[0], far[1], z + T), HOLE, T, mode="join", target=name))
    else:
        steps.append(cyl_step(name + "h1", (far[0], far[1], z), HOLE, T, mode="cut", target=name))
    return steps


def _fourbar(step):
    ground = S.union(S.box((-15, -15, -10), (165, 15, 0)), S.cyl(HOLE, T, base=(0, 0, 0)),
                     S.cyl(HOLE, T, base=(150, 0, 0)))
    places = {"K": (O2, 0, Q(3, 5), Q(4, 5), CRANK), "C": (A_PIN, T, Q(12, 13), Q(5, 13), COUPLER),
              "R": (O4, 0, Q(0), Q(1), ROCKER)}
    parts = {k: S.place(_link_local(*p[4]), (p[0][0], p[0][1], p[1]), _turn(p[2], p[3])) for k, p in places.items()}
    stop = S.box(*STOP)
    ref = S.union(ground, parts["K"], parts["C"], parts["R"], stop)
    # volumes and centres of mass
    hole = PI * HOLE * HOLE * T
    vg = q(180 * 30 * 10) + 2 * hole
    mg = (q(180 * 30 * 10) * 75 + hole * 150, q(0), q(180 * 30 * 10) * Q(-5) + 2 * hole * Q(5, 2))
    vs = q(30 * 20 * 15)
    ms = (vs * 155, vs * 120, vs * Q(15, 2))
    vol, mom = vg + vs, [mg[i] + ms[i] for i in range(3)]
    for k, (at, z, c, s, link) in places.items():
        v, mx = _link_mass(*link)
        # the bar and the hole are centred at height T / 2, the pin at T + T / 2
        hole_z = hole * Q(3 * T, 2) if link[3] else q(0)
        bar_mz = (v - (hole if link[3] else q(0))) * Q(T, 2)
        mom[0] += v * at[0] + mx * c
        mom[1] += v * at[1] + mx * s
        mom[2] += v * z + bar_mz + hole_z
        vol += v
    cen = tuple(m / vol for m in mom)
    build = [box_step("G", (-15, -15, -10), (180, 30, 10)),
             cyl_step("Gp2", (0, 0, 0), HOLE, T, mode="join", target="G"),
             cyl_step("Gp4", (150, 0, 0), HOLE, T, mode="join", target="G"),
             box_step("S", STOP[0], (30, 20, 15))]
    build += _link_steps("K", O2, 0, Q(4, 5), Q(3, 5), CRANK)           # the crank starts short of its angle
    build += _link_steps("R", O4, 0, Q(-3, 5), Q(4, 5), ROCKER)         # the rocker starts turned back
    build += _link_steps("C", (20, 50), 20, Q(12, 13), Q(5, 13), COUPLER)  # the coupler starts lifted
    rules = [
        _rule("concentric", _face("G", (3, 0, Q(5, 2)), 2), _face("K", (3, 0, Q(5, 2)), 2)),
        _rule("coincident", _face("G", (100, 10, 0), 4), _face("K", (16, 12, 0), 2)),
        _rule("angle", _face("G", (165, 0, -5), 4), _face("K", (44, 33, Q(5, 2)), 2), axis=(0, 0, 1),
              cos=Q(3, 5), sin=Q(4, 5)),
        _rule("concentric", _face("G", (153, 0, Q(5, 2)), 2), _face("R", (153, 0, Q(5, 2)), 2)),
        _rule("coincident", _face("G", (100, 10, 0), 4), _face("R", (126, 32, 0), 2)),
        _rule("concentric", _face("K", (43, 30, Q(15, 2)), 2), _face("C", (23, 50, Q(45, 2)), 2)),
        _rule("coincident", _face("K", (16, 12, 5), 2), _face("C", (32, 55, 20), 2)),
        _rule("concentric", _face("R", (99, 72, Q(15, 2)), 2), _face("C", (143, 100, Q(45, 2)), 2)),
    ]
    build.append({"op": "mate", "fixed": ["G", "S"], "rules": rules})
    if step:
        build.append(dict(ROUNDTRIP))
    build.append(_ask(["C", "S"]))
    # an upper bound on the area: each part's box, and the pins' and holes' walls
    area = q(box_area(180, 30, 10) + box_area(30, 20, 15) + box_area(60, 10, 5) + box_area(156, 13, 5)
             + box_area(100, 10, 5)) + PI * 6 * 5 * 8 + PI * 9 * 8
    text = ("Five parts. G, the ground: a plate from (-15, -15, -10) to (165, 15, 0) with two pins of radius 3 and "
            "height 5 standing on it at O2 = (0, 0) and O4 = (150, 0). S, a stop block from (140, 110, 0) to (170, 130, "
            "15). Three links, each a bar 5 thick with square ends, a hole of radius 3 through it at its first pin "
            "place and, at its second, either a hole or a pin of radius 3 and height 5 on its top face: K, the crank, "
            "50 between pin places, 10 wide, reaching 5 past each, with a pin at its second, built on z = 0 from O2 "
            "along the direction (4, 3) / 5; C, the coupler, 130 between holes, 13 wide, reaching 13 past each, built at height 20 from "
            "(20, 50) along the direction (12, 5) / 13; R, the rocker, 90 between pin places, 10 wide, reaching 5 past "
            "each, with a pin at its second, built on z = 0 from O4 along the direction (-3, 4) / 5. Then mate them, "
            "G and S fixed: K's hole concentric with the pin at O2 and K's bottom against G's top; K's end face "
            "at its pin's end turned from G's +X end face about +Z by the angle whose cosine is 3/5 and sine 4/5; R's "
            "hole concentric with the pin at O4 and R's bottom against G's top; C's first hole concentric with K's "
            "pin and C's bottom against K's top; C's second hole concentric with R's pin; the linkage closes on the "
            "branch next to where its parts start.%s" % (" Then write every body to one STEP file, discard the model and read the file back."
                               if step else ""))
    vol_check = q(54000 + 9000 + 3000 + 10140 + 5000)
    if repr(q(vol)) != repr(vol_check):
        raise ValueError("four-bar volume %s" % vol)
    return build, ref, vol, area, cen, text


CASES = ["pin_tight", "pin_loose", "corner", "fourbar", "fourbar_step"]
# 0.7.0: pins ((a, b, c), the hole's place, its radius, the pin's radius and length) and cubes
# ((a, b, c), the side, how far its +X and +Y faces lie beyond the block's)
PINS = {
    "pin_exact": ((60, 40, 25), (30, 20), 5, 5, 25),
    "pin_long_loose": ((80, 50, 20), (40, 25), 8, 6, 50),
    "pin_short_tight": ((50, 50, 30), (25, 25), 6, 7, 10),
    "pin_thin": ((40, 30, 10), (20, 15), 2, "1.5", 10),
    "pin_big_tight": ((100, 100, 40), (50, 50), 30, 32, 40),
    "pin_offset": ((120, 40, 15), (100, 20), 4, "4.5", 30),
    "pin_near_loose": ((60, 40, 25), (20, 20), 5, "4.99", 25),
    "pin_half_tight": ((70, 30, 18), (50, 15), 7, "7.5", 18),
}
CUBES = {
    "cube_inside": ((60, 40, 25), 20, 0, 0),
    "cube_gap_x": ((60, 40, 25), 10, 15, 0),
    "cube_gap_diagonal": ((60, 40, 25), 10, 13, 14),
    "cube_taller": ((80, 60, 20), 30, 10, 10),
    "cube_sliver": ((60, 40, 25), 20, "19.9", 5),
    "cube_touch": ((60, 40, 25), 20, 20, 5),
    "cube_big_block": ((200, 150, 50), 40, 10, 30),
}
ADDED = list(PINS) + list(CUBES)


def _overlap(a0, a1, b0, b1):
    return max(Q(0), min(a1, b1) - max(a0, b0))


def _added(case):
    if case in PINS:
        (a, b, c), (x, y), rh, r, L = PINS[case]
        a, b, c, x, y, rh, r, L = (Q(v) for v in (a, b, c, x, y, rh, r, L))
        bx, bz = a + 40, c + 5
        m1 = min(c / 2, a - x - rh, y, b - y, x + rh) / 2
        m3 = min((y - rh) / 2, x, a - x, c) / 2
        build = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("H", (x, y, 0), rh, c, mode="cut", target="A"),
                 cyl_step("B", (bx, y, bz), r, L),
                 {"op": "mate", "fixed": ["A"], "rules": [
                     _rule("concentric", _face("A", (x + rh, y, c / 2), m1), _face("B", (bx + r, y, bz + L / 2), L / 4)),
                     _rule("flush", _face("A", (x, (y - rh) / 2, 0), m3), _face("B", (bx, y, bz), min(r, L) / 2),
                           offset=0)]},
                 _ask()]
        block = S.diff(S.box((0, 0, 0), (a, b, c)), S.cyl(rh, c, base=(x, y, 0)))
        pin = S.cyl(r, L, base=(x, y, 0))
        shared = PI * (r * r - rh * rh) * min(L, c) if r > rh else q(0)
        gap = q(rh - r) if r < rh else q(0)
        v = q(a * b * c) - PI * rh * rh * c + PI * r * r * L
        area = q(box_area(a, b, c)) - PI * 2 * rh * rh + PI * 2 * rh * c + PI * 2 * r * (r + L)
        text = ("Two parts: A, a %s x %s x %s block with a corner at the origin and a hole of radius %s through it "
                "along Z at (%s, %s); B, a pin of radius %s and length %s along Z, built standing on (%s, %s, %s). Then "
                "mate them, A fixed: B's round face concentric with the hole's wall, and B's bottom face flush with A's "
                "bottom face (in one plane, facing the same way)."
                % tuple(fmt(t) for t in (a, b, c, rh, x, y, r, L, bx, y, bz)))
        # parts that touch or overlap: the union is a picture of them (its area is not their sum)
        overlap = r >= rh
        deltas = [("interference", S.inter(block, pin), shared)] if r > rh else []
        return Core("asm.mate", SUB, dict(case=case), text, build, ref=S.union(block, pin), volume=v, area=area,
                    bodies=2, measures=_measures(shared, gap, area, max(a, b, c, L) + 100), overlap=overlap,
                    deltas=deltas)
    (a, b, c), side, dx, dy = CUBES[case]
    a, b, c, side, dx, dy = (Q(v) for v in (a, b, c, side, dx, dy))
    bx = a + 40
    lo, hi = (a + dx - side, b + dy - side, c - side), (a + dx, b + dy, c)
    shared = _overlap(0, a, lo[0], hi[0]) * _overlap(0, b, lo[1], hi[1]) * _overlap(0, c, lo[2], hi[2])
    g2 = max(Q(0), lo[0] - a) ** 2 + max(Q(0), lo[1] - b) ** 2
    gap = Q(isqrt(g2.numerator), isqrt(g2.denominator))
    if gap * gap != g2:
        raise ValueError("an irrational clearance")
    build = [box_step("A", (0, 0, 0), (a, b, c)), box_step("B", (bx, 0, 0), (side, side, side)),
             {"op": "mate", "fixed": ["A"], "rules": [
                 _rule("flush", _face("A", (a / 2, b / 2, c), min(a, b) / 4), _face("B", (bx + side / 2, side / 2, side), side / 4),
                       offset=0),
                 _rule("flush", _face("A", (a, b / 2, c / 2), min(b, c) / 4), _face("B", (bx + side, side / 2, side / 2), side / 4),
                       offset=dx),
                 _rule("flush", _face("A", (a / 2, b, c / 2), min(a, c) / 4), _face("B", (bx + side / 2, side, side / 2), side / 4),
                       offset=dy)]},
             _ask()]

    def beyond(d, axis):
        return ("in its plane" if d == 0 else "%s beyond it along %s" % (fmt(d), axis))
    text = ("Two parts: A, a %s x %s x %s block with a corner at the origin; B, a %s x %s x %s cube with a corner at (%s, "
            "0, 0). Then mate them, A fixed: B's top face flush with A's top face; B's +X face flush with A's +X face, "
            "%s; B's +Y face flush with A's +Y face, %s." % tuple([fmt(t) for t in (a, b, c, side, side, side, bx)]
                                                                 + [beyond(dx, "+X"), beyond(dy, "+Y")]))
    A, B = S.box((0, 0, 0), (a, b, c)), S.box(lo, hi)
    area = q(box_area(a, b, c) + 6 * side * side)
    overlap = gap == 0
    deltas = [("interference", S.inter(A, B), q(shared))] if shared > 0 else []
    return Core("asm.mate", SUB, dict(case=case), text, build, ref=S.union(A, B), volume=q(a * b * c + side ** 3),
                area=area, bodies=2, measures=_measures(shared, gap, area, max(a, b, c) + 100), overlap=overlap,
                deltas=deltas)


@family("asm.mate", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "Parts placed by mates between named faces: a pin made concentric with a hole and "
        "flush with it (an interference fit and a clearance fit), a cube moved by three flush "
        "rules onto a block's corner, and a four-bar linkage closed at a crank angle with a "
        "rational cosine (also written to STEP and read back): the volume two parts share and "
        "the shortest distance between them.", label=LABEL)
def asm_mate(case):
    if case in ADDED:
        return _added(case)
    if case.startswith("fourbar"):
        build, ref, vol, area, cen, text = _fourbar(case == "fourbar_step")
        coupler = S.place(_link_local(*COUPLER), (A_PIN[0], A_PIN[1], T), _turn(Q(12, 13), Q(5, 13)))
        stop = S.box(*STOP)
        # the coupler's highest corner is B + 13 u + 6.5 n = (159.5, 101), under the stop's face y = 110
        measures = _measures(0, 9, area, 200)
        return Core("asm.mate", SUB, dict(case=case), text, build, ref=ref, volume=vol,
                    area_hi=area, centroid=cen, bodies=5, measures=measures,
                    deltas=[("coupler", coupler, q(10140) - PI * 90), ("stop", stop, q(9000))])
    if case == "corner":
        build, ref, v, area, shared, gap, a, b = _corner()
        text = ("Two parts: A, a 60 x 40 x 25 block with a corner at the origin; B, a 20 x 20 x 20 cube with a corner "
                "at (100, 0, 0). Then mate them, A fixed: B's top face flush with A's top face; B's +X face flush with "
                "A's +X face, 5 beyond it along +X; B's +Y face flush with A's +Y face, 8 beyond it along +Y.")
    else:
        r = 6 if case == "pin_tight" else 4
        build, ref, v, area, shared, gap, a, b, text = _pin(r)
    overlap = case != "pin_loose"
    deltas = [("interference", S.inter(a, b), shared)] if overlap else []
    return Core("asm.mate", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area, bodies=2,
                measures=_measures(shared, gap, area, 120), overlap=overlap, deltas=deltas)

