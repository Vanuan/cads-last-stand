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


SPRINGS = [("1", "1", "5", "3"), ("5", "0.5", "30", "1.5"), ("10", "1", "10", "2.5"), ("0.5", "3", "15", "10"),
           ("2", "4", "6", "9"), ("1.25", "2", "40", "5"), ("4", "1.5", "12", "3.1"), ("3", "5", "50", "12"),
           ("6", "0.25", "4", "1"), ("1.5", "6", "7", "20"), ("2", "2.5", "25", "5.01"), ("7", "1", "3", "2.2"),
           ("0.25", "8", "30", "40"), ("3.5", "3", "9", "6.5"), ("2.75", "0.8", "18", "2"), ("9", "2", "6", "4.5"),
           ("1", "10", "11", "25"), ("5", "3", "100", "7")]


@family("helix.spring", SUB, [], [dict(ONE, turns="3"), dict(ONE, turns="2.5")]
        + [dict(ONE, turns=n, r=r, R=R, pitch=p, _since="0.7.0") for n, r, R, p in SPRINGS],
        "A spring: a disc of radius 2 whose centre is 20 from the axis, swept round it at pitch "
        "10, three turns and two and a half; volume pi r^2 x 2 pi R x turns.", label=LABEL)
def helix_spring(turns, r=2, R=20, pitch=10):
    v = PI * PI * r * r * R * 2 * turns
    text = "A disc of radius %s in the plane y = 0 with its centre at (%s, 0, 0), %s." % (fmt(r), fmt(R), _how(pitch, turns))
    if pitch < 2 * r or R <= r:
        raise ValueError("the turns meet, or the disc crosses the axis")
    params = dict(turns=turns) if (r, R, pitch) == (2, 20, 10) else dict(turns=turns, r=r, R=R, pitch=pitch)
    return _core("helix.spring", params, text, [helix_step("A", circle((R, 0), r), pitch, turns)], v,
                 _area_hi(PI * r * 2, R + r, pitch, turns, PI * r * r))


# a ridge on, or a groove in, a cylinder of radius 10 and height 40: a profile 2 tall from
# z = 5, four turns at pitch 5 (it ends at z = 27)
THREAD = {
    "square_ridge": ("join", rect(10, 5, 12, 7), PI * 352, "a 2 x 2 square on the wall"),
    "triangle_ridge": ("join", polygon((10, 5), (12, 6), (10, 7)), PI * Q(512, 3), "a triangle 2 out and 2 tall on the wall"),
    "square_groove": ("cut", rect(8, 5, 10, 7), PI * 288, "a 2 x 2 square in the wall"),
}


# 0.7.0: (kind, cylinder radius Rc and height H, profile size s, its lowest point z0, pitch,
# turns). A square s x s on the wall (ridge, Rc to Rc + s) or in it (groove, Rc - s to Rc), or
# a triangle s out and s tall on it; the pitch is more than s, so no turn meets the next, and
# the last turn ends below the top.
THREADS = [("square_ridge", "5", "30", "1", "2", "1.5", "10"), ("square_ridge", "20", "60", "4", "5", "4.5", "8"),
           ("square_ridge", "2", "50", "0.5", "1", "10", "4"), ("square_ridge", "30", "20", "3", "2", "12", "1"),
           ("square_ridge", "8", "40", "2", "3", "2.2", "15"), ("square_ridge", "15", "100", "6", "10", "8.5", "9"),
           ("triangle_ridge", "5", "30", "2", "1", "2.1", "12"), ("triangle_ridge", "25", "45", "5", "5", "5.5", "6"),
           ("triangle_ridge", "3", "80", "1", "2", "1.25", "50"), ("triangle_ridge", "12", "24", "3", "4", "16", "1"),
           ("triangle_ridge", "40", "30", "10", "1", "12", "1.5"), ("square_groove", "5", "30", "1", "2", "1.5", "10"),
           ("square_groove", "20", "60", "4", "5", "4.5", "8"), ("square_groove", "3", "60", "2.5", "4", "5", "9"),
           ("square_groove", "50", "20", "1", "2", "1.1", "15"), ("square_groove", "10", "100", "8", "3", "9.5", "8"),
           ("square_groove", "6", "36", "0.5", "1", "0.55", "60")]


@family("helix.thread", SUB, [], [dict(ONE, kind=k) for k in THREAD]
        + [dict(ONE, kind=k, Rc=Rc, H=H, s=s_, z0=z0, pitch=p, turns=n, _since="0.7.0")
           for k, Rc, H, s_, z0, p, n in THREADS],
        "A thread on a cylinder of radius 10: a square or triangular ridge joined to its wall, "
        "and a square groove cut into it, each a profile in the plane through the axis swept "
        "four turns at pitch 5.", label=LABEL)
def helix_thread(kind, Rc=None, H=None, s=None, z0=None, pitch=None, turns=None):
    if Rc is not None:
        return _helix_thread(kind, Rc, H, s, z0, pitch, turns)
    mode, prof, swept, what = THREAD[kind]
    cyl = PI * 4000
    v = cyl + swept if mode == "join" else cyl - swept
    text = ("A cylinder of radius 10 and height 40 along +Z on the origin; then %s, in the plane y = 0 with its "
            "lowest point at z = 5, %s, %s the cylinder." % (what, _how(5, 4), "joined to" if mode == "join" else "cut from"))
    build = [cyl_step("C", (0, 0, 0), 10, 40), helix_step("T", prof, 5, 4, mode=mode, target="C")]
    return _core("helix.thread", dict(kind=kind), text, build, v,
                 PI * 1000 + _area_hi(q(8), 12, 5, 4, q(4)), traps={"noop": cyl})


