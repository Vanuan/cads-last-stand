"""The designs added in 0.7.0 so that every family has at least twenty core items, each
measured again by a second method that does not use its closed form (tests/independent.py).

A design added in 0.7.0 is a case marked `_since="0.7.0"` in its family. For each one:
  - its volume lies inside the proven subdivision bracket of its reference solid, and the
    lengths of lines along Z inside that solid agree with it to 0.1% (and, where the solid is
    not all thin wall, cadexact.numeric's adaptive integral to 0.4%, as cadexact.verify);
  - its area agrees with the weighted count of boundary crossings to 0.2%;
  - its other sizes are the same design: volume times s^3 and area times s^2, exactly;
  - it is not a scaled copy of another design of its family.
Families whose items have no reference solid, or ask for other measures, have their own
checks below.
"""
import math
import unittest
from fractions import Fraction as Q
from multiprocessing import Pool

from cadexact import judge
from cadexact import solid as S
from cadexact.exact import parse
from cadexact.families import FAMILIES
from cadexact.item import item_id
from tests import independent as I

SINCE = "0.7.0"
ITEMS = judge.load_items()
DESIGNS = {}
for _it in ITEMS.values():
    DESIGNS.setdefault(_it.get("design") or _it["id"], []).append(_it)
VOLUME_TOL = 1e-3
AREA_TOL = 2e-3
NUMERIC_TOL = 4e-3          # cadexact.numeric's adaptive integral, held as cadexact.verify holds it


def _base(case):
    return {k: v for k, v in case.items() if not k.startswith("_")}


def new_designs():
    """(family, parameter set, design id) of every design added in 0.7.0."""
    out = []
    for fam in FAMILIES:
        for case in fam["cases"]:
            if case.get("_since") == SINCE:
                base = _base(case)
                out.append((fam, base, item_id(fam["name"], [base])))
    return out


NEW = new_designs()

# Grids for the area count where the default (200 lines a side) is too coarse for a small
# feature: (family, a parameter that singles the design out) -> (n, zoom boxes).
GRIDS = {
    ("prim.torus", "R=50"): (400, ()),
    ("bool.blind", "r=0.25"): (200, [((48, 38, 0), (52, 42, 41), 120)]),
    ("bool.boss", "h=60"): (200, [((-1, -1, -1), (31, 21, "2.5"), 300),
                                  (("13.5", "8.5", "2.5"), ("16.5", "11.5", 63), 200)]),
}


# The same for the volume by chords along Z (default 300 lines a side).
VOLUME_GRIDS = {
    ("bool.steinmetz3", "L=40"): (600, ()),
}


def _grid(fam, params, grids=GRIDS, default=200):
    for (f, kv), g in grids.items():
        k, v = kv.split("=")
        if f == fam and str(params.get(k)) == v:
            return g
    return default, ()


def _turn(k, n):
    """cos and sin of 2 pi k / n as fractions within 1e-15 (the solid is a picture: the
    closed form is not taken from it)."""
    t = 2 * math.pi * k / n
    return Q(math.cos(t)).limit_denominator(10 ** 15), Q(math.sin(t)).limit_denominator(10 ** 15)


def _steps(it, op, **want):
    return [s for s in it["build"] if s["op"] == op and all(s.get(k) == v for k, v in want.items())]


def _pattern_circular(it):
    """The body of a circular pattern, built from the item's own steps: the disc less the
    hole turned about the pattern's axis (Z through the origin) k times by 2 pi / count."""
    disc, = _steps(it, "cylinder", mode="new")
    hole, = _steps(it, "cylinder", mode="cut")
    pat, = _steps(it, "pattern_circular")
    assert pat["axis"] == {"point": ["0", "0", "0"], "dir": ["0", "0", "1"]} and disc["axis"] == hole["axis"] == "+z"
    hx, hy, hz = (Q(v) for v in hole["base"])
    holes = []
    for k in range(pat["count"]):
        c, s = _turn(k, pat["count"])
        holes.append(S.cyl(Q(hole["r"]), Q(hole["h"]), base=(hx * c - hy * s, hx * s + hy * c, hz)))
    return S.diff(S.cyl(Q(disc["r"]), Q(disc["h"]), base=tuple(Q(v) for v in disc["base"])), S.union(*holes))


# the solid of an item that has no reference solid, built from its steps by the test
BUILDERS = {"pattern.circular": _pattern_circular}


def _solid(it):
    if it.get("reference") is not None:
        return I.unplaced(it["reference"])
    return BUILDERS[it["family"]](it)


def _measurable(it):
    return (it is not None and it.get("expected") and not it.get("overlap")
            and (it.get("reference") is not None or it["family"] in BUILDERS))


