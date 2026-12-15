"""Second methods for the expected values of the designs added in 0.7.0.

Nothing here reads a closed form. Every check starts from the item as the corpus file
holds it (its reference solid, or its build recipe) and measures the body again another
way; the closed form is then compared with that measurement.

Volume: the proven subdivision bracket of cadexact.solid and the line integration of
cadexact.numeric, as `python -m cadexact.verify` runs them, but held here to 0.1%.

Area: lines along X, along Y and along Z through the middles of a fine grid over the body's
bounding box. A line along the unit vector e_i crosses the boundary where it enters or
leaves the body; give each crossing the weight w = 1 / (|n_x| + |n_y| + |n_z|), n the
unit normal there. Over all lines along e_i the weights add up to the integral of
w |n_i| over the surface (Cauchy and Crofton: a surface element dS is crossed by lines
along e_i of total cross-section |n_i| dS), so over the three directions they add up to
the integral of w (|n_x| + |n_y| + |n_z|) = 1: the area. The weight is never more than 1,
so no face, however it is turned, is counted by a few lines with a large weight. The
crossings and their normals are found with their own line-primitive formulas here, not
cadexact.numeric's.
"""
import bisect
import collections
import math
from fractions import Fraction as Q

from cadexact import numeric
from cadexact import solid as S

INF = float("inf")
GOLD = 0.6180339887498949      # the lattice's step: it puts no line on a rational coordinate


def lattice(m):
    """m^2 points (s, t) in the unit square, s evenly spaced and t = the fractional part of
    k times the golden ratio: a straight or curved edge in the square falls in a different
    place in every row, so the error a grid makes along an edge does not add up row by row."""
    N = m * m
    return [((k + 0.5) / N, (k * GOLD + 0.5) % 1.0) for k in range(N)]


# --- lines against primitives, with the normal at each end ------------------------------

def _roots2(a, b, c):
    """Real roots of a t^2 + b t + c = 0, sorted (none for a double root)."""
    if abs(a) < 1e-300:
        if abs(b) < 1e-300:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc <= 0:
        return []
    s = math.sqrt(disc)
    q = -(b + s) / 2 if b >= 0 else -(b - s) / 2
    r = sorted((q / a, c / q if q != 0 else -b / a))
    return r


def _inside_quad(a, b, c):
    """[(t0, t1)] where a t^2 + b t + c <= 0 and a > 0; ([] or the whole line otherwise)."""
    if abs(a) < 1e-300:
        if abs(b) < 1e-300:
            return [(-INF, INF)] if c <= 0 else []
        t = -c / b
        return [(-INF, t)] if b > 0 else [(t, INF)]
    r = _roots2(a, b, c)
    if len(r) < 2:
        return [] if a > 0 else [(-INF, INF)]
    if a > 0:
        return [(r[0], r[1])]
    return [(-INF, r[0]), (r[1], INF)]


def _box(n, o, d):
    lo, hi = n[1], n[2]
    t0, t1, n0, n1 = -INF, INF, None, None
    for i in range(3):
        if abs(d[i]) < 1e-300:
            if not lo[i] <= o[i] <= hi[i]:
                return []
            continue
        a, b = (lo[i] - o[i]) / d[i], (hi[i] - o[i]) / d[i]
        if a > b:
            a, b = b, a
        e = [0.0, 0.0, 0.0]
        e[i] = 1.0
        if a > t0:
            t0, n0 = a, tuple(e)
        if b < t1:
            t1, n1 = b, tuple(e)
    return [(t0, n0, t1, n1)] if t0 < t1 else []


def _sphere(n, o, d):
    r = n[1]
    iv = _inside_quad(d[0] * d[0] + d[1] * d[1] + d[2] * d[2],
                      2 * (o[0] * d[0] + o[1] * d[1] + o[2] * d[2]),
                      o[0] * o[0] + o[1] * o[1] + o[2] * o[2] - r * r)
    out = []
    for a, b in iv:
        pa = tuple(o[k] + a * d[k] for k in range(3))
        pb = tuple(o[k] + b * d[k] for k in range(3))
        out.append((a, pa, b, pb))
    return out


def _clip_slab(iv, o, d, h):
    """Clip (t0, n0, t1, n1) intervals to 0 <= z <= h; the slab's faces have normal Z."""
    if abs(d[2]) < 1e-300:
        if not 0 <= o[2] <= h:
            return []
        return iv
    a, b = (0 - o[2]) / d[2], (h - o[2]) / d[2]
    if a > b:
        a, b = b, a
    z = (0.0, 0.0, 1.0)
    out = []
    for t0, n0, t1, n1 in iv:
        if a > t0:
            t0, n0 = a, z
        if b < t1:
            t1, n1 = b, z
        if t0 < t1:
            out.append((t0, n0, t1, n1))
    return out


def _cone(n, o, d):
    if n[0] == "cyl":
        r0, k, h = n[1], 0.0, n[2]
    else:
        r0, h = n[1], n[3]
        k = (n[2] - n[1]) / h
    rz, dz = r0 + k * o[2], k * d[2]
    iv = _inside_quad(d[0] * d[0] + d[1] * d[1] - dz * dz,
                      2 * (o[0] * d[0] + o[1] * d[1] - rz * dz),
                      o[0] * o[0] + o[1] * o[1] - rz * rz)

    def side(t):
        if t in (-INF, INF):
            return None
        x, y, z = (o[i] + t * d[i] for i in range(3))
        return (x, y, -(r0 + k * z) * k)
    return _clip_slab([(a, side(a), b, side(b)) for a, b in iv], o, d, h)


def _torus(n, o, d):
    R, r = n[1], n[2]

    def normal(t):
        x, y, z = (o[i] + t * d[i] for i in range(3))
        rho = math.hypot(x, y)
        if rho == 0:
            return (0.0, 0.0, 1.0)
        return ((rho - R) * x / rho, (rho - R) * y / rho, z)

    def g(t):
        x, y, z = (o[i] + t * d[i] for i in range(3))
        return (math.hypot(x, y) - R) ** 2 + z * z - r * r

    if abs(d[0]) < 1e-12 and abs(d[1]) < 1e-12:
        # along the axis: one interval, from the tube's section at this distance from it
        rho = math.hypot(o[0], o[1])
        s = r * r - (rho - R) ** 2
        if s <= 0:
            return []
        w = math.sqrt(s)
        a, b = (-w - o[2]) / d[2], (w - o[2]) / d[2]
        if a > b:
            a, b = b, a
        return [(a, normal(a), b, normal(b))]
    if abs(d[2]) < 1e-12:
        # across the axis, at height z: rho between R - w and R + w
        s = r * r - o[2] * o[2]
        if s <= 0:
            return []
        w = math.sqrt(s)
        A = d[0] * d[0] + d[1] * d[1]
        B = 2 * (o[0] * d[0] + o[1] * d[1])
        C = o[0] * o[0] + o[1] * o[1]
        outer = _inside_quad(A, B, C - (R + w) ** 2)
        if not outer:
            return []
        if R - w <= 0:
            iv = outer
        else:
            inner = _inside_quad(A, B, C - (R - w) ** 2)
            iv = [(p, q) for p, q in _plain_diff(outer, inner)]
        return [(a, normal(a), b, normal(b)) for a, b in iv]
    # any other direction: the roots of the quartic, isolated between the roots of its
    # derivatives, and each stretch between two roots kept when its middle is inside
    A = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
    B = 2 * (o[0] * d[0] + o[1] * d[1] + o[2] * d[2])
    C = o[0] * o[0] + o[1] * o[1] + o[2] * o[2] + R * R - r * r
    Ax = d[0] * d[0] + d[1] * d[1]
    Bx = 2 * (o[0] * d[0] + o[1] * d[1])
    Cx = o[0] * o[0] + o[1] * o[1]
    c = [C * C - 4 * R * R * Cx, 2 * B * C - 4 * R * R * Bx, B * B + 2 * A * C - 4 * R * R * Ax,
         2 * A * B, A * A]
    roots = _poly_roots(c)
    out = []
    for a, b in zip(roots, roots[1:]):
        if b > a and g((a + b) / 2) < 0:
            out.append((a, normal(a), b, normal(b)))
    return out