PITCH = ["-0.01", "-0.00001", "0", "0.00001", "0.00002", "0.01", "1"]


PITCHES = [("0", "4", "1", "10", "2"), ("0.5", "1", "5", "30", "4"), ("-1", "3", "3", "5", "5"),
           ("-3", "6", "2", "15", "3"), ("0.000005", "2", "0.5", "40", "6"), ("-0.000005", "1", "4", "8", "2.5"),
           ("10", "5", "10", "1", "2"), ("-9", "10", "1", "20", "1.5"), ("0.01", "2", "6", "12", "4"),
           ("0", "0.5", "2", "25", "8"), ("-0.01", "8", "8", "50", "2"), ("0.00002", "3", "1.5", "3", "3"),
           ("-0.00002", "1", "3", "6", "3")]


@family("helix.pitch", SUB, [], [dict(ONE, g=g) for g in PITCH]
        + [dict(ONE, g=g, h=h, w=w, R0=R0, n=n, _since="0.7.0") for g, h, w, R0, n in PITCHES],
        "A 2 x 2 square, 20 to 22 from the axis, swept three turns at pitch 2 + g: the turns are "
        "g apart for g > 0, touch along a helical face at g = 0, and overlap for g < 0, where "
        "the swept set's volume is the width integral times (n - 1) p + h.", label=LABEL)
def helix_pitch(g, n=3, h=2, w=None, R0=None):
    if w is not None:
        return _helix_pitch(g, n, h, w, R0)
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


def _helix_pitch(g, n, h, w, R0):
    p = h + g
    if p <= 0:
        raise ValueError("no pitch")
    width = PI * ((R0 + w) ** 2 - R0 * R0)      # the integral of 2 pi r over R0 <= r <= R0 + w
    v = width * h * n if g >= 0 else width * ((n - 1) * p + h)
    klass = "subtol" if 0 < abs(g) <= TAU else "degenerate" if g == 0 else "regular"
    text = ("A %s x %s rectangle from (%s, 0, 0) to (%s, 0, %s) in the plane y = 0, %s."
            % (fmt(w), fmt(h), fmt(R0), fmt(R0 + w), fmt(h), _how(p, n)))
    traps = {"overlap counted twice": width * h * n} if g < 0 else {}
    return _core("helix.pitch", dict(g=g, h=h, w=w, R0=R0, n=n), text,
                 [helix_step("A", rect(R0, 0, R0 + w, h), p, n)], v,
                 _area_hi(2 * (w + h), R0 + w, p, n, w * h), klass, traps)


def _helix_thread(kind, Rc, H, s, z0, pitch, turns):
    # the pitch more than the profile's height (at equal the turns would touch), the last turn
    # below the top, a groove short of the axis
    if pitch <= s or z0 + pitch * turns + s >= H or (kind == "square_groove" and s >= Rc):
        raise ValueError("the thread meets itself, leaves the cylinder or reaches the axis")
    if kind == "square_ridge":
        mode, prof, area, rbar = "join", rect(Rc, z0, Rc + s, z0 + s), s * s, Rc + s / 2
        what, per, ends = "a %s x %s square on the wall" % (fmt(s), fmt(s)), 4 * s, s * s
    elif kind == "triangle_ridge":
        mode, prof, area, rbar = "join", polygon((Rc, z0), (Rc + s, z0 + s / 2), (Rc, z0 + s)), s * s / 2, Rc + s / 3
        what, per, ends = "a triangle %s out and %s tall on the wall" % (fmt(s), fmt(s)), 4 * s, s * s / 2
    else:
        mode, prof, area, rbar = "cut", rect(Rc - s, z0, Rc, z0 + s), s * s, Rc - s / 2
        what, per, ends = "a %s x %s square in the wall" % (fmt(s), fmt(s)), 4 * s, s * s
    swept = PI * 2 * turns * area * rbar        # Pappus along the screw motion
    cyl = PI * Rc * Rc * H
    v = cyl + swept if mode == "join" else cyl - swept
    text = ("A cylinder of radius %s and height %s along +Z on the origin; then %s, in the plane y = 0 with its "
            "lowest point at z = %s, %s, %s the cylinder." % (fmt(Rc), fmt(H), what, fmt(z0), _how(pitch, turns),
                                                             "joined to" if mode == "join" else "cut from"))
    build = [cyl_step("C", (0, 0, 0), Rc, H), helix_step("T", prof, pitch, turns, mode=mode, target="C")]
    # the cylinder's own faces, plus the swept skin's bound
    return _core("helix.thread", dict(kind=kind, Rc=Rc, H=H, s=s, z0=z0, pitch=pitch, turns=turns), text, build, v,
                 PI * 2 * Rc * (Rc + H) + _area_hi(q(per), Rc + s, pitch, turns, q(ends)), traps={"noop": cyl})
