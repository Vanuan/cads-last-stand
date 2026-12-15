"""Bodies made from a sketch: extrude, revolve, sweep and loft.

The primitives of the other families are made by one call each. These are made the way
most parts are: a flat profile, and a command that moves it. The same solids come out (a
block, a cylinder, a cone, a ball, a torus), by another road through a program, and the
limits here are the ones that road has: a taper that closes to an apex, a profile that
reaches the axis it turns about, a turn that stops just short of a full one, a bend as
tight as the section is wide, a loft whose last section shrinks to a point.

A profile lies in a plane given by a point, its x direction and its normal; its y
direction is normal x x. docs/DERIVATIONS.md has each formula.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, sqrt, sign
from .item import Core, D, P, TAU
from .fam_base import family, box_step, box_area, fmt, ladder, BLOCK

XY = ((0, 0, 0), (1, 0, 0), (0, 0, 1))
# the half plane y = 0, x > 0 holds the profile: sketch x is the distance from the Z axis,
# sketch y is z
MERIDIAN = ((0, 0, 0), (1, 0, 0), (0, -1, 0))
Z_AXIS = {"point": P(0, 0, 0), "dir": P(0, 0, 1)}


def sketch_plane(point=(0, 0, 0), x=(1, 0, 0), normal=(0, 0, 1)):
    return {"point": P(*point), "x": P(*x), "normal": P(*normal)}


def polygon(*pts):
    return {"kind": "polygon", "points": [P(*p) for p in pts]}


def rect(u0, v0, u1, v1):
    return polygon((u0, v0), (u1, v0), (u1, v1), (u0, v1))


def circle(c, r):
    return {"kind": "circle", "center": P(*c), "r": D(r)}


def halfdisc(c, r):
    """The half of a disc on the +x side of its diameter parallel to the sketch's y."""
    return {"kind": "halfdisc", "center": P(*c), "r": D(r)}


def _feature(op, name, mode, target, **kw):
    st = {"op": op, "name": name, "mode": mode}
    if mode != "new":
        st["target"] = target
    st.update(kw)
    return st


def extrude_step(name, plane, profile, d1, d2=0, taper=None, mode="new", target=None):
    """d1 along the plane's normal and d2 against it. `taper` is a slope: how far each
    wall moves outward per unit of distance (negative: inward)."""
    kw = dict(plane=plane, profile=profile, d1=D(d1), d2=D(d2))
    if taper is not None:
        kw["taper"] = D(taper)
    return _feature("extrude", name, mode, target, **kw)


def revolve_step(name, plane, profile, angle, axis=None, mode="new", target=None):
    """Turned about the axis by the right-hand rule, starting in the sketch plane; the
    angle is in degrees, 360 a full turn."""
    return _feature("revolve", name, mode, target, plane=plane, profile=profile, axis=axis or Z_AXIS, angle=D(angle))


def sweep_step(name, section, path, mode="new", target=None):
    """The section is centred on the start of the path and square to it there, and stays
    square to the path all along it."""
    return _feature("sweep", name, mode, target, section=section, path=path)


def loft_step(name, sections, mode="new", target=None):
    """Straight lines join each section to the next."""
    return _feature("loft", name, mode, target, sections=sections)


def line_to(p):
    return {"kind": "line", "to": P(*p)}


def arc_to(center, p, turn):
    return {"kind": "arc", "center": P(*center), "to": P(*p), "turn": turn}


def _taper_moment(A, B, s, h):
    """(volume, first moment about the base) of a block A x B whose walls lean in by s."""
    v = A * B * h - s * (A + B) * h * h + 4 * s * s * h ** 3 / 3
    m = A * B * h * h / 2 - 2 * s * (A + B) * h ** 3 / 3 + s * s * h ** 4
    return v, m


# =====================================================================================
# extrude
# =====================================================================================

@family("sketch.extrude", "sketch", ["a", "b", "h1", "h2"],
        [dict(shape="rect", a="60", b="40", h1="25", h2="0"),
         dict(shape="rect", a="60", b="40", h1="15", h2="10", _scales=["1"]),
         dict(shape="tri", a="30", b="40", h1="20", h2="0"),
         dict(shape="ell", a="60", b="40", h1="20", h2="0"),
         dict(shape="ell", a="60", b="40", h1="5", h2="15", _scales=["1"]),
         dict(shape="disc", a="30", b="30", h1="20", h2="0"),
         dict(shape="disc", a="30", b="30", h1="20", h2="5", _scales=["1"]),
         # 0.7.0: a long thin triangle extruded both ways, and a tall narrow L
         dict(shape="tri", a="80", b="5", h1="3", h2="7", _since="0.7.0"),
         dict(shape="ell", a="10", b="90", h1="40", h2="0", _since="0.7.0")],
        "A flat profile pushed out of its plane, on one side or on both: a rectangle, a right "
        "triangle, an L and a disc. The plain road to a block and a cylinder, and the base "
        "line for the sketch families: a program that fails here fails before any limit.")
