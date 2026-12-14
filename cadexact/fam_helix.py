"""Helical features: a profile in a plane through an axis, carried round the axis while it
rises a pitch per turn (a screw motion).

The recipe step is `helix_sweep` (adapters/README.md): the profile lies in the sketch
plane, whose v direction is the axis, at u > 0 (u is the distance from the axis). It
turns `turns` times about the axis by the right-hand rule and rises `pitch` along it per
turn; the solid ends in the profile's first and last places, two half planes through
the axis.

The volume does not depend on the pitch while the turns do not overlap. In cylindrical
coordinates the screw motion is (r, z, t) -> (r, t, z + p t / 2 pi): a shear in (t, z),
which keeps the volume element r dr dt dz. So the swept volume is 2 pi n times the
integral of r over the profile, Pappus's area x the path of its centroid (docs/
DERIVATIONS.md, "Helical sweeps"), as long as every point is swept once: the profile's
axial height is at most the pitch. For a rectangle h tall that is overlapped by the next
turn (pitch p < h), the union at each angle is one interval (n - 1) p + h long, so the
volume is the profile's width integral times that; the ladder moves the pitch through h.

There is no reference solid for a helix (cadexact.solid has none): the volume is checked
by integrating the swept set's z extent over (r, t) in tests/test_helix.py.
"""
from fractions import Fraction as Q

from .exact import PI, q
from .fam_base import family, cyl_step, fmt
from .fam_sketch import polygon, rect, circle, sketch_plane
from .item import Core, D, P, TAU

SUB = "helix"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
# the profile's plane: the half plane y = 0, x > 0 seen from -y, so u is x and v is z
PLANE = sketch_plane((0, 0, 0), (1, 0, 0), (0, -1, 0))
AXIS = {"point": P(0, 0, 0), "dir": P(0, 0, 1)}


def helix_step(name, profile, pitch, turns, mode="new", target=None):
    st = {"op": "helix_sweep", "name": name, "mode": mode}
    if mode != "new":
        st["target"] = target
    st.update(axis=AXIS, plane=PLANE, profile=profile, pitch=D(pitch), turns=D(turns))
    return st


def _area_hi(perimeter, rmax, pitch, turns, ends):
    """An upper bound on the swept surface's area: every boundary point travels at most
    2 pi rmax + pitch per turn, plus the two end faces."""
    return perimeter * (PI * 2 * rmax + pitch) * turns + 2 * ends


def _core(fam, params, text, build, volume, area_hi, klass="regular", traps=None):
    return Core(fam, SUB, params, text, build, klass, volume=volume, area_hi=area_hi, traps=traps or {})


def _how(pitch, turns):
    return ("carried %s turns about the Z axis (counter-clockwise seen from +Z) while it rises %s per turn"
            % (fmt(turns), fmt(pitch)))


@family("helix.spring", SUB, [], [dict(ONE, turns="3"), dict(ONE, turns="2.5")],
        "A spring: a disc of radius 2 whose centre is 20 from the axis, swept round it at pitch "
        "10, three turns and two and a half; volume pi r^2 x 2 pi R x turns.", label=LABEL)
def helix_spring(turns, r=2, R=20, pitch=10):
    v = PI * PI * r * r * R * 2 * turns
    text = "A disc of radius %s in the plane y = 0 with its centre at (%s, 0, 0), %s." % (fmt(r), fmt(R), _how(pitch, turns))
    return _core("helix.spring", dict(turns=turns), text, [helix_step("A", circle((R, 0), r), pitch, turns)], v,
                 _area_hi(PI * r * 2, R + r, pitch, turns, PI * r * r))


# a ridge on, or a groove in, a cylinder of radius 10 and height 40: a profile 2 tall from
# z = 5, four turns at pitch 5 (it ends at z = 27)
THREAD = {
    "square_ridge": ("join", rect(10, 5, 12, 7), PI * 352, "a 2 x 2 square on the wall"),
    "triangle_ridge": ("join", polygon((10, 5), (12, 6), (10, 7)), PI * Q(512, 3), "a triangle 2 out and 2 tall on the wall"),
    "square_groove": ("cut", rect(8, 5, 10, 7), PI * 288, "a 2 x 2 square in the wall"),
}


@family("helix.thread", SUB, [], [dict(ONE, kind=k) for k in THREAD],
        "A thread on a cylinder of radius 10: a square or triangular ridge joined to its wall, "
        "and a square groove cut into it, each a profile in the plane through the axis swept "
        "four turns at pitch 5.", label=LABEL)
def helix_thread(kind):
    mode, prof, swept, what = THREAD[kind]
    cyl = PI * 4000
    v = cyl + swept if mode == "join" else cyl - swept
    text = ("A cylinder of radius 10 and height 40 along +Z on the origin; then %s, in the plane y = 0 with its "
            "lowest point at z = 5, %s, %s the cylinder." % (what, _how(5, 4), "joined to" if mode == "join" else "cut from"))
    build = [cyl_step("C", (0, 0, 0), 10, 40), helix_step("T", prof, 5, 4, mode=mode, target="C")]
    return _core("helix.thread", dict(kind=kind), text, build, v,
                 PI * 1000 + _area_hi(q(8), 12, 5, 4, q(4)), traps={"noop": cyl})


PITCH = ["-0.01", "-0.00001", "0", "0.00001", "0.00002", "0.01", "1"]


@family("helix.pitch", SUB, [], [dict(ONE, g=g) for g in PITCH],
        "A 2 x 2 square, 20 to 22 from the axis, swept three turns at pitch 2 + g: the turns are "
        "g apart for g > 0, touch along a helical face at g = 0, and overlap for g < 0, where "
        "the swept set's volume is the width integral times (n - 1) p + h.", label=LABEL)
def helix_pitch(g, n=3, h=2):
    p = h + g
    width = PI * (22 * 22 - 20 * 20)           # the integral of 2 pi r over 20 <= r <= 22
    if g >= 0:
        v = width * h * n
    else:
        v = width * ((n - 1) * p + h)
    klass = "subtol" if 0 < abs(g) <= TAU else "degenerate" if g == 0 else "regular"
    text = "A 2 x 2 square from (20, 0, 0) to (22, 0, 2) in the plane y = 0, %s." % _how(p, n)
    # a program that sweeps each turn on its own and adds them counts the overlap twice
    traps = {"overlap counted twice": width * h * n} if g < 0 else {}
    return _core("helix.pitch", dict(g=g), text, [helix_step("A", rect(20, 0, 22, 2), p, n)], v,
                 _area_hi(q(8), 22, p, n, q(4)), klass, traps)
