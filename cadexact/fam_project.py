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
import math
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, asin
from .fam_base import family, box_step, cyl_step, box_area
from .fam_sketch import sketch_plane, circle, rect, polygon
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


# 0.7.0. Each design: the body (a block from the origin, or half a cylinder of radius R and
# height h as above), the face split (z+ the block's top, z- its bottom, x+ its face x = a;
# round, flat or cap for the half cylinder's faces), the sketch plane (point, x axis,
# normal; its y axis is the normal times the x axis), the profile in the plane's (u, v),
# the projection, which runs along the plane's normal (one way or the other) as the
# existing three do, the pick of the face to split, the picks of the two pieces with their
# margins, the first piece's area and a bound on the length of its boundary. The second
# piece is the rest of the face.
def _rect(u0, v0, u1, v1):
    return ("rect", (u0, v0, u1, v1))


def _poly(*pts):
    return ("poly", pts)


def _circ(c, r):
    return ("circle", (c, r))


def _a(x):
    return asin(Q(x))


ZDOWN = ((0, 0, -1), (1, 0, 0), (0, 0, 1))              # (dir, x axis, normal)
ZUP = ((0, 0, 1), (1, 0, 0), (0, 0, 1))
YIN = ((0, -1, 0), (1, 0, 0), (0, -1, 0))               # onto a round face, (u, v) = (x, z)
ADDED = {
    # planar faces of a block: the piece is the profile, its own area
    "box_rect": dict(body=("box", 80, 50, 20), face="z+", plane=(0, 0, 35), axes=ZDOWN, profile=_rect(10, 5, 70, 20),
                     split=((75, 45, 20), 4), at=(((40, Q(25, 2), 20), 7), ((75, 45, 20), 4)), piece=900, per=150),
    "box_triangle": dict(body=("box", 50, 50, 10), face="z+", plane=(0, 0, 30), axes=ZDOWN,
                         profile=_poly((10, 10), (40, 10), (10, 40)), split=((45, 45, 10), 4),
                         at=(((18, 18, 10), 7), ((45, 45, 10), 4)), piece=450, per=103),
    "box_circle_offset": dict(body=("box", 40, 30, 20), face="z+", plane=(0, 0, 45), axes=ZDOWN,
                              profile=_circ((14, 15), 12), split=((35, 15, 20), 4),
                              at=(((14, 15, 20), 11), ((35, 15, 20), 4)), piece=PI * 144, per=76),
    "box_hexagon": dict(body=("box", 50, 44, 5), face="z+", plane=(0, 0, 25), axes=ZDOWN,
                        profile=_poly((10, 5), (30, 5), (35, 20), (30, 35), (10, 35), (5, 20)),
                        split=((44, 20, 5), 4), at=(((20, 20, 5), 4), ((44, 20, 5), 4)), piece=750, per=104),
    # a circle in a plane turned about X, projected along its normal: an ellipse of area
    # pi r^2 / cos, cos = 0.8 the normal's Z part
    "box_tilted": dict(body=("box", 60, 60, 10), face="z+", plane=(30, Q(105, 2), 40),
                       axes=((0, Q(-3, 5), Q(-4, 5)), (1, 0, 0), (0, Q(3, 5), Q(4, 5))), profile=_circ((0, 0), 10),
                       split=((5, 5, 10), 4), at=(((30, 30, 10), 9), ((5, 5, 10), 4)), piece=PI * 125, per=72),
    "box_side": dict(body=("box", 50, 48, 24), face="x+", plane=(70, 0, 0), axes=((-1, 0, 0), (0, 1, 0), (1, 0, 0)),
                     profile=_circ((16, 12), 8), split=((50, 40, 12), 7), at=(((50, 16, 12), 7), ((50, 40, 12), 7)),
                     piece=PI * 64, per=51),
    "box_bottom": dict(body=("box", 70, 30, 15), face="z-", plane=(0, 0, -20), axes=ZUP,
                       profile=_poly((15, 5), (45, 5), (55, 25), (25, 25)), split=((63, 15, 0), 6),
                       at=(((35, 15, 0), 9), ((63, 15, 0), 6)), piece=600, per=105),
    # a half cylinder's round face: a rectangle from x0 to x1 and z0 to z1 gives
    # R (asin(x1/R) - asin(x0/R)) (z1 - z0); a side z = a + b x of a polygon adds
    # R (a asin(x/R) - b sqrt(R^2 - x^2)) over its run of x
    "cyl_half": dict(body=("half", 20, 60), face="round", plane=(0, 50, 0), axes=YIN, profile=_rect(0, 5, 10, 55),
                     split=((-12, 16, 30), 11), at=(((Q(28, 5), Q(96, 5), 30), 4), ((-12, 16, 30), 11)),
                     piece=PI * Q(500, 3), per=121),
    "cyl_quarter": dict(body=("half", 20, 40), face="round", plane=(0, 50, 0), axes=YIN, profile=_rect(-12, 10, 16, 30),
                        split=((-16, 12, 35), 4), at=(((0, 20, 20), 9), ((-16, 12, 35), 4)), piece=PI * 200, per=103),
    "cyl_band": dict(body=("half", 20, 50), face="round", plane=(0, 50, 0), axes=YIN, profile=_rect(-16, 5, Q(-28, 5), 45),
                     split=((12, 16, 25), 14), at=(((-12, 16, 25), 4), ((12, 16, 25), 14)),
                     piece=(_a(Q(4, 5)) - _a(Q(7, 25))) * 800, per=106),
    "cyl_grazing": dict(body=("half", 20, 45), face="round", plane=(0, 50, 0), axes=YIN,
                        profile=_rect(16, 20, Q(96, 5), 40),
                        split=[((-12, 16, 30), 14), ((Q(468, 25), Q(176, 25), 10), 7)],
                        at=(((Q(468, 25), Q(176, 25), 30), 1), ((-12, 16, 30), 14)),
                        piece=(_a(Q(24, 25)) - _a(Q(4, 5))) * 400, per=55),
    "cyl_r13": dict(body=("half", 13, 40), face="round", plane=(0, 30, 0), axes=YIN, profile=_rect(5, 10, 12, 30),
                    split=[((-5, 12, 20), 9), ((Q(63, 5), Q(16, 5), 20), 3)],
                    at=(((Q(52, 5), Q(39, 5), 20), 2), ((-5, 12, 20), 9)),
                    piece=(_a(Q(12, 13)) - _a(Q(5, 13))) * 260, per=61),
    "cyl_triangle": dict(body=("half", 25, 50), face="round", plane=(0, 40, 0), axes=YIN,
                         profile=_poly((-15, 10), (20, 10), (-15, 40)), split=((15, 20, 40), 9),
                         at=(((0, 25, 18), 6), ((15, 20, 40), 9)), piece=(PI * 1500 - 750) / 7, per=139),
    "cyl_trapezoid": dict(body=("half", 20, 60), face="round", plane=(0, 50, 0), axes=YIN,
                          profile=_poly((-12, 10), (12, 10), (16, 50), (-16, 50)), split=((Q(-96, 5), Q(28, 5), 30), 4),
                          at=(((0, 20, 30), 9), ((Q(-96, 5), Q(28, 5), 30), 4)),
                          piece=_a(Q(4, 5)) * 6400 - _a(Q(3, 5)) * 4800 - 1600, per=155),
    "cyl_parallelogram": dict(body=("half", 20, 55), face="round", plane=(0, 50, 0), axes=YIN,
                              profile=_poly((-12, 10), (12, 20), (12, 50), (-12, 40)), split=((16, 12, 30), 3),
                              at=(((0, 20, 30), 9), ((16, 12, 30), 3)), piece=_a(Q(3, 5)) * 1200, per=132),
    # the half cylinder's flat face (y = 0) and its top (a half disc): the profile's own area
    "cyl_flat": dict(body=("half", 20, 70), face="flat", plane=(0, -30, 0), axes=((0, 1, 0), (-1, 0, 0), (0, 1, 0)),
                     profile=_rect(-5, 10, 15, 50), split=((15, 0, 30), 4), at=(((-5, 0, 30), 9), ((15, 0, 30), 4)),
                     piece=800, per=120),
    "cyl_cap": dict(body=("half", 20, 30), face="cap", plane=(0, 0, 50), axes=ZDOWN, profile=_circ((0, 10), 5),
                    split=((-13, 7, 30), 4), at=(((0, 10, 30), 4), ((-13, 7, 30), 4)), piece=PI * 25, per=32),
}