def sketch_extrude(shape, a, b, h1, h2):
    h = h1 + h2
    if shape == "rect":
        prof, A, per, cu, cv = rect(0, 0, a, b), a * b, 2 * (a + b), a / 2, b / 2
        ref = S.box((0, 0, -h2), (a, b, h1))
        what = "%s x %s rectangle" % (fmt(a), fmt(b))
    elif shape == "tri":
        prof, A, per = polygon((0, 0), (a, 0), (0, b)), a * b / 2, a + b + sqrt(a * a + b * b)
        cu, cv = a / 3, b / 3
        ref = S.inter(S.box((0, 0, -h2), (a, b, h1)), S.half((b, a, 0), a * b))
        what = "right triangle with legs %s and %s" % (fmt(a), fmt(b))
    elif shape == "ell":
        prof = polygon((0, 0), (a, 0), (a, b / 2), (a / 2, b / 2), (a / 2, b), (0, b))
        A, per, cu, cv = 3 * a * b / 4, 2 * (a + b), 5 * a / 12, 5 * b / 12
        ref = S.diff(S.box((0, 0, -h2), (a, b, h1)), S.box((a / 2, b / 2, -h2), (a, b, h1)))
        what = "L: a %s x %s rectangle less its far quarter" % (fmt(a), fmt(b))
    else:
        r = a / 2
        prof, A, per, cu, cv = circle((r, r), r), PI * r * r, 2 * PI * r, r, r
        ref = S.cyl(r, h, base=(r, r, -h2))
        what = "disc of radius %s" % fmt(r)
    text = "A %s in the plane z = 0, extruded %s up" % (what, fmt(h1))
    text += " and %s down." % fmt(h2) if h2 else "."
    return Core("sketch.extrude", "sketch", dict(shape=shape, a=a, b=b, h1=h1, h2=h2), text,
                [extrude_step("A", sketch_plane(*XY), prof, h1, h2)], "regular",
                ref=ref, volume=A * h, area=2 * A + per * h, centroid=(cu, cv, (h1 - h2) / 2),
                bbox=((0, 0, -h2), (a, b, h1)))


def _on_cases():
    spot = dict(u0="20", v0="15", u1="40", v1="25")
    out = []
    for kind, extra in (("boss", dict(spot, d="10")), ("boss", dict(u0="0", v0="0", u1="20", v1="40", d="10")),
                        ("boss", dict(u0="0", v0="15", u1="60", v1="25", d="10")),
                        ("pocket", dict(spot, d="10")), ("pocket", dict(u0="0", v0="15", u1="20", v1="25", d="10")),
                        ("pocket", dict(spot, d="25")), ("pocket", dict(u0="0", v0="15", u1="20", v1="25", d="25"))):
        out.append(dict(BLOCK, kind=kind, **extra))
    for c in out[1:]:
        c["_scales"] = ["1"]
    # 0.7.0: a boss over the whole top (a taller block), a notch at a corner, a boss flush
    # with two sides at a corner, and a channel across the top
    for kind, extra in (("boss", dict(u0="0", v0="0", u1="60", v1="40", d="5")),
                        ("pocket", dict(u0="0", v0="0", u1="15", v1="10", d="8")),
                        ("boss", dict(u0="40", v0="25", u1="60", v1="40", d="15")),
                        ("pocket", dict(u0="45", v0="0", u1="55", v1="40", d="10"))):
        out.append(dict(BLOCK, kind=kind, _since="0.7.0", **extra))
    return out


@family("sketch.extrude_on", "sketch", ["a", "b", "c", "u0", "v0", "u1", "v1", "d"], _on_cases(),
        "A rectangle sketched on the top of a block and extruded up as a boss, or down as a "
        "pocket: in the middle of the face, flush with its sides, across its whole width, "
        "open to a side, and through to the bottom face. The feature's walls then lie in the "
        "block's own faces, or end exactly on one.")
def sketch_extrude_on(a, b, c, kind, u0, v0, u1, v1, d):
    w, l = u1 - u0, v1 - v0
    v0_, area0 = a * b * c, box_area(a, b, c)
    # the profile's edges, and whether each lies in a side face of the block
    edges = [(w, v0 == 0), (w, v1 == b), (l, u0 == 0), (l, u1 == a)]
    blk = box_step("A", (0, 0, 0), (a, b, c))
    top = sketch_plane((0, 0, c))
    prof = rect(u0, v0, u1, v1)
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    where = "from (%s, %s) to (%s, %s)" % (fmt(u0), fmt(v0), fmt(u1), fmt(v1))
    params = dict(a=a, b=b, c=c, kind=kind, u0=u0, v0=v0, u1=u1, v1=v1, d=d)
    if kind == "boss":
        v = v0_ + w * l * d
        area = area0 + sum(n for n, _ in edges) * d
        ref = S.union(S.box((0, 0, 0), (a, b, c)), S.box((u0, v0, c), (u1, v1, c + d)))
        cen = tuple((v0_ * p + w * l * d * s) / v for p, s in zip((a / 2, b / 2, c / 2), (um, vm, c + d / 2)))
        text = ("A %s x %s x %s block; on its top a rectangle %s is extruded %s up and joined."
                % (fmt(a), fmt(b), fmt(c), where, fmt(d)))
        build = [blk, extrude_step("E", top, prof, d, mode="join", target="A")]
        bb = ((0, 0, 0), (a, b, c + d))
    else:
        if d > c:
            raise ValueError("the pocket is deeper than the block")
        v = v0_ - w * l * d
        area = area0 + sum(-n if side else n for n, side in edges) * d - (2 * w * l if d == c else 0)
        ref = S.diff(S.box((0, 0, 0), (a, b, c)), S.box((u0, v0, c - d), (u1, v1, c)))
        cen = tuple((v0_ * p - w * l * d * s) / v for p, s in zip((a / 2, b / 2, c / 2), (um, vm, c - d / 2)))
        text = ("A %s x %s x %s block; on its top a rectangle %s is extruded %s down and cut out%s."
                % (fmt(a), fmt(b), fmt(c), where, fmt(d), ", which is the block's whole height" if d == c else ""))
        build = [blk, extrude_step("E", top, prof, 0, d, mode="cut", target="A")]
        bb = ((0, 0, 0), (a, b, c))
    return Core("sketch.extrude_on", "sketch", params, text, build, "regular", ref=ref, volume=v, area=area,
                centroid=cen, bbox=bb, stages=[v0_, v], traps={"no_feature": v0_})


