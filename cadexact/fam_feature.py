"""Blends, shells, offsets, drafts, patterns, mirror, split, and inputs that must be refused."""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, sqrt, acos
from .item import Core, P, D, pick, TAU
from .fam_base import (family, box_step, cyl_step, sphere_step, cone_step, torus_step, plane,
                       box_area, lens2d, gap_class, fmt, ladder, BLOCK, SC3)

LIMIT = ["0.01", "0.00002", "0.00001", "0.000001", "0", "-0.00001", "-0.01"]
KEY_LIMIT = {"0.00002", "0.00001", "0", "-0.00001"}


# A feature a hundred tolerances across is the smallest one a regular item asks for: these
# cases are not scaled down, where the feature would be one tolerance across.
SMALL = ["1", "1000"]


def limit_ladder(base, name="eps", values=LIMIT):
    """Cases that approach a limit: eps is how far the parameter is short of it."""
    out = []
    for e in values:
        c = dict(base)
        c[name] = e
        c["_scales"] = SC3 if e in KEY_LIMIT else ["1"]
        c["_deep_scales"] = SC3
        out.append(c)
    return out


def _corner_cut(x0, y0, sx, sy, rho, c):
    """What a fillet of radius rho removes at the vertical edge (x0, y0) of a block; (sx, sy)
    point from the edge into the block."""
    xa, xb = sorted((x0, x0 + sx * rho))
    ya, yb = sorted((y0, y0 + sy * rho))
    return S.diff(S.box((xa, ya, 0), (xb, yb, c)), S.cyl(rho, c, base=(x0 + sx * rho, y0 + sy * rho, 0)))


# =====================================================================================
# Blends
# =====================================================================================

@family("blend.fillet_edges", "blend", ["a", "b", "c", "rho"],
        [dict(BLOCK, k=1, rho="5"), dict(BLOCK, k=2, rho="5"), dict(BLOCK, k=4, rho="5"),
         dict(BLOCK, k=1, rho="0.001", _scales=SMALL), dict(BLOCK, k=4, rho="19")]
        # at size 0.01 the rung 0.01 short of the limit (radius 0.2) is radius 0.19, the build
        # of the radius-19 design at that size: those items were removed in 0.7.0
        + [dict(c, _deep_scales=["1", "1000"]) if c["eps"] == "0.01" else c for c in limit_ladder(dict(BLOCK, k=4))]
        + limit_ladder(dict(BLOCK, k=1), values=["0.01", "0.00001", "0", "-0.01"]),
        "Rounds on k vertical edges of a block. The eps cases bring the radius to the largest "
        "one that fits: with 4 edges the two end faces of the block's short side shrink to "
        "nothing and the rounds meet in a tangent line; with 1 edge the round uses up a whole face.")
def blend_fillet_edges(a, b, c, k, rho=None, eps=None):
    limit = {1: min(a, b), 2: min(a / 2, b), 4: min(a, b) / 2}[k]
    corners = [(a, b, -1, -1), (0, b, 1, -1), (0, 0, 1, 1), (a, 0, -1, 1)][:k]
    params = dict(a=a, b=b, c=c, k=k)
    if eps is None:
        params["rho"] = rho
        eps = limit - rho
    else:
        params["eps"] = eps
        rho = limit - eps
    v0 = a * b * c
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "fillet", "body": "A", "r": D(rho),
              "edges": [pick((x, y, c / 2), min(a, b, c / 2)) for x, y, _, _ in corners]}]
    text = ("A %s x %s x %s block with %s rounded to radius %s: the largest radius that fits is %s."
            % (fmt(a), fmt(b), fmt(c),
               {1: "the vertical edge at (%s, %s)" % (fmt(a), fmt(b)),
                2: "the two vertical edges of the face Y = %s" % fmt(b), 4: "all four vertical edges"}[k],
               fmt(rho), fmt(limit)))
    if eps < 0 and -eps > TAU:
        return Core("blend.fillet_edges", "blend", params, text, build, "convention",
                    stages=[v0, None], traps={"noop": v0})
    r = rho if eps >= 0 else limit      # just past the limit, the acceptable body is the one at the limit
    removed = k * (1 - PI / 4) * r * r * c
    v = v0 - removed
    area = box_area(a, b, c) - k * (2 * r * c) + k * (PI / 2) * r * c - 2 * k * (1 - PI / 4) * r * r
    each = [_corner_cut(x, y, sx, sy, r, c) for x, y, sx, sy in corners]
    cuts = S.union(*each)
    klass = "degenerate" if eps == 0 else "subtol" if abs(eps) <= TAU else "regular"
    return Core("blend.fillet_edges", "blend", params, text, build, klass,
                ref=S.diff(S.box((0, 0, 0), (a, b, c)), cuts), volume=v, area=area,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"noop": v0},
                deltas=[("round %d" % i, e, (1 - PI / 4) * r * r * c) for i, e in enumerate(each)])


