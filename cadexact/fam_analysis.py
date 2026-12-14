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
from .fam_base import family, box_step, cyl_step, sphere_step, box_area
from .item import Core, P, pick, TAU

SUB = "query"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
CASES = ["thickness_shell", "thickness_tube", "curvature_cylinder", "curvature_sphere", "undercut_groove"]


def _ask(what, **kw):
    st = {"op": "measure", "what": [what], "body": "A"}
    st.update(kw)
    return st


@family("query.analysis", SUB, [], [dict(ONE, case=c) for c in CASES],
        "Readouts of a finished body: the thinnest wall of a hollowed block and of a tube, the "
        "curvature of a cylinder's and a sphere's face (1/R), and the number of undercut faces "
        "of a block with a groove across one side for a pull along Z.", label=LABEL)
def query_analysis(case):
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