POCKET = ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("sketch.pocket_floor", "sketch", ["a", "b", "c"], ladder(BLOCK, "g", POCKET)
        # 0.7.0: a long narrow plate with a floor 0.5 thick under the pocket
        + [dict(a="30", b="80", c="6", g="0.5", _scales=["1"], _since="0.7.0")],
        "A pocket sketched on the top of a block and cut down until a floor of thickness g is "
        "left. At g = 0 the pocket ends exactly on the bottom face, and for g < 0 it is asked "
        "to go deeper than the block: both are a hole through. A floor thinner than the "
        "tolerance may vanish.")
def sketch_pocket_floor(a, b, c, g):
    u0, v0, u1, v1 = a / 3, b / 4, 2 * a / 3, 3 * b / 4
    w, l = u1 - u0, v1 - v0
    d = c - g
    v0_, area0 = a * b * c, box_area(a, b, c)
    through, a_through = v0_ - w * l * c, area0 - 2 * w * l + 2 * (w + l) * c
    build = [box_step("A", (0, 0, 0), (a, b, c)),
             extrude_step("E", sketch_plane((0, 0, c)), rect(u0, v0, u1, v1), 0, d, mode="cut", target="A")]
    params = dict(a=a, b=b, c=c, g=g)
    text = ("A %s x %s x %s block; on its top a rectangle from (%s, %s) to (%s, %s) is extruded %s down and cut out, "
            % (fmt(a), fmt(b), fmt(c), fmt(u0), fmt(v0), fmt(u1), fmt(v1), fmt(d)))
    cen = (a / 2, b / 2)
    if g <= 0:
        text += "which is the block's whole height." if g == 0 else "%s more than the block's height." % fmt(-g)
        ref = S.diff(S.box((0, 0, 0), (a, b, c)), S.box((u0, v0, 0), (u1, v1, c)))
        return Core("sketch.pocket_floor", "sketch", params, text, build, "degenerate" if g == 0 else "regular",
                    ref=ref, volume=through, area=a_through, centroid=cen + (c / 2,), bbox=((0, 0, 0), (a, b, c)),
                    stages=[v0_, through], traps={"no_feature": v0_})
    v = v0_ - w * l * d
    klass = "subtol" if g <= TAU else "regular"
    text += "leaving a floor %s thick." % fmt(g)
    ref = S.diff(S.box((0, 0, 0), (a, b, c)), S.box((u0, v0, g), (u1, v1, c)))
    cz = (v0_ * c / 2 - w * l * d * (g + d / 2)) / v
    return Core("sketch.pocket_floor", "sketch", params, text, build, klass, ref=ref, volume=v,
                area=area0 + 2 * (w + l) * d, centroid=cen + (cz,), bbox=((0, 0, 0), (a, b, c)),
                stages=[v0_, v], traps={"no_feature": v0_},
                alts={"snapped": {"bodies": 1, "volume": through}} if klass == "subtol" else {})


# =====================================================================================
# extrude with a taper that closes
# =====================================================================================

TOP = ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


def _taper_cases():
    out = []
    for shape in ("square", "rect", "disc"):
        out += ladder(dict(shape=shape, a="30", b="20", s="0.75"), "g", TOP)
    out += ladder(dict(shape="square", a="30", b="20", s="0.25"), "g", ["0", "0.00001", "0.01"])
    return out


@family("sketch.taper", "sketch", ["a", "b"], _taper_cases(),
        "A profile extruded with its walls leaning inward by a slope s, to the height at which "
        "a profile of width a would close. The profile is a + g wide, so its top is g wide: a "
        "square closes to an apex, a rectangle to a ridge, a disc to a cone's tip. At g = 0 the "
        "top face is gone; for g < 0 the walls would cross before the top, and no solid has "
        "those walls.")