def _scale1(design):
    xs = [i for i in DESIGNS.get(design, []) if i["axes"]["scale"] == "1"]
    xs.sort(key=lambda i: i["axes"]["pose"] != "origin")
    return xs[0] if xs else None


def _volume_job(it):
    node = I.unplaced(it["reference"])
    root = it.get("root")
    if root is not None:
        root = (tuple(Q(x) for x in root[0]), tuple(Q(x) for x in root[1]))
    lo, hi = Q(it["expected"]["volume"]["lo"]), Q(it["expected"]["volume"]["hi"])
    blo, bhi, num = I.volume(node, root)
    problems = []
    if not (blo <= lo and hi <= bhi):
        problems.append("outside the proven bracket [%.9g, %.9g]" % (blo, bhi))
    want = float((lo + hi) / 2)
    if it.get("numeric", True) and abs(num - want) > NUMERIC_TOL * abs(want):
        problems.append("line integral %.9g vs closed form %.9g" % (num, want))
    return it["id"], problems


def _chord_job(args):
    it, n, zoom = args
    node = _solid(it)
    got = I.chord_volume(node, n, zoom=zoom)
    want = I.mid(it["expected"]["volume"])
    ok = abs(got - want) <= VOLUME_TOL * abs(want)
    return it["id"], [] if ok else ["chords %.9g vs closed form %.9g (%.2e)" % (got, want, got / want - 1)]


def _area_job(args):
    it, n, zoom = args
    node = _solid(it)
    got = I.area(node, n, zoom=zoom)
    want = I.mid(it["expected"]["area"])
    ok = abs(got - want) <= AREA_TOL * abs(want)
    return it["id"], [] if ok else ["crossing count %.9g vs closed form %.9g (%.2e)" % (got, want, got / want - 1)]


def _scaled_copy(fam, p1, p2):
    """Whether two parameter sets of a family are one part at two sizes."""
    lengths = fam["lengths"]
    if set(p1) != set(p2):
        return False
    ratio = None
    for k in p1:
        a, b = p1[k], p2[k]
        if k in lengths:
            try:
                a, b = parse(a), parse(b)
            except (TypeError, ValueError):
                if a != b:
                    return False
                continue
            if (a == 0) != (b == 0):
                return False
            if a == 0:
                continue
            r = a / b
            if ratio is None:
                ratio = r
            elif r != ratio:
                return False
        elif a != b:
            return False
    return True


class Floor(unittest.TestCase):
    def test_every_new_design_is_built(self):
        self.assertTrue(NEW)
        for fam, params, design in NEW:
            self.assertTrue(DESIGNS.get(design), "%s %s has no items" % (fam["name"], params))

    def test_no_scaled_copies(self):
        for fam, params, design in NEW:
            for case in fam["cases"]:
                other = _base(case)
                if other is params or other == params:
                    continue
                self.assertFalse(_scaled_copy(fam, params, other),
                                 "%s: %s is %s at another size" % (fam["name"], params, other))

    def test_sizes_are_one_design(self):
        for fam, params, design in NEW:
            one = _scale1(design)
            if one is None or not one.get("expected"):
                continue
            for it in DESIGNS[design]:
                s = Q(it["axes"]["scale"])
                for key, power in (("volume", 3), ("area", 2)):
                    m1, m = one["expected"].get(key), it["expected"].get(key)
                    if m1 is None:
                        continue
                    if "qpi" in m1:
                        want = {k: str(Q(v) * s ** power) for k, v in m1["qpi"].items()}
                        self.assertEqual(m["qpi"], want, it["id"])
                    else:
                        for end in ("lo", "hi"):
                            r = Q(m[end]) / (Q(m1[end]) * s ** power)
                            self.assertLess(abs(r - 1), Q(1, 10 ** 18), it["id"])

    def test_volumes_against_the_reference_solids(self):
        jobs = [it for fam, params, design in NEW for it in DESIGNS.get(design, [])
                if it.get("reference") is not None and it.get("expected") and not it.get("overlap")]
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_volume_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_volumes_by_chords(self):
        jobs = []
        for fam, params, design in NEW:
            it = _scale1(design)
            if not _measurable(it):
                continue
            n, zoom = _grid(fam["name"], params, VOLUME_GRIDS, 300)
            jobs.append((it, n, zoom))
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_chord_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])

    def test_areas_by_crossings(self):
        jobs = []
        for fam, params, design in NEW:
            it = _scale1(design)
            if not _measurable(it):
                continue
            if "area" not in it["expected"]:
                continue
            n, zoom = _grid(fam["name"], params)
            jobs.append((it, n, zoom))
        with Pool() as pool:
            bad = [(n, p) for n, p in pool.map(_area_job, jobs, chunksize=1) if p]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
