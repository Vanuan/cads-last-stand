"""Rounds whose radius runs along the edge (blend.fillet_variable): each law an item accepts,
measured again by rays from the corner (tests/independent.py, round_removed), a method that
uses none of the closed forms."""
import unittest
from fractions import Fraction as Q

from cadexact import judge
from tests import independent as I

ITEMS = judge.load_items()
# of the volume taken away: the laws the items accept differ by 2e-5 of it or more
TOL = 1e-8


def _law(name, a, r0, r1):
    """The radius at s along the edge and whether every ball counts (a rolling ball) or only
    the section at s (quarter circles square to the edge)."""
    if name == "smooth law":
        def r(s):
            t = min(max(s / a, 0.0), 1.0)
            return r0 + (r1 - r0) * (3 * t * t - 2 * t ** 3)
        return r, False
    return (lambda s: r0 + (r1 - r0) * s / a), name == "rolling ball"


class Laws(unittest.TestCase):
    def test_every_accepted_law_by_rays_from_the_corner(self):
        seen = set()
        for it in ITEMS.values():
            if it["family"] != "blend.fillet_variable":
                continue
            box, = [s for s in it["build"] if s["op"] == "box"]
            st, = [s for s in it["build"] if s["op"] == "fillet_variable"]
            a, b, c = (float(Q(x)) for x in box["size"])
            r0, r1 = float(Q(st["r0"])), float(Q(st["r1"]))
            self.assertEqual([Q(x) for x in st["start"]["point"]], [0, 0, Q(box["size"][2])], it["id"])
            self.assertEqual([Q(x) for x in st["edge"]["point"]], [Q(box["size"][0]) / 2, 0, Q(box["size"][2])], it["id"])
            self.assertLess(max(r0, r1), min(b, c), it["id"])
            if r0 == r1:
                self.assertEqual(it["class"], "regular", it["id"])
                self.assertEqual(it["alts"], {}, it["id"])
                continue
            self.assertEqual(it["class"], "convention", it["id"])
            self.assertLess(abs(r1 - r0), a, it["id"])
            laws = {"quarter circles": it["expected"]["volume"]}
            for name, alt in it["alts"].items():
                self.assertEqual((alt["bodies"], alt.get("verdict")), (1, "exact"), it["id"])
                laws[name] = alt["volume"]
            self.assertEqual(sorted(laws), ["quarter circles", "rolling ball", "smooth law"], it["id"])
            for name, m in laws.items():
                r, rolling = _law(name, a, r0, r1)
                got = I.round_removed(a, r, rolling)
                want = a * b * c - float(I.mid(m))
                self.assertLessEqual(abs(got - want), TOL * want, "%s %s: rays %.12g, closed form %.12g"
                                     % (it["id"], name, got, want))
            seen.add(it["design"])
        self.assertGreaterEqual(len(seen), 18)

    def test_a_round_by_another_law_is_exact_and_anything_else_wrong(self):
        it = next(i for i in ITEMS.values() if i["family"] == "blend.fillet_variable" and i["alts"]
                  and i["params"].get("r1") == "1")
        band = float(Q(it["band"]["volume"]))
        values = [float(I.mid(it["expected"]["volume"]))]
        for name, alt in it["alts"].items():
            v = float(I.mid(alt["volume"]))
            values.append(v)
            j = judge.judge(it, {"status": "built", "bodies": 1, "volume": v, "valid": True})
            self.assertEqual(j["verdict"], "exact", name)
            self.assertIn(name, " ".join(j["notes"]))
            self.assertGreaterEqual(j["digits"], 9, name)
        between = (values[0] + values[1]) / 2
        self.assertTrue(all(abs(between - v) > 4 * band for v in values))
        self.assertEqual(judge.judge(it, {"status": "built", "bodies": 1, "volume": between, "valid": True})["verdict"],
                         "wrong")


if __name__ == "__main__":
    unittest.main()
