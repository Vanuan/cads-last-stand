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
from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, box_area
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


@family("direct.after_import", SUB, [], [dict(ONE, case=c) for c in CASES],
        "A block with a through hole or a rounded edge, written to STEP and read back with no "
        "history, then edited by its faces: the end face moved, the top face offset, the round "
        "and the hole's wall deleted and healed, the hole widened by its wall.", label=LABEL)
def direct_after_import(case):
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