def _edge_mids(a, b, c):
    out = []
    for y in (0, b):
        for z in (0, c):
            out.append((a / 2, y, z))
    for x in (0, a):
        for z in (0, c):
            out.append((x, b / 2, z))
    for x in (0, a):
        for y in (0, b):
            out.append((x, y, c / 2))
    return out


@family("blend.fillet_all", "blend", ["a", "b", "c", "rho"],
        [dict(BLOCK, rho="3"), dict(a="20", b="20", c="20", rho="6"), dict(BLOCK, rho="0.002", _scales=SMALL)]
        + limit_ladder(dict(a="20", b="20", c="20"), values=["0.01", "0.00001", "0", "-0.01"])
        + limit_ladder(dict(BLOCK), values=["0.01", "0.00001", "0"]),
        "All twelve edges of a block rounded with one radius, so each corner becomes an eighth "
        "of a sphere. At the largest radius a cube turns into a sphere, and a block's two "
        "largest faces shrink to nothing.")
def blend_fillet_all(a, b, c, rho=None, eps=None):
    limit = min(a, b, c) / 2
    params = dict(a=a, b=b, c=c)
    if eps is None:
        params["rho"] = rho
        eps = limit - rho
    else:
        params["eps"] = eps
        rho = limit - eps
    v0 = a * b * c
    m = min(a, b, c) / 2
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "fillet", "body": "A", "r": D(rho), "edges": [pick(p, m) for p in _edge_mids(a, b, c)]}]
    text = ("A %s x %s x %s block with all twelve edges rounded to radius %s: the largest radius "
            "that fits is %s." % (fmt(a), fmt(b), fmt(c), fmt(rho), fmt(limit)))
    if eps < 0 and -eps > TAU:
        return Core("blend.fillet_all", "blend", params, text, build, "invalid", stages=[v0, None],
                    traps={"noop": v0})
    r = rho if eps >= 0 else limit
    x, y, z = a - 2 * r, b - 2 * r, c - 2 * r
    v = x * y * z + 2 * r * (x * y + y * z + z * x) + PI * r * r * (x + y + z) + PI * r ** 3 * 4 / 3
    area = 2 * (x * y + y * z + z * x) + 2 * PI * r * (x + y + z) + 4 * PI * r * r
    klass = "degenerate" if eps == 0 else "subtol" if abs(eps) <= TAU else "regular"
    return Core("blend.fillet_all", "blend", params, text, build, klass,
                ref=S.rbox((r, r, r), (a - r, b - r, c - r), r), volume=v, area=area,
                centroid=(a / 2, b / 2, c / 2), bbox=((0, 0, 0), (a, b, c)), stages=[v0, v],
                traps={"noop": v0})


@family("blend.fillet_rim", "blend", ["r", "h", "rho"],
        [dict(r="10", h="30", rho="2"), dict(r="10", h="30", rho="7"), dict(r="10", h="4", rho="2")]
        + limit_ladder(dict(r="10", h="30"), values=["0.01", "0.00001", "0", "-0.01"]),
        "The top rim of a cylinder rounded: the blend is a piece of a torus. At the largest "
        "radius the top face shrinks to a point and the top becomes a dome.")
def blend_fillet_rim(r, h, rho=None, eps=None):
    limit = min(r, h)
    params = dict(r=r, h=h)
    if eps is None:
        params["rho"] = rho
        eps = limit - rho
    else:
        params["eps"] = eps
        rho = limit - eps
    v0 = PI * r * r * h
    build = [cyl_step("A", (0, 0, 0), r, h),
             {"op": "fillet", "body": "A", "r": D(rho), "edges": [pick((r * Q(3, 5), r * Q(4, 5), h), h)]}]
    text = ("A cylinder of radius %s and height %s along Z with its top rim rounded to radius %s: "
            "the largest radius that fits is %s." % (fmt(r), fmt(h), fmt(rho), fmt(limit)))
    if eps < 0 and -eps > TAU:
        return Core("blend.fillet_rim", "blend", params, text, build, "invalid", stages=[v0, None],
                    traps={"noop": v0})
    p = rho if eps >= 0 else limit
    # the ring removed: a square corner of side p less a quarter disc, turned about the axis
    removed = 2 * PI * (p * p * (r - p / 2) - PI * p * p * (r - p) / 4 - p ** 3 / 3)
    v = v0 - removed
    area = (2 * PI * r * (h - p) + PI * r * r + PI * (r - p) ** 2 + PI * PI * p * (r - p) + 2 * PI * p * p)
    parts = [S.cyl(r, h - p)] if h > p else []
    if r > p:
        parts.append(S.cyl(r - p, h))
        parts.append(S.torus(r - p, p, (0, 0, h - p)))
    else:
        parts.append(S.sphere(p, (0, 0, h - p)))
    top = S.inter(S.union(*parts), S.half((0, 0, -1), 0))
    klass = "degenerate" if eps == 0 else "subtol" if abs(eps) <= TAU else "regular"
    return Core("blend.fillet_rim", "blend", params, text, build, klass, ref=top, volume=v, area=area,
                bbox=((-r, -r, 0), (r, r, h)), stages=[v0, v], traps={"noop": v0})


