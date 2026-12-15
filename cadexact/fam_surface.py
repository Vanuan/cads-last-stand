"""Bodies made from sheets: surfaces with no inside, turned into solids at the end.

A surface modeller builds a part as a skin first: a wall swept from a curve, a flat patch
filling a loop, a loft between curves, sheets trimmed against each other, extended past an
edge or offset. Every item here ends in a solid (a sheet thickened, or sheets stitched
until they close), so the judge scores it exactly as any other: a sheet that never becomes
a solid shows as no body at all.

The answers are forced. A thickened sheet is the set swept by its normal segments of
length t, so its volume is an offset of the same surface (Steiner's formula, which is
exact for planes, cylinders, cones, spheres and tori). Stitched sheets enclose a block, a
cylinder, a frustum, half a ball or a piece of a torus. A trim along a cylinder leaves a
disc or an ellipse. docs/DERIVATIONS.md ("Sheets") has each formula.

Every slope is the 3-4-5 one, so every slant length is rational. A cone's wall here falls
3 in radius for every 4 in height: its unit normal, pointing away from the axis, is
(4/5 out, 3/5 up).
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, sqrt, acos
from .item import Core, D, P, TAU, pick
from .fam_base import family, fmt, ladder, segment
from .fam_sketch import sketch_plane, polygon, rect, circle, line_to, arc_to, MERIDIAN, Z_AXIS

XY = ((0, 0, 0), (1, 0, 0), (0, 0, 1))
SUB = "surface"


# =====================================================================================
# recipe steps
# =====================================================================================

def path(start, *segments):
    """An open chain of lines and tangent arcs in the sketch plane, as a sweep's path."""
    return {"kind": "path", "start": P(*start), "segments": list(segments)}


def sheet_extrude(name, plane, curve, d1, d2=0):
    return {"op": "sheet_extrude", "name": name, "plane": plane, "curve": curve, "d1": D(d1), "d2": D(d2)}


def sheet_revolve(name, plane, curve, angle=360, axis=None):
    return {"op": "sheet_revolve", "name": name, "plane": plane, "curve": curve, "axis": axis or Z_AXIS,
            "angle": D(angle)}


def sheet_loft(name, sections):
    return {"op": "sheet_loft", "name": name, "sections": sections}


def sheet_sweep(name, section, route):
    return {"op": "sheet_sweep", "name": name, "section": section, "path": route}


def sheet_patch(name, plane, profile):
    return {"op": "sheet_patch", "name": name, "plane": plane, "profile": profile}


def toward(point, direction):
    """A point exactly on the sheet, away from its edges, and a direction from it into the
    side that is meant."""
    return {"point": P(*point), "dir": P(*direction)}


def thicken(body, t, side=None):
    st = {"op": "thicken", "body": body, "t": D(t)}
    if side is None:
        st["both"] = True
    else:
        st["toward"] = side
    return st


def stitch(name, bodies):
    return {"op": "stitch", "name": name, "bodies": list(bodies)}


def sheet_trim(body, tools, keep, margin):
    """`tools`: (body, a point on the face of that sheet whose surface cuts)."""
    return {"op": "sheet_trim", "body": body, "tools": [{"body": b, "point": P(*p)} for b, p in tools],
            "keep": pick(keep, margin)}


def sheet_extend(body, edge, margin, d):
    return {"op": "sheet_extend", "body": body, "edge": pick(edge, margin), "d": D(d)}


def sheet_offset(name, body, d, side):
    return {"op": "sheet_offset", "name": name, "body": body, "d": D(d), "toward": side}


def plane_at(z):
    return sketch_plane((0, 0, z))


def line_path(u0, v0, u1, v1):
    return path((u0, v0), line_to((u1, v1)))


def quarter_arc(r):
    """From (r, 0) a quarter turn to the left about the sketch's origin, to (0, r)."""
    return path((r, 0), arc_to((0, 0), (0, r), "left"))


def ring_curve(r0, r1, z):
    """In the meridian plane: the straight segment from radius r0 to r1 at height z; turned
    about Z it is a flat ring."""
    return line_path(r0, z, r1, z)


# =====================================================================================
# reference solids
# =====================================================================================

def _below(f0, f1, z0, z1):
    """The points whose distance from the Z axis is at most f(z), f linear from f0 at z0 to
    f1 at z1, for z0 <= z <= z1; None where f < 0 all along."""
    if f0 < 0 and f1 < 0:
        return None
    if f0 < 0 or f1 < 0:
        zc = z0 + (z1 - z0) * f0 / (f0 - f1)       # where f is 0
        if f0 < 0:
            z0, f0 = zc, Q(0)
        else:
            z1, f1 = zc, Q(0)
    if f0 == 0 and f1 == 0:
        return None
    return S.cone(f0, f1, z1 - z0, base=(0, 0, z0))


def turned(poly):
    """The solid of revolution about Z of a convex polygon in the half plane (rho, z),
    rho >= 0: the meeting of the regions each edge's line bounds, each turned."""
    pts = [(Q(r), Q(z)) for r, z in poly]
    z0, z1 = min(z for _, z in pts), max(z for _, z in pts)
    rmax = max(r for r, _ in pts)
    cr = sum(r for r, _ in pts) / len(pts)
    cz = sum(z for _, z in pts) / len(pts)
    parts = [S.cyl(rmax, z1 - z0, base=(0, 0, z0))]
    for k in range(len(pts)):
        (ra, za), (rb, zb) = pts[k], pts[(k + 1) % len(pts)]
        a, b = zb - za, ra - rb                    # a rho + b z = c on the edge
        c = a * ra + b * za
        if a * cr + b * cz > c:
            a, b, c = -a, -b, -c                   # the inside is a rho + b z <= c
        if a == 0:
            parts.append(S.half((0, 0, b), c))
            continue
        f0, f1 = (c - b * z0) / a, (c - b * z1) / a
        if a > 0:                                  # rho <= f(z)
            parts.append(_below(f0, f1, z0, z1))
        else:                                      # rho >= f(z)
            cut = _below(f0, f1, z0, z1)
            if cut is not None:
                parts[0] = S.diff(parts[0], cut)
    return S.inter(*[p for p in parts if p is not None])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def slab_prism(verts, n, s0, s1):
    """The set swept by the normal segments of a flat convex polygon, from s0 to s1 along
    its unit normal n (rational)."""
    verts = [tuple(Q(c) for c in v) for v in verts]
    n = tuple(Q(c) for c in n)
    m = len(verts)
    inside = tuple(sum(v[i] for v in verts) / m + n[i] * (s0 + s1) / 2 for i in range(3))
    planes = [(n, _dot(n, verts[0]) + s1), (tuple(-c for c in n), -(_dot(n, verts[0]) + s0))]
    for k in range(m):
        a, b = verts[k], verts[(k + 1) % m]
        w = _cross(tuple(b[i] - a[i] for i in range(3)), n)
        d = _dot(w, a)
        if _dot(w, inside) > d:
            w, d = tuple(-c for c in w), -d
        planes.append((w, d))
    corners = [tuple(v[i] + n[i] * s for i in range(3)) for v in verts for s in (s0, s1)]
    lo = tuple(min(c[i] for c in corners) for i in range(3))
    hi = tuple(max(c[i] for c in corners) for i in range(3))
    box = [S.box(lo, hi)] if all(a < b for a, b in zip(lo, hi)) else []
    return S.inter(*(box + [S.half(w, d) for w, d in planes]))


def quadrant(node, sx=1, sy=1):
    """The part of a solid with sx x >= 0 and sy y >= 0."""
    return S.inter(node, S.half((-sx, 0, 0), 0), S.half((0, -sy, 0), 0))


def tube(r0, r1, h, z0=0):
    """The points from r0 to r1 from the Z axis, between z0 and z0 + h."""
    outer = S.cyl(r1, h, base=(0, 0, z0))
    return outer if r0 == 0 else S.diff(outer, S.cyl(r0, h, base=(0, 0, z0)))


# =====================================================================================
# shared shapes: a cone's wall and a sphere's cap, thickened between two offsets
# =====================================================================================

def cone_wall(r0, r1, h, s0, s1):
    """The wall of a cone from radius r0 at z = 0 to r1 at z = h (3-4-5 slope, r0 > r1),
    with the set swept by its normal segments between the offsets s0 and s1 (s along the
    unit normal (4/5 out, 3/5 up)): (volume, area, reference)."""
    r0, r1, h, s0, s1 = (Q(x) for x in (r0, r1, h, s0, s1))
    L = (r0 - r1) * 5 / 3
    v = 2 * PI * L * (s1 - s0) * ((r0 + r1) / 2 + 2 * (s0 + s1) / 5)
    faces = sum((PI * (r0 + r1 + 8 * s / 5) * L for s in (s0, s1)), Q(0) * PI)
    ends = sum((PI * (2 * r + 4 * (s0 + s1) / 5) * (s1 - s0) for r in (r0, r1)), Q(0) * PI)
    pts = [(r0 + 4 * s0 / 5, 3 * s0 / 5), (r0 + 4 * s1 / 5, 3 * s1 / 5),
           (r1 + 4 * s1 / 5, h + 3 * s1 / 5), (r1 + 4 * s0 / 5, h + 3 * s0 / 5)]
    return v, faces + ends, turned(pts)