def _poly_eval(c, t):
    v = 0.0
    for x in reversed(c):
        v = v * t + x
    return v


def _poly_roots(c):
    """Real roots of the polynomial sum c[k] t^k (degree <= 4, leading coefficient > 0)."""
    while len(c) > 1 and c[-1] == 0:
        c = c[:-1]
    if len(c) <= 1:
        return []
    if len(c) == 2:
        return [-c[0] / c[1]]
    if len(c) == 3:
        return _roots2(c[2], c[1], c[0])
    dc = [k * c[k] for k in range(1, len(c))]
    crit = _poly_roots(dc)
    # a bound on the roots (Cauchy)
    lead = abs(c[-1])
    bound = 1 + max(abs(x) / lead for x in c[:-1])
    pts = [-bound] + [x for x in crit if -bound < x < bound] + [bound]
    out = []
    for a, b in zip(pts, pts[1:]):
        fa, fb = _poly_eval(c, a), _poly_eval(c, b)
        if fa == 0:
            out.append(a)
            continue
        if fa * fb > 0:
            continue
        for _ in range(200):
            m = (a + b) / 2
            if m in (a, b):
                break
            fm = _poly_eval(c, m)
            if (fm < 0) == (fa < 0):
                a, fa = m, fm
            else:
                b = m
        out.append((a + b) / 2)
    return sorted(out)


def _plain_diff(a, b):
    out = list(a)
    for y in b:
        nxt = []
        for x in out:
            if y[1] <= x[0] or y[0] >= x[1]:
                nxt.append(x)
                continue
            if x[0] < y[0]:
                nxt.append((x[0], y[0]))
            if y[1] < x[1]:
                nxt.append((y[1], x[1]))
        out = nxt
    return out


def _half(n, o, d):
    nv, dd = n[1], n[2]
    nd = nv[0] * d[0] + nv[1] * d[1] + nv[2] * d[2]
    no = nv[0] * o[0] + nv[1] * o[1] + nv[2] * o[2]
    if abs(nd) < 1e-300:
        return [(-INF, None, INF, None)] if no <= dd else []
    t = (dd - no) / nd
    return [(-INF, None, t, nv)] if nd > 0 else [(t, nv, INF, None)]


class Lines:
    """A reference solid compiled for lines, with an absolute tolerance for coincident ends."""

    def __init__(self, node, eps):
        self.c = numeric.compile_node(node)
        self.eps = eps

    def chord(self, o, d):
        return self._chord(self.c, o, d)

    def _chord(self, n, o, d):
        k = n[0]
        if k == "box":
            return _box(n, o, d)
        if k == "sphere":
            return _sphere(n, o, d)
        if k in ("cyl", "cone"):
            return _cone(n, o, d)
        if k == "torus":
            return _torus(n, o, d)
        if k == "half":
            return _half(n, o, d)
        if k == "union":
            out = []
            for ch in n[1]:
                out = self._union(out, self._chord(ch, o, d))
            return out
        if k == "inter":
            out = [(-INF, None, INF, None)]
            for ch in n[1]:
                out = self._inter(out, self._chord(ch, o, d))
                if not out:
                    return []
            return out
        if k == "diff":
            a = self._chord(n[1], o, d)
            return self._diff(a, self._chord(n[2], o, d)) if a else []
        if k == "scale":
            s = n[1]
            iv = self._chord(n[2], (o[0] / s[0], o[1] / s[1], o[2] / s[2]),
                             (d[0] / s[0], d[1] / s[1], d[2] / s[2]))
            f = lambda v: None if v is None else (v[0] / s[0], v[1] / s[1], v[2] / s[2])
            return [(a, f(na), b, f(nb)) for a, na, b, nb in iv]
        if k == "pose":
            Mt, t = n[1], n[2]
            p = (o[0] - t[0], o[1] - t[1], o[2] - t[2])
            o2 = tuple(Mt[i][0] * p[0] + Mt[i][1] * p[1] + Mt[i][2] * p[2] for i in range(3))
            d2 = tuple(Mt[i][0] * d[0] + Mt[i][1] * d[1] + Mt[i][2] * d[2] for i in range(3))
            iv = self._chord(n[3], o2, d2)

            def back(v):            # M v, with M the transpose of the stored Mt
                if v is None:
                    return None
                return tuple(Mt[0][i] * v[0] + Mt[1][i] * v[1] + Mt[2][i] * v[2] for i in range(3))
            return [(a, back(na), b, back(nb)) for a, na, b, nb in iv]
        raise ValueError(k)

    def _union(self, a, b):
        out = []
        for x in sorted(a + b, key=lambda v: v[0]):
            if out and x[0] <= out[-1][2] + self.eps:
                if x[2] > out[-1][2]:
                    out[-1] = (out[-1][0], out[-1][1], x[2], x[3])
            else:
                out.append(x)
        return out

    def _inter(self, a, b):
        out = []
        for x in a:
            for y in b:
                lo = (x[0], x[1]) if x[0] >= y[0] else (y[0], y[1])
                hi = (x[2], x[3]) if x[2] <= y[2] else (y[2], y[3])
                if hi[0] - lo[0] > self.eps:
                    out.append((lo[0], lo[1], hi[0], hi[1]))
        return sorted(out, key=lambda v: v[0])

    def _diff(self, a, b):
        out = a
        e = self.eps
        for y in b:
            nxt = []
            for x in out:
                if y[2] <= x[0] + e or y[0] >= x[2] - e:
                    nxt.append(x)
                    continue
                if y[0] - x[0] > e:
                    nxt.append((x[0], x[1], y[0], y[1]))
                if x[2] - y[2] > e:
                    nxt.append((y[2], y[3], x[2], x[3]))
            out = nxt
        return out


def _weight(n):
    if n is None:
        raise ValueError("a crossing with no surface: the body is not bounded")
    s = abs(n[0]) + abs(n[1]) + abs(n[2])
    return math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) / s


def _in(p, box):
    return all(box[0][i] <= p[i] < box[1][i] for i in range(3))


