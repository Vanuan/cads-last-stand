"""The model's state: undo and redo, and a save in the program's own format and a reopen.

A block with a through hole and one rounded edge is built step by step; then steps are
undone (`undo`, `count` of the recipe's steps), redone (`redo`), or the model is saved in
the program's native format, closed and opened again (`save_reopen`). Each must leave
exactly the part the steps still in force build: undo two and redo one is the block with
its hole; a saved and reopened model is the model.

One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, cyl_step, box_area
from .item import Core, D, pick

SUB = "state"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
HEAD = ("A 60 x 40 x 25 block with a corner at the origin; a hole of radius 5 cut through it along Z at (30, 20); "
        "its edge from (0, 0, 25) to (60, 0, 25) rounded with radius 5")


def _steps():
    return [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A"),
            {"op": "fillet", "body": "A", "r": D(5), "edges": [pick((30, 0, 25), 5)]}]


def _holed():
    return (S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(5, 25, base=(30, 20, 0))), q(60000) - PI * 625,
            q(box_area(60, 40, 25)) + PI * 200)


def _whole():
    strip = S.diff(S.box((0, 0, 20), (60, 5, 25)), S.cyl(5, 60, base=(0, 5, 20), axis="+x"))
    ref = S.diff(S.diff(S.box((0, 0, 0), (60, 40, 25)), strip), S.cyl(5, 25, base=(30, 20, 0)))
    return ref, q(58500) - PI * 250, q(box_area(60, 40, 25) - 650) + PI * Q(725, 2)


CASES = {"undo": ([{"op": "undo", "count": 1}], "; then undo the last step (the round)", _holed),
         "undo_redo": ([{"op": "undo", "count": 2}, {"op": "redo", "count": 1}],
                       "; then undo the last two steps and redo one (the hole comes back, the round does not)", _holed),
         "save_reopen": ([{"op": "save_reopen"}], "; then save the model in the program's own format, close it and "
                         "open the file again", _whole)}


# 0.7.0: other parts (a, b, c, x0, y0, r, rho): an a x b x c block, a hole of radius r through
# it along Z at (x0, y0), its edge along X at y = 0, z = c rounded with radius rho, the hole
# clear of the round (y0 - r > rho) and of the faces; and other sequences of undo, redo and
# save, each with the part it leaves: the block, the holed block or the whole part
PARTS = {"p1": (80, 50, 30, 40, 30, 6, 8), "p2": (40, 40, 40, 20, 25, 10, 3), "p3": (100, 30, 12, 50, 18, 4, 6),
         "p4": (50, 60, 20, 25, 35, 15, 2), "p5": (30, 25, 50, 15, 15, 3, 10)}
SEQUENCES = {
    "undo": ([{"op": "undo", "count": 1}], "then undo the last step (the round)", "holed"),
    "undo_redo": ([{"op": "undo", "count": 2}, {"op": "redo", "count": 1}],
                  "then undo the last two steps and redo one (the hole comes back, the round does not)", "holed"),
    "save_reopen": ([{"op": "save_reopen"}], "then save the model in the program's own format, close it and open the "
                    "file again", "whole"),
    "undo_two": ([{"op": "undo", "count": 2}], "then undo the last two steps (the round and the hole)", "block"),
    "undo_redo_all": ([{"op": "undo", "count": 2}, {"op": "redo", "count": 2}],
                      "then undo the last two steps and redo both", "whole"),
    "redo_after_undo": ([{"op": "undo", "count": 1}, {"op": "redo", "count": 1}],
                        "then undo the last step (the round) and redo it", "whole"),
    "undo_save": ([{"op": "undo", "count": 1}, {"op": "save_reopen"}],
                  "then undo the last step (the round), save the model in the program's own format, close it and open "
                  "the file again", "holed"),
}
ADDED = [("p1", "undo"), ("p1", "undo_two"), ("p1", "redo_after_undo"), ("p1", "save_reopen"),
         ("p2", "undo_redo"), ("p2", "undo_redo_all"), ("p2", "undo_save"),
         ("p3", "undo"), ("p3", "undo_two"), ("p3", "save_reopen"),
         ("p4", "undo_redo"), ("p4", "redo_after_undo"), ("p4", "undo_save"), ("p4", "undo_redo_all"),
         ("p5", "undo"), ("p5", "save_reopen"), ("p5", "undo_two")]


def _stages(a, b, c, x0, y0, r, rho):
    """(reference, volume, area) of the block, the holed block and the whole part."""
    box = S.box((0, 0, 0), (a, b, c))
    hole = S.cyl(r, c, base=(x0, y0, 0))
    strip = S.diff(S.box((0, 0, c - rho), (a, rho, c)), S.cyl(rho, a, base=(0, rho, c - rho), axis="+x"))
    area = q(box_area(a, b, c))
    holed_area = area - PI * 2 * r * r + PI * 2 * r * c
    # the round: two strips rho x a go, a quarter cylinder comes, each end loses (1 - pi/4) rho^2
    whole_area = holed_area - 2 * rho * a - 2 * rho * rho + PI * Q(rho * a + rho * rho, 2)
    return {"block": (box, q(a * b * c), area),
            "holed": (S.diff(box, hole), a * b * c - PI * r * r * c, holed_area),
            "whole": (S.diff(S.diff(box, strip), hole), a * b * c - (1 - PI / 4) * rho * rho * a - PI * r * r * c,
                      whole_area)}


def _added(part, case):
    a, b, c, x0, y0, r, rho = PARTS[part]
    if not (y0 - r > rho and 0 < x0 - r and x0 + r < a and y0 + r < b and rho < min(b, c)):
        raise ValueError("the hole is not clear of the round and the faces")
    extra, said, left = SEQUENCES[case]
    parts = _stages(a, b, c, x0, y0, r, rho)
    ref, v, area = parts[left]
    traps = {"holed": {"nothing undone": parts["whole"][1], "everything undone": parts["block"][1]},
             "block": {"nothing undone": parts["whole"][1], "the hole kept": parts["holed"][1]},
             "whole": {} if case == "save_reopen" else {"a redo lost": parts["holed"][1]}}[left]
    if case == "undo_redo_all":
        traps["no redo"] = parts["block"][1]
    steps = [box_step("A", (0, 0, 0), (a, b, c)), cyl_step("H", (x0, y0, 0), r, c, mode="cut", target="A"),
             {"op": "fillet", "body": "A", "r": D(rho), "edges": [pick((Q(a, 2), 0, c), rho)]}]
    text = ("A %s x %s x %s block with a corner at the origin; a hole of radius %s cut through it along Z at (%s, %s); "
            "its edge from (0, 0, %s) to (%s, 0, %s) rounded with radius %s; %s."
            % (a, b, c, r, x0, y0, c, a, c, rho, said))
    return Core("state.undo", SUB, dict(part=part, case=case), text, steps + extra, ref=ref, volume=q(v), area=q(area),
                traps=traps)


@family("state.undo", SUB, [], [dict(ONE, case=c) for c in CASES]
        + [dict(ONE, part=p, case=c, _since="0.7.0") for p, c in ADDED],
        "Undo, undo and redo, and a save and reopen in the native format, each after a block, "
        "a hole and a round: the part left must be exactly the one the steps in force build.", label=LABEL)
def state_undo(case, part=None):
    if part is not None:
        return _added(part, case)
    extra, said, part = CASES[case]
    ref, v, area = part()
    whole = q(58500) - PI * 250
    traps = {} if case == "save_reopen" else {"nothing undone": whole}
    if case != "save_reopen":
        traps["everything undone"] = q(60000)
    return Core("state.undo", SUB, dict(case=case), HEAD + said + ".", _steps() + extra, ref=ref, volume=v, area=area,
                traps=traps)