def cone_point(r0, r1, h):
    """A point on that wall half way up, with exact coordinates, and the outward normal."""
    rm = (r0 + r1) / 2
    return (rm * Q(3, 5), rm * Q(4, 5), h / 2), (Q(12, 25), Q(16, 25), Q(3, 5))


def ball_shell(R, s0, s1, cos_a):
    """The cap of a sphere of radius R about +Z, its rim at polar angle a, with the set
    swept by its normal segments between the offsets s0 and s1: (volume, area). The rim
    sweeps a cone through the centre, flat when the cap is a half ball."""
    R, s0, s1, cos_a = (Q(x) for x in (R, s0, s1, cos_a))
    r0, r1 = R + s0, R + s1
    omega = 2 * PI * (1 - cos_a)
    sin_a = sqrt(1 - cos_a * cos_a)
    v = omega * (r1 ** 3 - r0 ** 3) / 3
    area = omega * (r0 * r0 + r1 * r1) + PI * sin_a * (r1 * r1 - r0 * r0)
    return v, area


SIDES = {"out": (0, 1), "in": (-1, 0), "both": (Q(-1, 2), Q(1, 2))}


def _span(side, t):
    a, b = SIDES[side]
    return a * t, b * t


def _side_text(side, t, outward="outward", inward="inward"):
    if side == "both":
        return "thickened by %s, half on each side" % fmt(t)
    return "thickened by %s %s" % (fmt(t), outward if side == "out" else inward)


def _thick(side, t, point, out_dir):
    """The thicken step for a side: toward out_dir, against it, or both."""
    if side == "both":
        return thicken("A", t)
    d = out_dir if side == "out" else tuple(-c for c in out_dir)
    return thicken("A", t, toward(point, d))


# =====================================================================================
# 1. thicken
# =====================================================================================

def _thicken_cases():
    out = [dict(shape="rect", side="out", a="60", b="40", t="5"),
           dict(shape="rect", side="in", a="60", b="40", t="5", _scales=["1"]),
           dict(shape="rect", side="both", a="60", b="40", t="5"),
           dict(shape="disc", side="out", a="20", b="0", t="3"),
           dict(shape="strip", side="out", a="60", b="25", t="4"),
           dict(shape="jwall", side="in", a="30", b="20", r="15", t="3"),
           dict(shape="jwall", side="out", a="30", b="20", r="15", t="3")]
    for side in ("out", "in", "both"):
        out.append(dict(shape="cyl", side=side, r="10", h="30", t="2"))
    for side in ("out", "in", "both"):
        out.append(dict(shape="cone", side=side, r0="20", r1="8", h="16", t="2"))
    for side in ("out", "in", "both"):
        out.append(dict(shape="ball", side=side, r="20", t="2"))
    out.append(dict(shape="cap", side="out", r="25", t="3"))
    return out


@family("surface.thicken", SUB, ["a", "b", "r", "r0", "r1", "h", "t"], _thicken_cases(),
        "A sheet thickened into a solid: a flat rectangle and a disc, a flat strip swept from "
        "an open line, a wall swept from a line that runs into a quarter turn, a cylinder's "
        "wall, a cone's wall at the 3-4-5 slope, half a ball and a cap of a ball, each "
        "outward, inward and half on each side. The solid is the set the sheet's normal "
        "segments sweep, so its volume is an exact offset of the same surface; the other "
        "side's volume is a trap.")
def surface_thicken(shape, side, t, a=None, b=None, r=None, r0=None, r1=None, h=None):
    params = dict(shape=shape, side=side, t=t)
    s0, s1 = _span(side, t)
    traps, cen, bb = {}, None, None
    if shape in ("rect", "disc", "strip"):
        if shape == "strip":
            params.update(a=a, b=b)
            build = [sheet_extrude("A", sketch_plane(*XY), line_path(0, 0, a, 0), b)]
            pt, n = (a / 2, 0, b / 2), (0, 1, 0)
            v, area = a * b * t, 2 * a * b + 2 * (a + b) * t
            ref = S.box((0, s0, 0), (a, s1, b))
            bb = ((0, s0, 0), (a, s1, b))
            text = ("A straight line %s long along +x from the origin, swept %s along +z into a flat sheet, %s "
                    "(outward is +y)" % (fmt(a), fmt(b), _side_text(side, t)))
        elif shape == "rect":
            params.update(a=a, b=b)
            build = [sheet_patch("A", sketch_plane(*XY), rect(0, 0, a, b))]
            pt, n = (a / 2, b / 2, 0), (0, 0, 1)
            v, area = a * b * t, 2 * a * b + 2 * (a + b) * t
            ref = S.box((0, 0, s0), (a, b, s1))
            bb = ((0, 0, s0), (a, b, s1))
            text = ("A flat %s x %s rectangle filling a loop in the plane z = 0, %s (outward is +z)"
                    % (fmt(a), fmt(b), _side_text(side, t)))
        else:
            params.update(a=a)
            build = [sheet_patch("A", sketch_plane(*XY), circle((0, 0), a))]
            pt, n = (0, 0, 0), (0, 0, 1)
            v, area = PI * a * a * t, 2 * PI * a * a + 2 * PI * a * t
            ref = S.cyl(a, t, base=(0, 0, s0))
            bb = ((-a, -a, s0), (a, a, s1))
            text = "A flat disc of radius %s in the plane z = 0, %s (outward is +z)" % (fmt(a), _side_text(side, t))
        cen = None
        build.append(_thick(side, t, pt, n))
    elif shape == "jwall":
        # a line a long along +x, then a quarter turn of radius r to the left; swept b up
        params.update(a=a, b=b, r=r)
        build = [sheet_extrude("A", sketch_plane(*XY), path((0, 0), line_to((a, 0)), arc_to((a, r), (a + r, r), "left")), b)]
        sign = 1 if side == "in" else -1           # "in": toward the centre of the turn (+y)
        ri, ro = (r - t, r) if side == "in" else (r, r + t)
        v = a * t * b + PI * (ro * ro - ri * ri) * b / 4
        area = (b * (2 * a + PI * (ri + ro) / 2) + 2 * (a * t + PI * (ro * ro - ri * ri) / 4) + 2 * t * b)
        strip_ = S.box((0, min(0, sign * t), 0), (a, max(0, sign * t), b))
        ring = S.inter(tube(ri, ro, b, 0), S.half((-1, 0, 0), 0), S.half((0, 1, 0), 0))
        ref = S.union(strip_, S.place(ring, (a, r, 0)))
        build.append(thicken("A", t, toward((a / 2, 0, b / 2), (0, sign, 0))))
        other = (r, r + t) if side == "in" else (r - t, r)
        traps["other_side"] = a * t * b + PI * (other[1] ** 2 - other[0] ** 2) * b / 4
        text = ("A path in the plane z = 0, %s along +x from the origin and then a quarter turn to the left of "
                "radius %s, swept %s along +z into a wall, thickened by %s toward the %s side of the turn"
                % (fmt(a), fmt(r), fmt(b), fmt(t), "inner" if side == "in" else "outer"))
    elif shape == "cyl":
        params.update(r=r, h=h)
        build = [sheet_extrude("A", sketch_plane(*XY), circle((0, 0), r), h)]
        ri, ro = r + s0, r + s1
        v = PI * (ro * ro - ri * ri) * h
        area = 2 * PI * (ro + ri) * h + 2 * PI * (ro * ro - ri * ri)
        ref = tube(ri, ro, h)
        cen, bb = (0, 0, h / 2), ((-ro, -ro, 0), (ro, ro, h))
        build.append(_thick(side, t, (r * Q(3, 5), r * Q(4, 5), h / 2), (Q(3, 5), Q(4, 5), 0)))
        text = "The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, %s" % (
            fmt(r), fmt(h), _side_text(side, t))
    elif shape == "cone":
        params.update(r0=r0, r1=r1, h=h)
        if (r0 - r1) * 4 != 3 * h:
            raise ValueError("the cone's slope must be 3 in 4")
        build = [sheet_revolve("A", sketch_plane(*MERIDIAN), line_path(r0, 0, r1, h))]
        v, area, ref = cone_wall(r0, r1, h, s0, s1)
        cen = None
        p, n = cone_point(r0, r1, h)
        build.append(_thick(side, t, p, n))
        text = ("A straight line from radius %s at z = 0 to radius %s at z = %s, turned about the Z axis into a "
                "cone's wall, %s (outward is away from the axis)" % (fmt(r0), fmt(r1), fmt(h), _side_text(side, t)))
    else:
        params.update(r=r)
        cos_a = Q(0) if shape == "ball" else Q(4, 5)
        start = (r, 0) if shape == "ball" else (r * Q(3, 5), r * Q(4, 5))
        build = [sheet_revolve("A", sketch_plane(*MERIDIAN), path(start, arc_to((0, 0), (0, r), "left")))]
        v, area = ball_shell(r, s0, s1, cos_a)
        if shape == "ball":
            ref = S.inter(S.diff(S.sphere(r + s1), S.sphere(r + s0)), S.half((0, 0, -1), 0))
        else:
            top = r + s1
            ref = S.inter(S.diff(S.sphere(top), S.sphere(r + s0)), S.cone(0, top * 3 / 4, top))
        # at polar angle acos(24/25), inside the 3-4-5 cap (acos(4/5)) as well as the half ball
        u = (Q(21, 125), Q(28, 125), Q(24, 25))
        build.append(_thick(side, t, tuple(r * c for c in u), u))
        cen = None
        what = "a quarter circle" if shape == "ball" else "an arc"
        text = ("%s of radius %s about the origin, in the half plane y = 0, from %s to the Z axis, turned about "
                "the Z axis into %s, %s (outward is away from the centre)"
                % (what[0].upper() + what[1:], fmt(r), "the X axis" if shape == "ball" else
                   "the point (%s, 0, %s)" % (fmt(start[0]), fmt(start[1])),
                   "half a ball's skin" if shape == "ball" else "a ball's cap", _side_text(side, t)))
    if side != "both" and shape in ("cyl", "cone", "ball", "cap"):
        o0, o1 = (-s1, -s0)
        traps["other_side"] = {"cyl": lambda: PI * ((r + o1) ** 2 - (r + o0) ** 2) * h,
                               "cone": lambda: cone_wall(r0, r1, h, o0, o1)[0],
                               "ball": lambda: ball_shell(r, o0, o1, Q(0))[0],
                               "cap": lambda: ball_shell(r, o0, o1, Q(4, 5))[0]}[shape]()
    return Core("surface.thicken", SUB, params, text + ".", build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb, traps=traps)


