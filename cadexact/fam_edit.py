"""Features and direct edits a program offers beyond the booleans: the hole command,
stretching a body by a different factor along each axis, cutting off a corner, deleting a
feature's faces, moving a face, and writing a body to a file and reading it back.

A hole command is one request for a bore with its counterbore, countersink or drill point;
its limits are the ones where part of that shape has no length left. A stretch turns every
sphere, cylinder, cone and torus into a surface that is none of those. Deleting a face
asks the program to close the gap with the faces around it, and moving a face to carry
its neighbours along: both have one right answer when it exists, and it is a body the
corpus already knows. docs/DERIVATIONS.md has each formula.
"""
from . import solid as S
from .exact import PI, sqrt, acos, asin
from .item import Core, D, P, TAU, pick
from .fam_base import (family, box_step, cyl_step, sphere_step, cone_step, torus_step, box_area, segment, fmt,
                       ladder, gap_class, rational_sqrt, BLOCK)
from .fam_combo import rounded_volume, rounded_area


# =====================================================================================
# the hole command
# =====================================================================================

def hole_step(body, at, into, d, depth=None, kind="simple", tip="flat", **extra):
    """A hole of diameter d from the point `at` on a face, along `into`. depth None: through
    the body. kind counterbore takes cb_d and cb_depth; countersink takes cs_d, and its cone
    is 90 degrees across. tip "cone": a drill point 90 degrees across, below the depth."""
    st = {"op": "hole", "body": body, "at": {"point": P(*at)}, "dir": P(*into), "d": D(d),
          "depth": None if depth is None else D(depth), "kind": kind, "tip": tip}
    st.update({k: D(v) for k, v in extra.items()})
    return st


def _hole(a, b, c, r, depth=None, tip="flat", R=None, e=None, sink=False):
    """(volume removed, area change, reference solid of the tool) of a hole from the middle
    of the top of an a x b x c block: radius r, an optional counterbore of radius R and depth
    e, or a countersink from radius R."""
    cx, cy = a / 2, b / 2
    t = c if depth is None else depth
    vol = PI * r * r * t
    tool = [S.cyl(r, t, base=(cx, cy, c - t))]
    darea = 2 * PI * r * t - (2 * PI * r * r if depth is None else 0)      # wall; the two openings
    if tip == "cone":
        vol += PI * r ** 3 / 3
        tool.append(S.cone(0, r, r, base=(cx, cy, c - t - r)))
        darea += PI * r * r * sqrt(2) - PI * r * r
    if R is not None and sink:
        k = R - r                                   # the cone's depth
        vol += PI * k * (R * R + R * r + r * r) / 3 - PI * r * r * k
        tool.append(S.cone(r, R, k, base=(cx, cy, c - k)))
        darea += PI * (R + r) * k * sqrt(2) - 2 * PI * r * k - PI * (R * R - r * r)
    elif R is not None:
        vol += PI * (R * R - r * r) * e
        tool.append(S.cyl(R, e, base=(cx, cy, c - e)))
        darea += 2 * PI * R * e - 2 * PI * r * e
    return vol, darea, S.union(*tool) if len(tool) > 1 else tool[0]


def _hole_cases():
    out = [dict(BLOCK, kind="through", d="10", t="0", D2="0", e="0"),
           dict(BLOCK, kind="blind", d="10", t="12", D2="0", e="0"),
           dict(BLOCK, kind="drilled", d="10", t="12", D2="0", e="0"),
           dict(BLOCK, kind="counterbore", d="10", t="0", D2="16", e="5"),
           dict(BLOCK, kind="countersink", d="10", t="0", D2="16", e="0"),
           dict(BLOCK, kind="counterbore_blind", d="10", t="15", D2="16", e="5", _scales=["1"]),
           dict(BLOCK, kind="countersink_blind", d="10", t="15", D2="16", e="0", _scales=["1"]),
           # 0.7.0: a countersink 5 deep through a plate 6 thick, leaving 1 of straight bore
           dict(a="40", b="40", c="6", kind="countersink", d="6", t="0", D2="16", e="0", _since="0.7.0")]
    return out