@family("blend.chamfer_edge", "blend", ["a", "b", "c", "d1", "d2"],
        [dict(BLOCK, d1="5", d2="5"), dict(BLOCK, d1="3", d2="4"), dict(BLOCK, d1="12", d2="5"),
         dict(BLOCK, d1="0.001", d2="0.001", _scales=SMALL),
         # 0.7.0: a chamfer that leaves 1 of one face and 5 of the other on a low long block,
         # and a narrow one on a tall square column
         dict(a="20", b="80", c="10", d1="19", d2="75", _since="0.7.0"),
         dict(a="30", b="30", c="60", d1="0.5", d2="7", _since="0.7.0")],
        "A chamfer on one vertical edge, with equal and unequal setbacks. d1 is measured on "
        "the face Y = b and d2 on the face X = a; a program that swaps them gets the volume "
        "right and the centre of mass wrong.")
def blend_chamfer_edge(a, b, c, d1, d2):
    v0 = a * b * c
    rem = d1 * d2 * c / 2
    v = v0 - rem
    area = box_area(a, b, c) - (d1 + d2) * c + sqrt(d1 * d1 + d2 * d2) * c - d1 * d2
    cen = ((v0 * a / 2 - rem * (a - d1 / 3)) / v, (v0 * b / 2 - rem * (b - d2 / 3)) / v, c / 2)
    blk = S.box((0, 0, 0), (a, b, c))
    # the cut plane passes through (a - d1, b) and (a, b - d2)
    keep = S.half((d2, d1, 0), d2 * a + d1 * b - d1 * d2)
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "chamfer", "body": "A", "d1": D(d1), "d2": D(d2),
              "edges": [pick((a, b, c / 2), min(a, b, c / 2))],
              "d1_face": pick((a / 2, b, c / 2), min(a, c) / 2)}]
    return Core("blend.chamfer_edge", "blend", dict(a=a, b=b, c=c, d1=d1, d2=d2),
                "A %s x %s x %s block with the vertical edge at (%s, %s) chamfered: %s back along the "
                "face Y = %s and %s back along the face X = %s."
                % (fmt(a), fmt(b), fmt(c), fmt(a), fmt(b), fmt(d1), fmt(b), fmt(d2), fmt(a)),
                build, ref=S.inter(blk, keep), volume=v, area=area, centroid=cen,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"noop": v0},
                deltas=[("chamfer", S.diff(blk, keep), rem, ((a - d1, b - d2, 0), (a, b, c)))])


@family("blend.chamfer_rim", "blend", ["r", "h", "d"],
        [dict(r="10", h="30", d="2"), dict(r="10", h="30", d="9.99"),
         # 0.7.0: a flat disc, a thin rod, and a short wide drum chamfered nearly to its bottom
         dict(r="30", h="4", d="3", _since="0.7.0"), dict(r="2", h="50", d="1.5", _since="0.7.0"),
         dict(r="12", h="5", d="4.8", _since="0.7.0")],
        "The top rim of a cylinder chamfered: the new face is a piece of a cone.")
def blend_chamfer_rim(r, h, d):
    v0 = PI * r * r * h
    v = v0 - PI * d * d * (r - d / 3)
    area = 2 * PI * r * (h - d) + PI * r * r + PI * (r - d) ** 2 + PI * (2 * r - d) * d * sqrt(2)
    return Core("blend.chamfer_rim", "blend", dict(r=r, h=h, d=d),
                "A cylinder of radius %s and height %s along Z with its top rim chamfered %s by %s."
                % (fmt(r), fmt(h), fmt(d), fmt(d)),
                [cyl_step("A", (0, 0, 0), r, h),
                 {"op": "chamfer", "body": "A", "d1": D(d), "d2": D(d),
                  "edges": [pick((r * Q(3, 5), r * Q(4, 5), h), h)]}],
                ref=S.union(S.cyl(r, h - d), S.cone(r, r - d, d, base=(0, 0, h - d))), volume=v, area=area,
                bbox=((-r, -r, 0), (r, r, h)), stages=[v0, v], traps={"noop": v0})


# =====================================================================================
# Shell and offset
# =====================================================================================

@family("offset.shell_box", "offset", ["a", "b", "c", "t"],
        [dict(BLOCK, open="none", t="2"), dict(BLOCK, open="top", t="2"), dict(BLOCK, open="top", t="0.001", _scales=SMALL),
         dict(BLOCK, open="none", t="12")]
        + limit_ladder(dict(BLOCK, open="none"), values=["0.01", "0.00001", "0.000005", "0", "-0.01"])
        + limit_ladder(dict(BLOCK, open="top"), values=["0.01", "0.000005", "0"]),
        "A block hollowed to walls t thick, closed or with the top face removed. The eps cases "
        "bring t to the value where the inner faces meet: the cavity is 2 eps wide.")
