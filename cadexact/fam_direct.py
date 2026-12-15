"""Direct edits of an imported body: a part written to STEP, read back with no history, then
changed by a face edit.

What comes back from a STEP file is a body with faces and no features: no fillet to
re-radius, no hole to re-size, no block whose length is a number. A program edits it only
through its faces: moved (`move_face`), offset (`offset_face`), deleted and healed
(`delete_face`), a hole's wall moved to a new radius (`resize_hole`). The expected part is
the one built directly in its edited form, so each answer is a block, a block less a
cylinder, or a block with one rounded edge.

After the `roundtrip` the body keeps the name it had before it (A); the picks are points
on the faces of what came back. One placement and one size per design.
"""
import math
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, box_area, fmt
from .item import Core, D, P, pick

SUB = "edit"
LABEL = "kernel"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
BACK = {"op": "roundtrip", "format": "step"}
HEAD = "A 60 x 40 x 25 block with a corner at the origin"
FILED = " Write it to one STEP file, discard the model and read the file back (the body keeps the name A); then"


def _holed(r=5, h=25):
    return S.diff(S.box((0, 0, 0), (60, 40, h)), S.cyl(r, h, base=(30, 20, 0)))


def _rounded():
    strip = S.diff(S.box((0, 0, 20), (60, 5, 25)), S.cyl(5, 60, base=(0, 5, 20), axis="+x"))
    return S.diff(S.box((0, 0, 0), (60, 40, 25)), strip)


def _hole_steps(r=5):
    return [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), r, 25, mode="cut", target="A")]


HOLED_V = q(60000) - PI * 625
HOLED_A = q(box_area(60, 40, 25)) - PI * 50 + PI * 250
ROUND_V = q(58500) + PI * 375
CASES = ["move_face", "offset_face", "delete_round", "delete_hole", "resize_hole"]


# 0.7.0: the same five edits on other blocks, holes and distances. Each entry: the block
# (a, b, c), then for move, offset, resize and delete_hole the hole (x, y, r) and the
# distance or the new radius; for delete_round the round's radius.
ADDED = {
    "move_long": ("move", (40, 30, 10), (10, 15, 3), 60),
    "move_small": ("move", (80, 20, 50), (40, 10, 6), Q(1, 2)),
    "move_thin_walls": ("move", (30, 30, 30), (15, 15, 12), 10),
    "offset_tall": ("offset", (50, 50, 5), (25, 25, 10), 45),
    "offset_small": ("offset", (20, 60, 40), (10, 50, 2), Q(1, 4)),
    "offset_thin_walls": ("offset", (70, 40, 20), (35, 20, 15), 20),
    "round_large": ("round", (30, 80, 40), None, 20),
    "round_nearly_all": ("round", (100, 10, 10), None, Q(19, 2)),
    "round_small": ("round", (25, 25, 60), None, Q(1, 2)),
    "hole_thin_walls": ("delete_hole", (40, 40, 8), (20, 20, 18), None),
    "hole_small": ("delete_hole", (10, 90, 30), (5, 80, 1), None),
    "hole_cube": ("delete_hole", (60, 60, 60), (30, 30, 25), None),
    "resize_wider": ("resize", (50, 30, 20), (25, 15, 5), 12),
    "resize_narrower": ("resize", (80, 80, 10), (40, 40, 30), 2),
    "resize_slight": ("resize", (30, 60, 45), (15, 30, 4), Q(9, 2)),
}


@family("direct.after_import", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A block with a through hole or a rounded edge, written to STEP and read back with no "
        "history, then edited by its faces: the end face moved, the top face offset, the round "
        "and the hole's wall deleted and healed, the hole widened by its wall.", label=LABEL)
