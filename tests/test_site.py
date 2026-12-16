"""The site builder: its numbers are the judge's numbers."""
import json
import os
import tempfile
import unittest
from fractions import Fraction as Q

from cadexact import judge, site

ITEMS = judge.load_items()


def _read(name):
    with open(os.path.join(judge.ROOT, "corpus", name), encoding="utf-8") as f:
        return json.load(f)


# The rule, read here from corpus/history.json and not from the site's code: an item of
# today's corpus was added by this corpus version when the version's step names its family
# (as 0.6.0's does) or its id (as 0.7.0's does, which added items to older families).
STEP = _read("history.json")[_read("manifest.json")["version"]]
EARLIER = STEP["after"]
ADDED = {iid for iid, it in ITEMS.items()
         if it["family"] in STEP.get("new_families", ()) or iid in STEP.get("new_items", ())}
# families with items of both kinds: the family cannot tell their items apart
MIXED = sorted({ITEMS[i]["family"] for i in ADDED} & {it["family"] for i, it in ITEMS.items() if i not in ADDED})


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
        good, bad = [it for it in scored("prim.box", len(ITEMS)) if it["id"] not in ADDED][:2]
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
            with open(os.path.join(out, "data", "summary-%s.json" % EARLIER), encoding="utf-8") as f:
                history = json.load(f)
            with open(os.path.join(out, "history.html"), encoding="utf-8") as f:
                history_page = 'const HISTORY = "%s";' % EARLIER in f.read()

        self.assertEqual(summary["corpus"]["items"], len(ITEMS))
        # the demo runs hold only items the earlier corpus already had: they are not runs of
        # today's corpus, so the front page has none and the history has both
        self.assertEqual(summary["programs"], [])
        self.assertEqual(summary["not_run"], ["demo"])
        self.assertEqual(summary["corpus"]["previous"], EARLIER)
        self.assertIsNone(summary["compare"])
        self.assertTrue(history_page)
        self.assertEqual(history["corpus"]["version"], EARLIER)
        self.assertEqual(history["corpus"]["current"], summary["corpus"]["version"])
        self.assertEqual(history["corpus"]["items"], len(ITEMS) - len(ADDED))
        was = summary["corpus"]["since_previous"]
        self.assertEqual((was["items"], was["removed"]), (len(ITEMS) - len(ADDED), len(STEP.get("removed_items", ()))))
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
        # the headline is on the core items only; one program is compared with itself
        core = [it for it in (good, bad) if it["set"] == "core"]
        self.assertEqual(new["core"]["n"], len(core))
        self.assertEqual(old["core"]["exact"], sum(1 for it in core if it is good))
        self.assertEqual(summary["compare"]["items"], len(core))
        self.assertEqual(summary["compare"]["all_items"], 2)
        self.assertEqual(summary["compare"]["rows"][0]["build"]["exact"], len(core))
        self.assertEqual(summary["compare"]["rows"][0]["all"]["build"]["exact"], 2)

        self.assertEqual(per_item["runs"], ["demo 1.9.0", "demo 1.10.0"])
        verdict = lambda iid, k: per_item["verdicts"][int(per_item["items"][iid][k], 36)]
        self.assertEqual(verdict(good["id"], 0), "exact")
        self.assertEqual(verdict(bad["id"], 0), "wrong")
        self.assertEqual(verdict(bad["id"], 1), "exact")
        untouched = next(i for i in ITEMS if i not in (good["id"], bad["id"]))
        self.assertEqual(per_item["items"][untouched], "--")


    def test_a_run_of_todays_corpus_is_on_the_front_page(self):
        """A run with a row for an item this corpus version added is a run of today's corpus."""
        new = ITEMS[min(ADDED)]
        old = next(it for it in scored("prim.box", len(ITEMS)) if it["id"] not in ADDED)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "demo-2.0.0.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                for it in (old, new):
                    f.write(json.dumps({"id": it["id"], "status": "refused"}) + "\n")
            summary = site.build([p], os.path.join(tmp, "out"))
            with open(os.path.join(tmp, "out", "data", "summary-%s.json" % EARLIER), encoding="utf-8") as f:
                history = json.load(f)
        self.assertEqual([q["key"] for q in summary["programs"]], ["demo"])
        self.assertEqual(summary["not_run"], [])
        self.assertEqual(summary["programs"][0]["runs"][0]["build"]["n"] + summary["programs"][0]["runs"][0]["refuse"]["n"]
                         + sum(g["n"] for g in summary["programs"][0]["runs"][0]["latitude"].values()),
                         sum(1 for it in (old, new) if it.get("scored")))
        self.assertEqual(history["programs"][0]["runs"][0]["asked"], 1)   # the old item only

    def test_a_step_of_families_still_reads(self):
        """corpus/history.json's 0.6.0 step names the families it added, and no items: an item
        belongs to corpus 0.5.0 when its family is not one of them."""
        step = _read("history.json")["0.6.0"]
        self.assertNotIn("new_items", step)
        earlier, old_ids, got = site.previous_corpus(ITEMS, "0.6.0")
        self.assertEqual((earlier, got), ("0.5.0", step))
        self.assertEqual(old_ids, {i for i, it in ITEMS.items() if it["family"] not in step["new_families"]})
        self.assertEqual(site.previous_corpus(ITEMS, "0.0.1"), (None, None, None))

    def _demo(self, items):
        """The front page's and the history page's summaries for one run refusing items."""
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "demo-3.0.0.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                for it in items:
                    f.write(json.dumps({"id": it["id"], "status": "refused"}) + "\n")
            summary = site.build([p], os.path.join(tmp, "out"))
            with open(os.path.join(tmp, "out", "data", "summary-%s.json" % EARLIER), encoding="utf-8") as f:
                return summary, json.load(f)

    def test_a_run_of_earlier_items_only_is_not_on_the_front_page(self):
        """A run holding only items the earlier corpus had is on the history page alone, even
        when their family is one this version added items to, and the history page counts
        the earlier corpus's items only."""
        fam = (MIXED or sorted({it["family"] for i, it in ITEMS.items() if i not in ADDED}))[0]
        olds = [it for i, it in sorted(ITEMS.items()) if it["family"] == fam and i not in ADDED][:3]
        summary, history = self._demo(olds)
        self.assertEqual(summary["programs"], [])
        self.assertEqual(summary["not_run"], ["demo"])
        self.assertEqual(history["corpus"]["items"], len(ITEMS) - len(ADDED))
        (program,) = history["programs"]
        self.assertEqual(program["runs"][0]["asked"], sum(1 for it in olds if it.get("scored")))

    def test_a_run_with_one_added_item_is_on_the_front_page(self):
        """One row for an item this version added makes a run one of today's corpus, though
        its family is older than this version; with no row on the earlier items, the history
        page does not list it."""
        fam = (MIXED or sorted({ITEMS[i]["family"] for i in ADDED}))[0]
        new = next(it for i, it in sorted(ITEMS.items()) if it["family"] == fam and i in ADDED)
        summary, history = self._demo([new])
        self.assertEqual([q["key"] for q in summary["programs"]], ["demo"])
        self.assertEqual(summary["not_run"], [])
        self.assertEqual(history["programs"], [])

    def test_the_headline_is_on_the_core_set(self):
        """Each run's headline is cadexact.metrics.headline: the must-build exact rate on its
        core items with every subsystem weighing the same. Side by side, the programs are
        tallied on the core items all of them were asked, and on all those items beside."""
        from cadexact import metrics
        right = lambda it: {"id": it["id"], "status": "built", "bodies": 1, "valid": True,
                            "volume": mid(it["expected"]["volume"])}

        def regular(fam):
            return [it for it in ITEMS.values() if it["family"] == fam and it.get("scored") and it["class"] == "regular"
                    and "volume" in it["expected"] and judge.judge(it, right(it))["verdict"] == "exact"]
        # a family with core and extended items that a body of the right volume answers
        # exactly, a core one among them added by this corpus version (so that every run
        # below has a row for an added item and is on the front page)
        fam = next(f for f in sorted({ITEMS[i]["family"] for i in ADDED})
                   if {it["set"] for it in regular(f)} == {"core", "extended"}
                   and any(it["id"] in ADDED and it["set"] == "core" for it in regular(f)))
        mine = regular(fam) + regular("prim.box")[:12]
        core = [it for it in mine if it["set"] == "core"]
        extended = [it for it in mine if it["set"] == "extended"]
        # a: every item right; b: every extended item wrong, and one core item; c: the core items
        # (refusing one) and two extended ones, so those are the items all three were asked
        runs = {"a-1.0.0": [right(it) for it in mine],
                "b-1.0.0": [right(it) for it in core[1:]] + [dict(right(it), volume=0.5 * right(it)["volume"])
                                                         for it in extended + core[:1]],
                "c-1.0.0": [right(it) for it in core[:-1] + extended[:2]] + [{"id": core[-1]["id"], "status": "refused"}]}
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, rows in runs.items():
                paths.append(os.path.join(tmp, name + ".jsonl"))
                with open(paths[-1], "w", encoding="utf-8") as f:
                    f.writelines(json.dumps(r) + "\n" for r in rows)
            summary = site.build(paths, os.path.join(tmp, "out"))
            judged = {site.split_name(p)[0]: site.judge_file(p, ITEMS) for p in paths}
        by_key = {p["key"]: p["runs"][-1] for p in summary["programs"]}
        self.assertEqual(sorted(by_key), ["a", "b", "c"])
        for key, run in by_key.items():
            want = metrics.headline(judged[key])
            self.assertEqual({k: run["core"][k] for k in want}, want, key)
        self.assertEqual(by_key["a"]["core"]["by_subsystem"], 100.0)
        self.assertLess(by_key["b"]["core"]["by_subsystem"], 100.0)
        self.assertEqual(by_key["b"]["core"]["n"], len(core))
        self.assertEqual(by_key["b"]["build"]["n"], len(mine))
        # side by side: c was asked the fewest (a refusal is asked), so the items all three
        # were asked are c's, and the core among them is every core item
        cmp = summary["compare"]
        common = set(metrics.asked(judged["c"]))
        self.assertEqual(cmp["all_items"], len(core) + 2)
        self.assertEqual(cmp["items"], len(core))
        for row in cmp["rows"]:
            rows = judged[row["name"]]
            self.assertEqual(row["exact_by_subsystem"], metrics.tally(rows, {it["id"] for it in core})["exact_by_subsystem"])
            self.assertEqual(row["all"]["build"], metrics.tally(rows, common)["build"])
            self.assertEqual(row["all"]["skipped"], metrics.tally(rows)["skipped"])
        # here every program was asked the same core items, so side by side each big figure
        # is its own headline
        for row in cmp["rows"]:
            self.assertEqual(row["exact_by_subsystem"], by_key[row["name"]]["core"]["by_subsystem"])

    def test_a_corpus_with_no_core_set_counts_every_item(self):
        """A corpus written before 0.7.0 marks no core set: every item is core, so the
        headline is the all-items rate with every subsystem weighing the same."""
        from cadexact import metrics
        items = scored("prim.box", 3) + scored("prim.cylinder", 2)
        rows = {}
        for k, it in enumerate(items):
            it = {key: v for key, v in it.items() if key != "set"}
            obs = {"id": it["id"], "status": "built", "bodies": 1, "valid": True,
                   "volume": mid(it["expected"]["volume"]) * (2 if k == 0 else 1)}
            rows[it["id"]] = (it, judge.judge(it, obs))
        self.assertEqual(metrics.core_ids(rows), set(rows))
        h, t = site.core_row(rows), metrics.tally(rows)
        self.assertEqual((h["n"], h["exact"], h["by_subsystem"]), (5, 4, t["exact_by_subsystem"]))
        self.assertEqual(h["subsystems"], t["subsystems"])

    def test_the_pages_draw_the_headline(self):
        """The front page and the program page draw the headline from each run's "core"
        (falling back to every item for a summary with none), the all-items rate beside it,
        and say what the core set is; their scripts' brackets pair up."""
        for name in ("index.html", "program.html"):
            with open(os.path.join(judge.ROOT, "site", name), encoding="utf-8") as f:
                page = f.read()
            self.assertIn("const coreOf = r => r.core ||", page)
            self.assertIn("by_subsystem", page)
            self.assertIn("all items, one by one", page)
            self.assertIn("at most four items of each design", page)
            self.assertIn("never by any program's results", page)
            script = page[page.index("<script>") + 8:page.index("</script>")]
            self.assertEqual(unpaired(script), None, name)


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


def unpaired(code):
    """The first bracket of a script, strings and comments left out, that does not pair up
    (its offset and the bracket), or None: a check of the pages' scripts with no
    JavaScript engine at hand."""
    stack, k, n = [], 0, len(code)
    pairs = {")": "(", "]": "[", "}": "{"}
    while k < n:
        c = code[k]
        if c in "'\"":
            k += 1
            while code[k] != c:
                k += 2 if code[k] == "\\" else 1
        elif code.startswith("//", k):
            k = code.find("\n", k) % (n + 1)
        elif code.startswith("/*", k):
            k = code.index("*/", k) + 1
        elif c in "([{":
            stack.append((k, c))
        elif c in ")]}":
            if not stack or stack[-1][1] != pairs[c]:
                return k, c
            stack.pop()
        k += 1
    return stack[-1] if stack else None


if __name__ == "__main__":
    unittest.main()