def offset_shell_box(a, b, c, open, t=None, eps=None):
    limit = min(a, b, c) / 2 if open == "none" else min(a / 2, b / 2, c)
    params = dict(a=a, b=b, c=c, open=open)
    if eps is None:
        params["t"] = t
        eps = limit - t
    else:
        params["eps"] = eps
        t = limit - eps
    v0 = a * b * c
    faces = [] if open == "none" else [pick((a / 2, b / 2, c), min(a, b) / 2)]
    build = [box_step("A", (0, 0, 0), (a, b, c)), {"op": "shell", "body": "A", "t": D(t), "open": faces}]
    text = ("A %s x %s x %s block hollowed to walls %s thick, %s. Walls of %s would close the cavity."
            % (fmt(a), fmt(b), fmt(c), fmt(t),
               "with no face removed, so the cavity is sealed inside" if open == "none" else "with the top face removed",
               fmt(limit)))
    if eps <= 0:
        return Core("offset.shell_box", "offset", params, text, build, "invalid", stages=[v0, None],
                    traps={"noop": v0})
    x, y = a - 2 * t, b - 2 * t
    z = c - 2 * t if open == "none" else c - t
    v = v0 - x * y * z
    if open == "none":
        area = box_area(a, b, c) + box_area(x, y, z)
        inner = S.box((t, t, t), (a - t, b - t, c - t))
    else:
        area = box_area(a, b, c) - a * b + (a * b - x * y) + 2 * (x + y) * z + x * y
        inner = S.box((t, t, t), (a - t, b - t, c))
    width = min(x, y, z)
    klass = "subtol" if width <= TAU else "regular"
    return Core("offset.shell_box", "offset", params, text, build, klass,
                ref=S.diff(S.box((0, 0, 0), (a, b, c)), inner), volume=v, area=area,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"noop": v0},
                deltas=[("cavity", inner, x * y * z)], numeric=False)


@family("offset.shell_sphere", "offset", ["R", "t"],
        [dict(R="10", t="1"), dict(R="10", t="9.99")] + limit_ladder(dict(R="10"), values=["0.000005", "0"])
        # 0.7.0: a wall half the radius, and a skin a thousandth of it
        + [dict(R="8", t="4", _since="0.7.0"), dict(R="50", t="0.05", _since="0.7.0")],
        "A sphere hollowed with no face removed: a sealed spherical cavity.")
def offset_shell_sphere(R, t=None, eps=None):
    params = dict(R=R)
    if eps is None:
        params["t"] = t
        eps = R - t
    else:
        params["eps"] = eps
        t = R - eps
    v0 = PI * R ** 3 * 4 / 3
    build = [sphere_step("A", (0, 0, 0), R), {"op": "shell", "body": "A", "t": D(t), "open": []}]
    text = "A sphere of radius %s hollowed to a wall %s thick, with no face removed." % (fmt(R), fmt(t))
    if eps <= 0:
        return Core("offset.shell_sphere", "offset", params, text, build, "invalid", stages=[v0, None],
                    traps={"noop": v0})
    ri = R - t
    v = v0 - PI * ri ** 3 * 4 / 3
    return Core("offset.shell_sphere", "offset", params, text, build, "subtol" if 2 * ri <= TAU else "regular",
                ref=S.diff(S.sphere(R), S.sphere(ri)), volume=v, area=4 * PI * (R * R + ri * ri),
                centroid=(0, 0, 0), bbox=((-R, -R, -R), (R, R, R)), stages=[v0, v], traps={"noop": v0},
                deltas=[("cavity", S.sphere(ri), PI * ri ** 3 * 4 / 3)] if ri * 100 >= R else [],
                numeric=False)


@family("offset.shell_cylinder", "offset", ["r", "h", "t"],
        [dict(r="10", h="30", t="1"), dict(r="10", h="30", t="0.01"), dict(r="10", h="2", t="1.5"),
         # 0.7.0: a deep narrow cup, and a wide dish 2 deep with walls 4 thick
         dict(r="3", h="60", t="0.5", _since="0.7.0"), dict(r="40", h="6", t="4", _since="0.7.0")],
        "A cylinder hollowed with its top face removed: a cup.")