AXIS = ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("surface.thicken_axis", SUB, ["r", "h"], ladder(dict(r="10", h="30"), "g", AXIS)
        # 0.7.0: a tall thin wall thickened to a bore of 0.02 (g is not scaled, and at size 0.01
        # the radius is 0.04)
        + [dict(r="4", h="60", g="0.02", _since="0.7.0")],
        "A cylinder's wall thickened inward by its radius less g. At g = 0 the inner offset "
        "collapses onto the axis and the solid is the whole cylinder; just above it is a bore "
        "thinner than the tolerance. Below it the offset surface passes through itself: the "
        "union of the normal segments is still the whole cylinder, and refusing is defensible "
        "too, so those items are a convention.")
def surface_thicken_axis(r, h, g):
    t = r - g
    params = dict(r=r, h=h, g=g)
    build = [sheet_extrude("A", sketch_plane(*XY), circle((0, 0), r), h),
             thicken("A", t, toward((r * Q(3, 5), r * Q(4, 5), h / 2), (Q(-3, 5), Q(-4, 5), 0)))]
    text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, thickened by %s toward "
            "the axis" % (fmt(r), fmt(h), fmt(t)))
    full = PI * r * r * h
    if g < 0:
        # the normal segments, r + |g| long, run from the wall through the axis and end inside
        # the cylinder: their union is the whole cylinder (recorded), and a refusal (the offset
        # surface passes through itself) is as defensible: a convention, not scored
        text += ": %s more than its radius." % fmt(-g)
        return Core("surface.thicken_axis", SUB, params, text, build, "convention", ref=tube(0, r, h),
                    volume=full, area=2 * PI * r * h + 2 * PI * r * r, centroid=(0, 0, h / 2),
                    bbox=((-r, -r, 0), (r, r, h)))
    text += "." if g else ", which is its radius."
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    alts = {"snapped": {"bodies": 1, "volume": full}} if klass == "subtol" else {}
    return Core("surface.thicken_axis", SUB, params, text, build, klass, ref=tube(g, r, h),
                volume=PI * (r * r - g * g) * h, area=2 * PI * (r + g) * h + 2 * PI * (r * r - g * g),
                centroid=(0, 0, h / 2), bbox=((-r, -r, 0), (r, r, h)), alts=alts,
                traps={"other_side": PI * ((2 * r - g) ** 2 - r * r) * h})


# =====================================================================================
# 2. stitch
# =====================================================================================

def _faces_of_box(a, b, c, e=0):
    """The six sheets of an a x b x c block's faces, each grown by e past its edges."""
    out = []
    for nm, pt, x, n, (u, v) in (("B", (0, 0, 0), (1, 0, 0), (0, 0, 1), (a, b)),
                                 ("T", (0, 0, c), (1, 0, 0), (0, 0, 1), (a, b)),
                                 ("F", (0, 0, 0), (1, 0, 0), (0, -1, 0), (a, c)),
                                 ("K", (0, b, 0), (1, 0, 0), (0, -1, 0), (a, c)),
                                 ("L", (0, 0, 0), (0, 1, 0), (1, 0, 0), (b, c)),
                                 ("R", (a, 0, 0), (0, 1, 0), (1, 0, 0), (b, c))):
        out.append((nm, sketch_plane(pt, x, n), rect(-e, -e, u + e, v + e)))
    return out


def _stitch_cases():
    return [dict(shape="box", a="60", b="40", c="25"), dict(shape="tube", a="60", b="40", c="25"),
            dict(shape="cyl", r="10", h="30"), dict(shape="cone_rev", r0="20", r1="8", h="16"),
            dict(shape="cone_loft", r0="20", r1="8", h="16"), dict(shape="half_ball", r="20"),
            dict(shape="torus", r="5", R="20")]


@family("surface.stitch", SUB, ["a", "b", "c", "r", "h", "r0", "r1", "R"], _stitch_cases(),
        "Sheets that close and are stitched into one solid: six flat rectangles into a block; "
        "a rectangle's outline swept into four walls and two rectangles; a cylinder's wall and "
        "two discs; a cone's wall, turned and lofted, and two discs; half a ball's skin and a "
        "disc; a circle swept round a quarter turn and the two discs at its ends.")