@family("feature.hole", "feature", ["a", "b", "c", "d", "t", "D2", "e"], _hole_cases(),
        "The hole command, from the middle of a block's top face: through, blind with a flat "
        "bottom, blind with a 90 degree drill point, with a counterbore, and with a 90 degree "
        "countersink. One request for what would otherwise be two or three cuts.")
def feature_hole(a, b, c, kind, d, t, D2, e):
    r, R = d / 2, D2 / 2
    at, into = (a / 2, b / 2, c), (0, 0, -1)
    v0, area0 = a * b * c, box_area(a, b, c)
    head = "A %s x %s x %s block with a hole of diameter %s from the middle of its top face" % (
        fmt(a), fmt(b), fmt(c), fmt(d))
    if kind == "through":
        vol, da, tool = _hole(a, b, c, r)
        st, text = hole_step("A", at, into, d), head + ", through."
    elif kind == "blind":
        vol, da, tool = _hole(a, b, c, r, t)
        st, text = hole_step("A", at, into, d, t), head + ", %s deep with a flat bottom." % fmt(t)
    elif kind == "drilled":
        vol, da, tool = _hole(a, b, c, r, t, "cone")
        st = hole_step("A", at, into, d, t, tip="cone")
        text = head + ", %s deep to the shoulder of a 90 degree drill point." % fmt(t)
    elif kind.startswith("counterbore"):
        depth = t if kind.endswith("blind") else None
        vol, da, tool = _hole(a, b, c, r, depth, R=R, e=e)
        st = hole_step("A", at, into, d, depth, "counterbore", cb_d=D2, cb_depth=e)
        text = head + (", %s deep" % fmt(t) if depth else ", through") + (
            ", with a counterbore of diameter %s, %s deep." % (fmt(D2), fmt(e)))
    else:
        depth = t if kind.endswith("blind") else None
        vol, da, tool = _hole(a, b, c, r, depth, R=R, sink=True)
        st = hole_step("A", at, into, d, depth, "countersink", cs_d=D2)
        text = head + (", %s deep" % fmt(t) if depth else ", through") + (
            ", with a 90 degree countersink of diameter %s." % fmt(D2))
    v = v0 - vol
    return Core("feature.hole", "feature", dict(a=a, b=b, c=c, kind=kind, d=d, t=t, D2=D2, e=e), text,
                [box_step("A", (0, 0, 0), (a, b, c)), st], "regular",
                ref=S.diff(S.box((0, 0, 0), (a, b, c)), tool), volume=v, area=area0 + da,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"no_hole": v0})