def offset_shell_cylinder(r, h, t):
    v0 = PI * r * r * h
    ri = r - t
    v = v0 - PI * ri * ri * (h - t)
    area = (2 * PI * r * h + PI * r * r + PI * (r * r - ri * ri) + 2 * PI * ri * (h - t) + PI * ri * ri)
    return Core("offset.shell_cylinder", "offset", dict(r=r, h=h, t=t),
                "A cylinder of radius %s and height %s along Z hollowed to walls %s thick with its top "
                "face removed." % (fmt(r), fmt(h), fmt(t)),
                [cyl_step("A", (0, 0, 0), r, h),
                 {"op": "shell", "body": "A", "t": D(t), "open": [pick((0, 0, h), min(r, h))]}],
                ref=S.diff(S.cyl(r, h), S.cyl(ri, h - t, base=(0, 0, t))), volume=v, area=area,
                bbox=((-r, -r, 0), (r, r, h)), stages=[v0, v], traps={"noop": v0},
                deltas=[("cavity", S.cyl(ri, h - t, base=(0, 0, t)), PI * ri * ri * (h - t))],
                numeric=False)


@family("offset.face", "offset", ["a", "b", "c", "d"],
        [dict(BLOCK, d="5"), dict(BLOCK, d="-5"), dict(BLOCK, d="0.00002"), dict(BLOCK, d="-0.00002")]
        + limit_ladder(dict(BLOCK), values=["0.01", "0.00001", "0", "-0.01"]),
        "The top face of a block moved along its normal by d. The eps cases move it down to "
        "eps above the bottom face: at eps = 0 nothing is left.")
def offset_face(a, b, c, d=None, eps=None):
    params = dict(a=a, b=b, c=c)
    if eps is None:
        params["d"] = d
        eps = c + d
    else:
        params["eps"] = eps
        d = eps - c
    v0 = a * b * c
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "offset_face", "body": "A", "d": D(d), "face": pick((a / 2, b / 2, c), min(a, b) / 2)}]
    text = ("A %s x %s x %s block with its top face moved %s along its outward normal (down, if "
            "negative), leaving a block %s high." % (fmt(a), fmt(b), fmt(c), fmt(d), fmt(eps)))
    if eps < 0:
        return Core("offset.face", "offset", params, text, build, "invalid", stages=[v0, None], traps={"noop": v0})
    if eps == 0:
        return Core("offset.face", "offset", params, text, build, "empty", stages=[v0, None], traps={"noop": v0})
    v = a * b * eps
    return Core("offset.face", "offset", params, text, build, "subtol" if eps <= TAU else "regular",
                ref=S.box((0, 0, 0), (a, b, eps)), volume=v, area=box_area(a, b, eps),
                centroid=(a / 2, b / 2, eps / 2), bbox=((0, 0, 0), (a, b, eps)), stages=[v0, v],
                traps={"noop": v0})


# =====================================================================================
# Draft
# =====================================================================================

@family("draft.box", "draft", ["a", "b", "c"],
        [dict(BLOCK, s="0.05"), dict(BLOCK, s="0.2"), dict(a="30", b="30", c="20", s="0.75"),
         dict(BLOCK, w="0.01", _scales=["1"]), dict(BLOCK, w="0.00002"), dict(BLOCK, w="0.00001"),
         dict(BLOCK, w="0"), dict(BLOCK, w="-0.01", _scales=["1"])],
        "The four sides of a block drafted about the bottom face with slope s (the tangent of "
        "the draft angle), leaning inward going up. The w cases choose the slope that leaves "
        "the top face w wide: at w = 0 it shrinks to a ridge line, and at a = b to an apex.")
def draft_box(a, b, c, s=None, w=None):
    params = dict(a=a, b=b, c=c)
    if w is None:
        params["s"] = s
        w = min(a, b) - 2 * s * c
    else:
        params["w"] = w
        s = (min(a, b) - w) / (2 * c)
    v0 = a * b * c
    sides = [(0, b / 2, c / 2), (a, b / 2, c / 2), (a / 2, 0, c / 2), (a / 2, b, c / 2)]
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "draft", "body": "A", "slope": D(s), "neutral": plane((0, 0, 0), (0, 0, 1)),
              "faces": [pick(p, min(a, b, c) / 2) for p in sides]}]
    text = ("A %s x %s x %s block with its four side faces drafted about the bottom face, each "
            "leaning inward by %s per unit of height, so the top face is %s x %s."
            % (fmt(a), fmt(b), fmt(c), fmt(s), fmt(a - 2 * s * c), fmt(b - 2 * s * c)))
    if w < 0:
        # the opposite faces cross below the top face. Cutting the block with the four tilted
        # planes still gives a solid (a roof), but whether a draft may consume the top face
        # is a convention, so this case is recorded and not scored.
        return Core("draft.box", "draft", params, text, build, "convention", stages=[v0, None], traps={"noop": v0})
    at, bt = a - 2 * s * c, b - 2 * s * c
    v = c * (a * b - s * c * (a + b) + s * s * c * c * 4 / 3)
    area = a * b + at * bt + (a + at + b + bt) * c * sqrt(1 + s * s)
    ref = S.inter(S.box((0, 0, 0), (a, b, c)), S.half((-1, 0, s), 0), S.half((1, 0, s), a),
                  S.half((0, -1, s), 0), S.half((0, 1, s), b))
    klass = "degenerate" if w == 0 else "subtol" if w <= TAU else "regular"
    return Core("draft.box", "draft", params, text, build, klass, ref=ref, volume=v, area=area,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"noop": v0})