def sketch_taper(shape, a, b, s, g):
    h = a / (2 * s)
    A = a + g
    B = A + b if shape == "rect" else A
    params = dict(shape=shape, a=a, b=b, s=s, g=g)
    if shape == "disc":
        prof = circle((A / 2, A / 2), A / 2)
        what = "disc of radius %s" % fmt(A / 2)
    else:
        prof = rect(0, 0, A, B)
        what = "%s x %s rectangle" % (fmt(A), fmt(B))
    build = [extrude_step("A", sketch_plane(*XY), prof, h, taper=-s)]
    text = ("A %s in the plane z = 0, extruded %s up with every wall leaning inward by %s per unit of height"
            % (what, fmt(h), fmt(s)))
    if g < 0:
        text += ": the walls would meet below the top, the profile being %s narrower than one that closes there." % fmt(-g)
        # Not `invalid`: the pyramid that closes below the asked height is a solid, and whether it
        # answers the request is a judgement, not mathematics.
        return Core("sketch.taper", "sketch", params, text, build, "convention")
    text += ", so the top is %s wide." % fmt(g) if g else ", so the walls meet exactly at the top."
    L = sqrt(1 + s * s) * h
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    if shape == "disc":
        r0, r1 = A / 2, g / 2
        v = PI * h * (r0 * r0 + r0 * r1 + r1 * r1) / 3
        area = PI * (r0 * r0 + r1 * r1) + PI * (r0 + r1) * L
        vq, mq = _taper_moment(A, A, s, h)
        ref = S.cone(r0, r1, h, base=(r0, r0, 0))
    else:
        v, mq = _taper_moment(A, B, s, h)
        vq = v
        area = A * B + g * (B - A + g) + (A + g) * L + (B + B - A + g) * L
        ref = S.inter(S.box((0, 0, 0), (A, B, h)), S.half((-1, 0, s), 0), S.half((1, 0, s), A),
                      S.half((0, -1, s), 0), S.half((0, 1, s), B))
    return Core("sketch.taper", "sketch", params, text, build, klass, ref=ref, volume=v, area=area,
                centroid=(A / 2, B / 2, mq / vq), bbox=((0, 0, 0), (A, B, h)))


# =====================================================================================
# revolve
# =====================================================================================

WEDGE = {45: (-1, 1), 90: (-1, 0), 135: (-1, -1), 180: None, 225: (1, -1), 270: (1, 0), 315: (1, 1)}


def wedge(node, angle):
    """The part of a solid between the half plane y = 0, x > 0 and that half plane turned
    about Z by `angle` degrees (a multiple of 45)."""
    if angle == 360:
        return node
    up = S.half((0, -1, 0), 0)
    end = WEDGE[int(angle)]
    if angle <= 180:
        return S.inter(node, up) if end is None else S.inter(node, up, S.half(end + (0,), 0))
    return S.inter(node, S.union(up, S.inter(S.half((0, 1, 0), 0), S.half(end + (0,), 0))))


def _turn_class(angle, rout):
    """The class of a turn of `angle` degrees whose widest point is rout from the axis, and
    what a program may do under the tolerance."""
    if angle == 360:
        return "regular", None
    rad = PI * (angle if angle <= 180 else 360 - angle) / 180
    if angle > 1 and angle < 359:
        return "regular", None
    # the chord across the wedge, or across the slit left open, is under rout * rad
    if sign(rad * rout - TAU) <= 0:
        return "subtol", "wedge" if angle <= 1 else "slit"
    if sign(rad * rout * Q(999, 1000) - TAU) <= 0:
        raise ValueError("too close to the tolerance to class")
    return "regular", None


def _turn_cases():
    out = []
    for shape, r0, r1 in (("tube", "10", "30"), ("ring", "30", "8")):
        base = dict(shape=shape, r0=r0, r1=r1, h="20")
        for ang in ("90", "360"):
            out.append(dict(base, angle=ang))
        for ang in ("45", "180", "270", "359", "359.99", "359.999", "359.9999", "359.99999",
                    "1", "0.01", "0.001", "0.0001", "0.00001"):
            out.append(dict(base, angle=ang, _scales=["1"]))
    return out


@family("sketch.revolve", "sketch", ["r0", "r1", "h"], _turn_cases(),
        "A rectangle, or a circle, turned about an axis in its plane through part of a turn, a "
        "full turn, a turn that stops just short of full, and a turn of almost nothing. A full "
        "turn closes on itself along a seam; just short of it a slit is left, thinner than the "
        "tolerance at the smallest steps; a turn of almost nothing is a wedge thinner than the "
        "tolerance.")
