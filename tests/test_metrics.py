"""The per-design score and the unattempted items by label (cadexact.metrics)."""
import unittest

from cadexact import metrics


def item(i, design, klass="regular", label="kernel"):
    return {"id": i, "design": design, "class": klass, "scored": True, "family": "f", "subsystem": "s",
            "label": label}


def verdict(v, ok):
    return {"verdict": v, "pass": ok}


class Designs(unittest.TestCase):
    def test_a_design_is_right_only_when_every_asked_item_is(self):
        rows = {
            "a1": (item("a1", "A"), verdict("exact", True)),
            "a2": (item("a2", "A"), verdict("exact", True)),
            "b1": (item("b1", "B"), verdict("exact", True)),
            "b2": (item("b2", "B"), verdict("refused", False)),          # a gap in one pose
            "c1": (item("c1", "C", "invalid"), verdict("refused", True)),
            "d1": (item("d1", "D", "subtol"), verdict("exact", True)),   # latitude only: left out
        }
        t = metrics.tally(rows)
        self.assertEqual(t["designs"], {"n": 3, "exact": 2})

    def test_a_defect_in_a_latitude_item_spoils_its_design(self):
        rows = {
            "a1": (item("a1", "A"), verdict("exact", True)),
            "a2": (item("a2", "A", "subtol"), verdict("wrong", False)),
        }
        self.assertEqual(metrics.tally(rows)["designs"], {"n": 1, "exact": 0})

    def test_skipped_items_do_not_count_against_a_design(self):
        rows = {
            "a1": (item("a1", "A"), verdict("exact", True)),
            "a2": (item("a2", "A", label="modeler"), verdict("skipped", None)),
            "b1": (item("b1", "B", label="application"), verdict("skipped", None)),
        }
        t = metrics.tally(rows)
        self.assertEqual(t["designs"], {"n": 1, "exact": 1})
        self.assertEqual(t["skipped"], 2)
        self.assertEqual(t["skipped_by_label"], {"kernel": 0, "modeler": 1, "application": 1})


if __name__ == "__main__":
    unittest.main()


class CoreSet(unittest.TestCase):
    """The core set is chosen by a fixed rule on the items alone."""

    @classmethod
    def setUpClass(cls):
        from cadexact import judge
        cls.items = list(judge.load_items().values())

    def test_every_item_is_marked(self):
        self.assertEqual({i.get("set") for i in self.items}, {"core", "extended"})

    def test_a_design_keeps_four_items_at_most_and_a_family_48(self):
        from cadexact import gen
        designs, families = {}, {}
        for i in self.items:
            if i["set"] == "core":
                designs.setdefault(i.get("design") or i["id"], []).append(i)
                families[i["family"]] = families.get(i["family"], 0) + 1
        self.assertLessEqual(max(len(v) for v in designs.values()), gen.CORE_KEEP)
        self.assertLessEqual(max(families.values()), gen.CORE_CAP)
        self.assertEqual(set(families), {i["family"] for i in self.items})

    def test_a_design_built_everywhere_keeps_the_four_fixed_items(self):
        from cadexact import gen
        designs = {}
        for i in self.items:
            designs.setdefault(i.get("design") or i["id"], []).append(i)
        seen = 0
        for xs in designs.values():
            core = [x for x in xs if x["set"] == "core"]
            axes = {(x["axes"]["pose"], x["axes"]["scale"]) for x in xs}
            if len(xs) > gen.CORE_KEEP and core and axes >= set(gen.CORE_AXES):
                seen += 1
                self.assertEqual({(x["axes"]["pose"], x["axes"]["scale"]) for x in core}, set(gen.CORE_AXES))
        self.assertGreater(seen, 100)

    def test_the_mark_does_not_depend_on_the_order_of_the_items(self):
        from cadexact import gen
        import copy
        again = copy.deepcopy(self.items)[::-1]
        for i in again:
            del i["set"]
        gen.mark_sets(again)
        self.assertEqual({i["id"]: i["set"] for i in again}, {i["id"]: i["set"] for i in self.items})