def _face_size(body, face):
    """The face's area and a bound on its boundary's length."""
    if body[0] == "box":
        a, b, c = body[1:]
        u, v = {"z+": (a, b), "z-": (a, b), "x+": (b, c)}[face]
        return q(u * v), 2 * (u + v)
    R, h = body[1:]
    if face == "round":
        return PI * R * h, 2 * h + 2 * math.ceil(math.pi * R)
    if face == "flat":
        return q(2 * R * h), 2 * (2 * R + h)
    return PI * Q(R * R, 2), 2 * R + math.ceil(math.pi * R)


FACE_SAID = {"z+": "the block's top face", "z-": "the block's bottom face", "x+": "the block's face x = %s",
             "round": "the half cylinder's round face", "flat": "the half cylinder's flat face (y = 0)",
             "cap": "the half cylinder's top face (z = %s)"}


def _world(point, xa, nrm, u, v):
    ya = (nrm[1] * xa[2] - nrm[2] * xa[1], nrm[2] * xa[0] - nrm[0] * xa[2], nrm[0] * xa[1] - nrm[1] * xa[0])
    return tuple(Q(point[k]) + Q(u) * xa[k] + Q(v) * ya[k] for k in range(3))


def _plane_said(point, nrm):
    axis = [k for k in range(3) if nrm[k] != 0]
    if len(axis) == 1:
        return "the plane %s = %s" % ("xyz"[axis[0]], D(point[axis[0]]))
    return "the plane through (%s) square to (%s)" % (", ".join(P(*point)), ", ".join(P(*nrm)))