def sketch_revolve(shape, r0, r1, h, angle):
    th = PI * angle / 180
    full = angle == 360
    if shape == "tube":
        prof, Ap, rout = rect(r0, 0, r1, h), (r1 - r0) * h, r1
        vfull = PI * (r1 * r1 - r0 * r0) * h
        v = th * (r1 * r1 - r0 * r0) * h / 2
        area = th * (r1 + r0) * h + th * (r1 * r1 - r0 * r0)
        solid = S.diff(S.cyl(r1, h), S.cyl(r0, h))
        cen = (0, 0, h / 2)
        what = "A rectangle from %s to %s out from the Z axis and %s high" % (fmt(r0), fmt(r1), fmt(h))
        bb = ((-r1, -r1, 0), (r1, r1, h))
    else:
        prof, Ap, rout = circle((r0, 0), r1), PI * r1 * r1, r0 + r1
        vfull = 2 * PI * PI * r0 * r1 * r1
        v = th * Ap * r0
        area = th * 2 * PI * r1 * r0
        solid = S.torus(r0, r1)
        cen = (0, 0, 0)
        what = "A circle of radius %s whose centre is %s out from the Z axis" % (fmt(r1), fmt(r0))
        bb = ((-rout, -rout, -r1), (rout, rout, r1))
    if not full:
        area = area + 2 * Ap
    klass, thin = _turn_class(angle, rout)
    alts = {}
    if thin == "wedge":
        alts = {"snapped": {"bodies": 0}}
    elif thin == "slit":
        alts = {"snapped": {"bodies": 1, "volume": vfull}}
    ref = wedge(solid, angle) if angle % 45 == 0 else None
    text = "%s, in the half plane y = 0, x > 0, turned about the Z axis by %s degrees toward +y." % (what, fmt(angle))
    return Core("sketch.revolve", "sketch", dict(shape=shape, r0=r0, r1=r1, h=h, angle=angle), text,
                [revolve_step("A", sketch_plane(*MERIDIAN), prof, angle)], klass, ref=ref, volume=v, area=area,
                centroid=cen if full else None, bbox=bb if full else None, alts=alts)


AXIS = ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


def _axis_cases():
    out = []
    for shape in ("rect", "tri", "half"):
        out += ladder(dict(shape=shape, w="15", h="20"), "g", AXIS)
    return out


@family("sketch.revolve_axis", "sketch", ["w", "h"], _axis_cases(),
        "A profile turned a full turn about an axis, with its inner edge g from the axis: a "
        "rectangle (a tube, and at g = 0 a cylinder), a right triangle (at g = 0 a cone with "
        "its apex on the axis) and half a disc (at g = 0 a ball with both poles on the axis). "
        "At g = 0 the inner edge lies on the axis and sweeps no face; just above it is a bore "
        "thinner than the tolerance; below it the profile crosses the axis, which no solid of "
        "revolution allows.")
def sketch_revolve_axis(shape, w, h, g):
    params = dict(shape=shape, w=w, h=h, g=g)
    if shape == "rect":
        prof = rect(g, 0, g + w, h)
        what = "A rectangle %s wide and %s high" % (fmt(w), fmt(h))
        v = PI * ((g + w) ** 2 - g * g) * h
        area = 2 * PI * (g + w) * h + 2 * PI * g * h + 2 * PI * ((g + w) ** 2 - g * g)
        outer, top = S.cyl(g + w, h), h
    elif shape == "tri":
        prof = polygon((g, 0), (g + w, 0), (g, h))
        what = "A right triangle with a base %s wide and its upright side %s high" % (fmt(w), fmt(h))
        v = PI * w * h * (g + w / 3)
        area = PI * ((g + w) ** 2 - g * g) + PI * (2 * g + w) * sqrt(w * w + h * h) + 2 * PI * g * h
        outer, top = S.cone(g + w, g, h), h
    else:
        prof = halfdisc((g, w), w)
        what = "Half a disc of radius %s, its straight side upright" % fmt(w)
        v = PI * PI * w * w * g + 4 * PI * w ** 3 / 3
        area = 2 * PI * PI * w * g + 4 * PI * w * w + 4 * PI * g * w
        outer, top = (S.torus(g, w, c=(0, 0, w)) if g > 0 else S.sphere(w, (0, 0, w))), 2 * w
    build = [revolve_step("A", sketch_plane(*MERIDIAN), prof, 360)]
    text = what + ", in the half plane y = 0, with its inner side "
    if g < 0:
        text += "%s past the Z axis, turned a full turn about the Z axis." % fmt(-g)
        return Core("sketch.revolve_axis", "sketch", params, text, build, "invalid" if g < -TAU else "convention")
    text += ("on the Z axis" if g == 0 else "%s from the Z axis" % fmt(g)) + ", turned a full turn about the Z axis."
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    ref = outer if g == 0 else S.diff(outer, S.cyl(g, top))
    alts = {}
    if klass == "subtol":
        solid = {"rect": PI * w * w * h, "tri": PI * w * w * h / 3, "half": 4 * PI * w ** 3 / 3}[shape]
        alts = {"snapped": {"bodies": 1, "volume": solid}}
    return Core("sketch.revolve_axis", "sketch", params, text, build, klass, ref=ref, volume=v, area=area,
                centroid={"rect": (0, 0, h / 2), "tri": None, "half": (0, 0, w)}[shape],
                bbox=((-g - w, -g - w, 0), (g + w, g + w, top)), alts=alts)


# =====================================================================================
# sweep
# =====================================================================================

def _path(start, *segments):
    return {"plane": sketch_plane(*XY), "start": P(*start), "segments": list(segments)}


def _quarter(c, R, r, sx, sy):
    """The quarter of a torus about the point c of the plane z = 0, on the side sx of c in
    x and sy in y."""
    return S.inter(S.torus(R, r, c=(c[0], c[1], 0)), S.half((-sx, 0, 0), -sx * c[0]), S.half((0, -sy, 0), -sy * c[1]))


