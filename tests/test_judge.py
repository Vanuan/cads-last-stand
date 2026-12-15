"""The judge, the mesh reader and the generator's promises."""
import json
import os
import tempfile
import unittest
from fractions import Fraction as Q

from cadexact import gen, judge, leangen, mesh

ITEMS = judge.load_items()


def first(**want):
    for it in ITEMS.values():
        if all(it.get(k) == v for k, v in want.items()):
            return it
    raise KeyError(want)


def mid(m):
    return float((Q(m["lo"]) + Q(m["hi"])) / 2)


class Judge(unittest.TestCase):
    def test_exact_volume_passes(self):
        it = first(family="bool.hole")
        obs = {"status": "built", "bodies": 1, "volume": mid(it["expected"]["volume"]), "valid": True}
        j = judge.judge(it, obs)
        self.assertEqual(j["verdict"], "exact")
        self.assertTrue(j["pass"])

    def test_the_noop_volume_is_wrong_and_named(self):
        it = next(i for i in ITEMS.values() if "noop" in i.get("traps", {}) and not i["weak"]
                  and i["class"] == "regular")
        obs = {"status": "built", "bodies": 1, "volume": mid(it["traps"]["noop"]), "valid": True}
        j = judge.judge(it, obs)
        self.assertEqual(j["verdict"], "wrong")
        self.assertFalse(j["pass"])
        self.assertIn("noop", " ".join(j["notes"]))

    def test_a_measure_outside_its_band_is_mismeasured(self):
        it = first(family="mass.inertia")
        want = it["expected"]["measures"]
        obs = {"status": "built", "bodies": 1, "volume": mid(it["expected"]["volume"]), "valid": True,
               "measures": {k: mid(v) for k, v in want.items()}}
        self.assertEqual(judge.judge(it, obs)["verdict"], "exact")
        obs["measures"]["ixx"] *= 1.001
        j = judge.judge(it, obs)
        self.assertEqual(j["verdict"], "mismeasured")
        self.assertFalse(j["pass"])
        del obs["measures"]
        self.assertEqual(judge.judge(it, obs)["verdict"], "skipped")

    def test_a_turned_body_has_the_same_inertia_seen_along_other_axes(self):
        by = {}
        for it in ITEMS.values():
            if it["family"] == "mass.inertia":
                by.setdefault(it["orbit"], []).append(it)
        self.assertTrue(by)
        for group in by.values():
            traces = {round(sum(mid(i["expected"]["measures"][k]) for k in ("ixx", "iyy", "izz")), 3) for i in group}
            self.assertEqual(len(traces), 1)

    def test_two_bodies_in_contact_share_nothing_and_are_no_distance_apart(self):
        it = next(i for i in ITEMS.values() if i["family"] == "asm.rods" and i["params"]["g"] == "0")
        m = it["expected"]["measures"]
        self.assertEqual(m["interference"]["exact"], "0")
        self.assertEqual(m["clearance"]["exact"], "0")
        self.assertEqual(it["class"], "degenerate")
        obs = {"status": "built", "bodies": 2, "volume": mid(it["expected"]["volume"]), "valid": True,
               "measures": {"interference": 0.0, "clearance": 0.002}}
        self.assertEqual(judge.judge(it, obs)["verdict"], "mismeasured")

    def test_a_gap_is_a_distance_in_mm_at_every_size(self):
        for it in ITEMS.values():
            g = it["params"].get("g")
            if g is not None and it["class"] == "subtol" and it["family"].split(".")[0] in ("asm", "sketch", "edit"):
                self.assertLessEqual(abs(Q(g)), Q("0.00001"), it["id"])

    def test_a_round_trip_comes_after_the_placement(self):
        for it in ITEMS.values():
            if it["family"] == "io.step":
                ops = [s["op"] for s in it["build"]]
                self.assertEqual(ops[-1], "roundtrip")
                self.assertNotIn("roundtrip", ops[:-1])
                if it["axes"]["pose"].startswith("turned"):
                    self.assertEqual(ops[-2], "move")

    def test_a_result_thinner_than_the_tolerance_may_vanish(self):
        gone = {"status": "built", "bodies": 0, "valid": True}
        thin = next(i for i in ITEMS.values() if i["class"] == "subtol"
                    and any(a["bodies"] == 0 for a in i["alts"].values()))
        j = judge.judge(thin, gone)
        self.assertEqual(j["verdict"], "snapped")
        self.assertTrue(j["pass"])
        # only when the whole result is that thin: nothing passes for a sliver cut from a body.
        # The one other case: sheets that meet across a gap within the tolerance, which a
        # stitch may leave open (then nothing is enclosed)
        for it in ITEMS.values():
            if any(a["bodies"] == 0 for a in (it.get("alts") or {}).values()):
                self.assertEqual(it["class"], "subtol", it["id"])
                build = it["build"] if isinstance(it["build"], list) else json.loads(it["build"])
                if build[-1]["op"] == "stitch" or (len(build) > 1 and build[-1]["op"] == "move"
                                                   and build[-2]["op"] == "stitch"):
                    continue
                self.assertLessEqual(Q(it["expected"]["volume"]["hi"]),
                                     Q("0.00001") * Q(it["expected"]["area"]["hi"]), it["id"])
        thick = first(family="bool.hole")
        j = judge.judge(thick, gone)
        self.assertEqual(j["verdict"], "empty")
        self.assertFalse(j["pass"])

    def test_a_right_body_with_a_wrong_volume_report_is_mismeasured(self):
        it = first(family="bool.steinmetz")
        v = mid(it["expected"]["volume"])
        obs = {"status": "built", "bodies": 1, "volume": v * 1.01, "valid": True,
               "mesh": {"volume": v, "chord": 0.0, "watertight": True, "triangles": 100}}
        j = judge.judge(it, obs)
        self.assertEqual(j["verdict"], "mismeasured")
        self.assertFalse(j["pass"])
        # a mesh too coarse to tell leaves the verdict at wrong
        obs["mesh"]["chord"] = 1e6
        self.assertEqual(judge.judge(it, obs)["verdict"], "wrong")
        # and so does a mesh that is off as well
        obs["mesh"] = {"volume": v * 1.01, "chord": 0.0}
        self.assertEqual(judge.judge(it, obs)["verdict"], "wrong")

    def test_a_refusal_fails_a_regular_item_and_passes_an_invalid_one(self):
        reg = first(family="prim.box")
        bad = first(family="refuse.input")
        obs = {"status": "refused", "message": "no"}
        self.assertFalse(judge.judge(reg, obs)["pass"])
        self.assertTrue(judge.judge(bad, obs)["pass"])

    def test_building_from_an_invalid_request_is_wrong(self):
        bad = first(family="refuse.input")
        j = judge.judge(bad, {"status": "built", "bodies": 1, "volume": 1.0, "valid": True})
        self.assertEqual(j["verdict"], "wrong")
        self.assertFalse(j["pass"])

    def test_a_body_the_program_calls_invalid_never_passes(self):
        it = first(family="prim.box")
        obs = {"status": "built", "bodies": 1, "volume": mid(it["expected"]["volume"]), "valid": False}
        self.assertEqual(judge.judge(it, obs)["verdict"], "invalid-body")
        self.assertNotIn(judge.UNMEASURED, judge.judge(it, obs)["notes"])

    def test_a_body_the_program_cannot_measure_is_an_invalid_body(self):
        it = first(family="prim.box")
        rows = [
            # the status every adapter writes now (adapters/README.md)
            {"status": "unmeasured", "bodies": 1, "message": "Body1: physical properties: evaluation failed"},
            {"status": "unmeasured", "message": "1 body(s) could not be measured"},
            # the older spellings, still in results files: SolidCraft's adapter up to 0.65.0
            # (no bodies), MitCad's up to 0.77.0 (bodies counted)
            {"status": "built", "valid": False, "message": "error: 1 body(s) could not be measured"},
            {"status": "built", "valid": False, "bodies": 1, "message": "the properties query: evaluation failed"},
        ]
        for obs in rows:
            j = judge.judge(it, obs)
            self.assertEqual(j["verdict"], "invalid-body", obs)
            self.assertFalse(j["pass"], obs)
            self.assertIn(judge.UNMEASURED, j["notes"], obs)
        # an unmeasured body is a defect wherever it is built, a refusal item too
        self.assertFalse(judge.judge(first(family="refuse.input"), rows[0])["pass"])

    def test_crash_and_hang_fail_everywhere(self):
        for it in (first(family="prim.box"), first(family="refuse.input"), first(**{"class": "subtol"})):
            self.assertFalse(judge.judge(it, {"status": "crash"})["pass"])
            self.assertFalse(judge.judge(it, {"status": "timeout"})["pass"])

    def test_a_subtolerance_item_accepts_the_snapped_body(self):
        it = next(i for i in ITEMS.values() if i["class"] == "subtol" and "snapped" in i.get("alts", {}))
        alt = it["alts"]["snapped"]
        obs = {"status": "built", "bodies": alt["bodies"], "valid": True,
               "volume": mid(alt.get("volume", it["expected"]["volume"]))}
        j = judge.judge(it, obs)
        self.assertIn(j["verdict"], ("exact", "snapped"))
        self.assertTrue(j["pass"])

    def test_a_tapped_hole_accepts_each_bore_a_thread_table_documents(self):
        # adapters/README.md: the program's own tapped hole; the standard's tap drill is the
        # expected value, and each other bore a program's thread table documents is an alt
        tapped = [i for i in ITEMS.values() if i["family"] == "feature.std_hole"
                  and i["params"]["case"].startswith("iso2306")]
        self.assertEqual(len(tapped), 6)
        for it in tapped:
            self.assertEqual(set(it["alts"]), {"basic minor diameter (ISO 68-1)", "6H mid minor diameter (ISO 965-2)"})
            for name, m in [(None, it["expected"]["volume"])] + [(n, a["volume"]) for n, a in it["alts"].items()]:
                j = judge.judge(it, {"status": "built", "bodies": 1, "volume": mid(m), "valid": True})
                self.assertEqual((j["verdict"], j["pass"]), ("exact", True), name)
                if name:
                    self.assertIn("the %s value" % name, j["notes"])
        # the M8 bores in the results: MitCad 0.85.0's (the basic minor diameter) and Fusion's
        # (the 6H middle); a bore of 6.7 is none of the three
        it = next(i for i in tapped if i["params"]["case"] == "iso2306_M8")
        for vol in (59132.5194898404, 59097.545696721936):
            self.assertEqual(judge.judge(it, {"status": "built", "bodies": 1, "volume": vol, "valid": True})["verdict"],
                             "exact")
        self.assertEqual(judge.judge(it, {"status": "built", "bodies": 1, "valid": True,
                                          "volume": 60000 - 25 * 3.141592653589793 * 6.7 ** 2 / 4})["verdict"], "wrong")

    def test_not_a_number_is_wrong(self):
        it = first(family="prim.box")
        j = judge.judge(it, {"status": "built", "bodies": 1, "volume": float("nan"), "valid": True})
        self.assertEqual(j["verdict"], "wrong")

    def test_two_programs_agreeing_against_the_corpus_is_a_dispute(self):
        it = first(family="prim.box")
        v = mid(it["expected"]["volume"]) * 1.5
        obs = {"id": it["id"], "status": "built", "bodies": 1, "volume": v, "valid": True}
        out = open(os.devnull, "w")
        try:
            found = judge.disputes(ITEMS, [("a", [obs]), ("b", [dict(obs)])], out=out)
        finally:
            out.close()
        self.assertEqual(len(found), 1)