def area(node, n=240, root=None, zoom=()):
    """The surface area of a reference solid (a float): crossings of lines along X, Y and Z
    through the middles of an n x n grid on each face of its bounding box, weighted as in
    the module's docstring. The lines go through the points of `lattice(n)`, not a square
    grid.

    `zoom` is a list of disjoint boxes (lo, hi, m) around features too small for that grid:
    the part of the surface inside a box is measured by its own m x m grid of lines over
    the box, and the coarse lines count only crossings outside every box."""
    b = root or S.bbox(node)
    lo = [float(x) for x in b[0]]
    hi = [float(x) for x in b[1]]
    span = max(h - l for l, h in zip(lo, hi))
    lines = Lines(node, 1e-9 * span)
    boxes = [([float(x) for x in z[0]], [float(x) for x in z[1]]) for z in zoom]
    regions = [(lo, hi, n, None)] + [(bx[0], bx[1], z[2], bx) for bx, z in zip(boxes, zoom)]
    total = 0.0
    for rlo, rhi, m, own in regions:
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            du, dv = (rhi[u] - rlo[u]) / m, (rhi[v] - rlo[v]) / m
            d = [0.0, 0.0, 0.0]
            d[ax] = 1.0
            d = tuple(d)
            o = [0.0, 0.0, 0.0]
            o[ax] = lo[ax] - span
            part = 0.0
            for a, c in lattice(m):
                o[u] = rlo[u] + a * m * du
                o[v] = rlo[v] + c * m * dv
                for t0, n0, t1, n1 in lines.chord(tuple(o), d):
                    for t, nv in ((t0, n0), (t1, n1)):
                        if boxes:
                            p = list(o)
                            p[ax] += t
                            if own is None and any(_in(p, bx) for bx in boxes):
                                continue
                            if own is not None and not _in(p, own):
                                continue
                        part += _weight(nv)
            total += part * du * dv
    return total


def chord_volume(node, n=300, root=None, zoom=()):
    """The volume of a reference solid (a float): the length of each line along Z inside it,
    through the middles of an n x n grid over its bounding box, times the cell. A zoom box
    (lo, hi, m) is measured by its own m x m grid, its part of every other line left out."""
    b = root or S.bbox(node)
    lo = [float(x) for x in b[0]]
    hi = [float(x) for x in b[1]]
    span = max(h - l for l, h in zip(lo, hi))
    lines = Lines(node, 1e-9 * span)
    boxes = [([float(x) for x in z[0]], [float(x) for x in z[1]]) for z in zoom]
    regions = [(lo, hi, n, None)] + [(bx[0], bx[1], z[2], bx) for bx, z in zip(boxes, zoom)]
    total = 0.0
    z0 = lo[2] - span
    for rlo, rhi, m, own in regions:
        dx, dy = (rhi[0] - rlo[0]) / m, (rhi[1] - rlo[1]) / m
        part = 0.0
        for s, t in lattice(m):
            x = rlo[0] + s * m * dx
            y = rlo[1] + t * m * dy
            ivs = [(t0 + z0, t1 + z0) for t0, _, t1, _ in lines.chord((x, y, z0), (0.0, 0.0, 1.0))]
            if own is not None:
                part += sum(max(0.0, min(b2, own[1][2]) - max(a, own[0][2])) for a, b2 in ivs)
                continue
            length = sum(b2 - a for a, b2 in ivs)
            for bx in boxes:
                if bx[0][0] <= x < bx[1][0] and bx[0][1] <= y < bx[1][1]:
                    length -= sum(max(0.0, min(b2, bx[1][2]) - max(a, bx[0][2])) for a, b2 in ivs)
            part += length
        total += part * dx * dy
    return total


def volume(node, root=None):
    """(proven lower bound, proven upper bound, line integral) of a reference solid's volume."""
    lo, hi = S.volume_bounds(node, 6000, root)
    return lo, hi, numeric.volume(node, root=root)


def unplaced(ref_json):
    node = S.from_json(ref_json)
    while node[0] == "pose":
        node = node[3]
    return node


def mid(m):
    """The middle of a measure's certified bounds, as a float."""
    return (float(Q(m["lo"])) + float(Q(m["hi"]))) / 2


# --- the faces of a block or of half a cylinder, sampled ----------------------------------
# A face is (name, on, sample): on(p) says whether an exact point lies on it, sample(m)
# gives about m^2 points on it with the area each stands for.

def _box_faces(lo, hi):
    out = []
    for k in range(3):
        i, j = [a for a in range(3) if a != k]
        for side, c in (("-", lo[k]), ("+", hi[k])):
            def on(p, k=k, i=i, j=j, c=c):
                return p[k] == c and lo[i] <= p[i] <= hi[i] and lo[j] <= p[j] <= hi[j]

            def sample(m, k=k, i=i, j=j, c=c):
                a, b = float(hi[i] - lo[i]), float(hi[j] - lo[j])
                w = a * b / (m * m)
                for s, t in lattice(m):
                    p = [0.0, 0.0, 0.0]
                    p[k], p[i], p[j] = float(c), float(lo[i]) + a * s, float(lo[j]) + b * t
                    yield p, w
            out.append(("xyz"[k] + side, on, sample))
    return out


def _half_faces(R, h):
    """Half a cylinder: radius R, height h along Z on the origin, the half with y >= 0."""
    def on_round(p):
        return p[0] ** 2 + p[1] ** 2 == R * R and p[1] >= 0 and 0 <= p[2] <= h

    def round_(m):
        w = math.pi * float(R) * float(h) / (m * m)
        for s, t in lattice(m):
            a = math.pi * (s - 0.5)
            yield [float(R) * math.sin(a), float(R) * math.cos(a), float(h) * t], w

    def on_flat(p):
        return p[1] == 0 and -R <= p[0] <= R and 0 <= p[2] <= h

    def flat(m):
        w = 2 * float(R) * float(h) / (m * m)
        for s, t in lattice(m):
            yield [float(R) * (2 * s - 1), 0.0, float(h) * t], w

    def caps(c):
        def on(p):
            return p[2] == c and p[1] >= 0 and p[0] ** 2 + p[1] ** 2 <= R * R

        def sample(m):
            w = 2 * float(R) ** 2 / (m * m)
            for s, t in lattice(m):
                x, y = float(R) * (2 * s - 1), float(R) * t
                if x * x + y * y < float(R) ** 2:
                    yield [x, y, float(c)], w
        return on, sample
    return [("round", on_round, round_), ("flat", on_flat, flat), ("bottom",) + caps(0), ("top",) + caps(h)]


def body_faces(ref_json):
    """The faces of a reference solid that is a box, or a cylinder along Z on the origin cut
    to its half y >= 0 by a box; and a test for points strictly inside it."""
    node = unplaced(ref_json)
    if node[0] == "box":
        lo, hi = node[1], node[2]
        return _box_faces(lo, hi), lambda p: all(float(lo[k]) < p[k] < float(hi[k]) for k in range(3))
    assert node[0] == "inter" and node[1][0][0] == "cyl", node
    R, h = node[1][0][1], node[1][0][2]
    lo, hi = node[1][1][1], node[1][1][2]
    assert (lo, hi) == ((-R, 0, 0), (R, R, h)), (lo, hi)
    r, z = float(R), float(h)
    return _half_faces(R, h), lambda p: p[0] ** 2 + p[1] ** 2 < r * r and p[1] > 0 and 0 < p[2] < z


