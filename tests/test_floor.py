"""The designs added in 0.7.0 so that every family has at least twenty core items, each
measured again by a second method that does not use its closed form (tests/independent.py).

A design added in 0.7.0 is a case marked `_since="0.7.0"` in its family. For each one:
  - its volume lies inside the proven subdivision bracket of its reference solid, and the
    lengths of lines along Z inside that solid agree with it to 0.1% (and, where the solid is
    not all thin wall, cadexact.numeric's adaptive integral to 0.4%, as cadexact.verify);
  - its area agrees with the weighted count of boundary crossings to 0.2%;
  - each size it is built in is measured, not only size 1;
  - it is not a scaled copy of another design of its family.
And for every design, old or new: none is another of its family at another size, read from
the builds (prim.sphere excepted: a ball has one length).
Families whose items have no reference solid, or ask for other measures, have their own
checks below; so does many.features, whose thousands of small features are past what a grid
of lines resolves: its volumes and areas are summed again from the steps, exactly.
"""
import collections
import copy
import math
import unittest
from fractions import Fraction as Q
from multiprocessing import Pool

from cadexact import judge
from cadexact import solid as S
from cadexact.exact import parse
from cadexact.families import FAMILIES
from cadexact.item import item_id
from tests import independent as I

SINCE = "0.7.0"
ITEMS = judge.load_items()
DESIGNS = {}
for _it in ITEMS.values():
    DESIGNS.setdefault(_it.get("design") or _it["id"], []).append(_it)
VOLUME_TOL = 1e-3
AREA_TOL = 2e-3
NUMERIC_TOL = 4e-3          # cadexact.numeric's adaptive integral, held as cadexact.verify holds it


def _base(case):
    return {k: v for k, v in case.items() if not k.startswith("_")}


def new_designs():
    """(family, parameter set, design id) of every design added in 0.7.0."""
    out = []
    for fam in FAMILIES:
        for case in fam["cases"]:
            if case.get("_since") == SINCE:
                base = _base(case)
                out.append((fam, base, item_id(fam["name"], [base])))
    return out


NEW = new_designs()

# Grids for the area count where the default (200 lines a side) is too coarse for a small
# feature: (family, a parameter that singles the design out) -> (n, zoom boxes).
GRIDS = {
    ("prim.torus", "R=50"): (400, ()),
    ("pipe.route", "case=U_angles"): (600, ()),
    ("bool.blind", "r=0.25"): (200, [((48, 38, 0), (52, 42, 41), 120)]),
    ("bool.boss", "h=60"): (200, [((-1, -1, -1), (31, 21, "2.5"), 300),
                                  (("13.5", "8.5", "2.5"), ("16.5", "11.5", 63), 200)]),
}


# The same for the volume by chords along Z (default 300 lines a side).
VOLUME_GRIDS = {
    ("bool.steinmetz3", "L=40"): (600, ()),
    ("topo.torus", "R=100"): (1200, ()),
    ("query.edge_length", "case=thin_inner_rim"): (1200, ()),
    ("query.edge_length", "case=thin_outer_rim"): (1200, ()),
    ("query.analysis", "case=tube_thin"): (1500, ()),
    ("io.iges", "body=torus_thin"): (1200, ()),
}


def _grid(fam, params, grids=GRIDS, default=200):
    for (f, kv), g in grids.items():
        k, v = kv.split("=")
        if f == fam and str(params.get(k)) == v:
            return g
    return default, ()


def _turn(k, n):
    """cos and sin of 2 pi k / n as fractions within 1e-15 (the solid is a picture: the
    closed form is not taken from it)."""
    t = 2 * math.pi * k / n
    return Q(math.cos(t)).limit_denominator(10 ** 15), Q(math.sin(t)).limit_denominator(10 ** 15)


def _steps(it, op, **want):
    return [s for s in it["build"] if s["op"] == op and all(s.get(k) == v for k, v in want.items())]


def _pattern_circular(it):
    """The body of a circular pattern, built from the item's own steps: the disc less the
    hole turned about the pattern's axis (Z through the origin) k times by 2 pi / count."""
    disc, = _steps(it, "cylinder", mode="new")
    hole, = _steps(it, "cylinder", mode="cut")
    pat, = _steps(it, "pattern_circular")
    assert pat["axis"] == {"point": ["0", "0", "0"], "dir": ["0", "0", "1"]} and disc["axis"] == hole["axis"] == "+z"
    hx, hy, hz = (Q(v) for v in hole["base"])
    holes = []
    for k in range(pat["count"]):
        c, s = _turn(k, pat["count"])
        holes.append(S.cyl(Q(hole["r"]), Q(hole["h"]), base=(hx * c - hy * s, hx * s + hy * c, hz)))
    return S.diff(S.cyl(Q(disc["r"]), Q(disc["h"]), base=tuple(Q(v) for v in disc["base"])), S.union(*holes))


# the solid of an item that has no reference solid, built from its steps by the test
BUILDERS = {"pattern.circular": _pattern_circular}


def _solid(it):
    if it.get("reference") is not None:
        return I.unplaced(it["reference"])
    return BUILDERS[it["family"]](it)


# families measured again from their steps instead of by lines across the reference solid
BY_STEPS = {"many.features"}


def _measurable(it):
    return (it is not None and it.get("expected") and not it.get("overlap") and it["family"] not in BY_STEPS
            and (it.get("reference") is not None or it["family"] in BUILDERS))


def _scale1(design):
    xs = [i for i in DESIGNS.get(design, []) if i["axes"]["scale"] == "1"]
    xs.sort(key=lambda i: i["axes"]["pose"] != "origin")
    return xs[0] if xs else None


def _sizes(design):
    """One item of a design at each size it is built in (the origin one where there is one):
    its placements share the unplaced solid. A size is not always a scaled copy of the
    others (a family may keep a gap fixed while the part grows), so every size is measured."""
    out = {}
    for it in sorted(DESIGNS.get(design, []), key=lambda i: i["axes"]["pose"] != "origin"):
        out.setdefault(it["axes"]["scale"], it)
    return [out[k] for k in sorted(out)]


def _scaled(zoom, s):
    return [(tuple(Q(x) * s for x in lo), tuple(Q(x) * s for x in hi), m) for lo, hi, m in zoom]


def _volume_job(it):
    node = I.unplaced(it["reference"])
    root = it.get("root")
    if root is not None:
        root = (tuple(Q(x) for x in root[0]), tuple(Q(x) for x in root[1]))
    lo, hi = Q(it["expected"]["volume"]["lo"]), Q(it["expected"]["volume"]["hi"])
    blo, bhi, num = I.volume(node, root)
    problems = []
    if not (blo <= lo and hi <= bhi):
        problems.append("outside the proven bracket [%.9g, %.9g]" % (blo, bhi))
    want = float((lo + hi) / 2)
    if it.get("numeric", True) and abs(num - want) > NUMERIC_TOL * abs(want):
        problems.append("line integral %.9g vs closed form %.9g" % (num, want))
    return it["id"], problems