def direct_after_import(case):
    if case in ADDED:
        return _after_import_added(case)
    if case == "move_face":
        build = _hole_steps() + [BACK, {"op": "move_face", "body": "A", "faces": [pick((60, 10, 5), 5)],
                                        "by": P(15, 0, 0)}]
        ref = S.diff(S.box((0, 0, 0), (75, 40, 25)), S.cyl(5, 25, base=(30, 20, 0)))
        text = ("%s and a hole of radius 5 through it along Z at (30, 20).%s move its end face x = 60 by 15 "
                "along +X." % (HEAD, FILED))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=ref,
                    volume=q(75000) - PI * 625, area=q(box_area(75, 40, 25)) - PI * 50 + PI * 250,
                    traps={"no edit": HOLED_V})
    if case == "offset_face":
        build = _hole_steps() + [BACK, {"op": "offset_face", "body": "A", "face": pick((50, 10, 25), 10), "d": D(5)}]
        ref = _holed(5, 30)
        text = ("%s and a hole of radius 5 through it along Z at (30, 20).%s offset its top face z = 25 outward "
                "by 5 (the hole's wall runs on to the new top)." % (HEAD, FILED))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=ref,
                    volume=q(72000) - PI * 750, area=q(box_area(60, 40, 30)) - PI * 50 + PI * 300,
                    traps={"no edit": HOLED_V, "hole left 25 deep": q(72000) - PI * 625})
    if case == "delete_round":
        build = [box_step("A", (0, 0, 0), (60, 40, 25)),
                 {"op": "fillet", "body": "A", "r": D(5), "edges": [pick((30, 0, 25), 5)]}, BACK,
                 {"op": "delete_face", "body": "A", "faces": [pick((30, 2, 24), 1)]}]
        text = ("%s, its edge from (0, 0, 25) to (60, 0, 25) rounded with radius 5.%s delete the round face "
                "(through (30, 2, 24)) and heal the gap: the edge comes back sharp." % (HEAD, FILED))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (60, 40, 25)),
                    volume=q(60000), area=q(box_area(60, 40, 25)), traps={"no edit": ROUND_V})
    if case == "delete_hole":
        build = _hole_steps() + [BACK, {"op": "delete_face", "body": "A", "faces": [pick((35, 20, 10), 5)]}]
        text = ("%s and a hole of radius 5 through it along Z at (30, 20).%s delete the hole's wall and heal "
                "the gap: the block is whole again." % (HEAD, FILED))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (60, 40, 25)),
                    volume=q(60000), area=q(box_area(60, 40, 25)), traps={"no edit": HOLED_V})
    build = _hole_steps() + [BACK, {"op": "resize_hole", "body": "A", "face": pick((35, 20, 10), 5), "r": D(8)}]
    text = ("%s and a hole of radius 5 through it along Z at (30, 20).%s change the radius of the hole's wall "
            "to 8, about the same axis." % (HEAD, FILED))
    return Core("direct.after_import", SUB, dict(case=case), text, build, ref=_holed(8),
                volume=q(60000) - PI * 1600, area=q(box_area(60, 40, 25)) - PI * 128 + PI * 400,
                traps={"no edit": HOLED_V})


def _down(x):
    """A margin: the distance rounded down to a hundredth."""
    return Q(math.floor(float(x) * 100), 100)


