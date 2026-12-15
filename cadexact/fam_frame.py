"""Weldments: members of a set section along the lines of a sketch, cut at the corners.

A `frame` step puts one member along each side of a closed polygon in a plane, its
section centred on the line (a rectangle `w` wide in the plane and `h` along the normal,
or a ring), and cuts the members where they meet: `mitre` (each corner cut by the plane
that bisects it) or `butt` (the members listed in `through` run to the outside of the
ones they meet, which stop at the inside of them). Every member is a body.

A prism cut at each end by a plane through its axis point there has the volume of the
uncut prism between those points: the wedge cut off one side of the axis is the wedge
added on the other, for a section symmetric about the axis. So a mitred frame holds the
section's area times the polygon's perimeter, whatever its angles; a butted rectangle
too, since what the through members gain at the corners the others lose. The members'
cut lengths (each one's longest extent along its line) are L + (w/2)(cot(a/2) + cot(b/2))
for a mitred member between corners a and b, and L + w or L - w for butted ones.
One placement and one size per design.
"""
from fractions import Fraction as Q
from math import isqrt

from . import solid as S
from .exact import PI, q
from .fam_base import family, fmt
from .item import Core, D, P, TAU

SUB = "frame"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
PLANE = {"point": P(0, 0, 0), "x": P(1, 0, 0), "normal": P(0, 0, 1)}
W, H = 40, 30          # the rectangle section: width in the plane, height along the normal
RO, RI = 20, 16        # the ring section
RECT = [(0, 0), (400, 0), (400, 300), (0, 300)]
TRI = [(0, 0), (400, 0), (0, 300)]


def _dirs(pts):
    """The unit direction of each side (all rational here) and its length."""
    out = []
    for k, a in enumerate(pts):
        b = pts[(k + 1) % len(pts)]
        dx, dy = Q(b[0] - a[0]), Q(b[1] - a[1])
        L = {(400, 0): 400, (0, 300): 300, (400, 300): 500}[(abs(int(dx)), abs(int(dy)))]
        out.append(((dx / L, dy / L), L))
    return out


def _member(local, a, d, L, d_in, d_out):
    """The member along the side from a in direction d: `local` is its section swept along
    +X from -100 to L + 100, turned and moved onto the side, then cut by the mitre plane
    at each end (through the corner, square to the sum of the two sides' directions)."""
    body = S.place(local(L), (a[0], a[1], 0), S.rot_axis("z", d[0], d[1]))
    b = (a[0] + d[0] * L, a[1] + d[1] * L)
    n0 = (d_in[0] + d[0], d_in[1] + d[1], 0)            # the start: keep (p - a) . n0 >= 0
    n1 = (d[0] + d_out[0], d[1] + d_out[1], 0)          # the end: keep (p - b) . n1 <= 0
    return S.inter(body, S.half((-n0[0], -n0[1], 0), -(n0[0] * a[0] + n0[1] * a[1])),
                   S.half(n1, n1[0] * b[0] + n1[1] * b[1]))


def _rect(L):
    return S.box((-100, Q(-W, 2), Q(-H, 2)), (L + 100, Q(W, 2), Q(H, 2)))


def _ring(L):
    return S.diff(S.cyl(RO, L + 200, base=(-100, 0, 0), axis="+x"), S.cyl(RI, L + 200, base=(-100, 0, 0), axis="+x"))


def _mitred(pts, local):
    sides = _dirs(pts)
    n = len(sides)
    return S.union(*[_member(local, pts[k], sides[k][0], sides[k][1], sides[k - 1][0], sides[(k + 1) % n][0])
                     for k in range(n)])


def _step(pts, section, corner, through=None):
    st = {"op": "frame", "name": "F", "plane": PLANE, "points": [P(*p) for p in pts], "closed": True,
          "section": section, "corner": corner}
    if through is not None:
        st["through"] = through
    return st