def surface_stitch(shape, a=None, b=None, c=None, r=None, h=None, r0=None, r1=None, R=None):
    params = {"shape": shape}
    cen = bb = None
    if shape in ("box", "tube"):
        params.update(a=a, b=b, c=c)
        if shape == "box":
            faces = _faces_of_box(a, b, c)
            build = [sheet_patch(nm, pl, pr) for nm, pl, pr in faces]
            names = [nm for nm, _, _ in faces]
            text = "Six flat rectangles, the faces of the block from the origin to (%s, %s, %s), stitched together." % (
                fmt(a), fmt(b), fmt(c))
        else:
            build = [sheet_extrude("W", sketch_plane(*XY), rect(0, 0, a, b), c),
                     sheet_patch("B", plane_at(0), rect(0, 0, a, b)), sheet_patch("T", plane_at(c), rect(0, 0, a, b))]
            names = ["W", "B", "T"]
            text = ("A %s x %s rectangle's outline in the plane z = 0 swept %s up into four walls, and the "
                    "rectangle filled at z = 0 and z = %s, stitched together." % (fmt(a), fmt(b), fmt(c), fmt(c)))
        v, area, ref = a * b * c, 2 * (a * b + b * c + c * a), S.box((0, 0, 0), (a, b, c))
        cen, bb = (a / 2, b / 2, c / 2), ((0, 0, 0), (a, b, c))
    elif shape == "cyl":
        params.update(r=r, h=h)
        build = [sheet_extrude("W", sketch_plane(*XY), circle((0, 0), r), h),
                 sheet_patch("B", plane_at(0), circle((0, 0), r)), sheet_patch("T", plane_at(h), circle((0, 0), r))]
        names = ["W", "B", "T"]
        v, area, ref = PI * r * r * h, 2 * PI * r * h + 2 * PI * r * r, S.cyl(r, h)
        cen, bb = (0, 0, h / 2), ((-r, -r, 0), (r, r, h))
        text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, and the discs that "
                "close it at both ends, stitched together." % (fmt(r), fmt(h)))
    elif shape in ("cone_rev", "cone_loft"):
        params.update(r0=r0, r1=r1, h=h)
        if shape == "cone_rev":
            wall = sheet_revolve("W", sketch_plane(*MERIDIAN), line_path(r0, 0, r1, h))
            how = "a straight line from radius %s at z = 0 to radius %s at z = %s turned about the Z axis" % (
                fmt(r0), fmt(r1), fmt(h))
        else:
            wall = sheet_loft("W", [{"plane": plane_at(0), "curve": circle((0, 0), r0)},
                                    {"plane": plane_at(h), "curve": circle((0, 0), r1)}])
            how = "a circle of radius %s at z = 0 joined by straight lines to a circle of radius %s at z = %s" % (
                fmt(r0), fmt(r1), fmt(h))
        build = [wall, sheet_patch("B", plane_at(0), circle((0, 0), r0)), sheet_patch("T", plane_at(h), circle((0, 0), r1))]
        names = ["W", "B", "T"]
        L = (r0 - r1) * 5 / 3
        v = PI * h * (r0 * r0 + r0 * r1 + r1 * r1) / 3
        area = PI * (r0 + r1) * L + PI * (r0 * r0 + r1 * r1)
        ref = S.cone(r0, r1, h)
        bb = ((-r0, -r0, 0), (r0, r0, h))
        text = "A cone's wall, %s, and the discs that close it at both ends, stitched together." % how
    elif shape == "half_ball":
        params.update(r=r)
        build = [sheet_revolve("W", sketch_plane(*MERIDIAN), quarter_arc(r)), sheet_patch("B", plane_at(0), circle((0, 0), r))]
        names = ["W", "B"]
        v, area = 2 * PI * r ** 3 / 3, 3 * PI * r * r
        ref = S.inter(S.sphere(r), S.half((0, 0, -1), 0))
        cen, bb = (0, 0, 3 * r / 8), ((-r, -r, 0), (r, r, r))
        text = ("A quarter circle of radius %s, in the half plane y = 0, from the X axis to the Z axis, turned "
                "about the Z axis into half a ball's skin, and the disc that closes it, stitched together." % fmt(r))
    else:
        params.update(r=r, R=R)
        route = {"plane": sketch_plane(*XY), "start": P(0, 0), "segments": [arc_to((0, R), (R, R), "left")]}
        build = [sheet_sweep("W", {"kind": "circle", "r": D(r)}, route),
                 sheet_patch("B", sketch_plane((0, 0, 0), (0, 1, 0), (1, 0, 0)), circle((0, 0), r)),
                 sheet_patch("T", sketch_plane((R, R, 0), (1, 0, 0), (0, 1, 0)), circle((0, 0), r))]
        names = ["W", "B", "T"]
        v = PI * r * r * PI * R / 2
        area = 2 * PI * r * PI * R / 2 + 2 * PI * r * r
        ref = S.inter(S.torus(R, r, c=(0, R, 0)), S.half((-1, 0, 0), 0), S.half((0, 1, 0), R))
        text = ("A circle of radius %s swept round a quarter turn to the left of radius %s in the plane z = 0, "
                "starting at the origin along +x, and the discs that close its two ends, stitched together."
                % (fmt(r), fmt(R)))
    build.append(stitch("A", names))
    return Core("surface.stitch", SUB, params, text, build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb)


GAP = ["0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("surface.stitch_gap", SUB, ["r", "h"], ladder(dict(r="10", h="30"), "g", GAP)
        # 0.7.0: a flat wide drum that closes, a tall thin one with a gap half the tolerance,
        # and a cube-like one with a gap of 0.05
        + [dict(r="30", h="4", g="0", _since="0.7.0"), dict(r="2", h="60", g="0.000005", _since="0.7.0"),
           dict(r="15", h="15", g="0.05", _since="0.7.0")],
        "A cylinder's wall, a disc at its bottom and a disc g above its top, stitched. At g = 0 "
        "the sheets close; within the tolerance a program may sew the gap shut or leave it "
        "open; past it the sheets do not close, and no solid exists.")
def surface_stitch_gap(r, h, g):
    build = [sheet_extrude("W", sketch_plane(*XY), circle((0, 0), r), h),
             sheet_patch("B", plane_at(0), circle((0, 0), r)), sheet_patch("T", plane_at(h + g), circle((0, 0), r)),
             stitch("A", ["W", "B", "T"])]
    params = dict(r=r, h=h, g=g)
    text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, a disc of the same radius "
            "at z = 0 and another at z = %s, stitched together" % (fmt(r), fmt(h), fmt(h + g)))
    if g > TAU:
        return Core("surface.stitch_gap", SUB, params, text + ": the top disc is %s clear of the wall." % fmt(g),
                    build, "empty")
    text += "." if g == 0 else ": the top disc is %s clear of the wall." % fmt(g)
    return Core("surface.stitch_gap", SUB, params, text, build, "regular" if g == 0 else "subtol",
                ref=S.cyl(r, h), volume=PI * r * r * h, area=2 * PI * r * h + 2 * PI * r * r,
                centroid=(0, 0, h / 2), alts={"snapped": {"bodies": 0}} if g else {})


# =====================================================================================
# 3. loft
# =====================================================================================

@family("surface.loft", SUB, ["a", "e", "k", "r", "r0", "r1", "h", "t"],
        [dict(kind="frustum", side="out", r0="20", r1="8", h="16", t="2"),
         dict(kind="frustum", side="in", r0="20", r1="8", h="16", t="2"),
         dict(kind="cyl", side="out", r="10", h="30", t="2"),
         dict(kind="flat", side="out", a="60", e="15", k="4", t="3"),
         dict(kind="arcs", side="in", r="20", h="25", t="4"),
         # 0.7.0: a tall cone's wall nearly to its apex, half each side, and a narrow
         # trapezoid of slant 13 thickened inward
         dict(kind="frustum", side="both", r0="40", r1="4", h="48", t="1", _since="0.7.0"),
         dict(kind="flat", side="in", a="50", e="12", k="1", t="0.5", _since="0.7.0")],
        "Sheets lofted between two curves by straight lines, then thickened, so the loft is "
        "tested apart from any stitching: two circles of different radius (a cone's wall) and "
        "of the same radius (a cylinder's), two parallel lines in different planes (a flat "
        "trapezoid in neither plane), and two quarter circles (a quarter of a cylinder's wall).")
def surface_loft(kind, side, t, a=None, e=None, k=None, r=None, r0=None, r1=None, h=None):
    params = dict(kind=kind, side=side, t=t)
    s0, s1 = _span(side, t)
    traps, cen = {}, None
    if kind == "frustum":
        params.update(r0=r0, r1=r1, h=h)
        secs = [{"plane": plane_at(0), "curve": circle((0, 0), r0)}, {"plane": plane_at(h), "curve": circle((0, 0), r1)}]
        v, area, ref = cone_wall(r0, r1, h, s0, s1)
        traps["other_side"] = cone_wall(r0, r1, h, -s1, -s0)[0]
        p, n = cone_point(r0, r1, h)
        text = ("A circle of radius %s at z = 0 joined by straight lines to a circle of radius %s at z = %s, %s "
                "(outward is away from the axis)" % (fmt(r0), fmt(r1), fmt(h), _side_text(side, t)))
    elif kind == "cyl":
        params.update(r=r, h=h)
        secs = [{"plane": plane_at(0), "curve": circle((0, 0), r)}, {"plane": plane_at(h), "curve": circle((0, 0), r)}]
        ri, ro = r + s0, r + s1
        v, area, ref = PI * (ro * ro - ri * ri) * h, 2 * PI * (ro + ri) * h + 2 * PI * (ro * ro - ri * ri), tube(ri, ro, h)
        traps["other_side"] = PI * ((r - s0) ** 2 - (r - s1) ** 2) * h
        p, n = (r * Q(3, 5), r * Q(4, 5), h / 2), (Q(3, 5), Q(4, 5), 0)
        cen = (0, 0, h / 2)
        text = ("A circle of radius %s at z = 0 joined by straight lines to the same circle at z = %s, %s "
                "(outward is away from the axis)" % (fmt(r), fmt(h), _side_text(side, t)))
    elif kind == "flat":
        # the line (0,0,0)-(a,0,0) to the line (e, 3k, 4k)-(a - e, 3k, 4k): a trapezoid of
        # height 5k in the plane through the X axis and (0, 3, 4)
        params.update(a=a, e=e, k=k)
        slant = sqrt(e * e + 25 * k * k)
        if not hasattr(slant, "op") or slant.op != "q":
            raise ValueError("the trapezoid's slanted sides must have a rational length")
        secs = [{"plane": plane_at(0), "curve": line_path(0, 0, a, 0)},
                {"plane": plane_at(4 * k), "curve": line_path(e, 3 * k, a - e, 3 * k)}]
        n = (0, Q(-4, 5), Q(3, 5))
        A = (2 * a - 2 * e) * 5 * k / 2
        v = A * t
        area = 2 * A + (2 * a - 2 * e + 2 * slant.a) * t
        verts = [(0, 0, 0), (a, 0, 0), (a - e, 3 * k, 4 * k), (e, 3 * k, 4 * k)]
        ref = slab_prism(verts, n, s0, s1)
        p = (a / 2, 3 * k / 2, 2 * k)
        text = ("A line from the origin to (%s, 0, 0) joined by straight lines to the line from (%s, %s, %s) to "
                "(%s, %s, %s): a flat trapezoid, %s (outward is (0, -4, 3)/5)"
                % (fmt(a), fmt(e), fmt(3 * k), fmt(4 * k), fmt(a - e), fmt(3 * k), fmt(4 * k), _side_text(side, t)))
    else:
        params.update(r=r, h=h)
        secs = [{"plane": plane_at(0), "curve": quarter_arc(r)}, {"plane": plane_at(h), "curve": quarter_arc(r)}]
        ri, ro = r + s0, r + s1
        v = PI * (ro * ro - ri * ri) * h / 4
        area = PI * (ro + ri) * h / 2 + PI * (ro * ro - ri * ri) / 2 + 2 * t * h
        ref = quadrant(tube(ri, ro, h))
        traps["other_side"] = PI * ((r - s0) ** 2 - (r - s1) ** 2) * h / 4
        p, n = (r * Q(3, 5), r * Q(4, 5), h / 2), (Q(3, 5), Q(4, 5), 0)
        text = ("A quarter circle of radius %s about the Z axis from +x to +y at z = 0, joined by straight lines "
                "to the same quarter circle at z = %s, %s (outward is away from the axis)"
                % (fmt(r), fmt(h), _side_text(side, t)))
    build = [sheet_loft("A", secs), _thick(side, t, p, n)]
    return Core("surface.loft", SUB, params, text + ".", build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, traps=traps)