class Mesh(unittest.TestCase):
    CUBE = """v 100000 0 0\nv 100002 0 0\nv 100002 2 0\nv 100000 2 0
v 100000 0 2\nv 100002 0 2\nv 100002 2 2\nv 100000 2 2
f 1 3 2\nf 1 4 3\nf 5 6 7\nf 5 7 8\nf 1 2 6\nf 1 6 5
f 2 3 7\nf 2 7 6\nf 3 4 8\nf 3 8 7\nf 4 1 5\nf 4 5 8\n"""

    def measure(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.obj")
            with open(p, "w") as f:
                f.write(text)
            return mesh.measure(p)

    def test_a_cube_far_from_the_origin(self):
        m = self.measure(self.CUBE)
        self.assertEqual(m["volume"], 8.0)
        self.assertTrue(m["watertight"])

    def test_a_missing_triangle_is_not_watertight(self):
        m = self.measure(self.CUBE.replace("f 4 5 8\n", ""))
        self.assertFalse(m["watertight"])


class Generator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = gen.build_items()

    def test_the_committed_corpus_is_what_the_generator_writes(self):
        self.assertEqual(gen.main(["--check"]), 0)

    def test_every_scored_item_says_what_it_accepts(self):
        for it in self.items:
            if it["scored"]:
                self.assertTrue(it["accept"], it["id"])
            if it["class"] in ("regular", "degenerate"):
                self.assertEqual(it["accept"], ["exact"], it["id"])
                self.assertIsNotNone(it["expected"], it["id"])
            if it["class"] == "invalid":
                self.assertIsNone(it["expected"], it["id"])

    def test_bounds_enclose_and_are_tight(self):
        for it in self.items:
            if it["expected"]:
                m = it["expected"]["volume"]
                lo, hi = Q(m["lo"]), Q(m["hi"])
                self.assertLessEqual(lo, hi)
                if m["tier"] == "P":
                    # a proven enclosure: never more than 20 tolerance bands wide
                    self.assertTrue(m["why"], it["id"])
                    self.assertLessEqual(hi - lo, 20 * Q(it["band"]["volume"]), it["id"])
                else:
                    self.assertLessEqual(hi - lo, max(abs(hi), Q(1, 10 ** 30)) / 10 ** 20, it["id"])

    def test_every_tier_a_value_has_a_lean_theorem(self):
        found = leangen.collect()
        for it in self.items:
            for m in leangen.measures(it):
                self.assertIn(m["lean"].split(".")[-1], found)

    def test_orbits_share_one_volume(self):
        orbits = {}
        for it in self.items:
            if "orbit" in it:
                orbits.setdefault(it["orbit"], set()).add(it["expected"]["volume"]["exact"])
        self.assertTrue(orbits)
        for k, v in orbits.items():
            self.assertEqual(len(v), 1, k)


if __name__ == "__main__":
    unittest.main()


class Queries(unittest.TestCase):
    """Questions asked of a finished body are scored like the other measures."""

    def _built(self, it, measures):
        return {"status": "built", "bodies": 1, "volume": mid(it["expected"]["volume"]), "valid": True,
                "measures": measures}

    def test_a_point_is_judged_by_its_named_place(self):
        it = first(family="query.contains", params={"body": "block_hole"})
        want = it["expected"]["measures"]
        names = {1: "inside", 0: "on", -1: "outside"}
        right = {k: names[round(mid(v))] for k, v in want.items()}
        self.assertEqual(judge.judge(it, self._built(it, right))["verdict"], "exact")
        wrong = dict(right, **{"contains.1": "inside"})          # the point in the hole
        self.assertEqual(judge.judge(it, self._built(it, wrong))["verdict"], "mismeasured")

    def test_within_the_tolerance_on_or_the_side_is_right(self):
        it = first(family="query.contains", params={"body": "hole", "d": "0.00001"})
        self.assertEqual(it["class"], "subtol")
        for said, verdict in (("on", "exact"), ("inside", "exact"), ("outside", "mismeasured")):
            self.assertEqual(judge.judge(it, self._built(it, {"contains.0": said}))["verdict"], verdict, said)

    def test_two_tolerances_in_a_point_must_be_placed(self):
        it = first(family="query.contains", params={"body": "ball", "d": "0.00002"})
        self.assertEqual(it["class"], "regular")
        self.assertEqual(judge.judge(it, self._built(it, {"contains.0": "on"}))["verdict"], "mismeasured")
        self.assertEqual(judge.judge(it, self._built(it, {"contains.0": "inside"}))["verdict"], "exact")

    def test_a_section_area_inside_its_band(self):
        it = first(family="query.section", params={"case": "ellipse"})
        area = mid(it["expected"]["measures"]["section"])
        self.assertAlmostEqual(area, 125 * 3.141592653589793, 9)
        self.assertEqual(judge.judge(it, self._built(it, {"section": area}))["verdict"], "exact")
        self.assertEqual(judge.judge(it, self._built(it, {"section": area * 1.0001}))["verdict"], "mismeasured")

    def test_one_placement_and_one_size(self):
        q = [i for i in ITEMS.values() if i["subsystem"] == "query"]
        self.assertTrue(q)
        self.assertEqual({(i["axes"]["pose"], i["axes"]["scale"]) for i in q}, {("origin", "1")})
        self.assertEqual({i["label"] for i in q}, {"kernel"})