RECT_SEC = {"kind": "rect", "w": D(W), "h": D(H)}
RING_SEC = {"kind": "ring", "r": D(RO), "t": D(RO - RI)}
CASES = ["rect_mitre", "rect_butt", "ring_mitre", "triangle_mitre"]
# 0.7.0: other convex polygons (counter-clockwise, every side of whole length) and sections
HEX = [(0, 0), (300, 0), (390, 120), (300, 240), (0, 240), (-90, 120)]
MITRES = {
    "square_bar": ([(0, 0), (300, 0), (300, 300), (0, 300)], ("rect", 20, 20)),
    "long_flat": ([(0, 0), (1000, 0), (1000, 100), (0, 100)], ("rect", 30, 10)),
    "tall_bar": ([(0, 0), (400, 0), (400, 300), (0, 300)], ("rect", 10, 60)),
    "tri_5_12_13": ([(0, 0), (240, 0), (0, 100)], ("rect", 20, 15)),
    "tri_isosceles": ([(0, 0), (300, 0), (150, 200)], ("rect", 30, 20)),
    "trapezoid": ([(0, 0), (500, 0), (380, 160), (120, 160)], ("rect", 40, 20)),
    "parallelogram": ([(0, 0), (400, 0), (490, 120), (90, 120)], ("rect", 20, 30)),
    "rhombus": ([(0, 0), (400, -300), (800, 0), (400, 300)], ("rect", 40, 40)),
    "hexagon": (HEX, ("rect", 20, 20)),
    "house": ([(0, 0), (400, 0), (400, 300), (200, 450), (0, 300)], ("rect", 25, 40)),
    "ring_square": ([(0, 0), (500, 0), (500, 500), (0, 500)], ("ring", 25, 5)),
    "ring_triangle": ([(0, 0), (800, 0), (0, 600)], ("ring", 15, 3)),
    "ring_hexagon": (HEX, ("ring", 12, 4)),
    "ring_thin": ([(0, 0), (400, 0), (400, 300), (0, 300)], ("ring", 20, "0.5")),
}
# butted rectangles (x0, y0, x1, y1), the first and third sides running through
BUTTS = {"butt_square": ((0, 0, 300, 300), 20, 10), "butt_long": ((0, 0, 800, 200), 30, 30),
         "butt_upright": ((0, 0, 200, 500), 20, 40)}
ADDED = list(MITRES) + list(BUTTS)