TIP = ["0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("surface.loft_tip", SUB, ["k", "t"], ladder(dict(k="5", t="2"), "g", TIP)
        # 0.7.0: a thin wall on a tall cone to a circle of radius 0.5, a thick one to a circle
        # half the tolerance across, and a thin one to the point
        + [dict(k="10", t="1", g="0.5", _since="0.7.0"), dict(k="2", t="3", g="0.000005", _since="0.7.0"),
           dict(k="8", t="0.5", g="0", _since="0.7.0")],
        "A circle joined by straight lines to a circle of radius g on the same axis, 4k "
        "higher and 3k narrower, and the cone's wall thickened outward. As g falls the top "
        "circle shrinks to the apex; at g = 0 the loft ends in a point, where the wall has no "
        "normal: the thickened solid is the normal segments' set, with a conical dent above the "
        "apex that a program may also fill with a ball sector, so that item is a convention.")
def surface_loft_tip(k, t, g):
    r0, h = g + 3 * k, 4 * k
    if g == 0:
        top = {"apex": {"point": P(0, 0, h)}}
        what = "the point (0, 0, %s)" % fmt(h)
    else:
        top = {"plane": plane_at(h), "curve": circle((0, 0), g)}
        what = "a circle of radius %s at z = %s" % (fmt(g), fmt(h))
    p, n = cone_point(r0, g, h)
    build = [sheet_loft("A", [{"plane": plane_at(0), "curve": circle((0, 0), r0)}, top]),
             thicken("A", t, toward(p, n))]
    v, area, ref = cone_wall(r0, g, h, 0, t)
    klass = "convention" if g == 0 else "subtol" if g <= TAU else "regular"
    traps = {}
    if g == 0:
        # at the apex the wall has no normal: the normal segments leave a conical dent above
        # it, which a program may fill with the ball of radius t about the apex over the cone
        # of the apex's normals (polar angle up to acos(3/5)), a sector of volume
        # (2 pi / 3) t^3 (1 - 3/5); both are thickenings, so the item is recorded, not scored
        traps["rolled apex"] = v + 2 * PI / 3 * Q(t) ** 3 * Q(2, 5)
    text = ("A circle of radius %s at z = 0 joined by straight lines to %s, thickened by %s outward (away from "
            "the axis)." % (fmt(r0), what, fmt(t)))
    return Core("surface.loft_tip", SUB, dict(k=k, t=t, g=g), text, build, klass, ref=ref, volume=v, area=area,
                traps=traps)


# =====================================================================================
# 4. sweep
# =====================================================================================

def _route(start, *segments):
    return {"plane": sketch_plane(*XY), "start": P(*start), "segments": list(segments)}


@family("surface.sweep", SUB, ["r", "l", "rb", "h", "t"],
        [dict(kind="line", r="5", l="40", rb="0", h="0", t="1"),
         dict(kind="u", r="5", l="20", rb="15", h="0", t="1"),
         dict(kind="arc", r="5", l="0", rb="20", h="0", t="2"),
         dict(kind="band", r="0", l="0", rb="20", h="10", t="2"),
         dict(kind="j", r="0", l="30", rb="15", h="20", t="3"),
         # 0.7.0: a U whose thickened legs pass 1 apart round a bend 0.5 inside, and a tall
         # narrow band
         dict(kind="u", r="3", l="10", rb="4", h="0", t="0.5", _since="0.7.0"),
         dict(kind="band", r="0", l="0", rb="5", h="40", t="1", _since="0.7.0")],
        "Sheets swept along a path and thickened: a circle along a line (a cylinder's wall), "
        "along a U and round a quarter turn (a bent tube's wall), and a straight segment along "
        "a whole circle (a closed band, which has no ends) and along a line that runs into a "
        "quarter turn. By Pappus's theorem each is a section's area times the path's length.")
def surface_sweep(kind, r, l, rb, h, t):
    params = dict(kind=kind, r=r, l=l, rb=rb, h=h, t=t)
    traps, cen = {}, None
    circ = {"kind": "circle", "r": D(r)}
    if kind == "line":
        route = _route((0, 0), line_to((l, 0)))
        v = PI * ((r + t) ** 2 - r * r) * l
        area = 2 * PI * (2 * r + t) * l + 2 * PI * ((r + t) ** 2 - r * r)
        ref = S.diff(S.cyl(r + t, l, axis="+x"), S.cyl(r, l, axis="+x"))
        build = [sheet_sweep("A", circ, route), thicken("A", t, toward((l / 2, r * Q(3, 5), r * Q(4, 5)), (0, Q(3, 5), Q(4, 5))))]
        cen = (l / 2, 0, 0)
        text = "A circle of radius %s swept %s along +x from the origin into a tube's wall, thickened by %s outward" % (
            fmt(r), fmt(l), fmt(t))
    elif kind == "u":
        route = _route((0, 0), line_to((l, 0)), arc_to((l, rb), (l, 2 * rb), "left"), line_to((0, 2 * rb)))
        length = 2 * l + PI * rb

        def rod(x):
            return S.union(S.cyl(x, l, axis="+x"), S.inter(S.torus(rb, x, c=(l, rb, 0)), S.half((-1, 0, 0), -l)),
                           S.cyl(x, l, base=(0, 2 * rb, 0), axis="+x"))
        v = PI * ((r + t) ** 2 - r * r) * length
        area = 2 * PI * (2 * r + t) * length + 2 * PI * ((r + t) ** 2 - r * r)
        ref = S.diff(rod(r + t), rod(r))
        build = [sheet_sweep("A", circ, route), thicken("A", t, toward((l / 2, r * Q(3, 5), r * Q(4, 5)), (0, Q(3, 5), Q(4, 5))))]
        text = ("A circle of radius %s swept along a path in the plane z = 0, %s along +x from the origin, a half "
                "turn to the left of radius %s and %s back along -x, into a bent tube's wall, thickened by %s outward"
                % (fmt(r), fmt(l), fmt(rb), fmt(l), fmt(t)))
    elif kind == "arc":
        route = _route((0, 0), arc_to((0, rb), (rb, rb), "left"))
        length = PI * rb / 2
        ri = r - t
        v = PI * (r * r - ri * ri) * length
        area = 2 * PI * (r + ri) * length + 2 * PI * (r * r - ri * ri)

        def qt(x):
            return S.inter(S.torus(rb, x, c=(0, rb, 0)), S.half((-1, 0, 0), 0), S.half((0, 1, 0), rb))
        ref = S.diff(qt(r), qt(ri))
        build = [sheet_sweep("A", circ, route), thicken("A", t, toward((rb * Q(3, 5), rb / 5, r), (0, 0, -1)))]
        traps["other_side"] = PI * ((r + t) ** 2 - r * r) * length
        text = ("A circle of radius %s swept round a quarter turn to the left of radius %s in the plane z = 0, "
                "starting at the origin along +x, into a bent tube's wall, thickened by %s inward" % (fmt(r), fmt(rb), fmt(t)))
    elif kind == "band":
        route = _route((rb, 0), arc_to((0, 0), (-rb, 0), "left"), arc_to((0, 0), (rb, 0), "left"))
        seg = {"kind": "segment", "h": D(h)}
        v = PI * ((rb + t) ** 2 - rb * rb) * h
        area = 2 * PI * (2 * rb + t) * h + 2 * PI * ((rb + t) ** 2 - rb * rb)
        ref = tube(rb, rb + t, h, -h / 2)
        cen = (0, 0, 0)
        build = [sheet_sweep("A", seg, route), thicken("A", t, toward((rb * Q(3, 5), rb * Q(4, 5), 0), (Q(3, 5), Q(4, 5), 0)))]
        traps["other_side"] = PI * (rb * rb - (rb - t) ** 2) * h
        text = ("A straight segment %s long, square to the plane z = 0 and centred on it, swept round a whole "
                "circle of radius %s about the origin into a closed band, thickened by %s outward" % (fmt(h), fmt(rb), fmt(t)))
    else:
        route = _route((0, 0), line_to((l, 0)), arc_to((l, rb), (l + rb, rb), "left"))
        seg = {"kind": "segment", "h": D(h)}
        v = l * t * h + PI * (rb * rb - (rb - t) ** 2) * h / 4
        area = (h * (2 * l + PI * (2 * rb - t) / 2) + 2 * (l * t + PI * (rb * rb - (rb - t) ** 2) / 4) + 2 * t * h)
        ring = S.inter(tube(rb - t, rb, h, -h / 2), S.half((-1, 0, 0), 0), S.half((0, 1, 0), 0))
        ref = S.union(S.box((0, 0, -h / 2), (l, t, h / 2)), S.place(ring, (l, rb, 0)))
        build = [sheet_sweep("A", seg, route), thicken("A", t, toward((l / 2, 0, 0), (0, 1, 0)))]
        traps["other_side"] = l * t * h + PI * ((rb + t) ** 2 - rb * rb) * h / 4
        text = ("A straight segment %s long, square to the plane z = 0 and centred on it, swept %s along +x from "
                "the origin and then a quarter turn to the left of radius %s, thickened by %s toward the inner "
                "side of the turn" % (fmt(h), fmt(l), fmt(rb), fmt(t)))
    return Core("surface.sweep", SUB, params, text + ".", build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, traps=traps)


