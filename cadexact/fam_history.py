"""Editing an earlier step of a model's history and regenerating it (`edit`).

A part is built, then a value of one of its earlier steps is changed and the program
rebuilds every step after it. The expected values are those of the part built directly
with the new value: the later features land on the entities they were attached to. That
is the point of the test: a program that keeps a fillet on "the top front edge" after
the block grows, a through hole through, a shell's open face open and a pattern's copies
where they were.

Picks are given once, for the model as first built; they are not given again after the
edit. A program attaches each feature to what was picked (its own names for faces and
edges) and must carry that through the edit; every pick in these items lies on an
entity that still exists after it. The last item asks for an edit that leaves a later
feature impossible (a shell 3 thick of a block narrowed to 5): the only right answer is
a refusal, not a part. A round of radius 5 left on an edge whose face became 4 tall was
tried first and dropped: SolidCraft and MitCad both build the same part from it (the
round runs over the bottom edge, volume 9304.354...), so a refusal is not forced.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, box_area
from .item import Core, D, P, pick

SUB = "history"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}


def edit_step(step, **values):
    return {"op": "edit", "step": step, "set": values}


def _size(a, b, c):
    return [D(a), D(b), D(c)]


def _rounded(a, b, c, r):
    """A block with its edge along x at y = 0, z = c rounded with radius r."""
    strip = S.diff(S.box((0, 0, c - r), (a, r, c)), S.cyl(r, a, base=(0, r, c - r), axis="+x"))
    return S.diff(S.box((0, 0, 0), (a, b, c)), strip)


def _core(case, text, build, ref, volume, area, klass="regular", traps=None):
    return Core("history.edit", SUB, dict(case=case), text, build, klass, ref=ref, volume=volume, area=area,
                traps=traps or {})


CASES = ["fillet", "hole", "shell", "pattern", "impossible"]
# 0.7.0: other parts, features and edits; each the part as built, then the block's new size
FILLETS = {"fillet_long": ((50, 30, 20, 4), (90, 30, 20)), "fillet_tall": ((60, 40, 25, 8), (60, 40, 40)),
           "fillet_narrow": ((40, 40, 40, 10), (40, 20, 40)), "fillet_short": ((100, 20, 10, 2), (30, 20, 10))}
HOLES = {"hole_taller": ((50, 50, 10, 25, 25, 20), (50, 50, 30)),       # (a, b, c, x0, y0, d)
         "hole_longer": ((80, 30, 20, 60, 15, 6), (100, 30, 20)),
         "hole_lower": ((40, 40, 60, 20, 20, 16), (40, 40, 15))}
SHELLS = {"shell_lower": ((50, 50, 50, 5), (50, 50, 30)), "shell_narrower": ((100, 60, 20, 2), (100, 30, 20)),
          "shell_longer": ((30, 30, 40, 1), (60, 30, 40))}
PATTERNS = {"pattern_longer": ((60, 40, 25, 8, 20, 3, 5, 10), (120, 40, 25)),   # (a, b, c, x0, y0, r, n, pitch)
            "pattern_wider": ((80, 30, 10, 10, 15, 4, 4, 15), (80, 50, 10))}
# a top-open shell t thick, then a side shorter than the two walls 2t: no part to build
IMPOSSIBLE = {"impossible_length": ((50, 40, 30, 4), (7, 40, 30)), "impossible_width": ((60, 60, 30, 5), (60, 9, 30)),
              "impossible_both": ((40, 40, 20, 2), (3, 3, 20))}
ADDED = list(FILLETS) + list(HOLES) + list(SHELLS) + list(PATTERNS) + list(IMPOSSIBLE)


def _fillet_part(a, b, c, r):
    v = a * b * c - (1 - PI / 4) * r * r * a
    # two strips r wide go, a quarter cylinder comes, each end loses (1 - pi/4) r^2
    area = q(box_area(a, b, c) - 2 * r * a - 2 * r * r) + PI * Q(r * a + r * r, 2)
    return _rounded(a, b, c, r), v, area


def _shelled(a, b, c, t):
    return a * b * c - (a - 2 * t) * (b - 2 * t) * (c - t)


def _added(case):
    f = lambda *xs: tuple(str(x) for x in xs)                                         # noqa: E731
    if case in FILLETS:
        (a, b, c, r), (a2, b2, c2) = FILLETS[case]
        fil = {"op": "fillet", "body": "A", "r": D(r), "edges": [pick((Q(a, 2), 0, c), r)]}
        build = [box_step("A", (0, 0, 0), (a, b, c)), fil, edit_step("A", size=_size(a2, b2, c2))]
        ref, v, area = _fillet_part(a2, b2, c2, r)
        text = ("A %s x %s x %s block with a corner at the origin, its edge from (0, 0, %s) to (%s, 0, %s) rounded with "
                "radius %s; then the block's size changed to %s x %s x %s and the part rebuilt."
                % (f(a, b, c) + f(c, a, c, r) + f(a2, b2, c2)))
        return _core(case, text, build, ref, v, area, traps={"edit ignored": _fillet_part(a, b, c, r)[1]})
    if case in HOLES:
        (a, b, c, x0, y0, d), (a2, b2, c2) = HOLES[case]
        r = Q(d, 2)
        hole = {"op": "hole", "body": "A", "at": {"point": P(x0, y0, 0)}, "dir": P(0, 0, 1), "d": D(d),
                "depth": None, "kind": "simple", "tip": "flat"}
        build = [box_step("A", (0, 0, 0), (a, b, c)), hole, edit_step("A", size=_size(a2, b2, c2))]
        ref = S.diff(S.box((0, 0, 0), (a2, b2, c2)), S.cyl(r, c2, base=(x0, y0, 0), axis="+z"))
        v = a2 * b2 * c2 - PI * r * r * c2
        area = q(box_area(a2, b2, c2)) - PI * 2 * r * r + PI * 2 * r * c2
        traps = ({"hole kept %s deep" % c: a2 * b2 * c2 - PI * r * r * c} if c2 > c
                 else {"edit ignored": a * b * c - PI * r * r * c})
        text = ("A %s x %s x %s block with a corner at the origin and a hole of diameter %s through it from (%s, %s, 0) "
                "upward; then the block's size changed to %s x %s x %s and the part rebuilt (the hole stays through)."
                % (f(a, b, c, d, x0, y0) + f(a2, b2, c2)))
        return _core(case, text, build, ref, v, area, traps=traps)
    if case in SHELLS:
        (a, b, c, t), (a2, b2, c2) = SHELLS[case]
        sh = {"op": "shell", "body": "A", "t": D(t), "open": [pick((Q(a, 2), Q(b, 2), c), min(Q(a, 2), Q(b, 2), c))]}
        build = [box_step("A", (0, 0, 0), (a, b, c)), sh, edit_step("A", size=_size(a2, b2, c2))]
        ref = S.diff(S.box((0, 0, 0), (a2, b2, c2)), S.box((t, t, t), (a2 - t, b2 - t, c2 + 1)))
        # the opening and the cavity's floor are the same rectangle
        area = q(box_area(a2, b2, c2) + 2 * (c2 - t) * ((a2 - 2 * t) + (b2 - 2 * t)))
        text = ("A %s x %s x %s block with a corner at the origin, shelled %s thick inward with its top face open; then "
                "the block's size changed to %s x %s x %s and the part rebuilt." % (f(a, b, c, t) + f(a2, b2, c2)))
        return _core(case, text, build, ref, q(_shelled(a2, b2, c2, t)), area,
                     traps={"edit ignored": q(_shelled(a, b, c, t))})
    if case in PATTERNS:
        (a, b, c, x0, y0, r, n, p), (a2, b2, c2) = PATTERNS[case]
        hole = {"op": "cylinder", "name": "H", "mode": "cut", "target": "A", "base": P(x0, y0, 0), "r": D(r),
                "h": D(c), "axis": "+z"}
        pat = {"op": "pattern_linear", "feature": "H", "dir": P(1, 0, 0), "count": n, "pitch": D(p)}
        build = [box_step("A", (0, 0, 0), (a, b, c)), hole, pat, edit_step("A", size=_size(a2, b2, c2))]
        ref = S.box((0, 0, 0), (a2, b2, c2))
        for k in range(n):
            ref = S.diff(ref, S.cyl(r, c, base=(x0 + k * p, y0, 0), axis="+z"))
        v = a2 * b2 * c2 - PI * n * r * r * c
        area = q(box_area(a2, b2, c2)) - PI * 2 * n * r * r + PI * 2 * n * r * c
        text = ("A %s x %s x %s block with a corner at the origin, a cylinder of radius %s cut through it at (%s, %s) "
                "and that cut patterned %s times %s apart along +X; then the block's size changed to %s x %s x %s and "
                "the part rebuilt." % (f(a, b, c, r, x0, y0, n, p) + f(a2, b2, c2)))
        return _core(case, text, build, ref, v, area, traps={"edit ignored": a * b * c - PI * n * r * r * c})
    (a, b, c, t), (a2, b2, c2) = IMPOSSIBLE[case]
    if min(a2, b2) >= 2 * t:
        raise ValueError("the walls still fit")
    sh = {"op": "shell", "body": "A", "t": D(t), "open": [pick((Q(a, 2), Q(b, 2), c), min(Q(a, 2), Q(b, 2), c))]}
    build = [box_step("A", (0, 0, 0), (a, b, c)), sh, edit_step("A", size=_size(a2, b2, c2))]
    text = ("A %s x %s x %s block with a corner at the origin, shelled %s thick inward with its top face open; then "
            "the block's size changed to %s x %s x %s: two walls %s thick no longer fit in it."
            % (f(a, b, c, t) + f(a2, b2, c2, t)))
    return Core("history.edit", SUB, dict(case=case), text, build, "invalid",
                stages=[q(a * b * c), q(_shelled(a, b, c, t)), None])


@family("history.edit", SUB, [], [dict(ONE, case=c) for c in CASES] + [dict(ONE, case=c, _since="0.7.0") for c in ADDED],
        "A block under a round, a through hole, a shell and a pattern of holes, then the block's "
        "size changed and the history rebuilt: the expected part is the one built directly with "
        "the new size. An edit that leaves the shell impossible must be refused.", label=LABEL)
def history_edit(case):
    if case in ADDED:
        return _added(case)
    block = box_step("A", (0, 0, 0), (60, 40, 25))
    if case == "fillet":
        fil = {"op": "fillet", "body": "A", "r": D(5), "edges": [pick((30, 0, 25), 5)]}
        build = [block, fil, edit_step("A", size=_size(80, 40, 25))]
        v = q(78000) + PI * 500                 # 80000 - (1 - pi/4) 25 x 80
        # the two 5 wide strips go, the quarter cylinder (200 pi) comes, each end loses 25 (1 - pi/4)
        area = q(box_area(80, 40, 25) - 850) + PI * Q(425, 2)
        text = ("A 60 x 40 x 25 block with a corner at the origin, its edge from (0, 0, 25) to (60, 0, 25) rounded "
                "with radius 5; then the block's length changed to 80 and the part rebuilt.")
        return _core(case, text, build, _rounded(80, 40, 25, 5), v, area, traps={"edit ignored": q(58500) + PI * 375})
    if case == "hole":
        hole = {"op": "hole", "body": "A", "at": {"point": P(30, 20, 0)}, "dir": P(0, 0, 1), "d": D(10),
                "depth": None, "kind": "simple", "tip": "flat"}
        build = [block, hole, edit_step("A", size=_size(60, 40, 40))]
        ref = S.diff(S.box((0, 0, 0), (60, 40, 40)), S.cyl(5, 40, base=(30, 20, 0), axis="+z"))
        text = ("A 60 x 40 x 25 block with a corner at the origin and a hole of diameter 10 through it from (30, 20, 0) "
                "upward; then the block's height changed to 40 and the part rebuilt (the hole stays through).")
        return _core(case, text, build, ref, q(96000) - PI * 1000, q(box_area(60, 40, 40)) - PI * 50 + PI * 400,
                     traps={"hole kept 25 deep": q(96000) - PI * 625})
    if case == "shell":
        sh = {"op": "shell", "body": "A", "t": D(3), "open": [pick((30, 20, 25), 20)]}
        build = [block, sh, edit_step("A", size=_size(80, 40, 25))]
        ref = S.diff(S.box((0, 0, 0), (80, 40, 25)), S.box((3, 3, 3), (77, 37, 26)))
        v = q(80000 - 74 * 34 * 22)
        area = q(box_area(80, 40, 25)) - 74 * 34 + 2 * 22 * (74 + 34) + 74 * 34
        text = ("A 60 x 40 x 25 block with a corner at the origin, shelled 3 thick inward with its top face open; then "
                "the block's length changed to 80 and the part rebuilt.")
        return _core(case, text, build, ref, v, area)
    if case == "pattern":
        hole = {"op": "cylinder", "name": "H", "mode": "cut", "target": "A", "base": P(10, 20, 0), "r": D(5), "h": D(25),
                "axis": "+z"}
        pat = {"op": "pattern_linear", "feature": "H", "dir": P(1, 0, 0), "count": 3, "pitch": D(20)}
        build = [block, hole, pat, edit_step("A", size=_size(100, 40, 25))]
        ref = S.box((0, 0, 0), (100, 40, 25))
        for x in (10, 30, 50):
            ref = S.diff(ref, S.cyl(5, 25, base=(x, 20, 0), axis="+z"))
        text = ("A 60 x 40 x 25 block with a corner at the origin, a cylinder of radius 5 cut through it at (10, 20) "
                "and that cut patterned 3 times 20 apart along +X; then the block's length changed to 100 and the part "
                "rebuilt.")
        return _core(case, text, build, ref, q(100000) - PI * 1875, q(box_area(100, 40, 25)) - PI * 150 + PI * 750)
    sh = {"op": "shell", "body": "A", "t": D(3), "open": [pick((30, 20, 25), 20)]}
    build = [block, sh, edit_step("A", size=_size(60, 5, 25))]
    text = ("A 60 x 40 x 25 block with a corner at the origin, shelled 3 thick inward with its top face open; then "
            "the block's width changed to 5: two walls 3 thick no longer fit in it.")
    return Core("history.edit", SUB, dict(case=case), text, build, "invalid", stages=[q(60000), q(60000 - 54 * 34 * 22), None])