# =====================================================================================
# Patterns, mirror, split
# =====================================================================================

@family("pattern.linear", "pattern", ["a", "b", "c", "r"],
        [dict(a="120", b="40", c="10", r="4", n=5, e="12", _scales=["1"]),
         dict(a="120", b="40", c="10", r="4", n=5, e="-3", _scales=["1"])]
        + ladder(dict(a="120", b="40", c="10", r="4", n=5), "e",
                 ["-0.01", "-0.00002", "-0.00001", "0", "0.00001", "0.00002", "0.01"]),
        "A row of n through holes made by patterning one hole; e is the gap between "
        "neighbours. e = 0: the holes touch along lines; e < 0: they merge into one slot.")
def pattern_linear(a, b, c, r, n, e):
    p = 2 * r + e
    x0 = (a - (n - 1) * p) / 2
    if x0 <= r or p <= r:
        raise ValueError("the row does not fit")
    v0 = a * b * c
    removed = n * PI * r * r - (n - 1) * lens2d(r, p)
    v = v0 - removed * c
    if e >= 0:
        area = box_area(a, b, c) - 2 * n * PI * r * r + 2 * n * PI * r * c
    else:
        area = box_area(a, b, c) - 2 * removed + c * (n * 2 * PI * r - (n - 1) * 4 * r * acos(p / (2 * r)))
    blk = S.box((0, 0, 0), (a, b, c))
    holes = S.union(*[S.cyl(r, c, base=(x0 + i * p, b / 2, 0)) for i in range(n)])
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             cyl_step("H", (x0, b / 2, 0), r, c, mode="cut", target="A"),
             {"op": "pattern_linear", "feature": "H", "dir": P(1, 0, 0), "count": n, "pitch": D(p)}]
    text = ("A %s x %s x %s plate with a row of %d through holes of radius %s along X, %s apart "
            "centre to centre, starting at X = %s, Y = %s: made as one hole and a linear pattern. "
            % (fmt(a), fmt(b), fmt(c), n, fmt(r), fmt(p), fmt(x0), fmt(b / 2)))
    text += ("Neighbours are %s apart." % fmt(e) if e > 0 else "Neighbours touch along a line." if e == 0
             else "Neighbours overlap by %s." % fmt(-e))
    return Core("pattern.linear", "pattern", dict(a=a, b=b, c=c, r=r, n=n, e=e), text, build,
                gap_class(e, "nonmanifold"), ref=S.diff(blk, holes), volume=v, area=area,
                centroid=(a / 2, b / 2, c / 2), bbox=((0, 0, 0), (a, b, c)),
                stages=[v0, v0 - PI * r * r * c, v], traps={"noop": v0 - PI * r * r * c})


@family("pattern.circular", "pattern", ["R", "c", "r", "Rc"],
        [dict(R="50", c="10", r="2", Rc="35", n=4), dict(R="50", c="10", r="2", Rc="35", n=16),
         dict(R="50", c="10", r="1", Rc="35", n=64, _scales=["1"]),
         # 0.7.0: three wide holes at 120 degrees; twelve holes with webs 0.42 wide between them
         dict(R="30", c="8", r="6", Rc="18", n=3, _since="0.7.0"),
         dict(R="40", c="5", r="6", Rc="24", n=12, _since="0.7.0")],
        "A ring of n through holes in a disc, made by patterning one hole about the axis. The "
        "three sizes also show how build time grows with the count.")
def pattern_circular(R, c, r, Rc, n):
    # neighbours must be apart: 2 Rc sin(pi/n) > 2 r. sin x >= x - x^3/6, pi between 157/50 and 22/7.
    lo = Q(157, 50) / n - (Q(22, 7) / n) ** 3 / 6
    if not (Rc * lo > r and Rc + r < R):
        raise ValueError("the ring does not fit")
    v0 = PI * R * R * c
    v = v0 - n * PI * r * r * c
    ref = None
    if n == 4:
        ref = S.diff(S.cyl(R, c), S.union(*[S.cyl(r, c, base=p) for p in
                                           ((Rc, 0, 0), (-Rc, 0, 0), (0, Rc, 0), (0, -Rc, 0))]))
    return Core("pattern.circular", "pattern", dict(R=R, c=c, r=r, Rc=Rc, n=n),
                "A disc of radius %s and thickness %s about Z with %d through holes of radius %s on a "
                "circle of radius %s: made as one hole at (%s, 0) and a circular pattern about Z."
                % (fmt(R), fmt(c), n, fmt(r), fmt(Rc), fmt(Rc)),
                [cyl_step("A", (0, 0, 0), R, c), cyl_step("H", (Rc, 0, 0), r, c, mode="cut", target="A"),
                 {"op": "pattern_circular", "feature": "H", "count": n,
                  "axis": {"point": P(0, 0, 0), "dir": P(0, 0, 1)}}],
                ref=ref, volume=v, area=2 * PI * R * R + 2 * PI * R * c - 2 * n * PI * r * r + 2 * n * PI * r * c,
                centroid=(0, 0, c / 2), bbox=((-R, -R, 0), (R, R, c)),
                stages=[v0, v0 - PI * r * r * c, v], traps={"noop": v0 - PI * r * r * c})