def _dir_said(d):
    axis = [k for k in range(3) if d[k] != 0]
    if len(axis) == 1:
        return ("-" if d[axis[0]] < 0 else "+") + "XYZ"[axis[0]]
    return "(%s)" % ", ".join(P(*d))


def _project_added(case):
    g = ADDED[case]
    body, face = g["body"], g["face"]
    (d, xa, nrm), point = g["axes"], g["plane"]
    plane = sketch_plane(point, xa, nrm)
    kind, spec = g["profile"]
    if kind == "rect":
        prof = rect(*spec)
        u0, v0, u1, v1 = spec
        corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        said = "a rectangle with corners " + ", ".join("(%s)" % ", ".join(P(*_world(point, xa, nrm, *c))) for c in corners)
    elif kind == "poly":
        prof = polygon(*spec)
        said = "a polygon through " + ", ".join("(%s)" % ", ".join(P(*_world(point, xa, nrm, *c))) for c in spec)
    else:
        (cu, cv), r = spec
        prof = circle((cu, cv), r)
        said = "a circle of radius %s centred at (%s)" % (D(r), ", ".join(P(*_world(point, xa, nrm, cu, cv))))
    if body[0] == "box":
        a, b, c = body[1:]
        steps = [box_step("A", (0, 0, 0), (a, b, c))]
        ref = S.box((0, 0, 0), (a, b, c))
        vol, area = q(a * b * c), q(box_area(a, b, c))
        body_said = "A %s x %s x %s block with a corner at the origin." % (D(a), D(b), D(c))
        where = FACE_SAID[face] % D(a) if face == "x+" else FACE_SAID[face]
    else:
        R, h = body[1:]
        steps = [cyl_step("A", (0, 0, 0), R, h), box_step("B", (-R, 0, 0), (2 * R, R, h), mode="intersect", target="A")]
        ref = S.inter(S.cyl(R, h), S.box((-R, 0, 0), (R, R, h)))
        vol, area = PI * Q(R * R * h, 2), q(2 * R * h) + PI * R * (R + h)
        body_said = ("Half a cylinder: a cylinder of radius %s and height %s along Z on the origin, intersected with the "
                     "box from (%s, 0, 0) to (%s, %s, %s) (the half with y >= 0)." % (D(R), D(h), D(-R), D(R), D(R), D(h)))
        where = FACE_SAID[face] % D(h) if face == "cap" else FACE_SAID[face]
    (at0, m0), (at1, m1) = g["at"]
    # one pick, or several on the one face (a pick on each side of where a program may keep
    # the face in two pieces: the face is split whole, README `split_face`); `face` stays the
    # first pick, for a program whose face is one piece
    split = g["split"]
    picked = ({"face": pick(*split[0]), "faces": [pick(*s) for s in split]} if isinstance(split, list)
              else {"face": pick(*split)})
    build = steps + [dict({"op": "split_face", "body": "A"}, **picked, plane=plane, profile=prof, dir=P(*d)),
                     _ask([(at0, m0), (at1, m1)])]
    whole, rim = _face_size(body, face)
    piece = q(g["piece"])
    meas = _measures((piece, whole - piece), (g["per"], g["per"] + rim))
    text = ("%s %s in %s, projected along %s onto %s (where each line first meets it), splits that face. Report the "
            "area of the piece at (%s) (face_area.0) and of the rest of the face, at (%s) (face_area.1)."
            % (body_said, said[0].upper() + said[1:], _plane_said(point, nrm), _dir_said(d), where,
               ", ".join(P(*at0)), ", ".join(P(*at1))))
    return Core("sketch.project", SUB, dict(case=case), text, build, ref=ref, volume=vol, area=area, measures=meas)


@family("sketch.project", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A circle projected onto a block's top face and a rectangle projected square to a "
        "half cylinder's axis onto its round face, each splitting the face: the areas of the two "
        "pieces.", label=LABEL)
def sketch_project(case):
    if case in ADDED:
        return _project_added(case)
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
