"""Three more kinds of round and bevel: a radius that varies along the edge, a full round
across a thin face, and a chamfer given by a distance and an angle.

- blend.fillet_variable: a round whose radius runs linearly from r0 to r1 along a straight
  edge of a block. If every section square to the edge is a quarter circle of the local
  radius, the volume taken away is (1 - pi/4) times the integral of r(s)^2 ds. But that
  is a convention, not a consequence: a blend whose sections are circles in the planes
  square to the edge and a rolling ball of changing radius (the envelope of the balls)
  touch the faces along the same two lines and differ in between, by a little that grows
  with the slope of r. Both are tangent to the faces, and programs document either. So
  these items are `convention`: the quarter-circle value is recorded, not scored.
- blend.full_round: the thin end face of a slab replaced by a half cylinder tangent to
  both broad faces (`full_round`, a step of its own: the radius is not given, it is
  whatever touches the three faces). Degenerate in the corpus's sense: the middle face
  vanishes by design.
- blend.chamfer_angle: a chamfer by a setback d on one face and an angle from that face
  whose tangent is rational (3/4 and 12/5, with rational secants), so the setback on the other face is d tan a.
  The trap is the angle measured from the other face.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, box_area, fmt
from .item import Core, D, pick

SUB = "blend"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
BLOCK = "A 60 x 40 x 25 block with a corner at the origin"


@family("blend.fillet_variable", SUB, [], [dict(ONE, r0="2", r1="4"), dict(ONE, r0="1", r1="5")],
        "A round along the block's top front edge whose radius runs linearly from r0 at x = 0 to r1 "
        "at x = 60: the quarter-circle-section value (1 - pi/4) * integral r^2, recorded as a "
        "convention (a rolling ball of changing radius gives a little less).")
def fillet_variable(r0, r1):
    integral = Q(60) * (r0 * r0 + r0 * r1 + r1 * r1) / 3
    removed = integral - PI * integral / 4
    step = {"op": "fillet_variable", "body": "A", "edge": pick((30, 0, 25), 25), "r0": D(r0), "r1": D(r1),
            "start": {"point": ["0", "0", "25"]}}
    text = ("%s; then round its edge from (0, 0, 25) to (60, 0, 25) with a radius that runs linearly from %s at "
            "(0, 0, 25) to %s at (60, 0, 25)." % (BLOCK, fmt(r0), fmt(r1)))
    return Core("blend.fillet_variable", SUB, dict(r0=r0, r1=r1), text, [box_step("A", (0, 0, 0), (60, 40, 25)), step],
                "convention", volume=q(60000) - removed, area_hi=q(box_area(60, 40, 25)),
                traps={"noop": q(60000)})


@family("blend.full_round", SUB, [], [dict(ONE, t="6"), dict(ONE, t="2")],
        "The thin end face of a 60 x 40 x t slab replaced by a full round: a half cylinder of radius "
        "t/2 tangent to the top and bottom faces.")
def full_round(t):
    r = t / 2
    middle = pick((60, 20, r), r)
    sides = [pick((30, 20, t), r), pick((30, 20, 0), r)]
    step = {"op": "full_round", "body": "A", "middle": middle, "sides": sides}
    ref = S.union(S.box((0, 0, 0), (60 - r, 40, t)), S.cyl(r, 40, base=(60 - r, 0, r), axis="+y"))
    v = 2400 * t - (r * t * 40 - PI * r * r * 20)
    area = box_area(60, 40, t) - 40 * t - 2 * 40 * r - 2 * r * t + PI * r * r + PI * r * 40
    text = ("A 60 x 40 x %s slab with a corner at the origin; then a full round of its end face x = 60: the face "
            "is replaced by a round tangent to the top and bottom faces." % fmt(t))
    return Core("blend.full_round", SUB, dict(t=t), text, [box_step("A", (0, 0, 0), (60, 40, t)), step], "degenerate",
                ref=ref, volume=v, area=area, traps={"noop": q(2400 * t)})


@family("blend.chamfer_angle", SUB, [], [dict(ONE, d="4", tan="0.75"), dict(ONE, d="4", tan="2.4")],
        "A chamfer of the block's top front edge by a setback d on the top face and an angle from "
        "the top face whose tangent is 3/4 or 12/5: the setback on the front face is d tan.")
def chamfer_angle(d, tan):
    tan = Q(tan)
    e = d * tan                                 # the setback on the front face
    # the bevel's width: sqrt(d^2 + e^2), rational for these tangents (3-4-5 and 5-12-13)
    from .fam_base import rational_sqrt
    hyp = rational_sqrt(d * d + e * e)
    step = {"op": "chamfer_angle", "body": "A", "edges": [pick((30, 0, 25), 25)], "d": D(d), "tan": D(tan),
            "d_face": pick((30, 20, 25), 20)}
    # keep d z - e y <= d (25 - e): below the plane through (y = d, z = 25) and (y = 0, z = 25 - e)
    ref = S.inter(S.box((0, 0, 0), (60, 40, 25)), S.half((0, -e, d), d * (25 - e)))
    text = ("%s; then chamfer its edge from (0, 0, 25) to (60, 0, 25) by a setback of %s on the top face and an "
            "angle from the top face whose tangent is %s." % (BLOCK, fmt(d), fmt(tan)))
    removed = d * e / 2 * 60
    other = d / tan                             # the angle measured from the front face instead
    return Core("blend.chamfer_angle", SUB, dict(d=d, tan=tan), text,
                [box_step("A", (0, 0, 0), (60, 40, 25)), step], "regular", ref=ref, volume=q(60000) - removed,
                area=q(box_area(60, 40, 25)) - 60 * (d + e) + 60 * hyp - d * e,   # less the two end triangles, d e / 2 each
                traps={"noop": q(60000), "angle from the other face": q(60000) - d * other / 2 * 60})
