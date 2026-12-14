"""The site builder: its numbers are the judge's numbers."""
import json
import os
import tempfile
import unittest
from fractions import Fraction as Q

from cadexact import judge, site

ITEMS = judge.load_items()


def mid(m):
    return float((Q(m["lo"]) + Q(m["hi"])) / 2)


def scored(family, n):
    out = [it for it in ITEMS.values()
           if it["family"] == family and it.get("scored") and it["class"] == "regular"]
    return out[:n]


class Site(unittest.TestCase):
    def test_split_name(self):
        self.assertEqual(site.split_name("results/solidcraft-0.55.0.jsonl"), ("solidcraft", "0.55.0"))
        self.assertEqual(site.split_name("freecad-1.1.4.jsonl"), ("freecad", "1.1.4"))

    def test_versions_sort_by_number(self):
        versions = ["0.51.2", "0.9.0", "0.51.10", "0.50.0"]
        self.assertEqual(sorted(versions, key=site._key), ["0.9.0", "0.50.0", "0.51.2", "0.51.10"])
        # FreeCAD moved from 1.1 to year-based numbers: 26.3 is the newer release
        self.assertEqual(sorted(["26.3", "1.1.4"], key=site._key), ["1.1.4", "26.3"])

    def test_build(self):
        good, bad = scored("prim.box", 2)
        rows_old = [
            {"id": good["id"], "status": "built", "bodies": 1, "valid": True,
             "volume": mid(good["expected"]["volume"])},
            {"id": bad["id"], "status": "built", "bodies": 1, "valid": True,
             "volume": 2 * mid(bad["expected"]["volume"])},
        ]
        rows_new = [dict(rows_old[0]), dict(rows_old[0], id=bad["id"], volume=mid(bad["expected"]["volume"]))]
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, rows in (("demo-1.10.0.jsonl", rows_new), ("demo-1.9.0.jsonl", rows_old)):
                p = os.path.join(tmp, name)
                with open(p, "w", encoding="utf-8") as f:
                    for r in rows:
                        f.write(json.dumps(r) + "\n")
                paths.append(p)
            out = os.path.join(tmp, "out")
            summary = site.build(paths, out)

            for rel in ("index.html", "viewer/index.html", "corpus/items.jsonl", "corpus/manifest.json",
                        "data/summary.json", "data/item-results.json", ".nojekyll"):
                self.assertTrue(os.path.exists(os.path.join(out, rel)), rel)
            with open(os.path.join(out, "data", "item-results.json"), encoding="utf-8") as f:
                per_item = json.load(f)
            with open(os.path.join(out, "data", "summary-0.5.0.json"), encoding="utf-8") as f:
                history = json.load(f)
            with open(os.path.join(out, "history.html"), encoding="utf-8") as f:
                history_page = 'const HISTORY = "0.5.0";' in f.read()

        self.assertEqual(summary["corpus"]["items"], len(ITEMS))
        # the demo runs hold only prim.box items, which corpus 0.5.0 already had: they are
        # not runs of today's corpus, so the front page has none and the history has both
        self.assertEqual(summary["programs"], [])
        self.assertEqual(summary["not_run"], ["demo"])
        self.assertEqual(summary["corpus"]["previous"], "0.5.0")
        self.assertIsNone(summary["compare"])
        self.assertTrue(history_page)
        self.assertEqual(history["corpus"]["version"], "0.5.0")
        self.assertEqual(history["corpus"]["current"], summary["corpus"]["version"])
        self.assertLess(history["corpus"]["items"], len(ITEMS))
        summary = history
        (program,) = summary["programs"]
        self.assertEqual([r["version"] for r in program["runs"]], ["1.9.0", "1.10.0"])
        old, new = program["runs"]
        self.assertEqual((old["asked"], old["build"]["exact"], old["defects"], old["kinds"]["wrong"]), (2, 1, 1, 1))
        self.assertEqual((new["asked"], new["build"]["exact"], new["build"]["gaps"], new["defects"]), (2, 2, 0, 0))
        self.assertEqual(old["build"], {"n": 2, "exact": 1, "gaps": 0, "refused": 0, "defects": 1})
        self.assertNotIn("pass", new)                      # no single pass rate is published
        self.assertEqual(new["changes"], {"both": 2, "exact_gained": 1, "exact_lost": 0,
                                          "defects_fixed": 1, "defects_new": 0})
        self.assertEqual(old["families"]["prim.box"], [1, 2])
        self.assertEqual(new["subsystems"][good["subsystem"]], [2, 2])
        self.assertEqual(summary["compare"]["items"], 2)    # one program: its own tally
        self.assertEqual(summary["compare"]["rows"][0]["build"]["exact"], 2)

        self.assertEqual(per_item["runs"], ["demo 1.9.0", "demo 1.10.0"])
        verdict = lambda iid, k: per_item["verdicts"][int(per_item["items"][iid][k], 36)]
        self.assertEqual(verdict(good["id"], 0), "exact")
        self.assertEqual(verdict(bad["id"], 0), "wrong")
        self.assertEqual(verdict(bad["id"], 1), "exact")
        untouched = next(i for i in ITEMS if i not in (good["id"], bad["id"]))
        self.assertEqual(per_item["items"][untouched], "--")


    def test_a_run_of_todays_corpus_is_on_the_front_page(self):
        """A run with a row in a family this corpus version added is a run of today's corpus."""
        with open(os.path.join(judge.ROOT, "corpus", "history.json"), encoding="utf-8") as f:
            new_family = json.load(f)["0.6.0"]["new_families"][0]
        new = next(it for it in ITEMS.values() if it["family"] == new_family)
        (old,) = scored("prim.box", 1)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "demo-2.0.0.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                for it in (old, new):
                    f.write(json.dumps({"id": it["id"], "status": "refused"}) + "\n")
            summary = site.build([p], os.path.join(tmp, "out"))
            with open(os.path.join(tmp, "out", "data", "summary-0.5.0.json"), encoding="utf-8") as f:
                history = json.load(f)
        self.assertEqual([q["key"] for q in summary["programs"]], ["demo"])
        self.assertEqual(summary["not_run"], [])
        self.assertEqual(summary["programs"][0]["runs"][0]["build"]["n"] + summary["programs"][0]["runs"][0]["refuse"]["n"]
                         + sum(g["n"] for g in summary["programs"][0]["runs"][0]["latitude"].values()),
                         sum(1 for it in (old, new) if it.get("scored")))
        self.assertEqual(history["programs"][0]["runs"][0]["asked"], 1)   # the old item only

    def test_groups(self):
        """A refusal is a gap on a must-build item, the right answer on a must-refuse item,
        and one of several accepted choices, never a score, where the mathematics allows it."""
        from cadexact import metrics
        pick = lambda cls: next(i for i in ITEMS.values() if i["class"] == cls and i.get("scored")
                                and "refused" in i["accept"] + ["refused"] * (cls == "regular"))
        reg, inv, sub = pick("regular"), pick("invalid"), pick("subtol")
        rows = {i["id"]: (i, judge.judge(i, {"id": i["id"], "status": "refused"})) for i in (reg, inv, sub)}
        t = metrics.tally(rows)
        self.assertEqual((t["build"]["n"], t["build"]["exact"], t["build"]["gaps"]), (1, 0, 1))
        self.assertEqual((t["refuse"]["n"], t["refuse"]["refused"]), (1, 1))
        self.assertEqual((t["latitude"]["subtol"]["n"], t["latitude"]["subtol"]["refused"]), (1, 1))
        self.assertEqual(t["defects"], 0)
        crash = {i: (it, judge.judge(it, {"id": i, "status": "crash"})) for i, (it, _) in rows.items()}
        self.assertEqual(metrics.tally(crash)["defects"], 3)
        self.assertEqual(metrics.tally(rows, only={reg["id"]})["asked"], 1)


if __name__ == "__main__":
    unittest.main()
