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


@family("state.undo", SUB, [], [dict(ONE, case=c) for c in CASES],
        "Undo, undo and redo, and a save and reopen in the native format, each after a block, "
        "a hole and a round: the part left must be exactly the one the steps in force build.", label=LABEL)
def state_undo(case):
    extra, said, part = CASES[case]
    ref, v, area = part()
    whole = q(58500) - PI * 250
    traps = {} if case == "save_reopen" else {"nothing undone": whole}
    if case != "save_reopen":
        traps["everything undone"] = q(60000)
    return Core("state.undo", SUB, dict(case=case), HEAD + said + ".", _steps() + extra, ref=ref, volume=v, area=area,
                traps=traps)