def in_profile(prof, u, v):
    """Whether (u, v) is inside a sketch profile: a circle, or a polygon (even-odd rule)."""
    if prof["kind"] == "circle":
        cu, cv = (float(Q(x)) for x in prof["center"])
        return (u - cu) ** 2 + (v - cv) ** 2 < float(Q(prof["r"])) ** 2
    pts = [(float(Q(a)), float(Q(b))) for a, b in prof["points"]]
    inside = False
    for k in range(len(pts)):
        (x1, y1), (x2, y2) = pts[k - 1], pts[k]
        if (y1 > v) != (y2 > v) and u < x1 + (v - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


# --- solids, sealed voids and genus, counted on a picture of cells ------------------------
# The body is drawn on a grid of cells: a cell is in the body when its middle is, which a
# line along X through the middles of a row of cells says for the whole row at once. The
# cells taken as closed cubes make a cell complex whose Euler characteristic V - E + F - C
# equals b0 - b1 + b2 of the body when the grid is fine enough for every wall and gap: b0
# the solids (pieces of the complex, cells meeting at a corner joined), b2 the sealed voids
# (pieces of the space outside, cells joined through faces only, less the one outside
# everything). For a body, b0 - b1 + b2 = (boundary surfaces) - (their total genus) and the
# boundary surfaces are b0 + b2, so the genus is b0 + b2 - (V - E + F - C). Every plane of
# a box and every extent of a round primitive is a wall of the grid, so a wall or a gap of
# the body that runs along a grid plane, however thin, is a layer of cells of its own.

def _leaves(node, out):
    k = node[0]
    if k in ("union", "inter"):
        for ch in node[1]:
            _leaves(ch, out)
    elif k == "diff":
        _leaves(node[1], out)
        _leaves(node[2], out)
    else:
        out.append(node)
    return out


def _grid_planes(node):
    """The planes no cell may straddle, per axis, and the smallest round size."""
    planes, small = [set(), set(), set()], INF
    for leaf in _leaves(node, []):
        lo, hi = S.bbox(leaf)
        for a in range(3):
            planes[a].update((float(lo[a]), float(hi[a])))
        prim, t = (leaf[3], leaf[2]) if leaf[0] == "pose" else (leaf, (0, 0, 0))
        if prim[0] in ("cyl", "sphere"):
            small = min(small, float(prim[1]))
        elif prim[0] == "torus":
            R, r = float(prim[1]), float(prim[2])
            small = min(small, r, R - r)
            for a in range(2):
                planes[a].update((float(t[a]) - (R - r), float(t[a]) + (R - r)))
    return planes, small


def _walls(lo, hi, step, planes):
    n = int(math.ceil((hi - lo) / step)) + 2
    ws = sorted({lo - step + k * step for k in range(n + 1)} | {p for p in planes if lo - step < p < lo - step + n * step})
    out = [ws[0]]
    for w in ws[1:]:
        if w - out[-1] > 1e-12 * max(1.0, abs(w)):
            out.append(w)
    return out


def _runs(mask, n, ch):
    bits = format(mask, "b")[::-1].ljust(n, "0")
    out, i = [], 0
    while True:
        i = bits.find(ch, i)
        if i < 0:
            return out
        j = i
        while j + 1 < n and bits[j + 1] == ch:
            j += 1
        out.append((i, j))
        i = j + 1


def _pieces(rows, ny, nz, steps, grow):
    """The number of pieces of a set of runs (rows[j][k] = [(first, last)]): runs in the rows
    `steps` apart are joined when they overlap after each is grown by `grow` cells."""
    parent = []
    ids = [[[] for _ in range(nz)] for _ in range(ny)]
    for j in range(ny):
        for k in range(nz):
            for run in rows[j][k]:
                ids[j][k].append(len(parent))
                parent.append(len(parent))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for j in range(ny):
        for k in range(nz):
            a = rows[j][k]
            for dj, dk in steps:
                jj, kk = j + dj, k + dk
                if not (0 <= jj < ny and 0 <= kk < nz):
                    continue
                b = rows[jj][kk]
                p = r = 0
                while p < len(a) and r < len(b):
                    if a[p][0] <= b[r][1] + grow and b[r][0] <= a[p][1] + grow:
                        x, y = find(ids[j][k][p]), find(ids[jj][kk][r])
                        if x != y:
                            parent[x] = y
                    if a[p][1] < b[r][1]:
                        p += 1
                    else:
                        r += 1
    return len({find(x) for x in range(len(parent))})


def topology(node, step=None):
    """(solids, sealed voids, genus) of a reference solid (as unplaced gives it), counted on
    a grid of cells; the step defaults to a quarter of the smallest round size, at most 1."""
    planes, small = _grid_planes(node)
    step = step or min(1.0, small / 4)
    lo, hi = S.bbox(node)
    lo, hi = [float(x) for x in lo], [float(x) for x in hi]
    xw, yw, zw = (_walls(lo[a], hi[a], step, planes[a]) for a in range(3))
    mid_ = lambda ws: [(ws[i] + ws[i + 1]) / 2 for i in range(len(ws) - 1)]      # noqa: E731
    xc, yc, zc = mid_(xw), mid_(yw), mid_(zw)
    nx, ny, nz = len(xc), len(yc), len(zc)
    span = max(h - l for l, h in zip(lo, hi))
    lines = Lines(node, 1e-9 * span)
    x0 = lo[0] - span
    M = [[0] * nz for _ in range(ny)]
    for j, y in enumerate(yc):
        for k, z in enumerate(zc):
            m = 0
            for t0, _, t1, _ in lines.chord((x0, y, z), (1.0, 0.0, 0.0)):
                i0, i1 = bisect.bisect_right(xc, x0 + t0), bisect.bisect_left(xc, x0 + t1)
                if i1 > i0:
                    m |= ((1 << (i1 - i0)) - 1) << i0
            M[j][k] = m

    def g(j, k):
        return M[j][k] if 0 <= j < ny and 0 <= k < nz else 0
    pc = int.bit_count
    V = E = F = C = 0
    for j in range(ny + 1):
        for k in range(nz + 1):
            u = g(j - 1, k - 1) | g(j, k - 1) | g(j - 1, k) | g(j, k)
            V += pc(u | (u << 1))
            E += pc(u)                                              # edges along X
            if j < ny:
                w = g(j, k - 1) | g(j, k)
                E += pc(w | (w << 1))                               # edges along Y
                F += pc(w)                                          # faces across Z
            if k < nz:
                w = g(j - 1, k) | g(j, k)
                E += pc(w | (w << 1))                               # edges along Z
                F += pc(w)                                          # faces across Y
            if j < ny and k < nz:
                F += pc(g(j, k) | (g(j, k) << 1))                   # faces across X
                C += pc(g(j, k))
    chi = V - E + F - C
    body = [[_runs(M[j][k], nx, "1") for k in range(nz)] for j in range(ny)]
    space = [[_runs(M[j][k], nx, "0") for k in range(nz)] for j in range(ny)]
    solids = _pieces(body, ny, nz, [(0, 1), (1, -1), (1, 0), (1, 1)], 1)
    voids = _pieces(space, ny, nz, [(0, 1), (1, 0)], 0) - 1
    return solids, voids, solids + voids - chi


# --- questions asked of a finished body, answered again from its reference solid ---------

def _lines(node):
    lo, hi = S.bbox(node)
    lo, hi = [float(x) for x in lo], [float(x) for x in hi]
    return Lines(node, 1e-12 * max(h - l for l, h in zip(lo, hi))), lo, hi


def inside(lines, p):
    """Whether a point is inside: the line along X through it is inside the body there."""
    return any(t0 < 0 < t1 for t0, _, t1, _ in lines.chord(tuple(p), (1.0, 0.0, 0.0)))


def distance(node, p, k=24, rounds=14):
    """The distance from a point outside a reference solid to it: the nearest of the points
    where lines along X, Y and Z through a k x k grid cross its boundary, over a box that
    shrinks about the nearest point found so far (to 4 / k of its size each round)."""
    lines, lo, hi = _lines(node)
    best, at = INF, None
    for _ in range(rounds):
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            d = [0.0, 0.0, 0.0]
            d[ax] = 1.0
            for i in range(k + 1):
                for j in range(k + 1):
                    o = [0.0, 0.0, 0.0]
                    o[u] = lo[u] + (hi[u] - lo[u]) * i / k
                    o[v] = lo[v] + (hi[v] - lo[v]) * j / k
                    for t0, _, t1, _ in lines.chord(tuple(o), tuple(d)):
                        for t in (t0, t1):
                            if lo[ax] <= t <= hi[ax]:
                                q = list(o)
                                q[ax] = t
                                dq = math.dist(q, p)
                                if dq < best:
                                    best, at = dq, q
        h = max(hi[a] - lo[a] for a in range(3)) / k
        lo, hi = [at[a] - 2 * h for a in range(3)], [at[a] + 2 * h for a in range(3)]
    return best


def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def _cross3(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def section(node, p0, normal, m=1000):
    """The area of a plane section of a reference solid: points of a lattice over the
    plane's square that covers the body, each inside when the line along the normal through
    it is inside the body there."""
    lines, lo, hi = _lines(node)
    n = _unit(normal)
    e1 = _unit(_cross3(n, [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0]))
    e2 = _cross3(n, e1)
    corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    us = [sum((c[k] - p0[k]) * e1[k] for k in range(3)) for c in corners]
    vs = [sum((c[k] - p0[k]) * e2[k] for k in range(3)) for c in corners]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    hits = 0
    for s, t in lattice(m):
        u, v = u0 + s * (u1 - u0), v0 + t * (v1 - v0)
        q = tuple(p0[k] + u * e1[k] + v * e2[k] for k in range(3))
        if any(t0 < 0 < t1 for t0, _, t1, _ in lines.chord(q, tuple(n))):
            hits += 1
    return hits / (m * m) * (u1 - u0) * (v1 - v0)


def edge_length(node, p, margin):
    """The length of the edge through a point, found from the reference solid alone:
    ("line", length) for a straight edge along an axis, where the four points just off the
    line around it split 1 : 3 or 3 : 1 between inside and outside for at least half the
    margin each way, measured to where that split ends; ("circle", length) for a circle in
    a plane z = const, fitted to where lines in a plane just beside it cross the wall near
    the point and checked to be the wall all the way round; (None, 0) otherwise."""
    lines, lo, hi = _lines(node)
    P = [float(x) for x in p]
    eps = min(margin / 50, 1e-3)

    def pattern(ax, t):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        out = []
        for su, sv in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            r = list(P)
            r[ax] += t
            r[u] += su * eps
            r[v] += sv * eps
            out.append(inside(lines, r))
        return tuple(out)
    for ax in range(3):
        pat = pattern(ax, 0.0)
        if sum(pat) not in (1, 3) or any(pattern(ax, margin * s / 40) != pat for s in range(-20, 21)):
            continue
        ends = []
        for sgn in (1, -1):
            good, step = margin / 2, margin / 20
            while pattern(ax, sgn * (good + step)) == pat:
                good += step
            bad = good + step
            for _ in range(60):
                mid_ = (good + bad) / 2
                if pattern(ax, sgn * mid_) == pat:
                    good = mid_
                else:
                    bad = mid_
            ends.append(good)
        return "line", ends[0] + ends[1]
    rho = margin / 2
    for side in (1, -1):
        z = P[2] + side * eps
        pts = []
        for j in range(-10, 11):
            for ax, off in ((0, 1), (1, 0)):
                o = [P[0], P[1], z]
                o[off] += j * rho / 10
                d = [0.0, 0.0, 0.0]
                d[ax] = 1.0
                for t0, _, t1, _ in lines.chord(tuple(o), tuple(d)):
                    for t in (t0, t1):
                        q = list(o)
                        q[ax] += t
                        if math.dist(q[:2], P[:2]) < rho:
                            pts.append(q[:2])
        if len(pts) < 6:
            continue
        # x^2 + y^2 + D x + E y + F = 0 by least squares
        A = [[x, y, 1.0] for x, y in pts]
        b = [-(x * x + y * y) for x, y in pts]
        D, E, F = _least_squares(A, b)
        c = (-D / 2, -E / 2)
        r = math.sqrt(c[0] ** 2 + c[1] ** 2 - F)
        if max(abs(math.dist(q, c) - r) for q in pts) > 1e-7 * r or abs(math.dist(P[:2], c) - r) > 1e-7 * r:
            continue
        # the wall all the way round: on 72 lines out from the centre, the crossing nearest
        # the circle, which must be on it; the circle fitted again to those points
        ring = []
        for k in range(72):
            a = 2 * math.pi * (k + 0.5) / 72
            w = (math.cos(a), math.sin(a), 0.0)
            ts = [t for t0, _, t1, _ in lines.chord((c[0], c[1], z), w) for t in (t0, t1)]
            t = min(ts, key=lambda t: abs(t - r), default=None)
            if t is None or abs(t - r) > 1e-6 * r:
                return None, 0.0
            ring.append((c[0] + t * w[0], c[1] + t * w[1]))
        D, E, F = _least_squares([[x, y, 1.0] for x, y in ring], [-(x * x + y * y) for x, y in ring])
        c = (-D / 2, -E / 2)
        return "circle", 2 * math.pi * math.sqrt(c[0] ** 2 + c[1] ** 2 - F)
    return None, 0.0


def gauss_legendre(n):
    """Nodes and weights of Gauss and Legendre's n-point rule on [0, 1], the nodes found by
    Newton's method on the Legendre polynomial."""
    xs, ws = [], []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1)
            step = p1 / dp
            x -= step
            if abs(step) < 1e-16:
                break
        xs.append((1 - x) / 2)
        ws.append(1 / ((1 - x * x) * dp * dp))
    return xs, ws


def round_removed(a, r, rolling, nx=8, nphi=96):
    """The volume a round takes from a straight edge a long between two faces at a right
    angle, its radius r(s) at the distance s along the edge from its start.

    In the plane square to the edge at x, with u and v the distances from the two faces,
    a ball of radius r(s) touching both faces at s leaves a disc of radius
    sqrt(r(s)^2 - (x - s)^2) about (r(s), r(s)). The material taken is the part of the
    corner no disc reaches: with circular sections only the disc of s = x counts; with a
    rolling ball, every s at which r is positive (the law carried on past the ends, as the
    end faces trim it). A ray from the corner at the angle phi enters a disc where
    rho^2 - 2 rho r (cos phi + sin phi) + r^2 + (x - s)^2 = 0; the corner piece reaches the
    nearest entry over the discs, found by golden-section search over s (the balls the ray
    can meet are an interval about x, its ends found by bisection). Its area is the
    integral of rho^2 / 2 over phi, with phi = pi/4 (1 - cos pi t) so the integrand has no
    square-root end; Gauss and Legendre's rule in t, then in x."""
    X, WX = gauss_legendre(nx)
    T, WT = gauss_legendre(nphi)
    g = (math.sqrt(5) - 1) / 2
    total = 0.0
    for x0, wx in zip(X, WX):
        x = x0 * a
        area = 0.0
        for t, wt in zip(T, WT):
            phi = math.pi / 4 * (1 - math.cos(math.pi * t))
            dphi = math.pi ** 2 / 4 * math.sin(math.pi * t)
            cs, w2 = math.cos(phi) + math.sin(phi), math.sin(2 * phi)

            def entry(s):
                rs = r(s)
                d = rs * rs * w2 - (x - s) ** 2
                return INF if rs <= 0 or d < 0 else rs * cs - math.sqrt(d)
            if not rolling:
                rho = entry(x)
            else:
                def meets(s):
                    rs = r(s)
                    return rs > 0 and rs * rs * w2 >= (x - s) ** 2
                ends = []
                for sign in (-1, 1):
                    step = max(r(x), 1e-12) * 1e-3
                    good, bad = x, x + sign * step
                    while meets(bad):
                        good, step = bad, step * 2
                        bad = x + sign * step
                    for _ in range(200):
                        mid_ = (good + bad) / 2
                        if mid_ in (good, bad):
                            break
                        if meets(mid_):
                            good = mid_
                        else:
                            bad = mid_
                    ends.append(good)
                p, q = min(ends), max(ends)
                c1, c2 = q - g * (q - p), p + g * (q - p)
                f1, f2 = entry(c1), entry(c2)
                for _ in range(200):
                    if f1 < f2:
                        q, c2, f2 = c2, c1, f1
                        c1 = q - g * (q - p)
                        f1 = entry(c1)
                    else:
                        p, c1, f1 = c1, c2, f2
                        c2 = p + g * (q - p)
                        f2 = entry(c2)
                    if q - p < 1e-15 * (abs(p) + abs(q) + 1):
                        break
                rho = min(f1, f2, entry(p), entry(q))
            area += wt * dphi * rho * rho / 2
        total += wx * a * area
    return total


def _least_squares(A, b):
    """The least-squares solution of A x = b by the normal equations (Gauss and Jordan)."""
    m = len(A[0])
    M = [[sum(A[i][r] * A[i][c] for i in range(len(A))) for c in range(m)] + [sum(A[i][r] * b[i] for i in range(len(A)))]
         for r in range(m)]
    for c in range(m):
        piv = max(range(c, m), key=lambda i: abs(M[i][c]))
        M[c], M[piv] = M[piv], M[c]
        for i in range(m):
            if i != c:
                f = M[i][c] / M[c][c]
                M[i] = [x - f * y for x, y in zip(M[i], M[c])]
    return [M[i][m] / M[i][i] for i in range(m)]


def min_thickness(node, round_=False, n=80):
    """The least length of the body along a line entering it square to a face: for a body of
    planes square to the axes, the shortest piece of any line along X, Y or Z inside it; for
    a body round the Z axis (a tube), of any line through the axis square to it or along Z."""
    lines, lo, hi = _lines(node)
    best = INF
    if not round_:
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            d = [0.0, 0.0, 0.0]
            d[ax] = 1.0
            for s, t in lattice(n):
                o = [0.0, 0.0, 0.0]
                o[u] = lo[u] + s * (hi[u] - lo[u])
                o[v] = lo[v] + t * (hi[v] - lo[v])
                for t0, _, t1, _ in lines.chord(tuple(o), tuple(d)):
                    best = min(best, t1 - t0)
        return best
    for s, t in lattice(n):
        a = 2 * math.pi * s
        z = lo[2] + t * (hi[2] - lo[2])
        for t0, _, t1, _ in lines.chord((0.0, 0.0, z), (math.cos(a), math.sin(a), 0.0)):
            best = min(best, t1 - t0)
        rr = t * hi[0]
        for t0, _, t1, _ in lines.chord((rr * math.cos(a), rr * math.sin(a), lo[2] - 1), (0.0, 0.0, 1.0)):
            best = min(best, t1 - t0)
    return best


def _jacobi3(C):
    """Eigenvalues and eigenvectors (columns) of a symmetric 3 x 3 matrix, by Jacobi's rotations."""
    A = [row[:] for row in C]
    V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(100):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda ij: abs(A[ij[0]][ij[1]]))
        if abs(A[p][q]) < 1e-30:
            break
        th = (A[q][q] - A[p][p]) / (2 * A[p][q])
        t = (1 if th >= 0 else -1) / (abs(th) + math.sqrt(th * th + 1))
        c = 1 / math.sqrt(t * t + 1)
        s = t * c
        for k in range(3):
            akp, akq = A[k][p], A[k][q]
            A[k][p], A[k][q] = c * akp - s * akq, s * akp + c * akq
        for k in range(3):
            apk, aqk = A[p][k], A[q][k]
            A[p][k], A[q][k] = c * apk - s * aqk, s * apk + c * aqk
        for k in range(3):
            vkp, vkq = V[k][p], V[k][q]
            V[k][p], V[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    return [A[i][i] for i in range(3)], V


def curvature(node, p, margin):
    """The larger principal curvature (its size) of the boundary at a point on a smooth face:
    the points near it where lines along X, Y and Z cross the boundary, in a frame whose third
    axis is the normal of the plane through them, fitted with w = A u^2 + B u v + C v^2 + D u +
    E v + F; the shape operator of that graph at the point gives the curvatures. The patch
    is shrunk to 1/32 of the radius of curvature found, twice."""
    lines, lo, hi = _lines(node)
    P = [float(x) for x in p]
    rho = margin / 16
    kappa = 0.0
    for _ in range(3):
        pts = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            d = [0.0, 0.0, 0.0]
            d[ax] = 1.0
            for i in range(-12, 13):
                for j in range(-12, 13):
                    o = list(P)
                    o[u] += i * rho / 12
                    o[v] += j * rho / 12
                    o[ax] -= 4 * rho
                    for t0, _, t1, _ in lines.chord(tuple(o), tuple(d)):
                        for t in (t0, t1):
                            q = list(o)
                            q[ax] += t
                            if math.dist(q, P) < rho:
                                pts.append(q)
        cen = [sum(q[k] for q in pts) / len(pts) for k in range(3)]
        C = [[sum((q[a] - cen[a]) * (q[b] - cen[b]) for q in pts) for b in range(3)] for a in range(3)]
        vals, V = _jacobi3(C)
        order = sorted(range(3), key=lambda i: vals[i])
        nrm = [V[k][order[0]] for k in range(3)]
        e1 = [V[k][order[2]] for k in range(3)]
        e2 = _cross3(nrm, e1)
        A, b = [], []
        for q in pts:
            r = [q[k] - P[k] for k in range(3)]
            uu = sum(r[k] * e1[k] for k in range(3))
            vv = sum(r[k] * e2[k] for k in range(3))
            A.append([uu * uu, uu * vv, vv * vv, uu, vv, 1.0])
            b.append(sum(r[k] * nrm[k] for k in range(3)))
        a2, b2, c2, d1, e1_, _ = _least_squares(A, b)
        E_, F_, G_ = 1 + d1 * d1, d1 * e1_, 1 + e1_ * e1_
        W = math.sqrt(1 + d1 * d1 + e1_ * e1_)
        L, M, N = 2 * a2 / W, b2 / W, 2 * c2 / W
        det = E_ * G_ - F_ * F_
        s11, s12 = (G_ * L - F_ * M) / det, (G_ * M - F_ * N) / det
        s21, s22 = (E_ * M - F_ * L) / det, (E_ * N - F_ * M) / det
        tr, dt = s11 + s22, s11 * s22 - s12 * s21
        disc = math.sqrt(max(0.0, tr * tr / 4 - dt))
        kappa = max(abs(tr / 2 + disc), abs(tr / 2 - disc))
        if kappa == 0:
            break
        rho = min(margin / 16, 1 / (32 * kappa))
    return kappa


# --- the edges of a part made of blocks and half-spaces, found exactly ---------------------
#
# A solid made of boxes and half-spaces by union, intersection and difference is bounded by
# pieces of their planes, and every edge lies on a line where two of those planes meet. Each
# such line is cut into segments where the other planes cross it. Around the middle of a
# segment the planes through the line divide space into sectors; a point in each sector,
# nearer the line than any other plane, is inside the solid or not. The segment lies on an
# edge when the sectors inside are neither all nor none, and their boundary there is not one
# flat plane (two opposite rays). Neighbouring segments of one line with the same sectors
# inside are one edge. Fractions throughout: no length is rounded before it is compared.
# The edges are those of the part with every flat face whole: the faces a program leaves
# split in one plane would add edges, which is why the parts asked about have none.

def _pdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _pcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _padd(a, b, s=1):
    return (a[0] + s * b[0], a[1] + s * b[1], a[2] + s * b[2])


def _plane(n, d):
    """One form for the plane n.p = d: its first nonzero component made 1."""
    k = next(x for x in n if x != 0)
    return tuple(Q(x) / k for x in n), Q(d) / k


def _poly_planes(node, out):
    k = node[0]
    if k == "box":
        for i in range(3):
            e = tuple(int(j == i) for j in range(3))
            out.add(_plane(e, node[1][i]))
            out.add(_plane(e, node[2][i]))
    elif k == "half":
        out.add(_plane(node[1], node[2]))
    elif k in ("union", "inter"):
        for c in node[1]:
            _poly_planes(c, out)
    elif k == "diff":
        _poly_planes(node[1], out)
        _poly_planes(node[2], out)
    else:
        raise ValueError("not made of blocks and half-spaces: %s" % k)
    return out


def _poly_in(node, p):
    """Whether a point on none of the solid's planes is inside it."""
    k = node[0]
    if k == "box":
        return all(node[1][i] < p[i] < node[2][i] for i in range(3))
    if k == "half":
        return _pdot(node[1], p) < node[2]
    if k == "union":
        return any(_poly_in(c, p) for c in node[1])
    if k == "inter":
        return all(_poly_in(c, p) for c in node[1])
    if k == "diff":
        return _poly_in(node[1], p) and not _poly_in(node[2], p)
    raise ValueError(k)


def _meet(p1, p2):
    """The line where two planes meet, as (its point nearest the origin, its direction with
    the first nonzero component 1), or None when they are parallel."""
    (n1, d1), (n2, d2) = p1, p2
    d = _pcross(n1, n2)
    if d == (0, 0, 0):
        return None
    a11, a12, a22 = _pdot(n1, n1), _pdot(n1, n2), _pdot(n2, n2)
    det = a11 * a22 - a12 * a12
    a, b = (d1 * a22 - d2 * a12) / det, (d2 * a11 - d1 * a12) / det
    k = next(x for x in d if x != 0)
    return _padd(tuple(a * x for x in n1), tuple(b * x for x in n2)), tuple(x / k for x in d)


def _round_line(rays, u, w):
    """The rays sorted by their angle from u, turning toward w (exact)."""
    def key(v):
        x, y = _pdot(v, u), _pdot(v, w)
        return 0 if (y > 0 or (y == 0 and x > 0)) else 1, x, y

    def before(a, b):
        ha, xa, ya = key(a)
        hb, xb, yb = key(b)
        if ha != hb:
            return ha - hb
        c = xa * yb - ya * xb
        return -1 if c > 0 else (1 if c < 0 else 0)
    import functools
    return sorted(rays, key=functools.cmp_to_key(before))


def poly_edges(node):
    """[(a, b)] the two ends of every edge of a solid made of blocks and half-spaces."""
    ps = sorted(_poly_planes(node, set()))
    lines = {}
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            ln = _meet(ps[i], ps[j])
            if ln is not None:
                lines[ln] = None
    out = []
    for p0, d in lines:
        through = [pl for pl in ps if _pdot(pl[0], d) == 0 and _pdot(pl[0], p0) == pl[1]]
        ts = sorted({(c - _pdot(n, p0)) / _pdot(n, d) for n, c in ps if _pdot(n, d) != 0})
        u = _pcross(d, through[0][0])
        w = _pcross(d, u)
        rays = _round_line(list({r for n, _ in through for r in (_pcross(d, n), _pcross(n, d))}), u, w)
        # a direction inside each sector: between a ray and the next
        dirs = []
        for k in range(len(rays)):
            s = _padd(rays[k], rays[(k + 1) % len(rays)])
            dirs.append(s if s != (0, 0, 0) else _pcross(d, rays[k]))
        others = [pl for pl in ps if pl not in through]
        run = None
        for t0, t1 in zip(ts, ts[1:]):
            m = _padd(p0, d, (t0 + t1) / 2)
            eps = Q(1)
            for n, c in others:
                gap = abs(_pdot(n, m) - c)
                for s in dirs:
                    step = abs(_pdot(n, s))
                    if step:
                        eps = min(eps, gap / step / 2)
            pattern = tuple(_poly_in(node, _padd(m, s, eps)) for s in dirs)
            turns = [k for k in range(len(pattern)) if pattern[k] != pattern[k - 1]]
            flat = len(turns) == 2 and _padd(rays[turns[0]], rays[turns[1]]) == (0, 0, 0)
            a, b = _padd(p0, d, t0), _padd(p0, d, t1)
            if turns and not flat and run is not None and run[2] == pattern and run[1] == a:
                run = (run[0], b, pattern)
                continue
            if run is not None:
                out.append(run[:2])
            run = (a, b, pattern) if turns and not flat else None
        if run is not None:
            out.append(run[:2])
    return out


def edge_lengths2(node):
    """The squares of the lengths of the edges of a solid made of blocks and half-spaces."""
    return [_pdot(_padd(b, a, -1), _padd(b, a, -1)) for a, b in poly_edges(node)]


# --- many.features: the volume and area summed from the steps, exactly -------------------
#
# A part with thousands of small features is past what a grid of lines resolves, and it
# needs none: the steps say what it is. Each feature's footprint (a box or a disc on the
# plate's plane) is read from its step, every pattern spelled out copy by copy; then it is
# proven, in fractions, that the features never meet (so their volumes and areas add) and
# that each lies where the sums assume, and the sums are compared with the closed form.

def _many_footprint(st, dx=0, dy=0):
    """(kind, x0, y0, x1, y1, z0, z1): a box's corners, or a +Z cylinder's centre and radius
    (as x0, y0 and x1), moved by (dx, dy)."""
    if st["op"] == "box":
        (x, y, z), (a, b, c) = [Q(v) for v in st["min"]], [Q(v) for v in st["size"]]
        return ("box", x + dx, y + dy, x + dx + a, y + dy + b, z, z + c)
    if st["op"] == "cylinder" and st["axis"] == "+z":
        x, y, z = [Q(v) for v in st["base"]]
        return ("disc", x + dx, y + dy, Q(st["r"]), None, z, z + Q(st["h"]))
    raise ValueError("a feature the check does not read: %s" % st)


def _many_reach(f):
    """The footprint's box in the plane."""
    if f[0] == "box":
        return f[1], f[2], f[3], f[4]
    return f[1] - f[3], f[2] - f[3], f[1] + f[3], f[2] + f[3]


def _many_apart(f, g, m=0):
    """Whether two footprints are more than m apart in the plane (exact)."""
    if f[0] == "box" and g[0] == "box":
        dx = max(0, g[1] - f[3], f[1] - g[3])
        dy = max(0, g[2] - f[4], f[2] - g[4])
        return (dx > 0 or dy > 0) and dx * dx + dy * dy > m * m
    if f[0] == "disc" and g[0] == "disc":
        return (f[1] - g[1]) ** 2 + (f[2] - g[2]) ** 2 > (f[3] + g[3] + m) ** 2
    if f[0] == "disc":
        f, g = g, f
    nx, ny = min(max(g[1], f[1]), f[3]), min(max(g[2], f[2]), f[4])
    return (nx - g[1]) ** 2 + (ny - g[2]) ** 2 > (g[3] + m) ** 2


def _many_inside(base, f):
    """Whether a footprint lies inside the base's, clear of its edge (exact)."""
    x0, y0, x1, y1 = _many_reach(f)
    if base[0] == "box":
        return base[1] < x0 and base[2] < y0 and x1 < base[3] and y1 < base[4]
    cx, cy, R = base[1], base[2], base[3]
    if f[0] == "disc":
        return f[3] < R and (f[1] - cx) ** 2 + (f[2] - cy) ** 2 < (R - f[3]) ** 2
    return all((x - cx) ** 2 + (y - cy) ** 2 < R * R for x in (x0, x1) for y in (y0, y1))


def many_parts(it):
    """The base's footprint, the features (mode, footprint) with every pattern spelled out,
    and the rounds (radius, pick point, margin)."""
    steps = it["build"]
    base = _many_footprint(steps[0])
    if steps[0].get("mode") != "new":
        raise ValueError("the first step is not the base")
    named, feats, rounds = {}, [], []
    for st in steps[1:]:
        if st["op"] in ("box", "cylinder"):
            if st["mode"] not in ("join", "cut") or st["target"] != steps[0]["name"]:
                raise ValueError("a step neither joined to the base nor cut from it")
            named[st["name"]] = st
            feats.append((st["mode"], _many_footprint(st)))
        elif st["op"] == "pattern_linear":
            src = named[st["feature"]]
            d1 = [Q(v) for v in st["dir"]]
            d2 = [Q(v) for v in st.get("dir2", ["0", "0", "0"])]
            n1, n2 = st["count"], st.get("count2", 1)
            p1, p2 = Q(st["pitch"]), Q(st.get("pitch2", "0"))
            for d, n in ((d1, n1), (d2, n2)):
                if n > 1 and (d[2] != 0 or d[0] * d[0] + d[1] * d[1] != 1):
                    raise ValueError("a pattern not along a unit vector in the plate's plane")
            for j in range(n2):
                for i in range(n1):
                    if i or j:
                        feats.append((src["mode"], _many_footprint(src, i * p1 * d1[0] + j * p2 * d2[0],
                                                                   i * p1 * d1[1] + j * p2 * d2[1])))
        elif st["op"] == "fillet":
            rounds += [(Q(st["r"]), tuple(Q(v) for v in e["point"]), Q(e["margin"])) for e in st["edges"]]
        else:
            raise ValueError("a step the check does not read: %s" % st["op"])
    return base, feats, rounds


def many_sums(it):
    """(volume, area, problems): each as (rational part, coefficient of pi), summed from the
    steps; the problems are the premises of the sums that fail."""
    base, feats, rounds = many_parts(it)
    bad = []
    bz0, bz1 = base[5], base[6]
    t = bz1 - bz0
    if base[0] == "box":
        a, b = base[3] - base[1], base[4] - base[2]
        V, A = [a * b * t, Q(0)], [2 * (a * b + b * t + t * a), Q(0)]
    else:
        R = base[3]
        V, A = [Q(0), R * R * t], [Q(0), 2 * R * R + 2 * R * t]
    blocks = []
    for mode, f in feats:
        if not _many_inside(base, f):
            bad.append("a feature reaches the base's edge: %s" % (f,))
        z0, z1 = f[5], f[6]
        if mode == "cut":
            if z1 < bz1 or not z0 < bz1:
                bad.append("a cut not from the top: %s" % (f,))
            through = z0 <= bz0
            d = t if through else bz1 - z0
            if f[0] == "box":
                w, l = f[3] - f[1], f[4] - f[2]
                V[0] -= w * l * d
                A[0] += 2 * (w + l) * d - (2 * w * l if through else 0)
            else:
                r = f[3]
                V[1] -= r * r * d
                A[1] += 2 * r * d - (2 * r * r if through else 0)
        else:
            if z0 != bz1 or not z1 > z0:
                bad.append("a boss not standing on the top: %s" % (f,))
            h = z1 - z0
            if f[0] == "box":
                w, l = f[3] - f[1], f[4] - f[2]
                V[0] += w * l * h
                A[0] += 2 * (w + l) * h
                blocks.append(f)
            else:
                r = f[3]
                V[1] += r * r * h
                A[1] += 2 * r * h
    # no two features meet (nor come nearer than a pick's margin, where there are picks):
    # each feature is filed in the cells of a grid that its reach covers, and checked against
    # those filed before it in the cells its reach, grown by the margin, covers: any feature
    # within the margin of it has a point there
    reach = [_many_reach(f) for _, f in feats]
    size = max([max(x1 - x0, y1 - y0) for x0, y0, x1, y1 in reach] + [Q(1)])
    gap = max([m for _, _, m in rounds] + [Q(0)])
    cells = collections.defaultdict(list)
    span = lambda lo, hi: range(math.floor(lo / size), math.floor(hi / size) + 1)
    for k, (x0, y0, x1, y1) in enumerate(reach):
        near = set()
        for i in span(x0 - gap, x1 + gap):
            for j in span(y0 - gap, y1 + gap):
                near.update(cells.get((i, j), ()))
        for o in sorted(near):
            if not _many_apart(feats[o][1], feats[k][1], gap):
                bad.append("features meet: %s and %s" % (feats[o][1], feats[k][1]))
        for i in span(x0, x1):
            for j in span(y0, y1):
                cells[(i, j)].append(k)
    # each round on a vertical edge of one block, once, narrower than half of either face
    corner = collections.defaultdict(list)
    for f in blocks:
        for x in (f[1], f[3]):
            for y in (f[2], f[4]):
                corner[(x, y)].append(f)
    done = set()
    for r, (x, y, z), m in rounds:
        owner = corner.get((x, y), [])
        if len(owner) != 1 or (x, y) in done or not owner[0][5] < z < owner[0][6]:
            bad.append("a round not on one block's vertical edge, once: %s" % ((x, y, z),))
            continue
        f = owner[0]
        w, l, h = f[3] - f[1], f[4] - f[2], f[6] - f[5]
        if not 2 * r < min(w, l):
            bad.append("a round of %s on a face narrower than twice it" % r)
        if not m <= min(w, l, z - f[5], f[6] - z):
            bad.append("a pick's margin %s past the next edge of its block" % m)
        # of the base's edges, the nearest to the pick are the lines round its top face
        if base[0] != "box":
            raise ValueError("a round on a part whose base is not a box: the check does not read it")
        dz = z - bz1
        if not all(d * d + dz * dz >= m * m for d in (x - base[1], base[3] - x, y - base[2], base[4] - y)):
            bad.append("a pick's margin %s past the base's edge" % m)
        done.add((x, y))
        V[0] -= r * r * h
        V[1] += r * r * h / 4
        A[0] -= 2 * r * h
        A[1] += r * h / 2
    return V, A, bad