BEND = ["0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("surface.sweep_bend", SUB, ["r", "t"], ladder(dict(r="5", t="2"), "g", BEND)
        # 0.7.0: a thick tube with a thin wall, a thin tube with a thick wall, and a third
        # proportion closed to a point inside
        + [dict(r="10", t="1", g="0.01", _since="0.7.0"), dict(r="2", t="4", g="0.00001", _since="0.7.0"),
           dict(r="8", t="0.5", g="0", _since="0.7.0")],
        "A circle of radius r swept round a quarter turn of radius r + t + g and thickened "
        "outward by t. The inside of the thickened bend has radius g: at g = 0 its outer "
        "surface closes to a point on the turn's axis.")
def surface_sweep_bend(r, t, g):
    R = r + t + g
    route = _route((0, 0), arc_to((0, R), (R, R), "left"))
    build = [sheet_sweep("A", {"kind": "circle", "r": D(r)}, route),
             thicken("A", t, toward((R * Q(3, 5), R / 5, r), (0, 0, 1)))]

    def qt(x):
        return S.inter(S.torus(R, x, c=(0, R, 0)), S.half((-1, 0, 0), 0), S.half((0, 1, 0), R))
    length = PI * R / 2
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    text = ("A circle of radius %s swept round a quarter turn to the left of radius %s in the plane z = 0, "
            "starting at the origin along +x, into a bent tube's wall, thickened by %s outward." % (fmt(r), fmt(R), fmt(t)))
    return Core("surface.sweep_bend", SUB, dict(r=r, t=t, g=g), text, build, klass, ref=S.diff(qt(r + t), qt(r)),
                volume=PI * ((r + t) ** 2 - r * r) * length,
                area=2 * PI * (2 * r + t) * length + 2 * PI * ((r + t) ** 2 - r * r),
                traps={"other_side": PI * (r * r - (r - t) ** 2) * length})


# =====================================================================================
# 5. trim
# =====================================================================================

@family("surface.trim", SUB, ["a", "b", "c", "r", "h", "t", "e"],
        [dict(kind="disc", r="10", t="3", e="10"),
         dict(kind="cyl", r="10", h="30", e="5"),
         dict(kind="slant", r="10", h="20", e="5"),
         dict(kind="box", a="60", b="40", c="25", e="10"),
         # 0.7.0: a wide thin disc, a long thin cylinder, and a tall square column with its
         # sheets grown by 0.5
         dict(kind="disc", r="30", t="0.5", e="2", _since="0.7.0"),
         dict(kind="cyl", r="4", h="50", e="1", _since="0.7.0"),
         dict(kind="box", a="10", b="10", c="80", e="0.5", _since="0.7.0")],
        "Sheets made larger than needed and cut back against each other: a square cut by a "
        "cylinder's wall to a disc, then thickened; a cylinder's wall cut by two planes and "
        "the planes cut by the wall, then stitched; the same with the top plane leaning at the "
        "3-4-5 slope, so the top is an ellipse; six oversized rectangles each cut by the "
        "planes of its four neighbours to a block's faces.")
def surface_trim(kind, e, a=None, b=None, c=None, r=None, h=None, t=None):
    params = dict(kind=kind, e=e)
    traps, cen, bb = {}, None, None
    if kind == "disc":
        params.update(r=r, t=t)
        s = 2 * r
        build = [sheet_patch("A", plane_at(0), rect(-s, -s, s, s)),
                 sheet_extrude("C", plane_at(-e), circle((0, 0), r), 2 * e),
                 sheet_trim("A", [("C", (r * Q(3, 5), r * Q(4, 5), 0))], (0, 0, 0), r),
                 thicken("A", t, toward((0, 0, 0), (0, 0, 1)))]
        v, area, ref = PI * r * r * t, 2 * PI * r * r + 2 * PI * r * t, S.cyl(r, t)
        traps["kept_outside"] = (4 * s * s - PI * r * r) * t
        cen, bb = (0, 0, t / 2), ((-r, -r, 0), (r, r, t))
        text = ("A %s x %s square centred on the origin in the plane z = 0, cut by the wall of a cylinder of radius "
                "%s about the Z axis (from z = %s to %s), keeping the piece at the origin, and thickened by %s "
                "toward +z." % (fmt(2 * s), fmt(2 * s), fmt(r), fmt(-e), fmt(e), fmt(t)))
    elif kind in ("cyl", "slant"):
        params.update(r=r, h=h)
        s = 2 * r
        rise = 0 if kind == "cyl" else Q(3, 4) * r
        top_plane = plane_at(h) if kind == "cyl" else sketch_plane((0, 0, h), (Q(4, 5), 0, Q(3, 5)), (Q(-3, 5), 0, Q(4, 5)))
        wall_h = h + rise + 2 * e
        build = [sheet_extrude("W", plane_at(-e), circle((0, 0), r), wall_h),
                 sheet_patch("B", plane_at(0), rect(-s, -s, s, s)),
                 sheet_patch("T", top_plane, rect(-s, -s, s, s))]
        on_wall = (r * Q(3, 5), r * Q(4, 5), h / 2)
        margin = h / 2
        build += [sheet_trim("W", [("B", (0, 0, 0)), ("T", (0, 0, h))], on_wall, margin),
                  sheet_trim("B", [("W", on_wall)], (0, 0, 0), r),
                  sheet_trim("T", [("W", on_wall)], (0, 0, h), r),
                  stitch("A", ["W", "B", "T"])]
        v = PI * r * r * h
        if kind == "cyl":
            area = 2 * PI * r * h + 2 * PI * r * r
            ref, cen, bb = S.cyl(r, h), (0, 0, h / 2), ((-r, -r, 0), (r, r, h))
            top = "the plane z = %s" % fmt(h)
        else:
            area = 2 * PI * r * h + PI * r * r + PI * r * r * Q(5, 4)
            ref = S.inter(S.cyl(r, h + rise), S.half((Q(-3, 4), 0, 1), h))
            top = "the plane through (0, 0, %s) that rises 3 in z for every 4 in x" % fmt(h)
        text = ("The wall of a cylinder of radius %s about the Z axis from z = %s to %s, swept from a circle, and "
                "two squares %s wide centred on the axis, one in the plane z = 0 and one in %s. The wall is cut by "
                "both planes, keeping the piece between them; each square is cut by the wall, keeping the piece "
                "inside it; and the three are stitched together." % (fmt(r), fmt(-e), fmt(wall_h - e), fmt(2 * s), top))
    else:
        params.update(a=a, b=b, c=c)
        faces = _faces_of_box(a, b, c, e)
        centre = {"B": (a / 2, b / 2, 0), "T": (a / 2, b / 2, c), "F": (a / 2, 0, c / 2), "K": (a / 2, b, c / 2),
                  "L": (0, b / 2, c / 2), "R": (a, b / 2, c / 2)}
        nb = {"B": "FKLR", "T": "FKLR", "F": "BTLR", "K": "BTLR", "L": "BTFK", "R": "BTFK"}
        build = [sheet_patch(nm, pl, pr) for nm, pl, pr in faces]
        for nm, _, _ in faces:
            ctr = centre[nm]
            # the nearest of the four cutting planes is half the face's shorter side away
            m = (min(a, b) if nm in "BT" else min(a, c) if nm in "FK" else min(b, c)) / 2
            build.append(sheet_trim(nm, [(x, centre[x]) for x in nb[nm]], ctr, m))
        build.append(stitch("A", [nm for nm, _, _ in faces]))
        v, area, ref = a * b * c, 2 * (a * b + b * c + c * a), S.box((0, 0, 0), (a, b, c))
        cen, bb = (a / 2, b / 2, c / 2), ((0, 0, 0), (a, b, c))
        text = ("Six rectangles in the planes of the faces of the block from the origin to (%s, %s, %s), each "
                "grown by %s past every edge; each is cut by the planes of its four neighbours, keeping the piece "
                "in the block's face, and the six are stitched together." % (fmt(a), fmt(b), fmt(c), fmt(e)))
    return Core("surface.trim", SUB, params, text, build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb, traps=traps)