BEND = ["-0.01", "-0.00001", "0", "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("sketch.sweep_bend", "sketch", ["r", "l"], ladder(dict(r="5", l="20"), "g", BEND),
        "A disc of radius r swept along a line, a quarter turn of radius r + g and another "
        "line: a bent rod. The inside of the bend has radius g. At g = 0 it closes to a point, "
        "where the swept surface pinches; for g < 0 the disc would sweep through material it "
        "has already swept, and the surface crosses itself.")
def sketch_sweep_bend(r, l, g):
    rb = r + g
    path = _path((0, 0), line_to((l, 0)), arc_to((l, rb), (l + rb, rb), "left"), line_to((l + rb, rb + l)))
    build = [sweep_step("A", {"kind": "disc", "r": D(r)}, path)]
    params = dict(r=r, l=l, g=g)
    text = ("A disc of radius %s swept along a path in the plane z = 0: %s along +x from the origin, a quarter "
            "turn to the left of radius %s, then %s along +y." % (fmt(r), fmt(l), fmt(rb), fmt(l)))
    if g < 0:
        # Not `invalid`: the set of points the disc passes over is a solid. It has no closed-form
        # volume here, so the item is not scored.
        return Core("sketch.sweep_bend", "sketch", params, text, build, "convention")
    length = 2 * l + PI * rb / 2
    ref = S.union(S.cyl(r, l, axis="+x"), _quarter((l, rb), rb, r, 1, -1), S.cyl(r, l, base=(l + rb, rb, 0), axis="+y"))
    klass = "degenerate" if g == 0 else "subtol" if g <= TAU else "regular"
    return Core("sketch.sweep_bend", "sketch", params, text, build, klass, ref=ref, volume=PI * r * r * length,
                area=2 * PI * r * length + 2 * PI * r * r, bbox=((0, -r, -r), (l + rb + r, rb + l, r)))


@family("sketch.sweep", "sketch", ["r", "l", "rb", "t"],
        [dict(kind="u", r="5", l="20", rb="15", t="0"), dict(kind="s", r="5", l="10", rb="15", t="0"),
         dict(kind="arc", r="5", l="0", rb="15", t="0", _scales=["1"]),
         dict(kind="loop", r="5", l="0", rb="15", t="0"),
         dict(kind="square", r="3", l="20", rb="15", t="0", _scales=["1"]),
         dict(kind="tube", r="5", l="20", rb="15", t="1"),
         # 0.7.0: a U whose legs pass 1 apart, and a thin tube round a bend 1.25 times its radius
         dict(kind="u", r="5", l="40", rb="5.5", t="0", _since="0.7.0"),
         dict(kind="tube", r="4", l="30", rb="5", t="0.5", _since="0.7.0")],
        "A section swept along a path of lines and arcs that meet tangent: a U, an S whose "
        "curvature changes side half way, a bare quarter turn, a whole circle (which closes on "
        "itself and has no ends), a square section round a bend, and a hollow tube. By "
        "Pappus's theorem each is the section's area times the length of the path.")