def _sides(pts):
    """The unit direction and the length of each side; the polygon convex and counter-clockwise."""
    out = []
    for k, a in enumerate(pts):
        b = pts[(k + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = isqrt(dx * dx + dy * dy)
        if L * L != dx * dx + dy * dy:
            raise ValueError("a side of irrational length")
        out.append(((Q(dx, L), Q(dy, L)), L))
    for k in range(len(out)):
        (d0, _), (d1, _) = out[k - 1], out[k]
        if d0[0] * d1[1] - d0[1] * d1[0] <= 0:
            raise ValueError("not convex and counter-clockwise")
    return out


def _cots(pts):
    """cot(a / 2) = (1 + cos a) / sin a at each corner (the corner at pts[k])."""
    sides = _sides(pts)
    out = []
    for k in range(len(sides)):
        d0, d1 = sides[k - 1][0], sides[k][0]
        c = -(d0[0] * d1[0] + d0[1] * d1[1])
        out.append((1 + c) / (d0[0] * d1[1] - d0[1] * d1[0]))
    return out


def _mitred_any(pts, local):
    sides = _sides(pts)
    n = len(sides)
    return S.union(*[_member(local, pts[k], sides[k][0], sides[k][1], sides[k - 1][0], sides[(k + 1) % n][0])
                     for k in range(n)])


def _added(case):
    head = "A frame in the plane z = 0, one member along each side of the closed polygon "
    if case in BUTTS:
        (x0, y0, x1, y1), w, h = BUTTS[case]
        pts = [(x1, y0), (x1, y1), (x0, y1), (x0, y0)] if case == "butt_upright" else \
            [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        sides = _sides(pts)
        w, h = Q(w), Q(h)
        ref = S.diff(S.box((x0 - w / 2, y0 - w / 2, -h / 2), (x1 + w / 2, y1 + w / 2, h / 2)),
                     S.box((x0 + w / 2, y0 + w / 2, -h / 2), (x1 - w / 2, y1 - w / 2, h / 2)))
        per = sum(L for _, L in sides)
        cuts = sorted([sides[k][1] + (w if k in (0, 2) else -w) for k in range(4)], reverse=True)
        meas = {"cut_length.%d" % k: (q(x), 2 * TAU + Q(x) / 10 ** 9) for k, x in enumerate(cuts)}
        text = head + ("%s: a bar %s wide in the plane and %s high along Z, centred on each line, butted at each "
                       "corner: the members along the first and third sides (from %s and from %s) run through to the "
                       "outside of the others, which stop at their inside. Report each member's cut length (its "
                       "longest extent along its line), longest first (cut_length.0 to cut_length.3)."
                       % (", ".join("(%d, %d)" % p for p in pts), fmt(w), fmt(h), "(%d, %d)" % pts[0],
                          "(%d, %d)" % pts[2]))
        build = [_step(pts, {"kind": "rect", "w": D(w), "h": D(h)}, "butt", [0, 2]),
                 {"op": "measure", "what": ["cut_length"], "body": "F"}]
        return Core("frame.members", SUB, dict(case=case), text, build, ref=ref, volume=q(w * h * per),
                    area_hi=q(2 * (w + h) * per + 8 * w * h), bodies=4, measures=meas)
    pts, (kind, a, b) = MITRES[case]
    sides = _sides(pts)
    cots = _cots(pts)
    a, b = Q(a), Q(b)
    half = a / 2 if kind == "rect" else a
    for k, (_, L) in enumerate(sides):
        if L - half * (cots[k] + cots[(k + 1) % len(sides)]) <= 0:
            raise ValueError("the members' inner faces do not meet")
    E = half * max(cots) + 10            # how far past a corner each member's mitre runs, and a margin
    per = sum(L for _, L in sides)
    ends = sum(1 + c for c in cots)       # 1 / sin(a / 2) <= 1 + cot(a / 2) at each corner
    if kind == "rect":
        local = lambda L: S.box((-E, -a / 2, -b / 2), (L + E, a / 2, b / 2))           # noqa: E731
        v = q(a * b * per)
        area_hi = 2 * (a + b) * per + 2 * a * b * ends
        sec = {"kind": "rect", "w": D(a), "h": D(b)}
        said = "a bar %s wide in the plane and %s high along Z" % (fmt(a), fmt(b))
    else:
        ri = a - b
        local = lambda L: S.diff(S.cyl(a, L + 2 * E, base=(-E, 0, 0), axis="+x"),        # noqa: E731
                                 S.cyl(ri, L + 2 * E, base=(-E, 0, 0), axis="+x"))
        v = PI * (a * a - ri * ri) * per
        area_hi = Q(22, 7) * (2 * (a + ri) * per + 2 * (a * a - ri * ri) * ends)
        sec = {"kind": "ring", "r": D(a), "t": D(b)}
        said = "a tube of outer radius %s and wall %s" % (fmt(a), fmt(b))
    text = head + "%s: %s, centred on each line, each corner mitred (cut by the plane bisecting it)." % (
        ", ".join("(%d, %d)" % p for p in pts), said)
    # a member under 20 wide is too thin for the sampled line integral; the bracket and chords still apply
    return Core("frame.members", SUB, dict(case=case), text, [_step(pts, sec, "mitre")], ref=_mitred_any(pts, local),
                volume=v, area_hi=q(area_hi), bodies=len(pts), numeric=2 * half >= 20)


@family("frame.members", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "Members along the sides of a 400 x 300 rectangle (a 40 x 30 bar mitred and butted, a "
        "tube of radii 20 and 16 mitred) and of a 300-400-500 triangle (the bar mitred): the "
        "volume, the section's area times the perimeter, and the butted members' cut lengths.",
        label=LABEL)
def frame_members(case):
    if case in ADDED:
        return _added(case)
    head = "A frame in the plane z = 0, one member along each side of the closed polygon "
    if case == "triangle_mitre":
        ref = _mitred(TRI, _rect)
        v, bodies, area_hi = q(W * H * 1200), 3, q(240000)
        text = head + ("(0, 0), (400, 0), (0, 300): a bar 40 wide in the plane and 30 high along Z, centred on each "
                       "line, each corner mitred (cut by the plane bisecting it).")
        build = [_step(TRI, RECT_SEC, "mitre")]
    elif case == "ring_mitre":
        ref = _mitred(RECT, _ring)
        v, bodies, area_hi = PI * (RO * RO - RI * RI) * 1400, 4, q(370000)
        text = head + ("(0, 0), (400, 0), (400, 300), (0, 300): a tube of outer radius 20 and wall 4 centred on each "
                       "line, each corner mitred.")
        build = [_step(RECT, RING_SEC, "mitre")]
    else:
        ref = S.diff(S.box((Q(-W, 2), Q(-W, 2), Q(-H, 2)), (400 + Q(W, 2), 300 + Q(W, 2), Q(H, 2))),
                     S.box((Q(W, 2), Q(W, 2), Q(-H, 2)), (400 - Q(W, 2), 300 - Q(W, 2), Q(H, 2))))
        v, bodies, area_hi = q(W * H * 1400), 4, q(240000)
        text = head + ("(0, 0), (400, 0), (400, 300), (0, 300): a bar 40 wide in the plane and 30 high along Z, "
                       "centred on each line, ")
        if case == "rect_mitre":
            text += "each corner mitred (cut by the plane bisecting it)."
            build = [_step(RECT, RECT_SEC, "mitre")]
        else:
            text += ("butted at each corner: the members along the first and third sides (y = 0 and y = 300) run "
                     "through to the outside of the others, which stop at their inside. Report each member's cut "
                     "length (its longest extent along its line), longest first (cut_length.0 to cut_length.3).")
            build = [_step(RECT, RECT_SEC, "butt", [0, 2]),
                     {"op": "measure", "what": ["cut_length"], "body": "F"}]
            meas = {"cut_length.%d" % k: (q(x), 2 * TAU + Q(x) / 10 ** 9) for k, x in enumerate((440, 440, 260, 260))}
            return Core("frame.members", SUB, dict(case=case), text, build, ref=ref, volume=v, area_hi=area_hi,
                        bodies=bodies, measures=meas)
    return Core("frame.members", SUB, dict(case=case), text, build, ref=ref, volume=v, area_hi=area_hi, bodies=bodies)
