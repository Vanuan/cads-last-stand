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
