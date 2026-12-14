"""Projection: a closed curve projected onto a face and used to split it.

A closed profile is drawn in a plane away from the body and projected along a direction
onto a face (where each projecting line first meets the face); the face is split along the
projected curve (`split_face`). The body does not change, so the volume is not the test:
the areas of the two pieces are (`face_area`, each piece picked by a point on it).

On a plane the piece is the profile itself: a disc of radius 10, 100 pi. On a cylinder of
radius R projected square to its axis, a point at x across the axis lands at angle asin(x/R)
from the line facing the projection, and the area element is R dphi dz, so a rectangle
from x0 to x1 and z0 to z1 gives R (asin(x1/R) - asin(x0/R)) (z1 - z0): for |x| <= R/2,
R pi/3 times the height; for 0 <= x <= 3R/5, R asin(3/5) times the height.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, asin
from .fam_base import family, box_step, cyl_step, box_area
from .fam_sketch import sketch_plane, circle, rect
from .item import Core, D, P, pick, TAU

SUB = "sketch"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


def _ask(points):
    return {"op": "measure", "what": ["face_area"], "body": "A", "faces": [pick(p, m) for p, m in points]}


def _measures(areas, perimeters):
    """Each piece's area; its band: the dividing curve moved by TAU moves TAU x its length of
    area, and a part in a billion for the program's integration."""
    return {"face_area.%d" % k: (q(a), TAU * Q(p) + Q(1, 10 ** 9) * 10 ** 4) for k, (a, p) in
            enumerate(zip(areas, perimeters))}


CASES = ["box_circle", "cyl_square", "cyl_offset"]


@family("sketch.project", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A circle projected onto a block's top face and a rectangle projected square to a "
        "half cylinder's axis onto its round face, each splitting the face: the areas of the two "
        "pieces.", label=LABEL)
def sketch_project(case):
    if case == "box_circle":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "split_face", "body": "A", "face": pick((5, 5, 25), 4),
                  "plane": sketch_plane((0, 0, 40)), "profile": circle((30, 20), 10), "dir": P(0, 0, -1)},
                 _ask([((30, 20, 25), 9), ((5, 5, 25), 4)])]
        ref = S.box((0, 0, 0), (60, 40, 25))
        areas = (PI * 100, q(2400) - PI * 100)
        meas = _measures(areas, (63, 263))
        text = ("A 60 x 40 x 25 block with a corner at the origin. A circle of radius 10 centred at (30, 20) in the "
                "plane z = 40, projected along -Z onto the block's top face, splits that face. Report the area of the "
                "piece at (30, 20, 25) (face_area.0) and of the piece at (5, 5, 25) (face_area.1).")
        return Core("sketch.project", SUB, dict(case=case), text, build, ref=ref, volume=q(60000),
                    area=q(box_area(60, 40, 25)), measures=meas)
    # half a cylinder (y >= 0): every projecting line meets the round face once
    R, h = 20, 60
    cyl = [cyl_step("A", (0, 0, 0), R, h), box_step("B", (-R, 0, 0), (2 * R, R, h), mode="intersect", target="A")]
    ref = S.inter(S.cyl(R, h), S.box((-R, 0, 0), (R, R, h)))
    side = PI * R * h
    # the rectangle in the plane y = 50 (sketch x along +X, sketch y along +Z: normal -Y)
    plane = sketch_plane((0, 50, 0), (1, 0, 0), (0, -1, 0))
    if case == "cyl_square":
        prof, inner = rect(-10, 20, 10, 40), PI * R * 20 / 3
        said, at, per, rest = "from x = -10 to 10 and z = 20 to 40", (0, 20, 30), 82, ((16, 12, 30), 7)
    else:
        # (5.6, 19.2) is on the circle (5.6^2 + 19.2^2 = 400) between x = 0 and 12
        prof, inner = rect(0, 10, 12, 50), asin(Q(3, 5)) * R * 40
        said, at, per, rest = "from x = 0 to 12 and z = 10 to 50", (Q(28, 5), Q(96, 5), 30), 106, ((-12, 16, 30), 9)
    build = cyl + [{"op": "split_face", "body": "A", "face": pick(rest[0], rest[1]), "plane": plane, "profile": prof,
                    "dir": P(0, -1, 0)},
                   _ask([(at, 5), rest])]
    meas = _measures((inner, side - inner), (per, per + 2 * 40 + 2 * 63 + 2 * 60))
    text = ("Half a cylinder: a cylinder of radius 20 and height 60 along Z on the origin, intersected with the box "
            "from (-20, 0, 0) to (20, 20, 60) (the half with y >= 0). A rectangle %s in the plane y = 50, "
            "projected along -Y onto the cylinder's round face (where each line first meets it), splits that face. "
            "Report the area of the piece at (%s) (face_area.0) and of the rest of the round face, at (%s) "
            "(face_area.1)." % (said, ", ".join(P(*at)), ", ".join(P(*rest[0]))))
    return Core("sketch.project", SUB, dict(case=case), text, build, ref=ref, volume=PI * R * R * h / 2,
                area=q(2 * R * h) + PI * R * (R + h), measures=meas)