REACH = ["-0.01", "-0.0001", "-0.00002", "-0.00001", "-0.000001", "0",
         "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("surface.trim_reach", SUB, ["a", "t"], ladder(dict(a="20", t="2"), "g", REACH),
        "A square of side a cut by a cylinder's wall of radius a/2 - g about its centre, "
        "keeping the middle piece, then thickened. For g > 0 the cut is a circle inside the "
        "square; at g = 0 it touches the four sides at their midpoints; for g < 0 it crosses "
        "them and the piece is a disc with four flats.")
def surface_trim_reach(a, t, g):
    rho, m = a / 2 - g, a / 2
    build = [sheet_patch("A", plane_at(0), rect(0, 0, a, a)),
             sheet_extrude("C", plane_at(-a), circle((m, m), rho), 2 * a),
             sheet_trim("A", [("C", (m + rho * Q(3, 5), m + rho * Q(4, 5), 0))], (m, m, 0), min(rho, m)),
             thicken("A", t, toward((m, m, 0), (0, 0, 1)))]
    if g >= 0:
        A, per = PI * rho * rho, 2 * PI * rho
    else:
        half = sqrt(rho * rho - m * m)
        A = PI * rho * rho - 4 * segment(rho, m)
        per = 8 * half + 2 * PI * rho - 8 * rho * acos(m / rho)
    klass = "degenerate" if g == 0 else "subtol" if abs(g) <= TAU else "regular"
    text = ("A %s x %s square in the plane z = 0 with a corner at the origin, cut by the wall of a cylinder of "
            "radius %s about the line x = y = %s, keeping the piece at its centre, and thickened by %s toward +z."
            % (fmt(a), fmt(a), fmt(rho), fmt(m), fmt(t)))
    ref = S.inter(S.cyl(rho, t, base=(m, m, 0)), S.box((0, 0, 0), (a, a, t)))
    # the piece reaches the square's sides only where the circle crosses them (g <= 0)
    lo = m - rho if g > 0 else Q(0)
    return Core("surface.trim_reach", SUB, dict(a=a, t=t, g=g), text, build, klass, ref=ref, volume=A * t,
                area=2 * A + per * t, centroid=(m, m, t / 2), bbox=((lo, lo, 0), (a - lo, a - lo, t)),
                traps={"untrimmed": a * a * t})


# =====================================================================================
# 6. extend
# =====================================================================================

@family("surface.extend", SUB, ["a", "b", "r", "r0", "r1", "h", "t", "d"],
        [dict(kind="rect", a="60", b="40", t="3", d="15"),
         dict(kind="cyl", r="10", h="30", d="12"),
         dict(kind="arc", r="10", h="30", t="2", d="5"),
         dict(kind="cone", r0="20", r1="8", h="16", d="5"),
         # 0.7.0: a narrow strip extended to four times its length, a short wide wall
         # extended to nine times its height, and a tall cone's wall extended 10 down
         dict(kind="rect", a="20", b="80", t="1", d="60", _since="0.7.0"),
         dict(kind="cyl", r="25", h="5", d="40", _since="0.7.0"),
         dict(kind="cone", r0="30", r1="6", h="32", d="10", _since="0.7.0")],
        "A sheet extended by d past one edge, the surface continued as itself, and then "
        "thickened or stitched, so the volume shows whether the extension has the right "
        "length and stays on the surface: a flat rectangle, a cylinder's wall past its top "
        "circle, a quarter of a cylinder's wall past a straight edge (d along the arc), and a "
        "cone's wall past its bottom circle (d along the slant).")
def surface_extend(kind, d, a=None, b=None, r=None, r0=None, r1=None, h=None, t=None):
    params = dict(kind=kind, d=d)
    traps, cen, bb, ref = {}, None, None, None
    if kind == "rect":
        params.update(a=a, b=b, t=t)
        build = [sheet_patch("A", plane_at(0), rect(0, 0, a, b)), sheet_extend("A", (a, b / 2, 0), min(a, b / 2), d),
                 thicken("A", t, toward((a / 2, b / 2, 0), (0, 0, 1)))]
        v, area = (a + d) * b * t, 2 * (a + d) * b + 2 * (a + d + b) * t
        ref, cen, bb = S.box((0, 0, 0), (a + d, b, t)), ((a + d) / 2, b / 2, t / 2), ((0, 0, 0), (a + d, b, t))
        traps["not_extended"] = a * b * t
        text = ("A %s x %s rectangle in the plane z = 0 with a corner at the origin, extended by %s past its edge "
                "x = %s, then thickened by %s toward +z." % (fmt(a), fmt(b), fmt(d), fmt(a), fmt(t)))
    elif kind == "cyl":
        params.update(r=r, h=h)
        H = h + d
        build = [sheet_extrude("W", sketch_plane(*XY), circle((0, 0), r), h),
                 sheet_extend("W", (r * Q(3, 5), r * Q(4, 5), h), h, d),
                 sheet_patch("B", plane_at(0), circle((0, 0), r)), sheet_patch("T", plane_at(H), circle((0, 0), r)),
                 stitch("A", ["W", "B", "T"])]
        v, area = PI * r * r * H, 2 * PI * r * H + 2 * PI * r * r
        ref, cen, bb = S.cyl(r, H), (0, 0, H / 2), ((-r, -r, 0), (r, r, H))
        text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, extended by %s past its "
                "top circle; then discs at z = 0 and z = %s, and the three stitched together."
                % (fmt(r), fmt(h), fmt(d), fmt(H)))
    elif kind == "arc":
        params.update(r=r, h=h, t=t)
        th = PI / 2 + d / r
        ri = r - t
        build = [sheet_extrude("A", sketch_plane(*XY), quarter_arc(r), h),
                 sheet_extend("A", (0, r, h / 2), min(h / 2, r), d),
                 thicken("A", t, toward((r * Q(3, 5), r * Q(4, 5), h / 2), (Q(-3, 5), Q(-4, 5), 0)))]
        v = th * (r * r - ri * ri) * h / 2
        area = th * (r + ri) * h + th * (r * r - ri * ri) + 2 * t * h
        traps["not_extended"] = PI * (r * r - ri * ri) * h / 4
        text = ("A quarter circle of radius %s about the Z axis from +x to +y, swept from z = 0 to %s into a "
                "quarter of a cylinder's wall, extended by %s (along the circle) past its straight edge on the "
                "+y side, then thickened by %s toward the axis." % (fmt(r), fmt(h), fmt(d), fmt(t)))
    else:
        params.update(r0=r0, r1=r1, h=h)
        R0, z0 = r0 + 3 * d / 5, -4 * d / 5
        H = h - z0
        build = [sheet_revolve("W", sketch_plane(*MERIDIAN), line_path(r0, 0, r1, h)),
                 sheet_extend("W", (r0 * Q(3, 5), r0 * Q(4, 5), 0), (r0 - r1) * 5 / 3, d),
                 sheet_patch("B", plane_at(z0), circle((0, 0), R0)), sheet_patch("T", plane_at(h), circle((0, 0), r1)),
                 stitch("A", ["W", "B", "T"])]
        v = PI * H * (R0 * R0 + R0 * r1 + r1 * r1) / 3
        area = PI * (R0 + r1) * (R0 - r1) * 5 / 3 + PI * (R0 * R0 + r1 * r1)
        ref, bb = S.cone(R0, r1, H, base=(0, 0, z0)), ((-R0, -R0, z0), (R0, R0, h))
        text = ("A straight line from radius %s at z = 0 to radius %s at z = %s, turned about the Z axis into a "
                "cone's wall, extended by %s (along the slant) past its bottom circle; then discs at z = %s "
                "(radius %s) and z = %s (radius %s), and the three stitched together."
                % (fmt(r0), fmt(r1), fmt(h), fmt(d), fmt(z0), fmt(R0), fmt(h), fmt(r1)))
    return Core("surface.extend", SUB, params, text, build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb, traps=traps)