def sketch_sweep(kind, r, l, rb, t):
    section = {"kind": "disc", "r": D(r)}
    A, per = PI * r * r, 2 * PI * r
    ends = 2
    bb = cen = None
    lead = "A disc of radius %s" % fmt(r)
    if kind == "u":
        path = _path((0, 0), line_to((l, 0)), arc_to((l, rb), (l, 2 * rb), "left"), line_to((0, 2 * rb)))
        length = 2 * l + PI * rb
        ref = S.union(S.cyl(r, l, axis="+x"), S.inter(S.torus(rb, r, c=(l, rb, 0)), S.half((-1, 0, 0), -l)),
                      S.cyl(r, l, base=(0, 2 * rb, 0), axis="+x"))
        route = "%s along +x from the origin, a half turn to the left of radius %s, then %s back along -x" % (
            fmt(l), fmt(rb), fmt(l))
        bb = ((0, -r, -r), (l + rb + r, 2 * rb + r, r))
    elif kind == "s":
        path = _path((0, 0), line_to((l, 0)), arc_to((l, rb), (l + rb, rb), "left"),
                     arc_to((l + 2 * rb, rb), (l + 2 * rb, 2 * rb), "right"), line_to((2 * l + 2 * rb, 2 * rb)))
        length = 2 * l + PI * rb
        ref = S.union(S.cyl(r, l, axis="+x"), _quarter((l, rb), rb, r, 1, -1), _quarter((l + 2 * rb, rb), rb, r, -1, 1),
                      S.cyl(r, l, base=(l + 2 * rb, 2 * rb, 0), axis="+x"))
        route = ("%s along +x from the origin, a quarter turn to the left of radius %s, a quarter turn to the "
                 "right of the same radius, then %s along +x" % (fmt(l), fmt(rb), fmt(l)))
        cen = (l + rb, rb, 0)
    elif kind == "arc":
        path = _path((0, 0), arc_to((0, rb), (rb, rb), "left"))
        length = PI * rb / 2
        ref = _quarter((0, rb), rb, r, 1, -1)
        route = "a quarter turn to the left of radius %s, starting at the origin along +x" % fmt(rb)
    elif kind == "loop":
        path = _path((rb, 0), arc_to((0, 0), (-rb, 0), "left"), arc_to((0, 0), (rb, 0), "left"))
        length, ends = 2 * PI * rb, 0
        ref = S.torus(rb, r)
        route = "a whole circle of radius %s about the origin, starting at (%s, 0) along +y" % (fmt(rb), fmt(rb))
        cen, bb = (0, 0, 0), ((-rb - r, -rb - r, -r), (rb + r, rb + r, r))
    else:
        path = _path((0, 0), line_to((l, 0)), arc_to((l, rb), (l + rb, rb), "left"), line_to((l + rb, rb + l)))
        length = 2 * l + PI * rb / 2
        route = "%s along +x from the origin, a quarter turn to the left of radius %s, then %s along +y" % (
            fmt(l), fmt(rb), fmt(l))

        def rod(rad):
            return S.union(S.cyl(rad, l, axis="+x"), _quarter((l, rb), rb, rad, 1, -1),
                           S.cyl(rad, l, base=(l + rb, rb, 0), axis="+y"))
        if kind == "square":
            w = 2 * r
            section = {"kind": "rect", "w": D(w), "h": D(w)}
            A, per = w * w, 4 * w
            lead = "A %s x %s square" % (fmt(w), fmt(w))
            ring = S.diff(S.cyl(rb + r, w, base=(l, rb, -r)), S.cyl(rb - r, w, base=(l, rb, -r)))
            ref = S.union(S.box((0, -r, -r), (l, r, r)),
                          S.inter(ring, S.half((-1, 0, 0), -l), S.half((0, 1, 0), rb)),
                          S.box((l + rb - r, rb, -r), (l + rb + r, rb + l, r)))
        else:
            section = {"kind": "ring", "r": D(r), "t": D(t)}
            ri = r - t
            A, per = PI * (r * r - ri * ri), 2 * PI * (r + ri)
            lead = "A ring of outer radius %s and wall %s" % (fmt(r), fmt(t))
            ref = S.diff(rod(r), rod(ri))
        bb = ((0, -r, -r), (l + rb + r, rb + l, r))
    text = "%s swept along a path in the plane z = 0: %s." % (lead, route)
    return Core("sketch.sweep", "sketch", dict(kind=kind, r=r, l=l, rb=rb, t=t), text,
                [sweep_step("A", section, path)], "regular", ref=ref, volume=A * length,
                area=per * length + ends * A, centroid=cen, bbox=bb)


# =====================================================================================
# loft
# =====================================================================================

def _frustum(a, b, h, e):
    """A block a x b whose four walls lean in by e over the height h."""
    return S.inter(S.box((0, 0, 0), (a, b, h)), S.half((-h, 0, e), 0), S.half((h, 0, e), a * h),
                   S.half((0, -h, e), 0), S.half((0, h, e), b * h))


def _at(z):
    return sketch_plane((0, 0, z))


@family("sketch.loft", "sketch", ["a", "b", "h", "e"],
        [dict(kind="frustum", a="60", b="40", h="20", e="15"), dict(kind="shift", a="60", b="40", h="20", e="15"),
         dict(kind="cone", a="40", b="40", h="20", e="5"), dict(kind="oblique", a="40", b="40", h="20", e="15"),
         dict(kind="pyramid", a="30", b="30", h="20", e="0"), dict(kind="tip", a="30", b="30", h="20", e="0"),
         # 0.7.0: a narrow block leaning 30 over a height of 8
         dict(kind="shift", a="10", b="40", h="8", e="30", _since="0.7.0")],
        "Two sections joined by straight lines: a rectangle to a smaller one (a frustum), to "
        "the same one moved sideways (a leaning block), a circle to a smaller one (a cone's "
        "frustum), to the same one moved sideways (a leaning cylinder, whose wall is no longer "
        "a cylinder or a cone), and a rectangle or a circle to a single point.")