@family("pattern.mirror", "pattern", ["a", "b", "c"],
        ladder(dict(BLOCK), "g", ["-15", "-0.01", "-0.00001", "0", "0.00001", "0.01"]),
        "A block mirrored across a plane g away from its face and joined to its mirror image. "
        "g = 0: the two meet face to face; g < 0: they overlap; g > 0: they are apart.")
def pattern_mirror(a, b, c, g):
    v0 = a * b * c
    A = S.box((0, 0, 0), (a, b, c))
    B = S.box((-2 * g - a, 0, 0), (-2 * g, b, c))
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "mirror", "body": "A", "plane": plane((-g, 0, 0), (1, 0, 0)), "join": True}]
    params = dict(a=a, b=b, c=c, g=g)
    text = ("A %s x %s x %s block mirrored across the plane X = %s and joined to its mirror image."
            % (fmt(a), fmt(b), fmt(c), fmt(-g)))
    if g > 0:
        klass = "subtol" if g <= TAU else "convention"
        return Core("pattern.mirror", "pattern", params, text, build, klass, ref=S.union(A, B), volume=2 * v0,
                    area=2 * box_area(a, b, c), bodies=2, stages=[v0, 2 * v0],
                    alts={"snapped": {"bodies": 1, "volume": 2 * v0}} if klass == "subtol" else {})
    L = 2 * (a + g)
    return Core("pattern.mirror", "pattern", params, text, build, gap_class(g, "regular"), ref=S.union(A, B),
                volume=L * b * c, area=box_area(L, b, c), centroid=(-g, b / 2, c / 2),
                bbox=((-2 * g - a, 0, 0), (a, b, c)), stages=[v0, L * b * c], traps={"noop": v0})


@family("pattern.split", "pattern", ["a", "b", "c"],
        [dict(BLOCK, eps="12.5", _scales=["1"]), dict(BLOCK, eps="0.01", _scales=["1"]),
         dict(BLOCK, eps="0.00002"), dict(BLOCK, eps="0.00001"), dict(BLOCK, eps="0"),
         dict(BLOCK, eps="-0.01", _scales=["1"])],
        "A block split by a horizontal plane eps below its top face, keeping both pieces. "
        "At eps = 0 the plane lies in the face and there is nothing to split.")
def pattern_split(a, b, c, eps):
    v0 = a * b * c
    z0 = c - eps
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             {"op": "split", "body": "A", "plane": plane((0, 0, z0), (0, 0, 1))}]
    params = dict(a=a, b=b, c=c, eps=eps)
    text = "A %s x %s x %s block split by the plane Z = %s, keeping both pieces." % (fmt(a), fmt(b), fmt(c), fmt(z0))
    if eps <= 0:
        return Core("pattern.split", "pattern", params, text, build, "convention", ref=S.box((0, 0, 0), (a, b, c)),
                    volume=v0, area=box_area(a, b, c), stages=[v0, None])
    klass = "subtol" if eps <= TAU else "regular"
    return Core("pattern.split", "pattern", params, text, build, klass, ref=S.box((0, 0, 0), (a, b, c)),
                volume=v0, area=box_area(a, b, c) + 2 * a * b, bodies=2, centroid=(a / 2, b / 2, c / 2),
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v0],
                alts={"snapped": {"bodies": 1, "volume": v0}} if klass == "subtol" else {})


# =====================================================================================
# Inputs that must be refused, and results that are empty
# =====================================================================================

def _invalid_cases():
    return [dict(kind=k, _scales=["1"]) for k in (
        "box_zero", "box_negative", "cylinder_zero_radius", "cylinder_zero_height",
        "cylinder_negative_radius", "sphere_zero", "cone_zero", "torus_zero_tube",
        "fillet_zero", "fillet_negative", "chamfer_zero", "shell_zero",
        "cut_everything", "intersect_apart")] + [dict(kind=k, _scales=["1"], _since="0.7.0") for k in REFUSE_ADDED]


# 0.7.0: a round wider than the faces beside its edge (a convention: a program may build the
# round cut off where the narrower face ends, and two do, to the same volume), walls thicker than half the block, a
# negative radius on a sphere and on a cone's end, a sphere that touches the block at one
# point, and a cylinder of negative height (a convention: some programs build it the other way)
REFUSE_ADDED = ["fillet_too_big", "shell_too_thick", "sphere_negative", "cone_negative_radius", "intersect_touching",
                "cylinder_negative_height"]