LIMIT = ["-0.01", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


def _limit_cases():
    out = []
    for sweep in ("floor", "sink", "bore"):
        out += ladder(dict(BLOCK, sweep=sweep, d="10"), "g", LIMIT)
    return out


@family("feature.hole_limit", "feature", ["a", "b", "c", "d"], _limit_cases(),
        "The hole command at the three limits where part of the hole has no length left. "
        "floor: a blind hole that leaves a floor g thick (at 0 it is a through hole). sink: a "
        "countersink g wider in radius than the hole (at 0 there is no cone). bore: a "
        "counterbore that stops g above the bottom face (at 0 the narrow hole below it is "
        "gone). Below zero the request contradicts itself, except for the floor, where a "
        "depth past the bottom is a through hole.")
def feature_hole_limit(a, b, c, sweep, d, g):
    r = d / 2
    at, into = (a / 2, b / 2, c), (0, 0, -1)
    v0, area0 = a * b * c, box_area(a, b, c)
    blk = box_step("A", (0, 0, 0), (a, b, c))
    box = S.box((0, 0, 0), (a, b, c))
    params = dict(a=a, b=b, c=c, sweep=sweep, d=d, g=g)
    head = "A %s x %s x %s block with a hole of diameter %s from the middle of its top face" % (
        fmt(a), fmt(b), fmt(c), fmt(d))
    plain, plain_da, plain_tool = _hole(a, b, c, r)
    klass = "degenerate" if g == 0 else "subtol" if 0 < g <= TAU else "regular"
    alts = {}
    if sweep == "floor":
        st = hole_step("A", at, into, d, c - g)
        text = head + ", %s deep with a flat bottom: " % fmt(c - g)
        if g <= 0:
            vol, da, tool = plain, plain_da, plain_tool
            text += "the block's whole height." if g == 0 else "%s more than the block's height." % fmt(-g)
        else:
            vol, da, tool = _hole(a, b, c, r, c - g)
            text += "a floor %s thick is left." % fmt(g)
            if klass == "subtol":
                alts = {"snapped": {"bodies": 1, "volume": v0 - plain}}
    elif sweep == "sink":
        st = hole_step("A", at, into, d, None, "countersink", cs_d=d + 2 * g)
        text = head + ", through, with a 90 degree countersink of diameter %s" % fmt(d + 2 * g)
        if g < 0:
            return Core("feature.hole_limit", "feature", params, text + ", which is narrower than the hole.",
                        [blk, st], "convention", stages=[v0, None], traps={"no_hole": v0})
        text += ": the hole's own diameter." if g == 0 else ": %s wider in radius than the hole." % fmt(g)
        vol, da, tool = (plain, plain_da, plain_tool) if g == 0 else _hole(a, b, c, r, R=r + g, sink=True)
    else:
        R = r + 3 * r / 5
        st = hole_step("A", at, into, d, None, "counterbore", cb_d=2 * R, cb_depth=c - g)
        text = head + ", through, with a counterbore of diameter %s, %s deep" % (fmt(2 * R), fmt(c - g))
        if g < 0:
            return Core("feature.hole_limit", "feature", params, text + ", which is more than the block's height.",
                        [blk, st], "convention", stages=[v0, None], traps={"no_hole": v0})
        wide = _hole(a, b, c, R)
        if g == 0:
            vol, da, tool = wide
            text += ": the block's whole height."
        else:
            vol, da, tool = _hole(a, b, c, r, R=R, e=c - g)
            text += ": it stops %s above the bottom face." % fmt(g)
            if klass == "subtol":
                alts = {"snapped": {"bodies": 1, "volume": v0 - wide[0]}}
    v = v0 - vol
    return Core("feature.hole_limit", "feature", params, text, [blk, st], klass, ref=S.diff(box, tool),
                volume=v, area=area0 + da, bbox=((0, 0, 0), (a, b, c)), stages=[v0, v],
                traps={"no_hole": v0}, alts=alts)


# =====================================================================================
# a different factor along each axis
# =====================================================================================

def scale_step(bodies, factors, about=(0, 0, 0)):
    return {"op": "scale", "bodies": list(bodies), "factors": P(*factors), "about": {"point": P(*about)}}


def _scale_cases():
    rows = [("ball", "1", "1", "1.25"), ("ball", "2", "1", "1"), ("ball", "2", "1", "0.5"), ("ball", "1", "1", "0.01"),
            ("cyl", "1", "1", "3"), ("cyl", "2", "1", "1"), ("cone", "1", "1", "2"), ("cone", "2", "1", "1"),
            ("torus", "1", "1", "2"), ("torus", "2", "1", "1"), ("block", "2", "1", "0.5"), ("round", "2", "1", "1"),
            ("ball", "3", "3", "3")]
    out = [dict(shape=s, u="1", sx=x, sy=y, sz=z, cut="no") for s, x, y, z in rows]
    out += [dict(shape=s, u="1", sx=x, sy=y, sz=z, cut="half", _scales=["1"])
            for s, x, y, z in (("ball", "2", "1", "0.5"), ("torus", "1", "1", "2"), ("cyl", "2", "1", "1"))]
    for c in out[1:]:
        c.setdefault("_scales", ["1"])
    return out


@family("edit.scale", "edit", ["u"], _scale_cases(),
        "A body stretched by a different factor along each axis. The volume is the product of "
        "the factors times the old volume, whatever the body; but a stretched sphere is an "
        "ellipsoid, a stretched cylinder has an elliptical section, and a stretched torus is no "
        "torus, so the program must carry every face over to a more general surface. Three "
        "are then cut in half through their centre.")
def edit_scale(shape, u, sx, sy, sz, cut):
    f = (sx, sy, sz)
    k = sx * sy * sz
    big = sorted(f)[1] * sorted(f)[2]          # no area grows by more than the two largest factors
    cen = (0, 0, 0)
    area = None
    if shape == "ball":
        r = 10 * u
        step, node, v0, a0 = sphere_step("A", (0, 0, 0), r), S.sphere(r), 4 * PI * r ** 3 / 3, 4 * PI * r * r
        what = "A sphere of radius %s about the origin" % fmt(r)
        if sx == sy == sz:
            area = a0 * sx * sx
        elif sx == sy and sz > sx:
            # a prolate spheroid, semi-axes a, a, c
            a, c = r * sx, r * sz
            try:
                e = rational_sqrt(1 - a * a / (c * c))
                area = 2 * PI * a * a + 2 * PI * a * c * asin(e) / e
            except ValueError:
                pass                    # no closed form the corpus can write: a bound instead
    elif shape == "cyl":
        r, h = 10 * u, 20 * u
        step, node = cyl_step("A", (0, 0, -h / 2), r, h), S.cyl(r, h, base=(0, 0, -h / 2))
        v0, a0 = PI * r * r * h, 2 * PI * r * r + 2 * PI * r * h
        what = "A cylinder of radius %s and height %s along Z, centred on the origin" % (fmt(r), fmt(h))
        if sx == sy:
            area = 2 * PI * (r * sx) ** 2 + 2 * PI * r * sx * h * sz
    elif shape == "cone":
        r, h = 10 * u, 20 * u
        step, node = cone_step("A", (0, 0, -h / 2), r, 0, h), S.cone(r, 0, h, base=(0, 0, -h / 2))
        v0, a0 = PI * r * r * h / 3, PI * r * r + PI * r * sqrt(r * r + h * h)
        what = "A cone of base radius %s and height %s along Z, its base %s below the origin" % (fmt(r), fmt(h), fmt(h / 2))
        cen = (0, 0, -h * sz / 4)
        if sx == sy:
            area = PI * (r * sx) ** 2 + PI * r * sx * sqrt((r * sx) ** 2 + (h * sz) ** 2)
    elif shape == "torus":
        R, r = 30 * u, 8 * u
        step, node = torus_step("A", (0, 0, 0), R, r), S.torus(R, r)
        v0, a0 = 2 * PI * PI * R * r * r, 4 * PI * PI * R * r
        what = "A torus of radii %s and %s about Z, centred on the origin" % (fmt(R), fmt(r))
    else:
        a, b, c = 60 * u, 40 * u, 25 * u
        lo, hi = (-a / 2, -b / 2, -c / 2), (a / 2, b / 2, c / 2)
        step = box_step("A", lo, (a, b, c))
        what = "A %s x %s x %s block centred on the origin" % (fmt(a), fmt(b), fmt(c))
        if shape == "block":
            node, v0, a0 = S.box(lo, hi), a * b * c, box_area(a, b, c)
            area = box_area(a * sx, b * sy, c * sz)
        else:
            rho = 5 * u
            node = S.rbox(tuple(x + rho for x in lo), tuple(x - rho for x in hi), rho)
            v0, a0 = rounded_volume(a, b, c, rho), rounded_area(a, b, c, rho)
            mids = [pick(p, rho) for p in _mid_edges(lo, hi)]
            what += ", every edge rounded to radius %s" % fmt(rho)
            step = [step, {"op": "fillet", "body": "A", "r": D(rho), "edges": mids}]
    build = (step if isinstance(step, list) else [step]) + [scale_step(["A"], f)]
    v = v0 * k
    text = "%s, stretched about the origin by %s along x, %s along y and %s along z." % (what, fmt(sx), fmt(sy), fmt(sz))
    ref = S.scale(node, f)
    stages = [None] * (len(build) - 1) + [v]
    stages[len(build) - 2] = v0
    traps = {"not_stretched": v0} if k != 1 else {}
    params = dict(shape=shape, u=u, sx=sx, sy=sy, sz=sz, cut=cut)
    if cut == "half":
        bb = S.bbox(ref)
        w = 2 * max(abs(x) for x in bb[0] + bb[1])
        build.append(box_step("K", (0, -w, -w), (w, 2 * w, 2 * w), mode="cut", target="A"))
        text += " Then everything with x > 0 is cut away: the plane through the centre leaves half."
        # the half's skin is half the stretched skin plus the flat cut, which is no larger
        # than the stretched body's largest section
        return Core("edit.scale", "edit", params, text, build, "regular", ref=S.inter(ref, S.half((1, 0, 0), 0)),
                    volume=v / 2, area_hi=a0 * big, stages=stages + [v / 2], traps={"not_cut": v})
    return Core("edit.scale", "edit", params, text, build, "regular", ref=ref, volume=v, area=area,
                area_hi=None if area is not None else a0 * big, centroid=cen, stages=stages, traps=traps)


def _mid_edges(lo, hi):
    out = []
    mid = tuple((l + h) / 2 for l, h in zip(lo, hi))
    for i in range(3):
        j, m = (i + 1) % 3, (i + 2) % 3
        for u in (lo[j], hi[j]):
            for v in (lo[m], hi[m]):
                p = [0, 0, 0]
                p[i], p[j], p[m] = mid[i], u, v
                out.append(tuple(p))
    return out


# =====================================================================================
# a corner cut off
# =====================================================================================

CORNER = ["0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("edit.vertex_chamfer", "edit", ["a", "b", "c", "d1", "d2"],
        [dict(BLOCK, d1="5", d2="5", g="20", _scales=["1"]), dict(BLOCK, d1="6", d2="4", g="22", _scales=["1"])]
        + ladder(dict(BLOCK, d1="6", d2="4"), "g", CORNER)
        # 0.7.0: a tall narrow column, its corner cut 19 of 20 across, 2 of 30 deep and all but
        # 0.5 of its height (g is not scaled: at size 0.01 the cut is 0.3 high)
        + [dict(a="20", b="30", c="80", d1="19", d2="2", g="0.5", _since="0.7.0")],
        "One corner of a block cut off by the plane through three points on its edges: d1 "
        "along x, d2 along y, and all but g of the upright edge. At g = 0 the plane passes "
        "through the corner below, and the upright edge is gone.")
def edit_vertex_chamfer(a, b, c, d1, d2, g):
    d3 = c - g
    if d3 <= 0:
        raise ValueError("no cut")
    v0 = a * b * c
    cutv = d1 * d2 * d3 / 6
    tri = sqrt(d1 * d1 * d2 * d2 + d2 * d2 * d3 * d3 + d3 * d3 * d1 * d1) / 2
    v = v0 - cutv
    area = box_area(a, b, c) - (d1 * d2 + d2 * d3 + d3 * d1) / 2 + tri
    ref = S.inter(S.box((0, 0, 0), (a, b, c)),
                  S.half((d2 * d3, d1 * d3, d1 * d2), d2 * d3 * a + d1 * d3 * b + d1 * d2 * c - d1 * d2 * d3))
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    st = {"op": "vertex_chamfer", "body": "A", "vertex": pick((a, b, c), min(a, b, c)), "d": P(d1, d2, d3)}
    text = ("A %s x %s x %s block; the corner at (%s, %s, %s) is cut off by the plane through the points %s "
            "along x, %s along y and %s along z from it." % (fmt(a), fmt(b), fmt(c), fmt(a), fmt(b), fmt(c),
                                                             fmt(d1), fmt(d2), fmt(d3)))
    text += " The last is the whole upright edge." if g == 0 else ""
    # the corner's centroid is a quarter of the way from the corner to each of the three points
    cen = tuple((v0 * m - cutv * (p - dd / 4)) / v for m, p, dd in zip((a / 2, b / 2, c / 2), (a, b, c), (d1, d2, d3)))
    return Core("edit.vertex_chamfer", "edit", dict(a=a, b=b, c=c, d1=d1, d2=d2, g=g), text,
                [box_step("A", (0, 0, 0), (a, b, c)), st], klass, ref=ref, volume=v, area=area, centroid=cen,
                bbox=((0, 0, 0), (a, b, c)), stages=[v0, v], traps={"no_cut": v0})


# =====================================================================================
# a feature's faces deleted
# =====================================================================================

def delete_step(body, points, margin):
    return {"op": "delete_face", "body": body, "faces": [pick(p, margin) for p in points]}


@family("edit.delete_face", "edit", ["a", "b", "c", "r"],
        [dict(BLOCK, what=w, r="5") for w in ("fillet", "chamfer", "hole", "pocket", "boss", "one_of_two", "corner")]
        + [dict(BLOCK, what="side", r="5", _scales=["1"])],
        "A block is given one feature (a round, a chamfer, a hole, a pocket, a boss), and then "
        "the feature's faces are deleted and the gap closed by the faces around it. The answer "
        "is the block again. Two rounds of which one is deleted leave the other; three rounds "
        "that meet at a corner take their corner patch with them. Deleting a side of the plain "
        "block leaves a gap no neighbour can close.")
def edit_delete_face(a, b, c, what, r):
    v0, area0 = a * b * c, box_area(a, b, c)
    blk = box_step("A", (0, 0, 0), (a, b, c))
    box = S.box((0, 0, 0), (a, b, c))
    cen = (a / 2, b / 2, c / 2)
    params = dict(a=a, b=b, c=c, what=what, r=r)
    head = "A %s x %s x %s block" % (fmt(a), fmt(b), fmt(c))
    # a point on a round of radius r: 3/5 and 4/5 of r from its axis
    k3, k4 = 3 * r / 5, 4 * r / 5
    notch = (1 - PI / 4) * r * r                    # the section a round takes off an edge
    v_after, a_after, ref = v0, area0, box
    if what == "side":
        return Core("edit.delete_face", "edit", params, head + "; its face x = 0 is deleted, and nothing can "
                    "close the gap.", [blk, delete_step("A", [(0, b / 2, c / 2)], r)], "invalid",
                    stages=[v0, None], traps={"unchanged": v0})
    if what in ("fillet", "one_of_two"):
        edges = [pick((a / 2, 0, c), r)] + ([pick((a / 2, b, c), r)] if what == "one_of_two" else [])
        feat = [{"op": "fillet", "body": "A", "r": D(r), "edges": edges}]
        v1 = v0 - len(edges) * notch * a
        faces = [(a / 2, r - k3, c - r + k4)]
        text = "; the top edge along x at y = 0 is rounded to radius %s" % fmt(r)
        if what == "one_of_two":
            text = "; both top edges along x are rounded to radius %s, and then the round at y = 0 is deleted" % fmt(r)
            v_after = v0 - notch * a
            a_after = area0 - 2 * r * a + PI * r * a / 2 - 2 * notch
            ref = S.diff(box, S.diff(S.box((0, b - r, c - r), (a, b, c)), S.cyl(r, a, base=(0, b - r, c - r), axis="+x")))
            cen = None
        else:
            text += ", and then the round is deleted"
    elif what == "chamfer":
        feat = [{"op": "chamfer", "body": "A", "d1": D(r), "d2": D(r), "edges": [pick((a / 2, 0, c), r)]}]
        v1 = v0 - r * r * a / 2
        faces = [(a / 2, r / 2, c - r / 2)]
        text = "; the top edge along x at y = 0 is chamfered by %s, and then the chamfer is deleted" % fmt(r)
    elif what == "hole":
        feat = [cyl_step("H", (a / 2, b / 2, 0), r, c, mode="cut", target="A")]
        v1 = v0 - PI * r * r * c
        faces = [(a / 2 + r, b / 2, c / 2)]
        text = "; a hole of radius %s is cut through its middle, and then the hole's wall is deleted" % fmt(r)
    elif what == "pocket":
        lo, hi = (a / 2 - 2 * r, b / 2 - r, c - r), (a / 2 + 2 * r, b / 2 + r, c)
        feat = [box_step("K", lo, (4 * r, 2 * r, r), mode="cut", target="A")]
        v1 = v0 - 8 * r ** 3
        zm = c - r / 2
        faces = [(a / 2, b / 2, c - r), (lo[0], b / 2, zm), (hi[0], b / 2, zm), (a / 2, lo[1], zm), (a / 2, hi[1], zm)]
        text = ("; a pocket %s x %s and %s deep is cut in the middle of its top, and then the pocket's floor and "
                "four walls are deleted" % (fmt(4 * r), fmt(2 * r), fmt(r)))
    elif what == "boss":
        feat = [cyl_step("B", (a / 2, b / 2, c), r, r, mode="join", target="A")]
        v1 = v0 + PI * r ** 3
        faces = [(a / 2 + r, b / 2, c + r / 2), (a / 2, b / 2, c + r)]
        text = ("; a boss of radius %s and height %s is joined to the middle of its top, and then the boss's wall "
                "and top are deleted" % (fmt(r), fmt(r)))
    else:
        # three rounds that meet at the corner (a, b, c), with their ball-shaped corner patch
        feat = [{"op": "fillet", "body": "A", "r": D(r),
                 "edges": [pick((a / 2, b, c), r), pick((a, b / 2, c), r), pick((a, b, c / 2), r)]}]
        v1 = v0 - notch * (a + b + c - 3 * r) - (1 - PI / 6) * r ** 3
        faces = [(a / 2, b - r + k3, c - r + k4), (a - r + k3, b / 2, c - r + k4), (a - r + k3, b - r + k4, c / 2),
                 (a - r + 3 * r / 5, b - r + 16 * r / 25, c - r + 12 * r / 25)]
        text = ("; the three edges that meet at the corner (%s, %s, %s) are rounded to radius %s, and then the "
                "three rounds and their corner patch are deleted" % (fmt(a), fmt(b), fmt(c), fmt(r)))
    build = [blk] + feat + [delete_step("A", faces, r / 5)]
    return Core("edit.delete_face", "edit", params, head + text + ".", build, "regular", ref=ref, volume=v_after,
                area=a_after, centroid=cen, bbox=((0, 0, 0), (a, b, c)),
                stages=[v0, v1, v_after], traps={"feature_left": v1})


# =====================================================================================
# a hole moved by its wall
# =====================================================================================

@family("edit.move_face", "edit", ["a", "b", "c", "r"],
        ladder(dict(BLOCK, r="5"), "g", ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"])
        + [dict(BLOCK, r="5", g="10", _scales=["1"]), dict(BLOCK, r="5", g="-2", _scales=["1"])],
        "A through hole in the middle of a block, moved by moving its wall, until its side is g "
        "from the block's face x = 0. The hole command or the cut that made it is not asked "
        "again: the program must carry the top and bottom faces along with the wall. At g = 0 "
        "the hole touches the face along a line, and below that it breaks out into a slot. The "
        "answers are those of contact.wall, reached by another road.")
def edit_move_face(a, b, c, r, g):
    d = r + g                       # where the hole's axis ends up, from x = 0
    if d < 0 or b / 2 <= r or d + r >= a / 2:
        raise ValueError("out of range")
    v0 = a * b * c
    blk = S.box((0, 0, 0), (a, b, c))
    hole = v0 - PI * r * r * c
    build = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("H", (a / 2, b / 2, 0), r, c, mode="cut", target="A"),
             {"op": "move_face", "body": "A", "faces": [pick((a / 2 + r, b / 2, c / 2), r)], "by": P(d - a / 2, 0, 0)}]
    ref = S.diff(blk, S.cyl(r, c, base=(d, b / 2, 0)))
    params = dict(a=a, b=b, c=c, r=r, g=g)
    text = ("A %s x %s x %s block with a through hole of radius %s along z in its middle; the hole's wall is then "
            "moved %s along -x, " % (fmt(a), fmt(b), fmt(c), fmt(r), fmt(a / 2 - d)))
    if g >= 0:
        text += ("which leaves its side %s inside the face x = 0." % fmt(g)) if g else \
            "which leaves its side touching the face x = 0 along a line."
        area = box_area(a, b, c) - 2 * PI * r * r + 2 * PI * r * c
        return Core("edit.move_face", "edit", params, text, build, gap_class(g, "nonmanifold"), ref=ref,
                    volume=hole, area=area, stages=[v0, hole, hole], traps={"no_hole": v0})
    out = segment(r, d)
    removed = PI * r * r - out
    chord = 2 * sqrt(r * r - d * d)
    arc_in = 2 * PI * r - 2 * r * acos(d / r)
    v = v0 - removed * c
    area = box_area(a, b, c) - 2 * removed - chord * c + arc_in * c
    return Core("edit.move_face", "edit", params, text + "which breaks it %s through the face x = 0, leaving a slot."
                % fmt(-g), build, gap_class(g, "nonmanifold"), ref=ref, volume=v, area=area,
                stages=[v0, hole, v], traps={"no_hole": v0, "not_moved": hole})