# =====================================================================================
# 7. offset
# =====================================================================================

@family("surface.offset", SUB, ["a", "b", "r", "r0", "r1", "h", "d"],
        [dict(kind="rect", a="60", b="40", d="10"),
         dict(kind="cyl", r="10", h="30", d="3"),
         dict(kind="cone", r0="20", r1="8", h="16", d="2"),
         dict(kind="ball", r="20", d="3"),
         # 0.7.0: a long narrow rectangle offset 2, a tall cone's wall offset 1, and a small
         # half ball offset four times its radius
         dict(kind="rect", a="10", b="90", d="2", _since="0.7.0"),
         dict(kind="cone", r0="50", r1="2", h="64", d="1", _since="0.7.0"),
         dict(kind="ball", r="5", d="20", _since="0.7.0")],
        "A sheet offset by d to a second sheet, and the gap between them closed with sheets "
        "and stitched: a flat rectangle and four lofted walls; a cylinder's wall and two flat "
        "rings; a cone's wall and the two cone rings its offset's ends span; half a ball's "
        "skin and a flat ring. The offset of each is the same kind of surface, d further out.")
def surface_offset(kind, d, a=None, b=None, r=None, r0=None, r1=None, h=None):
    params = dict(kind=kind, d=d)
    cen = bb = None
    M = sketch_plane(*MERIDIAN)
    if kind == "rect":
        params.update(a=a, b=b)
        build = [sheet_patch("S", plane_at(0), rect(0, 0, a, b)),
                 sheet_offset("O", "S", d, toward((a / 2, b / 2, 0), (0, 0, 1))),
                 sheet_loft("W", [{"plane": plane_at(0), "curve": rect(0, 0, a, b)},
                                  {"plane": plane_at(d), "curve": rect(0, 0, a, b)}]),
                 stitch("A", ["S", "O", "W"])]
        v, area, ref = a * b * d, 2 * (a * b + b * d + d * a), S.box((0, 0, 0), (a, b, d))
        cen, bb = (a / 2, b / 2, d / 2), ((0, 0, 0), (a, b, d))
        text = ("A %s x %s rectangle in the plane z = 0 with a corner at the origin, offset by %s toward +z; the "
                "rectangle's outline at z = 0 joined by straight lines to the same at z = %s; the three stitched "
                "together." % (fmt(a), fmt(b), fmt(d), fmt(d)))
        traps = {}
    elif kind == "cyl":
        params.update(r=r, h=h)
        build = [sheet_extrude("S", sketch_plane(*XY), circle((0, 0), r), h),
                 sheet_offset("O", "S", d, toward((r * Q(3, 5), r * Q(4, 5), h / 2), (Q(3, 5), Q(4, 5), 0))),
                 sheet_revolve("R0", M, ring_curve(r, r + d, 0)), sheet_revolve("R1", M, ring_curve(r, r + d, h)),
                 stitch("A", ["S", "O", "R0", "R1"])]
        v = PI * ((r + d) ** 2 - r * r) * h
        area = 2 * PI * (2 * r + d) * h + 2 * PI * ((r + d) ** 2 - r * r)
        ref, cen, bb = tube(r, r + d, h), (0, 0, h / 2), ((-r - d, -r - d, 0), (r + d, r + d, h))
        traps = {"other_side": PI * (r * r - (r - d) ** 2) * h}
        text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, offset by %s outward; "
                "flat rings from radius %s to %s at z = 0 and z = %s, each a segment turned about the Z axis; the "
                "four stitched together." % (fmt(r), fmt(h), fmt(d), fmt(r), fmt(r + d), fmt(h)))
    elif kind == "cone":
        params.update(r0=r0, r1=r1, h=h)
        p, n = cone_point(r0, r1, h)
        build = [sheet_revolve("S", M, line_path(r0, 0, r1, h)), sheet_offset("O", "S", d, toward(p, n)),
                 sheet_revolve("R0", M, line_path(r0, 0, r0 + 4 * d / 5, 3 * d / 5)),
                 sheet_revolve("R1", M, line_path(r1, h, r1 + 4 * d / 5, h + 3 * d / 5)),
                 stitch("A", ["S", "O", "R0", "R1"])]
        v, area, ref = cone_wall(r0, r1, h, 0, d)
        traps = {"other_side": cone_wall(r0, r1, h, -d, 0)[0]}
        text = ("A straight line from radius %s at z = 0 to radius %s at z = %s, turned about the Z axis into a "
                "cone's wall, offset by %s outward (away from the axis); at each end, the segment from the wall's "
                "edge to the offset's, along the wall's normal, turned about the Z axis; the four stitched "
                "together." % (fmt(r0), fmt(r1), fmt(h), fmt(d)))
    else:
        params.update(r=r)
        build = [sheet_revolve("S", M, quarter_arc(r)),
                 sheet_offset("O", "S", d, toward((r * Q(12, 25), r * Q(16, 25), r * Q(3, 5)), (Q(12, 25), Q(16, 25), Q(3, 5)))),
                 sheet_revolve("R0", M, ring_curve(r, r + d, 0)), stitch("A", ["S", "O", "R0"])]
        v, area = ball_shell(r, 0, d, Q(0))
        ref = S.inter(S.diff(S.sphere(r + d), S.sphere(r)), S.half((0, 0, -1), 0))
        traps = {"other_side": ball_shell(r, -d, 0, Q(0))[0]}
        text = ("A quarter circle of radius %s, in the half plane y = 0, from the X axis to the Z axis, turned about "
                "the Z axis into half a ball's skin, offset by %s outward; the flat ring from radius %s to %s at "
                "z = 0; the three stitched together." % (fmt(r), fmt(d), fmt(r), fmt(r + d)))
    return Core("surface.offset", SUB, params, text, build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb, traps=traps)


@family("surface.offset_axis", SUB, ["r", "h"], ladder(dict(r="10", h="30"), "g", AXIS)
        # 0.7.0: a flat wide drum offset to a bore of 0.01, and a tall thin one to a bore half
        # the tolerance across
        + [dict(r="25", h="4", g="0.01", _since="0.7.0"), dict(r="2", h="50", g="0.000005", _since="0.7.0")],
        "A cylinder's wall offset toward its axis by its radius less g, closed with two flat "
        "rings and stitched. At g = 0 the offset would be the axis itself, a line and not a "
        "sheet; just above it the bore is thinner than the tolerance; below it the offset "
        "would pass through the axis.")
def surface_offset_axis(r, h, g):
    d = r - g
    M = sketch_plane(*MERIDIAN)
    inner = g if g > 0 else Q(0)
    build = [sheet_extrude("S", sketch_plane(*XY), circle((0, 0), r), h),
             sheet_offset("O", "S", d, toward((r * Q(3, 5), r * Q(4, 5), h / 2), (Q(-3, 5), Q(-4, 5), 0))),
             sheet_revolve("R0", M, ring_curve(inner, r, 0)), sheet_revolve("R1", M, ring_curve(inner, r, h)),
             stitch("A", ["S", "O", "R0", "R1"])]
    params = dict(r=r, h=h, g=g)
    text = ("The wall of a cylinder of radius %s from z = 0 to %s, swept from a circle, offset by %s toward the "
            "axis; flat rings from radius %s to %s at z = 0 and z = %s, each a segment turned about the Z axis; "
            "the four stitched together" % (fmt(r), fmt(h), fmt(d), fmt(inner), fmt(r), fmt(h)))
    if g <= 0:
        text += (": the offset is its radius, which leaves no sheet." if g == 0
                 else ": the offset is %s more than its radius." % fmt(-g))
        # the rings are whole discs here: they close the wall into a cylinder with or without
        # the offset sheet, so the solid cannot tell a refused offset from a loose sheet
        return Core("surface.offset_axis", SUB, params, text, build, "convention")
    klass = "subtol" if g <= TAU else "regular"
    alts = {"snapped": {"bodies": 1, "volume": PI * r * r * h}} if klass == "subtol" else {}
    return Core("surface.offset_axis", SUB, params, text + ".", build, klass, ref=tube(g, r, h),
                volume=PI * (r * r - g * g) * h, area=2 * PI * (r + g) * h + 2 * PI * (r * r - g * g),
                centroid=(0, 0, h / 2), bbox=((-r, -r, 0), (r, r, h)), alts=alts)