@family("refuse.input", "validation", [], _invalid_cases(),
        "Requests with no solid answer. A size of zero or below, a round of radius zero, a "
        "wall of thickness zero: the program has to say no. Building anything, or reporting "
        "success and changing nothing, is the failure.")
def refuse_input(kind):
    a, b, c = Q(60), Q(40), Q(25)
    v0 = a * b * c
    blk = box_step("A", (0, 0, 0), (a, b, c))
    edge = [pick((a, b, c / 2), c / 2)]
    table = {
        "box_zero": ("A 60 x 40 x 0 block.", [box_step("A", (0, 0, 0), (a, b, 0))], "invalid"),
        "box_negative": ("A 60 x 40 x -25 block.", [box_step("A", (0, 0, 0), (a, b, -c))], "convention"),
        "cylinder_zero_radius": ("A cylinder of radius 0 and height 20.", [cyl_step("A", (0, 0, 0), 0, 20)], "invalid"),
        "cylinder_zero_height": ("A cylinder of radius 5 and height 0.", [cyl_step("A", (0, 0, 0), 5, 0)], "invalid"),
        "cylinder_negative_radius": ("A cylinder of radius -5 and height 20.", [cyl_step("A", (0, 0, 0), -5, 20)], "invalid"),
        "sphere_zero": ("A sphere of radius 0.", [sphere_step("A", (0, 0, 0), 0)], "invalid"),
        "cone_zero": ("A cone with radius 0 at both ends and height 10.", [cone_step("A", (0, 0, 0), 0, 0, 10)], "invalid"),
        "torus_zero_tube": ("A torus with centre-circle radius 30 and tube radius 0.", [torus_step("A", (0, 0, 0), 30, 0)], "invalid"),
        "fillet_zero": ("A 60 x 40 x 25 block with one vertical edge rounded to radius 0.",
                        [blk, {"op": "fillet", "body": "A", "r": "0", "edges": edge}], "invalid"),
        "fillet_negative": ("A 60 x 40 x 25 block with one vertical edge rounded to radius -2.",
                            [blk, {"op": "fillet", "body": "A", "r": "-2", "edges": edge}], "invalid"),
        "chamfer_zero": ("A 60 x 40 x 25 block with one vertical edge chamfered 0 by 0.",
                         [blk, {"op": "chamfer", "body": "A", "d1": "0", "d2": "0", "edges": edge}], "invalid"),
        "shell_zero": ("A 60 x 40 x 25 block hollowed to walls 0 thick with the top face removed.",
                       [blk, {"op": "shell", "body": "A", "t": "0", "open": [pick((a / 2, b / 2, c), b / 2)]}], "invalid"),
        "cut_everything": ("A 60 x 40 x 25 block with a larger block cut from it, which removes all of it.",
                           [blk, box_step("K", (-1, -1, -1), (a + 2, b + 2, c + 2), mode="cut", target="A")], "empty"),
        "intersect_apart": ("A 60 x 40 x 25 block intersected with a sphere of radius 5 at (200, 0, 0), which it does not meet.",
                            [blk, sphere_step("K", (200, 0, 0), 5, mode="intersect", target="A")], "empty"),
        "fillet_too_big": ("A 60 x 40 x 25 block with one vertical edge rounded to radius 50, wider than the 40 wide face "
                           "beside it.", [blk, {"op": "fillet", "body": "A", "r": "50", "edges": edge}], "convention"),
        "shell_too_thick": ("A 60 x 40 x 25 block hollowed to walls 25 thick with the top face removed: two walls 25 "
                            "thick do not fit in its width of 40.",
                            [blk, {"op": "shell", "body": "A", "t": "25", "open": [pick((a / 2, b / 2, c), b / 2)]}],
                            "invalid"),
        "sphere_negative": ("A sphere of radius -5.", [sphere_step("A", (0, 0, 0), -5)], "invalid"),
        "cone_negative_radius": ("A cone with radius -3 at its base, 5 at its top and height 10.",
                                 [cone_step("A", (0, 0, 0), -3, 5, 10)], "invalid"),
        "intersect_touching": ("A 60 x 40 x 25 block intersected with a sphere of radius 5 at (65, 20, 12.5), which "
                               "touches it only at the point (60, 20, 12.5).",
                               [blk, sphere_step("K", (a + 5, b / 2, c / 2), 5, mode="intersect", target="A")], "empty"),
        "cylinder_negative_height": ("A cylinder of radius 5 and height -20.", [cyl_step("A", (0, 0, 0), 5, -20)],
                                     "convention"),
    }
    text, build, klass = table[kind]
    stages = [None] if len(build) == 1 else [v0, None]
    traps = {"noop": v0} if len(build) == 2 else {}
    return Core("refuse.input", "validation", dict(kind=kind), text, build, klass, stages=stages, traps=traps)
