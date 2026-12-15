"""How the adapters read what a program says when it stops."""
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "adapters"))
import fusion  # noqa: E402
import mitcad  # noqa: E402
import solidcraft  # noqa: E402
import solidworks  # noqa: E402  (the runner; only its worker needs Windows and pywin32)

# what solidcraft-cli 0.55.0 to 0.60.0 write to stderr, word for word
UNMEASURED = ("error: 1 body(s) could not be measured, so eval exits with status 1 (the report gives each "
              "body's error; --allow-errors exits 0):\n"
              "  A: the operation failed: SMLib mass properties: solidcore: mass_properties: solidcore failed "
              "(status 1022)\n")
SHELL_REFUSED = ("error: step 3 (solid.shell): invalid input: shell: a wall of 3000 mm does not fit: the kernel "
                 "refuses the offset: a face's surface cannot be extended past its edges as far as the faces "
                 "beside it need to meet it: its length across the side could not be measured to the kernel's "
                 "stop; a wall of 1500 mm builds\n")


class _MitCadDoc:
    """A document whose queries give the answers set, or raise them."""

    def __init__(self, **answers):
        self.answers = answers

    def bodies(self):
        return [{"uid": "u1", "kind": "solid"}]

    def q(self, query, optional=()):
        a = self.answers[query["query"]]
        if isinstance(a, Exception):
            raise a
        return a


class MitCadMeasure(unittest.TestCase):
    def test_a_body_the_properties_query_cannot_measure_is_unmeasured(self):
        # what MitCad 0.76.0 and 0.77.0 said of chain.crown.7c812f8d7b
        why = "Body1: physical properties: GeomAdaptor_Surface::EvalD1: evaluation failed"
        obs = mitcad.measure(_MitCadDoc(properties=mitcad.Refused(why)))
        self.assertEqual(obs, {"status": "unmeasured", "bodies": 1, "message": why})

    def test_a_volume_that_is_not_finite_is_unmeasured(self):
        for vol in (None, float("nan"), float("inf")):
            obs = mitcad.measure(_MitCadDoc(properties={"total": {"volume": vol}}))
            self.assertEqual(obs["status"], "unmeasured")
            self.assertNotIn("volume", obs)

    def test_a_measured_body_is_left_to_the_built_row(self):
        obs = mitcad.measure(_MitCadDoc(properties={"total": {"volume": 6.0, "area": 22.0}},
                                        check_geometry={"bodies": [{"valid": True}]}))
        self.assertNotIn("status", obs)
        self.assertEqual((obs["volume"], obs["valid"]), (6.0, True))


class SolidCraftExit(unittest.TestCase):
    def test_a_body_the_tool_cannot_measure_is_unmeasured(self):
        status, msg = solidcraft.classify(1, UNMEASURED)
        self.assertEqual(status, "unmeasured")
        self.assertTrue(msg.startswith("error: 1 body(s) could not be measured, so eval exits with status 1"))

    def test_a_step_error_that_says_could_not_be_measured_is_a_refusal(self):
        status, msg = solidcraft.classify(1, SHELL_REFUSED)
        self.assertEqual(status, "refused")
        self.assertEqual(msg, SHELL_REFUSED.strip())

    def test_a_panic_is_a_crash(self):
        status, _ = solidcraft.classify(101, "thread 'main' panicked at src/x.rs:1:1:\nboom\n")
        self.assertEqual(status, "crash")

    def test_a_sheet_left_over_is_neither_counted_nor_a_fault(self):
        data = {"body_count": 2, "total": {"volume_mm3": 10.0, "area_mm2": 99.0, "open_bodies_skipped": 1},
                "bodies": [{"name": "A~sheet", "closed": False, "area_mm2": 5.0},
                           {"name": "A", "closed": True, "volume_mm3": 10.0, "area_mm2": 94.0,
                            "center_of_mass": [1, 2, 3], "bbox": {"min": [0, 0, 0], "max": [2, 4, 6]}}]}
        obs = solidcraft.summarise(data, sheets=True)
        self.assertEqual((obs["bodies"], obs["volume"], obs["area"], obs["valid"]), (1, 10.0, 94.0, True))
        self.assertEqual(obs["names"], ["A~sheet", "A"])
        # without sheets in the recipe an open body is a fault of the body check
        self.assertFalse(solidcraft.summarise(data)["valid"])

    def test_a_stitch_asks_for_the_recipe_tolerance(self):
        (cmd, params), = solidcraft.sheet_commands({"op": "stitch", "name": "A", "bodies": ["W", "B"]}, 0, {})
        self.assertEqual((cmd, params["tolerance"]), ("surface.stitch", 1e-5))


    def test_a_step_after_a_round_trip_names_the_body_read_back(self):
        pk = {"point": ["35", "20", "10"], "margin": "5"}
        st = solidcraft._renamed({"op": "offset_face", "body": "A", "face": pk, "d": "5"}, {"A": "a"})
        self.assertEqual(solidcraft.command(st, ())[1]["body"], "a")
        # a hole's new radius is checked as the face offset it becomes
        st = solidcraft._renamed({"op": "resize_hole", "body": "A", "face": pk, "r": "8"}, {})
        self.assertEqual(solidcraft.command(st, ())[0], "solid.offset_face")