def _chord_job(args):
    it, n, zoom = args
    node = _solid(it)
    got = I.chord_volume(node, n, zoom=zoom)
    want = I.mid(it["expected"]["volume"])
    ok = abs(got - want) <= VOLUME_TOL * abs(want)
    return it["id"], [] if ok else ["chords %.9g vs closed form %.9g (%.2e)" % (got, want, got / want - 1)]


def _area_job(args):
    it, n, zoom = args
    node = _solid(it)
    got = I.area(node, n, zoom=zoom)
    want = I.mid(it["expected"]["area"])
    ok = abs(got - want) <= AREA_TOL * abs(want)
    return it["id"], [] if ok else ["crossing count %.9g vs closed form %.9g (%.2e)" % (got, want, got / want - 1)]


def _project_job(it):
    """The two pieces of a face split by a projected profile, measured on the face itself:
    points on a lattice over the face, each carried back along the projection to the sketch
    plane and tested against the profile. Every pick is checked to lie on its face, in its
    piece, and farther than its margin from every other face (lattice points on them)."""
    split = _steps(it, "split_face")[0]
    ask = _steps(it, "measure")[0]
    faces, inside_body = I.body_faces(it["reference"])
    f = lambda v: [float(Q(x)) for x in v]                                  # noqa: E731
    p0, xa, n, d = f(split["plane"]["point"]), f(split["plane"]["x"]), f(split["plane"]["normal"]), f(split["dir"])
    ya = [n[1] * xa[2] - n[2] * xa[1], n[2] * xa[0] - n[0] * xa[2], n[0] * xa[1] - n[1] * xa[0]]
    dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]             # noqa: E731
    bad = []
    nd = dot(n, d)
    if abs(abs(nd) - 1) > 1e-12:
        bad.append("the projection does not run along the plane's normal")

    def piece(q):
        t = dot(n, [p0[k] - q[k] for k in range(3)]) / nd
        m = [q[k] + t * d[k] for k in range(3)]
        r = [m[k] - p0[k] for k in range(3)]
        return t, I.in_profile(split["profile"], dot(r, xa), dot(r, ya))

    exact = lambda pk: [Q(x) for x in pk["point"]]                          # noqa: E731
    target = [g for g in faces if g[1](exact(split["face"]))]
    if len(target) != 1:
        return it["id"], ["the split pick is on %d faces" % len(target)]
    name, on, sample = target[0]
    picks = [(exact(split["face"]), Q(split["face"]["margin"]), None)] + \
        [(exact(pk), Q(pk["margin"]), k == 0) for k, pk in enumerate(ask["faces"])]
    near = [float("inf")] * len(picks)
    m = 1000
    got = [0.0, 0.0]
    for q, w in sample(m):
        t, inner = piece(q)
        if t >= 0:
            bad.append("the sketch plane is not behind the face at %s" % q)
            break
        got[0 if inner else 1] += w
        if inner and any(inside_body([q[k] + t * d[k] * s / 8 for k in range(3)]) for s in range(1, 8)):
            bad.append("a projecting line meets the body before the face at %s" % q)
            break
        for j, (pk, _, want) in enumerate(picks):
            if want is not None and inner != want:
                near[j] = min(near[j], math.dist(q, [float(x) for x in pk]))
    gap = 3 * math.sqrt(max(w for _, w in sample(4)) * 16 / (m * m))
    for g in faces:
        if g[0] == name:
            continue
        for q, w in g[2](500):
            for j, (pk, _, _) in enumerate(picks):
                near[j] = min(near[j], math.dist(q, [float(x) for x in pk]))
    for j, (pk, margin, want) in enumerate(picks):
        if not on(pk):
            bad.append("pick %d is not on the face" % j)
        if want is not None and piece([float(x) for x in pk])[1] != want:
            bad.append("pick %d is in the other piece" % j)
        if near[j] - gap <= margin:
            bad.append("pick %d: another face is %.3g away, the margin %s" % (j, near[j], margin))
    for k, key in enumerate(("face_area.0", "face_area.1")):
        want = I.mid(it["expected"]["measures"][key])
        if abs(got[k] - want) > AREA_TOL * want:
            bad.append("%s: lattice %.9g vs closed form %.9g (%.2e)" % (key, got[k], want, got[k] / want - 1))
    return it["id"], bad


def _shoelace(pts):
    return sum(pts[k - 1][0] * pts[k][1] - pts[k][0] * pts[k - 1][1] for k in range(len(pts))) / 2


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _simple(pts, tol=1e-9):
    """Whether a closed polygon is simple: no side of zero length, no side folding back on the
    one before it, and no two sides that are not neighbours meeting."""
    n = len(pts)
    size = max(max(abs(x), abs(y)) for x, y in pts) + 1
    sides = [(pts[k], pts[(k + 1) % n]) for k in range(n)]
    for (a, b) in sides:
        if math.dist(a, b) < tol * size:
            return False
    for k in range(n):
        (a, b), (c, d) = sides[k - 1], sides[k]
        u, v = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
        if abs(_cross(u, v)) < tol * size * size and u[0] * v[0] + u[1] * v[1] < 0:
            return False
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            (a, b), (c, d) = sides[i], sides[j]
            d1 = _cross((b[0] - a[0], b[1] - a[1]), (c[0] - a[0], c[1] - a[1]))
            d2 = _cross((b[0] - a[0], b[1] - a[1]), (d[0] - a[0], d[1] - a[1]))
            d3 = _cross((d[0] - c[0], d[1] - c[1]), (a[0] - c[0], a[1] - c[1]))
            d4 = _cross((d[0] - c[0], d[1] - c[1]), (b[0] - c[0], b[1] - c[1]))
            flat = tol * size * size
            if abs(d1) < flat and abs(d2) < flat:        # on one line: do the two overlap?
                u = (b[0] - a[0], b[1] - a[1])
                t = sorted(((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]) / (u[0] ** 2 + u[1] ** 2) for p in (c, d))
                if t[0] <= 1 and t[1] >= 0:
                    return False
            elif d1 * d2 <= 0 and d3 * d4 <= 0:
                return False
    return True


def _prism(it, area, perimeter):
    """Volume and area of a prism 10 high (the extrude's d1 + d2) on a profile, against the
    item's expected values."""
    st = it["build"][0]
    h = float(Q(st["d1"]) + Q(st["d2"]))
    bad = []
    for key, got in (("volume", area * h), ("area", 2 * area + perimeter * h)):
        want = I.mid(it["expected"][key])
        if abs(got - want) > 1e-9 * abs(want):
            bad.append("%s: %.12g from the build vs closed form %.12g" % (key, got, want))
    return bad


