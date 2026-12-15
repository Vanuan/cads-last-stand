"""Analysis readouts: the thinnest wall, the curvature of a face, the undercut faces.

Questions asked of a finished body whose answers are forced:
- `min_thickness`: the least thickness of material behind any point of the body's faces,
  along the inward normal: a hollowed block's wall, t; a tube's wall, its two radii apart;
- `curvature`: the largest principal curvature of a picked face (its magnitude): 1/R on a
  cylinder of radius R and on a sphere;
- `undercut` for a pull direction: the number of faces with a point from which the line
  along +pull and the line along -pull both pass through the body's inside (neither mold
  half can be drawn off it). A block with a groove cut across one side: the groove's top,
  bottom and back.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, sphere_step, box_area, fmt
from .item import Core, P, pick, TAU

SUB = "query"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = ["thickness_shell", "thickness_tube", "curvature_cylinder", "curvature_sphere", "undercut_groove"]


def _ask(what, **kw):
    st = {"op": "measure", "what": [what], "body": "A"}
    st.update(kw)
    return st


# 0.7.0: (kind, sizes). Shells: a block a x b x c hollowed to t with the named faces open;
# tubes: radii R > r, height h; curvature: a face of a cylinder, a ball, a hole or a void,
# picked at a point with the margin to every other face.
ADDED = {
    "shell_cube": ("shell", (50, 50, 50), 1, ["top"]),
    "shell_open_end": ("shell", (100, 20, 10), Q(1, 2), ["+x"]),
    "shell_both_ends": ("shell", (30, 30, 60), 3, ["top", "bottom"]),
    "shell_wide": ("shell", (80, 60, 20), 5, ["top"]),
    "tube_wide": ("tube", 50, 45, 10),
    "tube_slim": ("tube", 3, 1, 100),
    "tube_thin": ("tube", 25, Q(49, 2), 40),
    "tube_short": ("tube", 12, 2, 6),
    "tube_even": ("tube", 10, 6, 4),
    "curvature_rod": ("cylinder", 2, 50, (Q(-8, 5), Q(-6, 5), 25), 20),
    "curvature_drum": ("cylinder", 40, 5, (-32, -24, Q(5, 2)), 2),
    "curvature_bead": ("ball", Q(1, 2), (Q(-3, 10), Q(-2, 5), 0), Q(1, 4)),
    "curvature_globe": ("ball", 100, (-48, -64, 60), 50),
    "curvature_hole": ("hole", 5, (16, 17, 10), 8),
    "curvature_void": ("void", 10, (-6, -8, 0), 15),
}


@family("query.analysis", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "Readouts of a finished body: the thinnest wall of a hollowed block and of a tube, the "
        "curvature of a cylinder's and a sphere's face (1/R), and the number of undercut faces "
        "of a block with a groove across one side for a pull along Z.", label=LABEL)
def query_analysis(case):
    if case in ADDED:
        return _analysis_added(case)
    if case == "thickness_shell":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "shell", "body": "A", "open": [pick((30, 20, 25), 15)], "t": "2"},
                 _ask("min_thickness")]
        ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.box((2, 2, 2), (58, 38, 25)))
        v = q(60000 - 56 * 36 * 23)
        text = ("A 60 x 40 x 25 block with a corner at the origin hollowed to a wall of 2, its top face open. Report the "
                "least thickness of its walls (min_thickness).")
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=ref, volume=v, area_hi=q(20000),
                    measures={"min_thickness": (q(2), 2 * TAU + Q(1, 10 ** 7))}, traps={"not hollowed": q(60000)})
    if case == "thickness_tube":
        build = [cyl_step("A", (0, 0, 0), 20, 50), cyl_step("B", (0, 0, 0), 17, 50, mode="cut", target="A"),
                 _ask("min_thickness")]
        ref = S.diff(S.cyl(20, 50), S.cyl(17, 50))
        text = ("A tube: a cylinder of radius 20 and height 50 along Z on the origin less a cylinder of radius 17 on the "
                "same axis. Report the least thickness of its wall (min_thickness).")
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=ref, volume=PI * (400 - 289) * 50,
                    area=PI * (2 * (400 - 289) + 2 * 37 * 50), measures={"min_thickness": (q(3), 2 * TAU + Q(1, 10 ** 7))})
    if case == "curvature_cylinder":
        build = [cyl_step("A", (0, 0, 0), 15, 40), _ask("curvature", face=pick((15, 0, 20), 10))]
        text = ("A cylinder of radius 15 and height 40 along Z on the origin. Report the curvature of its round face at "
                "(15, 0, 20): the larger principal curvature, 1 over the radius of curvature (curvature).")
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=S.cyl(15, 40), volume=PI * 9000,
                    area=PI * 2 * 15 * 55, measures={"curvature": (q(Q(1, 15)), TAU / 225 + Q(1, 10 ** 12))})
    if case == "curvature_sphere":
        build = [sphere_step("A", (0, 0, 0), 12), _ask("curvature", face=pick((0, 0, 12), 10))]
        text = ("A ball of radius 12 on the origin. Report the curvature of its face at (0, 0, 12): 1 over the radius "
                "of curvature (curvature).")
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=S.sphere(12), volume=PI * 2304,
                    area=PI * 576, measures={"curvature": (q(Q(1, 12)), TAU / 144 + Q(1, 10 ** 12))})
    # a groove 10 high and 5 deep across the +X side, from z = 10 to 20
    build = [box_step("A", (0, 0, 0), (60, 40, 30)), box_step("G", (55, 0, 10), (5, 40, 10), mode="cut", target="A"),
             _ask("undercut", pull=P(0, 0, 1))]
    ref = S.diff(S.box((0, 0, 0), (60, 40, 30)), S.box((55, 0, 10), (60, 40, 20)))
    text = ("A 60 x 40 x 30 block with a corner at the origin less the box from (55, 0, 10) to (60, 40, 20): a groove "
            "10 high and 5 deep across its +X side. For a pull along Z, report how many faces have a point from which "
            "the line along +Z and the line along -Z both pass through the body's inside (undercut).")
    return Core("query.analysis", SUB, dict(case=case), text, build, ref=ref, volume=q(72000 - 2000),
                area=q(box_area(60, 40, 30) + 2 * 5 * 40 - 2 * 50), measures={"undercut": (q(3), Q(1, 2))})


# the face a shell leaves open: (pick point, the inner box's side that opens)
def _opening(face, a, b, c):
    return {"top": ((a / 2, b / 2, c), (2, 1)), "bottom": ((a / 2, b / 2, 0), (2, 0)),
            "+x": ((a, b / 2, c / 2), (0, 1))}[face]


def _analysis_added(case):
    spec = ADDED[case]
    kind = spec[0]
    thick = (2 * TAU + Q(1, 10 ** 7))
    if kind == "shell":
        _, size, t, faces = spec
        a, b, c = (Q(x) for x in size)
        t = Q(t)
        lo, hi = [t, t, t], [a - t, b - t, c - t]
        picks, words = [], []
        for f in faces:
            at, (ax, side) = _opening(f, a, b, c)
            other = [x for k, x in enumerate((a, b, c)) if k != ax]
            picks.append(pick(at, int(min(other) * 3 / 8)))
            (hi if side else lo)[ax] = (a, b, c)[ax] if side else 0
            words.append({"top": "its top face", "bottom": "its bottom face", "+x": "its end face x = %s" % fmt(a)}[f])
        inner = [h - l for l, h in zip(lo, hi)]
        opened = [inner[1] * inner[2], inner[0] * inner[2], inner[0] * inner[1]]
        holes = sum(opened[_opening(f, a, b, c)[1][0]] for f in faces)
        v = a * b * c - inner[0] * inner[1] * inner[2]
        area = box_area(a, b, c) + box_area(*inner) - 2 * holes
        build = [box_step("A", (0, 0, 0), (a, b, c)), {"op": "shell", "body": "A", "open": picks, "t": fmt(t)},
                 _ask("min_thickness")]
        ref = S.diff(S.box((0, 0, 0), (a, b, c)), S.box(tuple(lo), tuple(hi)))
        text = ("A %s x %s x %s block with a corner at the origin hollowed to a wall of %s, %s open. Report the least "
                "thickness of its walls (min_thickness)." % (fmt(a), fmt(b), fmt(c), fmt(t), " and ".join(words)))
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=ref, volume=q(v), area=q(area),
                    measures={"min_thickness": (q(min(t, *[s for s in (a, b, c)])), thick)},
                    traps={"not hollowed": q(a * b * c)}, numeric=t >= 1)
    if kind == "tube":
        _, R, r, h = spec
        R, r, h = Q(R), Q(r), Q(h)
        build = [cyl_step("A", (0, 0, 0), R, h), cyl_step("B", (0, 0, 0), r, h, mode="cut", target="A"),
                 _ask("min_thickness")]
        text = ("A tube: a cylinder of radius %s and height %s along Z on the origin less a cylinder of radius %s on "
                "the same axis. Report the least thickness of its material behind any point of its faces, along "
                "the inward normal (min_thickness)." % (fmt(R), fmt(h), fmt(r)))
        # the wall is R - r thick through its round faces and h through its flat ends
        return Core("query.analysis", SUB, dict(case=case), text, build, ref=S.diff(S.cyl(R, h), S.cyl(r, h)),
                    volume=PI * (R * R - r * r) * h, area=PI * (2 * (R * R - r * r) + 2 * (R + r) * h),
                    measures={"min_thickness": (q(min(R - r, h)), thick)}, numeric=R - r >= 1)
    _, R, at, margin = spec[0], Q(spec[1]), spec[-2], Q(spec[-1])
    at = tuple(Q(x) for x in at)
    band = TAU / (R * R) + Q(1, 10 ** 12)
    if kind == "cylinder":
        h = Q(spec[2])
        build = [cyl_step("A", (0, 0, 0), R, h)]
        ref, v, area = S.cyl(R, h), PI * R * R * h, PI * (2 * R * R + 2 * R * h)
        what = "A cylinder of radius %s and height %s along Z on the origin. Report the curvature of its round face" % (
            fmt(R), fmt(h))
    elif kind == "ball":
        build = [sphere_step("A", (0, 0, 0), R)]
        ref, v, area = S.sphere(R), PI * R ** 3 * Q(4, 3), PI * 4 * R * R
        what = "A ball of radius %s on the origin. Report the curvature of its face" % fmt(R)
    elif kind == "hole":
        build = [box_step("A", (0, 0, 0), (40, 40, 20)), cyl_step("H", (20, 20, 0), R, 20, mode="cut", target="A")]
        ref = S.diff(S.box((0, 0, 0), (40, 40, 20)), S.cyl(R, 20, base=(20, 20, 0)))
        v, area = q(32000) - PI * R * R * 20, q(box_area(40, 40, 20)) + PI * (40 * R - 2 * R * R)
        what = ("A 40 x 40 x 20 block with a corner at the origin and a through hole of radius %s along Z at (20, 20). "
                "Report the curvature of the hole's wall" % fmt(R))
    else:
        build = [sphere_step("A", (0, 0, 0), 30), sphere_step("V", (0, 0, 0), R, mode="cut", target="A")]
        ref = S.diff(S.sphere(30), S.sphere(R))
        v, area = PI * (27000 - R ** 3) * Q(4, 3), PI * 4 * (900 + R * R)
        what = ("A ball of radius 30 on the origin with a ball of radius %s about the same centre cut from inside it "
                "(a sealed void). Report the curvature of the void's face" % fmt(R))
    if sum(x * x for x in at) and kind in ("ball", "void") and sum(x * x for x in at) != R * R:
        raise ValueError("the pick is not on the sphere")
    build.append(_ask("curvature", face=pick(at, margin)))
    text = "%s at (%s): the larger principal curvature, 1 over the radius of curvature (curvature)." % (
        what, ", ".join(fmt(x) for x in at))
    return Core("query.analysis", SUB, dict(case=case), text, build, ref=ref, volume=v, area=area,
                measures={"curvature": (q(1 / R), band)})