def sketch_loft(kind, a, b, h, e):
    params = dict(kind=kind, a=a, b=b, h=h, e=e)
    base = rect(0, 0, a, b)
    r = a / 2
    disc = circle((r, r), r)
    cen = bb = area_hi = None
    if kind == "frustum":
        top = rect(e, e, a - e, b - e)
        L = sqrt(h * h + e * e)
        s = e / h
        v, m = _taper_moment(a, b, s, h)
        area = a * b + (a - 2 * e) * (b - 2 * e) + (2 * a - 2 * e) * L + (2 * b - 2 * e) * L
        ref, cen, bb = _frustum(a, b, h, e), (a / 2, b / 2, m / v), ((0, 0, 0), (a, b, h))
        sections = [{"plane": _at(0), "profile": base}, {"plane": _at(h), "profile": top}]
        text = ("A %s x %s rectangle in the plane z = 0, joined by straight lines to the rectangle %s inside it "
                "on every side, %s higher." % (fmt(a), fmt(b), fmt(e), fmt(h)))
    elif kind == "shift":
        top = rect(e, 0, a + e, b)
        v = a * b * h
        area = 2 * a * b + 2 * a * h + 2 * b * sqrt(h * h + e * e)
        ref = S.inter(S.box((0, 0, 0), (a + e, b, h)), S.half((-h, 0, e), 0), S.half((h, 0, -e), a * h))
        cen, bb = ((a + e) / 2, b / 2, h / 2), ((0, 0, 0), (a + e, b, h))
        sections = [{"plane": _at(0), "profile": base}, {"plane": _at(h), "profile": top}]
        text = ("A %s x %s rectangle in the plane z = 0, joined by straight lines to the same rectangle moved %s "
                "along x, %s higher." % (fmt(a), fmt(b), fmt(e), fmt(h)))
    elif kind == "cone":
        v = PI * h * (r * r + r * e + e * e) / 3
        area = PI * (r * r + e * e) + PI * (r + e) * sqrt(h * h + (r - e) ** 2)
        ref = S.cone(r, e, h, base=(r, r, 0))
        cen = (r, r, h * (r * r + 2 * r * e + 3 * e * e) / (4 * (r * r + r * e + e * e)))
        bb = ((0, 0, 0), (a, a, h))
        sections = [{"plane": _at(0), "profile": disc}, {"plane": _at(h), "profile": circle((r, r), e)}]
        text = ("A circle of radius %s in the plane z = 0, joined by straight lines to a circle of radius %s on "
                "the same axis, %s higher." % (fmt(r), fmt(e), fmt(h)))
    elif kind == "oblique":
        v, area, ref = PI * r * r * h, None, None
        area_hi = 2 * PI * r * r + 2 * PI * r * sqrt(h * h + e * e)
        cen = (r + e / 2, r, h / 2)
        sections = [{"plane": _at(0), "profile": disc}, {"plane": _at(h), "profile": circle((r + e, r), r)}]
        text = ("A circle of radius %s in the plane z = 0, joined by straight lines to the same circle moved %s "
                "along x, %s higher." % (fmt(r), fmt(e), fmt(h)))
    elif kind == "pyramid":
        v = a * b * h / 3
        area = a * b + a * sqrt(h * h + b * b / 4) + b * sqrt(h * h + a * a / 4)
        ref = S.inter(S.box((0, 0, 0), (a, b, h)), S.half((-2 * h, 0, a), 0), S.half((2 * h, 0, a), 2 * a * h),
                      S.half((0, -2 * h, b), 0), S.half((0, 2 * h, b), 2 * b * h))
        cen, bb = (a / 2, b / 2, h / 4), ((0, 0, 0), (a, b, h))
        sections = [{"plane": _at(0), "profile": base}, {"apex": {"point": P(a / 2, b / 2, h)}}]
        text = ("A %s x %s rectangle in the plane z = 0, joined by straight lines to the point %s above its "
                "middle." % (fmt(a), fmt(b), fmt(h)))
    else:
        v = PI * r * r * h / 3
        area = PI * r * r + PI * r * sqrt(h * h + r * r)
        ref = S.cone(r, 0, h, base=(r, r, 0))
        cen, bb = (r, r, h / 4), ((0, 0, 0), (a, a, h))
        sections = [{"plane": _at(0), "profile": disc}, {"apex": {"point": P(r, r, h)}}]
        text = ("A circle of radius %s in the plane z = 0, joined by straight lines to the point %s above its "
                "centre." % (fmt(r), fmt(h)))
    return Core("sketch.loft", "sketch", params, text, [loft_step("A", sections)], "regular", ref=ref,
                volume=v, area=area, area_hi=area_hi, centroid=cen, bbox=bb)


LOFT_TOP = ["0.000001", "0.00001", "0.00002", "0.0001", "0.01"]


@family("sketch.loft_top", "sketch", ["a", "h"], ladder(dict(a="30", h="20"), "g", LOFT_TOP)
        # 0.7.0: a tall narrow frustum, a flat wide one, and a top half the tolerance across on
        # a third proportion
        + [dict(a="10", h="40", g="0.05", _since="0.7.0"), dict(a="50", h="5", g="0.01", _since="0.7.0"),
           dict(a="20", h="30", g="0.000005", _since="0.7.0")],
        "A square joined by straight lines to a small square of side g above its middle. As g "
        "falls the top face shrinks toward the apex of a pyramid; under the tolerance it is a "
        "face no wider than the tolerance, which a program may drop.")
def sketch_loft_top(a, h, g):
    e = (a - g) / 2
    L = sqrt(h * h + e * e)
    v, m = _taper_moment(a, a, e / h, h)
    sections = [{"plane": _at(0), "profile": rect(0, 0, a, a)}, {"plane": _at(h), "profile": rect(e, e, a - e, a - e)}]
    text = ("A %s x %s square in the plane z = 0, joined by straight lines to a square of side %s above its "
            "middle, %s higher." % (fmt(a), fmt(a), fmt(g), fmt(h)))
    return Core("sketch.loft_top", "sketch", dict(a=a, h=h, g=g), text, [loft_step("A", sections)],
                "subtol" if g <= TAU else "regular", ref=_frustum(a, a, h, e), volume=v,
                area=a * a + g * g + 2 * (a + g) * L, centroid=(a / 2, a / 2, m / v), bbox=((0, 0, 0), (a, a, h)))