def _after_import_added(case):
    kind, (a, b, c), hole, n = ADDED[case]
    a, b, c = Q(a), Q(b), Q(c)
    head = "A %s x %s x %s block with a corner at the origin" % (fmt(a), fmt(b), fmt(c))
    block_v, block_a = a * b * c, box_area(a, b, c)
    if kind == "round":
        rho = Q(n)
        if rho >= min(b, c):
            raise ValueError("the round does not fit")
        on = (a / 2, 2 * rho / 5, c - rho / 5)          # on the round: 3-4-5 from its axis
        build = [box_step("A", (0, 0, 0), (a, b, c)),
                 {"op": "fillet", "body": "A", "r": D(rho), "edges": [pick((a / 2, 0, c), min(a / 2, b, c))]}, BACK,
                 {"op": "delete_face", "body": "A",
                  "faces": [pick(on, _down(min(rho * 10 ** 0.5 / 5, a / 2, b - 2 * rho / 5, c - rho / 5)))]}]
        text = ("%s, its edge from (0, 0, %s) to (%s, 0, %s) rounded with radius %s.%s delete the round face "
                "(through (%s)) and heal the gap: the edge comes back sharp."
                % (head, fmt(c), fmt(a), fmt(c), fmt(rho), FILED, ", ".join(P(*on))))
        rounded = block_v - (1 - PI / 4) * rho * rho * a
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (a, b, c)),
                    volume=q(block_v), area=q(block_a), traps={"no edit": rounded})
    hx, hy, r = (Q(x) for x in hole)
    wall_gap = min(hx - r, a - hx - r, hy - r, b - hy - r)
    if wall_gap <= 0:
        raise ValueError("the hole is not inside the block")
    steps = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("H", (hx, hy, 0), r, c, mode="cut", target="A")]
    holed_v = block_v - PI * r * r * c
    hole_text = "%s and a hole of radius %s through it along Z at (%s, %s)." % (head, fmt(r), fmt(hx), fmt(hy))
    wall = (hx + r, hy, c / 2)                          # on the hole's wall, half way up
    wall_margin = _down(min(c / 2, a - hx - r, hx + r, hy, b - hy))
    if kind == "move":
        m = Q(n)
        at = (a, b / 2, c / 2)
        margin = _down(min(b / 2, c / 2, a, ((a - hx) ** 2 + (b / 2 - hy) ** 2) ** 0.5 - r))
        build = steps + [BACK, {"op": "move_face", "body": "A", "faces": [pick(at, margin)], "by": P(m, 0, 0)}]
        ref = S.diff(S.box((0, 0, 0), (a + m, b, c)), S.cyl(r, c, base=(hx, hy, 0)))
        text = "%s%s move its end face x = %s by %s along +X." % (hole_text, FILED, fmt(a), fmt(m))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=ref,
                    volume=(a + m) * b * c - PI * r * r * c,
                    area=q(box_area(a + m, b, c)) - PI * 2 * r * r + PI * 2 * r * c, traps={"no edit": holed_v})
    if kind == "offset":
        d = Q(n)
        # a point on the top face as far from its edges and the hole as the face allows
        at, margin = max((((x, y, c), min(x, a - x, y, b - y, c, ((x - hx) ** 2 + (y - hy) ** 2) ** 0.5 - r))
                          for x in (a / 4, a / 2, 3 * a / 4) for y in (b / 4, b / 2, 3 * b / 4)), key=lambda t: t[1])
        build = steps + [BACK, {"op": "offset_face", "body": "A", "face": pick(at, _down(margin)), "d": D(d)}]
        ref = S.diff(S.box((0, 0, 0), (a, b, c + d)), S.cyl(r, c + d, base=(hx, hy, 0)))
        text = ("%s%s offset its top face z = %s outward by %s (the hole's wall runs on to the new top)."
                % (hole_text, FILED, fmt(c), fmt(d)))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=ref,
                    volume=a * b * (c + d) - PI * r * r * (c + d),
                    area=q(box_area(a, b, c + d)) - PI * 2 * r * r + PI * 2 * r * (c + d),
                    traps={"no edit": holed_v, "hole left %s deep" % fmt(c): a * b * (c + d) - PI * r * r * c})
    if kind == "delete_hole":
        build = steps + [BACK, {"op": "delete_face", "body": "A", "faces": [pick(wall, wall_margin)]}]
        text = ("%s%s delete the hole's wall and heal the gap: the block is whole again." % (hole_text, FILED))
        return Core("direct.after_import", SUB, dict(case=case), text, build, ref=S.box((0, 0, 0), (a, b, c)),
                    volume=q(block_v), area=q(block_a), traps={"no edit": holed_v})
    R = Q(n)
    if min(hx - R, a - hx - R, hy - R, b - hy - R) <= 0:
        raise ValueError("the new hole is not inside the block")
    build = steps + [BACK, {"op": "resize_hole", "body": "A", "face": pick(wall, wall_margin), "r": D(R)}]
    text = ("%s%s change the radius of the hole's wall to %s, about the same axis." % (hole_text, FILED, fmt(R)))
    return Core("direct.after_import", SUB, dict(case=case), text, build,
                ref=S.diff(S.box((0, 0, 0), (a, b, c)), S.cyl(R, c, base=(hx, hy, 0))),
                volume=block_v - PI * R * R * c, area=q(block_a) - PI * 2 * R * R + PI * 2 * R * c,
                traps={"no edit": holed_v})