def _offset_job(it):
    """The offset built from the item's own polygon: each side's line moved d along its
    outward normal, the corners where neighbouring lines meet. It is the profile while every
    side keeps its direction and the polygon stays simple; otherwise nothing is left."""
    prof = it["build"][0]["profile"]
    pts = [(float(Q(x)), float(Q(y))) for x, y in prof["of"]["points"]]
    if _shoelace(pts) < 0:
        pts.reverse()
    d = float(Q(prof["d"]))
    n = len(pts)
    lines = []
    for k in range(n):
        (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = (y2 - y1) / L, (x1 - x2) / L
        lines.append((nx, ny, nx * x1 + ny * y1 + d))
    new = []
    for k in range(n):
        (a1, b1, c1), (a2, b2, c2) = lines[k - 1], lines[k]
        det = a1 * b2 - a2 * b1
        new.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    kept = all(((new[(k + 1) % n][0] - new[k][0]) * (pts[(k + 1) % n][0] - pts[k][0])
                + (new[(k + 1) % n][1] - new[k][1]) * (pts[(k + 1) % n][1] - pts[k][1])) > 1e-9
               for k in range(n)) and _simple(new)
    if it["class"] == "invalid":
        return it["id"], [] if not kept else ["the offset is a profile of area %.9g" % _shoelace(new)]
    if not kept:
        return it["id"], ["the offset loses a side"]
    per = sum(math.dist(new[k - 1], new[k]) for k in range(n))
    return it["id"], _prism(it, _shoelace(new), per)


def _residuals(cons, xs):
    pts = [(xs[2 * k], xs[2 * k + 1]) for k in range(len(xs) // 2)]
    n = len(pts)
    side = [(pts[(k + 1) % n][0] - pts[k][0], pts[(k + 1) % n][1] - pts[k][1]) for k in range(n)]
    size = [math.hypot(*e) + 1e-300 for e in side]
    out = []
    for c in cons:
        if c["type"] == "length":
            out.append(size[c["line"]] - float(Q(c["value"])))
        else:
            i, j = c["lines"]
            if c["type"] == "equal":
                out.append(size[i] - size[j])
            elif c["type"] == "perpendicular":
                out.append(100 * (side[i][0] * side[j][0] + side[i][1] * side[j][1]) / (size[i] * size[j]))
            else:
                out.append(100 * _cross(side[i], side[j]) / (size[i] * size[j]))
    return out


def _solve(cons, xs, steps=300):
    """Levenberg and Marquardt's damped least squares from a start; the end and its residual."""
    lam = 1e-3
    r = _residuals(cons, xs)
    f = sum(v * v for v in r)
    m = len(xs)
    for _ in range(steps):
        if f < 1e-26:
            break
        J = []
        for k in range(m):
            h = 1e-7 * (abs(xs[k]) + 1)
            up, dn = list(xs), list(xs)
            up[k] += h
            dn[k] -= h
            ru, rd = _residuals(cons, up), _residuals(cons, dn)
            J.append([(a - b) / (2 * h) for a, b in zip(ru, rd)])
        g = [sum(J[k][i] * r[i] for i in range(len(r))) for k in range(m)]
        A = [[sum(J[a][i] * J[b][i] for i in range(len(r))) for b in range(m)] for a in range(m)]
        while True:
            M = [row[:] + [-g[a]] for a, row in enumerate(A)]
            for a in range(m):
                M[a][a] += lam * (1 + A[a][a])
            for c in range(m):                       # Gauss-Jordan with partial pivoting
                p = max(range(c, m), key=lambda i: abs(M[i][c]))
                M[c], M[p] = M[p], M[c]
                for i in range(m):
                    if i != c and M[c][c] != 0:
                        t = M[i][c] / M[c][c]
                        M[i] = [x - t * y for x, y in zip(M[i], M[c])]
            step = [M[a][m] / M[a][a] if M[a][a] else 0.0 for a in range(m)]
            trial = [x + s for x, s in zip(xs, step)]
            rt = _residuals(cons, trial)
            ft = sum(v * v for v in rt)
            if ft < f:
                xs, r, f, lam = trial, rt, ft, max(lam / 10, 1e-12)
                break
            lam *= 10
            if lam > 1e12:
                return xs, f
    return xs, f


def _constrained_job(it):
    """The constraints solved again, from the item's rough start and from 60 random starts:
    every solution that is a simple polygon must have the area the closed form says (the
    set fixes the polygon up to a rigid motion and a mirror image), and an inconsistent set
    must leave no simple polygon with area."""
    import random
    prof = it["build"][0]["profile"]
    cons = prof["constraints"]
    start = [float(Q(c)) for p in prof["points"] for c in p]
    rng = random.Random(7)
    starts = [start] + [[rng.uniform(0, 100) for _ in start] for _ in range(60)]
    found = []
    for xs in starts:
        xs, f = _solve(cons, xs)
        pts = [(xs[2 * k], xs[2 * k + 1]) for k in range(len(xs) // 2)]
        if f < 1e-20 and _simple(pts, 1e-6) and abs(_shoelace(pts)) > 1e-6:
            n = len(pts)
            found.append((abs(_shoelace(pts)), sum(math.dist(pts[k - 1], pts[k]) for k in range(n))))
    if it["class"] == "invalid":
        return it["id"], [] if not found else ["a simple polygon of area %.9g has these constraints" % found[0][0]]
    if not found:
        return it["id"], ["no start reached a solution"]
    bad = []
    if len(cons) != 2 * len(prof["points"]) - 3:
        bad.append("%d constraints on %d points: not exactly constrained" % (len(cons), len(prof["points"])))
    for area, per in found:
        b = _prism(it, area, per)
        if b:
            bad.append("a solution of area %.9g: %s" % (area, b))
            break
    return it["id"], bad


def _fillet_variable_job(it):
    """A round whose radius runs linearly along a block's edge, taken as quarter-circle
    sections (the family's convention): the block's volume less, slice by slice along the
    edge, the corner square of the local radius outside the quarter disc, the share outside
    counted on a lattice."""
    box = _steps(it, "box")[0]
    st = _steps(it, "fillet_variable")[0]
    a, b, c = (float(Q(x)) for x in box["size"])
    r0, r1 = float(Q(st["r0"])), float(Q(st["r1"]))
    if [float(Q(x)) for x in st["start"]["point"]] != [0.0, 0.0, c] or \
            [float(Q(x)) for x in st["edge"]["point"]] != [a / 2, 0.0, c]:
        return it["id"], ["the round is not on the edge from (0, 0, c) to (a, 0, c)"]
    # in the section, with the corner at (y, z) = (0, c): the square [0, r] x [c - r, c], less
    # the quarter disc about (r, c - r); in the square's own unit coordinates (u, v), the disc
    # is about (1, 0)
    outside = sum(1 for u, v in I.lattice(1000) if (u - 1) ** 2 + v ** 2 > 1) / 10 ** 6
    n = 4000
    removed = 0.0
    for k in range(n):
        x = (k + 0.5) / n * a
        r = r0 + (r1 - r0) * x / a
        removed += outside * r * r * a / n
    want = a * b * c - I.mid(it["expected"]["volume"])
    ok = abs(removed - want) <= 1e-4 * want and max(r0, r1) < min(b, c)
    return it["id"], [] if ok else ["slices take %.12g, the closed form %.12g" % (removed, want)]


def _helix_job(it):
    """What the helical closed forms take for granted, read from the build: the profile clear
    of the axis; for a spring or a thread, turns that do not meet (the pitch more than the
    profile's height); for a thread, the swept profile inside the cylinder's height, a ridge
    outside its wall and a groove inside it. (tests/test_helix.py integrates the volumes.)"""
    st = _steps(it, "helix_sweep")[0]
    prof, p, n = st["profile"], Q(st["pitch"]), Q(st["turns"])
    if prof["kind"] == "circle":
        (cu, cv), r = [Q(x) for x in prof["center"]], Q(prof["r"])
        ulo, uhi, vlo, vhi = cu - r, cu + r, cv - r, cv + r
    else:
        us, vs = [Q(x[0]) for x in prof["points"]], [Q(x[1]) for x in prof["points"]]
        ulo, uhi, vlo, vhi = min(us), max(us), min(vs), max(vs)
    bad = [] if ulo > 0 else ["the profile reaches the axis"]
    if it["family"] != "helix.pitch" and p <= vhi - vlo:
        bad.append("the turns meet")
    cyl = _steps(it, "cylinder")
    if cyl:
        R, H = Q(cyl[0]["r"]), Q(cyl[0]["h"])
        if not (0 < vlo and vhi + p * n < H):
            bad.append("the thread leaves the cylinder's height")
        if (st["mode"] == "join" and ulo != R) or (st["mode"] == "cut" and uhi != R):
            bad.append("the profile is not on the wall")
    return it["id"], bad


def _topology_job(it):
    """Solids, sealed voids and genus counted on a picture of the reference solid's cells
    (tests/independent.py), each within the item's band of 1/2."""
    got = I.topology(I.unplaced(it["reference"]))
    bad = []
    for key, n in zip(("solids", "voids", "genus"), got):
        want = Q(it["expected"]["measures"][key]["exact"])
        if abs(n - want) > Q(1, 2):
            bad.append("%s: %d counted, %s expected" % (key, n, want))
    return it["id"], bad


def _query_job(it):
    """The answer to a question asked of the body, found again from its reference solid:
    a distance by the boundary points nearest the point, a section's area by a lattice on
    the plane, an edge's length by finding the edge, a wall's least thickness by lines
    square to its faces, a face's curvature by a surface fitted to its points."""
    node = I.unplaced(it["reference"])
    ask = _steps(it, "measure")[-1]
    what = ask["what"][0]
    f = lambda v: [float(Q(x)) for x in v]                                  # noqa: E731
    exp = it["expected"]["measures"]
    key = {"section": "section", "distance": "distance", "edge_length": "edge_length"}.get(what, what)
    want = I.mid(exp[key])
    if what == "distance":
        got = I.distance(node, f(ask["point"]))
        tol = 1e-7 * want
    elif what == "section":
        got = I.section(node, f(ask["plane"]["point"]), f(ask["plane"]["normal"]))
        tol = AREA_TOL * want
    elif what == "edge_length":
        kind, got = I.edge_length(node, f(ask["edge"]["point"]), float(Q(ask["edge"]["margin"])))
        if kind is None:
            return it["id"], ["no straight or round edge found at the pick"]
        tol = 1e-7 * want
    elif what == "min_thickness":
        got = I.min_thickness(node, round_=not _steps(it, "shell"))
        tol = 1e-7 * want
    elif what == "curvature":
        got = I.curvature(node, f(ask["face"]["point"]), float(Q(ask["face"]["margin"])))
        tol = 2e-3 * want
    else:
        return it["id"], ["no second method for %s" % what]
    return it["id"], [] if abs(got - want) <= tol else ["%s: %.10g found again, %.10g expected" % (what, got, want)]


def _winding(v, tris, p):
    """How many times a closed mesh winds about p: its triangles' solid angles over 4 pi
    (the formula of van Oosterom and Strackee)."""
    def dot(x, y):
        return x[0] * y[0] + x[1] * y[1] + x[2] * y[2]
    tot = 0.0
    for i, j, k in tris:
        a, b, c = ([v[n][t] - p[t] for t in range(3)] for n in (i, j, k))
        la, lb, lc = (math.sqrt(dot(x, x)) for x in (a, b, c))
        det = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
               + a[2] * (b[0] * c[1] - b[1] * c[0]))
        tot += 2 * math.atan2(det, la * lb * lc + dot(a, b) * lc + dot(a, c) * lb + dot(b, c) * la)
    return tot / (4 * math.pi)


def _in_step(st, p):
    """Whether p is inside the box or the cylinder (along +X, +Y or +Z) a step makes."""
    if st["op"] == "box":
        lo, size = [float(Q(x)) for x in st["min"]], [float(Q(x)) for x in st["size"]]
        return all(lo[t] < p[t] < lo[t] + size[t] for t in range(3))
    base, r, h = [float(Q(x)) for x in st["base"]], float(Q(st["r"])), float(Q(st["h"]))
    ax = {"+x": 0, "+y": 1, "+z": 2}[st["axis"]]
    u, w = [t for t in range(3) if t != ax]
    return 0 < p[ax] - base[ax] < h and (p[u] - base[u]) ** 2 + (p[w] - base[w]) ** 2 < r * r


def _mesh_job(it, n=12):
    """The mesh (or cage) in the recipe bounds the reference solid: its edges pair up, each
    run once each way, and at a lattice of points over both it winds once about those that
    the steps after it leave inside the reference solid and not at all about the rest."""
    first, later = it["build"][0], it["build"][1:]
    v = [tuple(float(Q(x)) for x in p) for p in first["vertices"]]
    faces = first["triangles"] if first["op"] == "mesh_solid" else first["faces"]
    tris = [(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)]
    bad = []
    runs = collections.Counter((t[a], t[(a + 1) % 3]) for t in tris for a in range(3))
    if any(m != 1 or runs[(b, a)] != 1 for (a, b), m in runs.items()):
        bad.append("the mesh's edges do not pair up")
    lines, lo, hi = I._lines(I.unplaced(it["reference"]))
    lo = [min(lo[t], min(p[t] for p in v)) for t in range(3)]
    hi = [max(hi[t], max(p[t] for p in v)) for t in range(3)]
    pad = [0.03 * (hi[t] - lo[t]) for t in range(3)]
    lo, hi = [lo[t] - pad[t] for t in range(3)], [hi[t] + pad[t] for t in range(3)]
    off = (0.3819660113, 0.2360679775, 0.4142135624)
    wrong = 0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                p = [lo[t] + (hi[t] - lo[t]) * ((i, j, k)[t] + off[t]) / n for t in range(3)]
                w = _winding(v, tris, p)
                m = round(w)
                if abs(w - m) > 1e-6 or m not in (0, 1):
                    bad.append("the mesh winds %.6f times about %s" % (w, p))
                    return it["id"], bad
                got = m == 1
                for st in later:
                    if st.get("mode") in ("cut", "join") and _in_step(st, p):
                        got = st["mode"] == "join"
                if got != I.inside(lines, p):
                    wrong += 1
    if wrong:
        bad.append("%d of %d points inside one of the mesh and the reference solid only" % (wrong, n ** 3))
    return it["id"], bad


def _band_job(it):
    """The premise of io.mesh's band (docs/DERIVATIONS.md, "File exchange"): the solid the
    mesh bounds differs from the body only within rho = c + delta of the body's boundary,
    delta the 32-bit rounding of a point at the body's largest coordinate; that shell holds
    at most 2 rho A, plus pi rho^2 per unit length of edge and 4/3 pi rho^3 per vertex, and
    it must lie within the band. Edges and vertices are over-counted from the steps: every
    box's twelve edges and eight vertices, and for every cylinder two rims and two curves
    of length 2 sqrt2 pi r where it may meet another wall, with four vertices."""
    c = float(Q(_steps(it, "measure")[-1]["chord"]))
    lo, hi = S.bbox(I.unplaced(it["reference"]))
    big = max(abs(float(x)) for x in list(lo) + list(hi))
    delta = math.sqrt(3) * 2.0 ** (math.frexp(big)[1] - 25)     # half a unit in the last place
    rho, edges, verts = c + delta, 0.0, 0
    for st in it["build"]:
        if st["op"] == "box":
            edges, verts = edges + 4 * sum(float(Q(x)) for x in st["size"]), verts + 8
        elif st["op"] == "cylinder":
            r = float(Q(st["r"]))
            edges, verts = edges + 4 * math.pi * r + 4 * math.sqrt(2) * math.pi * r, verts + 4
    area = float(Q(it["expected"]["area"]["hi"]))
    shell = 2 * rho * area + math.pi * rho ** 2 * edges + 4 / 3 * math.pi * rho ** 3 * verts
    band = float(Q(it["band"]["measures"]["mesh_volume"]))
    return it["id"], [] if shell <= band else ["the shell may hold %.6g, more than the band %.6g" % (shell, band)]


def _stages_job(it):
    """A refused edit (history.edit's class invalid): the block and the block shelled with
    its top open, measured by chords on solids built from the steps, are the first two
    stages, and the edit leaves a side shorter than the two walls."""
    if it.get("class") != "invalid":
        return it["id"], []
    a, b, c = (Q(x) for x in _steps(it, "box")[0]["size"])
    t = Q(_steps(it, "shell")[0]["t"])
    new = [Q(x) for x in _steps(it, "edit")[0]["set"]["size"]]
    block = S.box((0, 0, 0), (a, b, c))
    bad = [] if min(new[0], new[1]) < 2 * t else ["the edit leaves room for the walls"]
    for k, node in enumerate((block, S.diff(block, S.box((t, t, t), (a - t, b - t, c + 1))))):
        got, want = I.chord_volume(node, 200), float(Q(it["stages"][k]["exact"]))
        if abs(got - want) > VOLUME_TOL * want:
            bad.append("stage %d: chords %.9g vs %.9g" % (k, got, want))
    return it["id"], bad


def _deltas_job(it, n=300):
    """Each body the item names, measured by chords on its own reference solid, and each
    measure that asks for one of them (link.follow's volume_at.k, the k-th body) equal to it."""
    bad = []
    deltas = it.get("deltas") or []
    for d in deltas:
        got, want = I.chord_volume(I.unplaced(d["reference"]), n), I.mid(d["volume"])
        if abs(got - want) > VOLUME_TOL * abs(want):
            bad.append("%s: chords %.9g vs closed form %.9g" % (d["name"], got, want))
    for key, m in it["expected"].get("measures", {}).items():
        if key.startswith("volume_at.") and m["exact"] != deltas[int(key.split(".")[1])]["volume"]["exact"]:
            bad.append("%s is not the body it names" % key)
    return it["id"], bad


def _compare_job(it):
    """compare.feature: A less B and B less A as solids, measured by chords (a body named
    in deltas on its own reference, a side with nothing alone must have no delta)."""
    _, bad = _deltas_job(it, 600)
    names = {d["name"] for d in it.get("deltas") or []}
    for key, name in (("only_a", "only a"), ("only_b", "only b")):
        zero = it["expected"]["measures"][key]["exact"] == "0"
        if zero == (name in names):
            bad.append("%s: %s but %s" % (key, "zero" if zero else "not zero", "a delta" if zero else "no delta"))
        for d in it.get("deltas") or []:
            if d["name"] == name and d["volume"]["exact"] != it["expected"]["measures"][key]["exact"]:
                bad.append("%s is not the delta %s" % (key, name))
    # the area: A, and B rebuilt as A less what only A has with what only B has, by crossing counts
    box = _steps(it, "box")[0]
    lo = [Q(x) for x in box["min"]]
    a = S.box(lo, [x + Q(y) for x, y in zip(lo, box["size"])])
    parts = {d["name"]: I.unplaced(d["reference"]) for d in it.get("deltas") or []}
    b = S.diff(a, parts["only a"]) if "only a" in parts else a
    b = S.union(b, parts["only b"]) if "only b" in parts else b
    got, want = I.area(a, 300) + I.area(b, 300), I.mid(it["expected"]["area"])
    if abs(got - want) > AREA_TOL * abs(want):
        bad.append("crossing count %.9g vs closed form %.9g" % (got, want))
    return it["id"], bad


def _mold_job(it):
    """mold.split: the core, the cavity and the part by chords on their own solids (each
    volume_at the body it names); a draft angle from the reference solid itself, the side's
    place along X found by lines across the part at a quarter and three quarters of its
    height, and the pick on that side."""
    if it.get("deltas"):
        return _deltas_job(it)
    ask = _steps(it, "measure")[0]
    lines, lo, hi = I._lines(I.unplaced(it["reference"]))
    p = [float(Q(x)) for x in ask["face"]["point"]]
    x0 = lo[0] - 1.0

    def side(z):
        return x0 + min(t0 for t0, _, t1, _ in lines.chord((x0, p[1], z), (1.0, 0.0, 0.0)))
    z1, z2 = lo[2] + (hi[2] - lo[2]) / 4, lo[2] + 3 * (hi[2] - lo[2]) / 4
    got = math.atan2(side(z2) - side(z1), z2 - z1)
    want = float(I.mid(it["expected"]["measures"]["draft_angle"]))
    bad = [] if abs(got - want) <= 1e-9 else ["the side's slope gives %.12g, the closed form %.12g" % (got, want)]
    if abs(side(p[2]) - p[0]) > 1e-9:
        bad.append("the pick is not on the side")
    return it["id"], bad


def _frame_job(it):
    """frame.members butted: the cut lengths from the reference solid. A member that runs
    through is the piece of the frame on its line; one that stops at the others fills the gap
    between them, measured on the line through the frame's middle along it."""
    if "cut_length.0" not in it["expected"].get("measures", {}):
        return it["id"], []
    st = _steps(it, "frame")[0]
    pts = [[float(Q(x)) for x in p] for p in st["points"]]
    lines, _, _ = I._lines(I.unplaced(it["reference"]))
    mid = [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
    got = []
    for k, a in enumerate(pts):
        b = pts[(k + 1) % len(pts)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L, 0.0)
        through = k in st["through"]
        o = a if through else mid
        start = (o[0] - 2 * L * d[0], o[1] - 2 * L * d[1], 0.0)
        iv = sorted((t0, t1) for t0, _, t1, _ in lines.chord(start, d))
        got.append(iv[0][1] - iv[0][0] if through else iv[1][0] - iv[0][1])
    got.sort(reverse=True)
    bad = []
    for k, x in enumerate(got):
        want = float(I.mid(it["expected"]["measures"]["cut_length.%d" % k]))
        if abs(x - want) > 1e-6:
            bad.append("cut_length.%d: the reference gives %.9g, the closed form %.9g" % (k, x, want))
    return it["id"], bad


def _refuse_job(it):
    """refuse.input: the reason there is no solid, from the steps alone (a radius or a height
    below zero, a round wider than a face beside its edge, two walls wider than the block, a
    sphere no nearer the block than its radius), and the block before it by chords."""
    st = it["build"][-1]
    op, mode = st["op"], st.get("mode", "new")
    box = (_steps(it, "box") or [None])[0]
    if box is not None:
        lo = [Q(x) for x in box["min"]]
        hi = [x + Q(y) for x, y in zip(lo, box["size"])]
    if op == "fillet":
        ok = Q(st["r"]) > min(hi[0] - lo[0], hi[1] - lo[1])
    elif op == "shell":
        ok = 2 * Q(st["t"]) > min(hi[0] - lo[0], hi[1] - lo[1])
    elif op == "sphere" and mode == "intersect":
        c = [Q(x) for x in st["center"]]
        ok = sum(max(a - x, Q(0), x - b) ** 2 for a, x, b in zip(lo, c, hi)) >= Q(st["r"]) ** 2
    elif op == "sphere":
        ok = Q(st["r"]) < 0
    elif op == "cone":
        ok = Q(st["r0"]) < 0 or Q(st["r1"]) < 0
    elif op == "cylinder":
        ok = Q(st["h"]) < 0
    else:
        ok = False
    bad = [] if ok else ["the steps do not show why there is no solid"]
    if it["stages"][0] is not None:
        got, want = I.chord_volume(S.box(lo, hi), 100), float(Q(it["stages"][0]["exact"]))
        if abs(got - want) > VOLUME_TOL * want:
            bad.append("stage 0: chords %.9g vs %.9g" % (got, want))
    return it["id"], bad


def _sheet_job(it):
    """sheet.flange: every section across X is the same, so the volume is the width times the
    section's area, found by lines along Z at 60000 places across it. The section is the
    sheet's middle line thickened by t on straight parts and on ring sectors alike, so its
    area over t is the middle line's length; the flat pattern takes the line at K t instead
    of t / 2, which moves each bend's arc by (K - 1/2) t a, a = 2 atan(tan_half)."""
    if not it.get("expected"):
        return it["id"], []
    base = _steps(it, "sheet_base")[0]
    t, K = float(Q(base["t"])), float(Q(base["k"]))
    w = max(float(Q(p[0])) for p in base["profile"]["points"])
    lines, lo, hi = I._lines(I.unplaced(it["reference"]))
    m = 60000
    dy = (hi[1] - lo[1]) / m
    sec = dy * sum(t1 - t0 for k in range(m)
                   for t0, _, t1, _ in lines.chord((w / 2, lo[1] + (k + 0.5) * dy, lo[2] - 1.0), (0.0, 0.0, 1.0)))
    bad = []
    want = float(I.mid(it["expected"]["volume"]))
    if abs(w * sec - want) > VOLUME_TOL * want:
        bad.append("volume: lines %.9g vs closed form %.9g" % (w * sec, want))
    flat = w * sec / t + sum((K - 0.5) * t * w * 2 * math.atan(float(Q(f["tan_half"])))
                             for f in _steps(it, "sheet_flange"))
    want = float(I.mid(it["expected"]["measures"]["flat_area"]))
    if abs(flat - want) > VOLUME_TOL * want:
        bad.append("flat area: from the section %.9g vs closed form %.9g" % (flat, want))
    return it["id"], bad


def _prism_volume(node, m=40000):
    """The volume of a solid that is a prism along Z (its box's height times its section):
    the section's area by lines along X at m places across it, at mid-height."""
    lines, lo, hi = I._lines(node)
    zm, dy = (lo[2] + hi[2]) / 2, (hi[1] - lo[1]) / m
    area = dy * sum(t1 - t0 for k in range(m)
                    for t0, _, t1, _ in lines.chord((lo[0] - 1.0, lo[1] + (k + 0.5) * dy, zm), (1.0, 0.0, 0.0)))
    return area * (hi[2] - lo[2])


def _mate_job(it):
    """asm.mate, a pin or a cube mated to a block: the part they share, a solid of its own,
    by lines across it (it is a prism along Z) is the interference, and the picture of both
    parts is their union, so each part by chords and by crossing counts gives the sum of the
    volumes and of the areas. The clearance: for a pin, the gap on the line along X through
    the hole's axis halfway up the pin's part of the hole; for a cube, the distance between
    the two boxes."""
    ms = it["expected"]["measures"]
    bad = []
    deltas = {d["name"]: d for d in it.get("deltas") or []}
    shared = 0.0
    if "interference" in deltas:
        d = deltas["interference"]
        shared = _prism_volume(I.unplaced(d["reference"]))
        if d["volume"]["exact"] != ms["interference"]["exact"]:
            bad.append("the interference is not the shared part")
    want = float(I.mid(ms["interference"]))
    if abs(shared - want) > VOLUME_TOL * abs(want) + 1e-12:
        bad.append("interference: lines %.9g vs closed form %.9g" % (shared, want))
    ref = I.unplaced(it["reference"])
    parts = ref[1]
    got, want = sum(I.chord_volume(n, 300) for n in parts), float(I.mid(it["expected"]["volume"]))
    if abs(got - want) > VOLUME_TOL * want:
        bad.append("volume: chords %.9g vs closed form %.9g" % (got, want))
    got, want = sum(I.area(n, 300) for n in parts), float(I.mid(it["expected"]["area"]))
    if abs(got - want) > AREA_TOL * want:
        bad.append("area: crossing count %.9g vs closed form %.9g" % (got, want))
    if ref[0] == "union" and all(c[0] == "box" for c in ref[1]):
        (l0, h0), (l1, h1) = [([float(x) for x in c[1]], [float(x) for x in c[2]]) for c in ref[1]]
        gap = math.sqrt(sum(max(0.0, l1[k] - h0[k], l0[k] - h1[k]) ** 2 for k in range(3)))
    else:
        hole = [st for st in _steps(it, "cylinder") if st.get("mode") == "cut"][0]
        x, y = float(Q(hole["base"][0])), float(Q(hole["base"][1]))
        pin = [st for st in _steps(it, "cylinder") if st.get("mode") == "new"][0]
        rh, zm = float(Q(hole["r"])), min(float(Q(hole["h"])), float(Q(pin["h"]))) / 2
        lines, lo, _ = I._lines(ref)
        iv = sorted((t0, t1) for t0, _, t1, _ in lines.chord((lo[0] - 1.0, y, zm), (1.0, 0.0, 0.0)))
        x0 = lo[0] - 1.0
        gaps = [iv[k + 1][0] - iv[k][1] for k in range(len(iv) - 1)
                if x - rh - 1e-9 <= x0 + iv[k][1] and x0 + iv[k + 1][0] <= x + rh + 1e-9]
        gap = min(gaps) if gaps else 0.0
    want = float(I.mid(ms["clearance"]))
    if abs(gap - want) > 1e-6:
        bad.append("clearance: the reference gives %.9g, the closed form %.9g" % (gap, want))
    return it["id"], bad


QUERY = {k: _query_job for k in ("query.distance", "query.section", "query.edge_length", "query.analysis")}
TOPOLOGY = {"topo." + k: _topology_job for k in ("holes", "void", "torus", "cross_holes", "membrane")}
MEASURE_JOBS = {**TOPOLOGY, **QUERY, "sketch.project": _project_job, "sketch.offset": _offset_job, "sketch.constrained": _constrained_job,
                "blend.fillet_variable": _fillet_variable_job, "helix.spring": _helix_job, "helix.pitch": _helix_job,
                "helix.thread": _helix_job, "mesh.solid": _mesh_job, "subdiv.creased": _mesh_job, "io.mesh": _band_job,
                "history.edit": _stages_job, "link.follow": _deltas_job, "compare.feature": _compare_job,
                "mold.split": _mold_job, "frame.members": _frame_job,
                "refuse.input": _refuse_job, "sheet.flange": _sheet_job,
                "asm.mate": _mate_job}


def _call(job):
    fn, it = job
    return fn(it)


def _many_job(it):
    """many.features: the volume and area summed from the steps (tests/independent.py,
    many_sums), every premise of the sums proven, compared with the closed form."""
    try:
        V, A, bad = I.many_sums(it)
    except (ValueError, KeyError) as e:
        return it["id"], [str(e)]
    for key, got in (("volume", V), ("area", A)):
        want = it["expected"][key].get("qpi")
        if want is None or set(want) - {"0", "1"}:
            bad.append("%s: no closed form in pi to compare" % key)
            continue
        if [Q(want.get("0", "0")), Q(want.get("1", "0"))] != got:
            bad.append("%s: the steps give %s + %s pi, the closed form %s"
                       % (key, got[0], got[1], it["expected"][key]["exact"]))
    return it["id"], bad


# Fields of a build step whose numbers are not lengths (directions, turns, counts, ratios,
# angles, indices), and fields that only name a body or say how far a pick may stray.
NOT_LENGTH = {"axis", "dir", "dir2", "normal", "x", "rotation", "pull", "count", "count2", "turns", "tan",
              "tan_half", "slope", "cos", "sin", "k", "taper", "angle", "crease", "factors", "tip", "line",
              "lines", "triangles", "faces", "through"}
NOT_SHAPE = {"margin", "name", "target", "body", "feature", "step", "tool", "source"}
# A ball has one length, so every ball is every other at another size: the one family let off
# (docs/DERIVATIONS.md, Building blocks).
SAME_SOLID = {"prim.sphere"}


def _unmoved(it):
    """An item's build as it stands at the origin, unturned: a far item's points less the
    offset, a turned one without its last move."""
    from cadexact.gen import FAR
    pose = it["axes"]["pose"]

    def back(obj):
        if isinstance(obj, list):
            return [back(x) for x in obj]
        if isinstance(obj, dict):
            return {k: ([str(parse(v[i]) - FAR[i]) for i in range(3)]
                        if k in ("min", "base", "center", "point") and isinstance(v, list) and len(v) == 3
                        else back(v)) for k, v in obj.items()}
        return obj
    if pose == "origin":
        return it["build"]
    if pose == "far":
        return back(it["build"])
    last = max(k for k, s in enumerate(it["build"]) if s["op"] == "move")       # the placement
    return it["build"][:last] + it["build"][last + 1:]


def _shape(obj, key=None, out=None):
    """(everything in a build but its lengths, its lengths in order)."""
    if out is None:
        out = ([], [])
    if isinstance(obj, dict):
        for k in sorted(obj):
            if k not in NOT_SHAPE:
                out[0].append("{" + k)
                _shape(obj[k], k, out)
        out[0].append("}")
    elif isinstance(obj, list):
        out[0].append("[%d" % len(obj))
        for x in obj:
            _shape(x, key, out)
        out[0].append("]")
    elif isinstance(obj, str) and key not in NOT_LENGTH:
        try:
            out[1].append(Q(obj))
            out[0].append("#")
        except (ValueError, ZeroDivisionError):
            out[0].append(obj)
    else:
        out[0].append(repr(obj))
    return out


def scaled_copies(items):
    """Pairs of designs of one family whose builds at size 1 are the same but for one
    positive factor on every length: one part at two sizes (or the same part twice). Size 1
    is the design as drawn: at another size a gap or rung that is not scaled with the part
    changes its shape."""
    first = {}
    order = ["origin", "far", "turned", "turned+far", "skew", "skew+far"]
    for it in items:
        key = (it["family"], it.get("design") or it["id"])
        if it["axes"]["scale"] != "1":
            first.setdefault(key, None)
        elif first.get(key) is None or order.index(it["axes"]["pose"]) < order.index(first[key]["axes"]["pose"]):
            first[key] = it
    unseen = sorted(k for k, it in first.items() if it is None)
    assert not unseen, "designs with no item at size 1: %s" % unseen[:5]
    by = collections.defaultdict(list)
    for (fam, design), it in first.items():
        s, lengths = _shape(_unmoved(it))
        by[fam].append((design, (tuple(s), lengths)))
    found = []
    for fam, ds in by.items():
        if fam in SAME_SOLID:
            continue
        for i, (d1, (s1, l1)) in enumerate(ds):
            for d2, (s2, l2) in ds[i + 1:]:
                if s1 != s2:
                    continue
                ratio = None
                for a, b in zip(l1, l2):
                    if a == 0 or b == 0:
                        if a != b:
                            break
                    elif ratio is None:
                        ratio = b / a
                    elif b / a != ratio:
                        break
                else:
                    if ratio is None or ratio > 0:
                        found.append((fam, d1, d2, ratio))
    return found


def _scaled_copy(fam, p1, p2):
    """Whether two parameter sets of a family are one part at two sizes."""
    lengths = fam["lengths"]
    if set(p1) != set(p2):
        return False
    ratio = None
    for k in p1:
        a, b = p1[k], p2[k]
        if k in lengths:
            try:
                a, b = parse(a), parse(b)
            except (TypeError, ValueError):
                if a != b:
                    return False
                continue
            if (a == 0) != (b == 0):
                return False
            if a == 0:
                continue
            r = a / b
            if ratio is None:
                ratio = r
            elif r != ratio:
                return False
        elif a != b:
            return False
    return True


class Floor(unittest.TestCase):
    def test_every_new_design_is_built(self):
        self.assertTrue(NEW)
        for fam, params, design in NEW:
            self.assertTrue(DESIGNS.get(design), "%s %s has no items" % (fam["name"], params))

    def test_no_design_is_another_at_another_size(self):
        """Every family, read from the builds: no two designs are one part at two sizes."""
        self.assertEqual(scaled_copies(ITEMS.values()), [])

    def test_no_two_items_of_a_family_have_one_build(self):
        seen = {}
        for it in ITEMS.values():
            s, lengths = _shape(it["build"])
            key = (it["family"], tuple(s), tuple(lengths))
            self.assertNotIn(key, seen, "%s and %s" % (seen.get(key), it["id"]))
            seen[key] = it["id"]

    def test_the_size_check_sees_a_scaled_copy(self):
        it = next(i for i in ITEMS.values() if i["family"] == "bool.hole" and i["axes"]["pose"] == "far")
        twice = dict(it, design="twice", axes=dict(it["axes"], pose="origin"), build=copy.deepcopy(_unmoved(it)))
        for s in twice["build"]:
            for k in ("min", "base", "size"):
                if k in s:
                    s[k] = [str(2 * Q(v)) for v in s[k]]
            for k in ("r", "h"):
                if k in s:
                    s[k] = str(2 * Q(s[k]))
        found = scaled_copies([it, twice])
        self.assertEqual([(f, r) for f, _, _, r in found], [("bool.hole", 2)])

    def test_a_new_circle_is_picked_clear_of_the_seams(self):
        """A program may start a closed edge where its surface's seam crosses it, 0 degrees
        round from +X or (SolidCraft 0.64.0) 35: every circle a 0.7.0 design picks is picked
        further from both than the pick's margin, so the pick names one edge whatever the
        seam. (The old item `rim` picks 2.5 from the 35-degree seam with a margin of 5.)"""
        seen = 0
        for fam, params, design in NEW:
            if fam["name"] != "query.edge_length":
                continue
            it = _scale1(design)
            pick = it["build"][-1]["edge"]
            px, py, pz = (Q(x) for x in pick["point"])
            for st in _steps(it, "cylinder"):
                (bx, by, bz), r, h = (Q(x) for x in st["base"]), Q(st["r"]), Q(st["h"])
                if st["axis"] == "+z" and (px - bx) ** 2 + (py - by) ** 2 == r * r and bz <= pz <= bz + h:
                    seen += 1
                    for deg in (0, 35):
                        t = math.radians(deg)
                        gap = math.dist((float(px), float(py)), (float(bx) + float(r) * math.cos(t),
                                                                 float(by) + float(r) * math.sin(t)))
                        self.assertGreater(gap, float(Q(pick["margin"])), (it["id"], deg))
        self.assertEqual(seen, 10)

    def test_every_short_edge_count_from_the_edges_themselves(self):
        """check.short_edges, every design old and new: the edges of the reference solid found
        exactly (tests/independent.py), counted below the length asked; and none of them
        within a tenth of that length of it, so no program's rounding can move one across."""
        seen = 0
        for it in ITEMS.values():
            if it["family"] != "check.short_edges":
                continue
            seen += 1
            L = Q(it["build"][-1]["length"])
            lens2 = I.edge_lengths2(I.unplaced(it["reference"]))
            got = sum(1 for x in lens2 if x < L * L)
            self.assertEqual(got, int(it["expected"]["measures"]["short_edges"]["exact"]), it["id"])
            near = [x for x in lens2 if (L * 9 / 10) ** 2 <= x <= (L * 11 / 10) ** 2]
            self.assertEqual(near, [], it["id"])
        self.assertGreaterEqual(seen, 20)

    def test_the_edge_finder_on_parts_counted_by_hand(self):
        cube = S.box((0, 0, 0), (60, 40, 25))
        self.assertEqual(len(I.poly_edges(cube)), 12)
        # a cube's corner cut off by a plane through three points on its edges: a triangle
        corner = S.inter(cube, S.half((1, 1, 1), 124))
        self.assertEqual(sorted(I.edge_lengths2(corner))[:3], [2, 2, 2])
        self.assertEqual(len(I.poly_edges(corner)), 15)
        # two blocks touching along a whole face are one block; along part of one, an L
        self.assertEqual(len(I.poly_edges(S.union(cube, S.box((60, 0, 0), (70, 40, 25))))), 12)
        self.assertEqual(len(I.poly_edges(S.union(cube, S.box((60, 0, 0), (70, 20, 25))))), 18)

    def test_many_features_summed_from_the_steps(self):
        """many.features, every design old and new: the volume and area again from the steps."""
        jobs = [(_many_job, it) for it in ITEMS.values() if it["family"] == "many.features"]
        self.assertGreaterEqual(len(jobs), 20)
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_call, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_the_sums_see_features_that_meet(self):
        it = next(i for i in ITEMS.values() if i["family"] == "many.features" and i["params"]["case"] == "holes_1000")
        moved = copy.deepcopy(it)
        moved["build"][2]["base"][0] = "8"            # the second hole 3 from the first, both radius 2
        self.assertTrue(any("meet" in p for p in _many_job(moved)[1]))
        moved = copy.deepcopy(it)
        moved["build"][1]["base"][0] = "1"            # the first hole 1 from the plate's side
        self.assertTrue(any("edge" in p for p in _many_job(moved)[1]))
        rounds = next(i for i in ITEMS.values() if i["family"] == "many.features" and i["params"]["case"] == "fillets_200")
        moved = copy.deepcopy(rounds)
        moved["build"][-1]["r"] = "5"                 # a round as wide as half the block
        self.assertTrue(any("narrower" in p for p in _many_job(moved)[1]))
        moved = copy.deepcopy(rounds)                 # the first block's picks are sqrt 50 from the plate's top edges
        moved["build"][-1]["edges"] = [dict(e, margin="7.1") for e in moved["build"][-1]["edges"]]
        self.assertTrue(any("base's edge" in p for p in _many_job(moved)[1]))
        fours = next(i for i in ITEMS.values() if i["family"] == "many.features" and i["params"]["case"] == "fillets_400")
        moved = copy.deepcopy(fours)                  # a block 4 from the next, nearer than the picks' margin 5
        next(st for st in moved["build"] if st.get("name") == "B1")["min"][0] = "22"
        self.assertTrue(any("meet" in p for p in _many_job(moved)[1]))

    def test_every_constrained_sketch_fixes_its_shape(self):
        """The designs before 0.7.0 too: solved from many starts, one area or none."""
        jobs = [(_constrained_job, it) for it in ITEMS.values() if it["family"] == "sketch.constrained"]
        self.assertGreaterEqual(len(jobs), 20)
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_call, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_no_scaled_copies(self):
        for fam, params, design in NEW:
            if fam["name"] in SAME_SOLID:
                continue
            for case in fam["cases"]:
                other = _base(case)
                if other is params or other == params:
                    continue
                self.assertFalse(_scaled_copy(fam, params, other),
                                 "%s: %s is %s at another size" % (fam["name"], params, other))

    def test_measures_by_second_methods(self):
        jobs = [(MEASURE_JOBS[fam["name"]], it) for fam, params, design in NEW if fam["name"] in MEASURE_JOBS
                for it in _sizes(design)]
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_call, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_volumes_against_the_reference_solids(self):
        jobs = [it for fam, params, design in NEW for it in _sizes(design)
                if it.get("reference") is not None and it.get("expected") and not it.get("overlap")
                and fam["name"] not in BY_STEPS]
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_volume_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_volumes_by_chords(self):
        jobs = []
        for fam, params, design in NEW:
            for it in _sizes(design):
                if _measurable(it):
                    n, zoom = _grid(fam["name"], params, VOLUME_GRIDS, 300)
                    jobs.append((it, n, _scaled(zoom, Q(it["axes"]["scale"]))))
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_chord_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_areas_by_crossings(self):
        jobs = []
        for fam, params, design in NEW:
            for it in _sizes(design):
                if _measurable(it) and "area" in it["expected"]:
                    n, zoom = _grid(fam["name"], params)
                    jobs.append((it, n, _scaled(zoom, Q(it["axes"]["scale"]))))
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_area_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