class _NsSanitizedWriter:
    """Stands in for the writer Fusion's MCP server puts round sys.stdout on every call."""

    def __init__(self, original):
        self._original = original

    def write(self, s):
        return self._original.write(s)


class FusionScripts(unittest.TestCase):
    def test_the_item_script_compiles(self):
        src = fusion.ITEM % {"module": fusion.MODULE, "stamp": "s", "job": '{"id": "x", "build": []}', "obs": "o.json"}
        compile(src, "item", "exec")
        compile(fusion.INSTALL % {"module": fusion.MODULE, "src": "x = 1", "stamp": "s"}, "install", "exec")

    def test_the_output_wrappers_left_by_earlier_calls_are_skipped(self):
        ns = {}
        exec(fusion.UNWRAP, ns)
        base = io.StringIO()
        w = base
        for _ in range(500):            # one per earlier call: printing through them all overflows
            w = _NsSanitizedWriter(w)
        saved = sys.stdout
        sys.stdout = w
        try:
            ns["_unwrap"]()
            print("seen")
            self.assertIs(vars(sys.stdout)["_original"], base)
        finally:
            sys.stdout = saved
        self.assertEqual(base.getvalue(), "seen\n")


class SolidWorksMessages(unittest.TestCase):
    ENV = {"USERNAME": "jdoe", "COMPUTERNAME": "WS-7", "USERDOMAIN": "ACME", "USERPROFILE": "C:\\Users\\jdoe"}

    def test_a_path_keeps_only_its_last_part(self):
        msg = 'File "C:\\Users\\jdoe\\repo\\adapters\\solidworks_worker.py", line 9, in item'
        self.assertEqual(solidworks.scrub(msg, self.ENV), 'File "solidworks_worker.py", line 9, in item')
        msg = "Open STEP: C:/Users/jdoe/AppData/Local/Temp/cadexact-sw-1/roundtrip.step was not read"
        self.assertEqual(solidworks.scrub(msg, self.ENV), "Open STEP: roundtrip.step was not read")
        self.assertEqual(solidworks.scrub("at \\\\WS-7\\cad\\a.sldprt", self.ENV), "at a.sldprt")

    def test_the_user_and_machine_are_not_named(self):
        self.assertEqual(solidworks.scrub("jdoe on ws-7 (ACME)", self.ENV),
                         "<username> on <computername> (<userdomain>)")

    def test_what_solidworks_says_is_kept(self):
        msg = "Revolved Cut: Cut-Revolve1: The intended cut does not intersect the model. Please check the sketch."
        self.assertEqual(solidworks.scrub(msg, self.ENV), msg)


if __name__ == "__main__":
    unittest.main()
