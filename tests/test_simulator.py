"""End-to-end JSON simulator protocol and independent comparison tests."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

from common.models import RunContext, RunPlan, TargetProfile, TestItem
from backends.simulator import Backend, compare_observation, export_bundle, first_trace_divergence


class SimulatorTests(unittest.TestCase):
    def test_exact_masked_and_alternative_comparisons(self):
        self.assertTrue(compare_observation({"kind": "masked", "mask": 15, "value": 2}, 18))
        self.assertTrue(compare_observation({"kind": "one_of", "values": [1, 2]}, 2))
        self.assertFalse(compare_observation(2, 3))
        self.assertFalse(compare_observation(1, True))
        with self.assertRaises(ValueError):
            compare_observation({"kind": "masked", "mask": -1, "value": 0}, 0)

    def run_backend(self, actual=2, mutation="", raw_number=None, cancelled=False):
        with tempfile.TemporaryDirectory(prefix="simulator space ") as td:
            root = Path(td)
            script = root / "dut.py"
            script.write_text("""import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads(p.read_text())
o={k:r[k] for k in ('run_id','attempt_id','plan_id','target_id')}
o.update(schema_version='1.0',request_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),completion='completed',cases=[{'id':r['cases'][0]['id'],'actual':ACTUAL}])
__MUTATION__
encoded=json.dumps(o)
__OUTPUT_MUTATION__
Path(sys.argv[2]).write_text(encoded)
""".replace("ACTUAL", repr(actual)).replace("__MUTATION__", mutation).replace("__OUTPUT_MUTATION__", "encoded=encoded.replace('123456789', " + repr(raw_number) + ")" if raw_number is not None else ""))
            target = TargetProfile("test-dut", "simulator", {"command": [sys.executable, str(script), "{request}", "{result}"]})
            item = TestItem("case-a", "custom", "One plus one", "", unit="case", metadata={"input": {"left": 1, "right": 1}, "expected": 2})
            plan = RunPlan("plan-a", "custom", target, (item,), {}, {}, ())
            context = RunContext("run-a", "attempt-a", root / "result", lambda *a, **k: {}, root / "cancel")
            context.run_dir.mkdir()
            if cancelled:
                context.cancel_path.touch()
            result = Backend().execute(plan, context)
            request = json.loads((context.run_dir / "simulator-request.json").read_text())
            self.assertNotIn("expected", request["cases"][0])
            return result

    def test_simulator_success_and_real_mismatch(self):
        passed = self.run_backend()
        self.assertEqual(passed.status, "PASS")
        failed = self.run_backend(actual=3)
        self.assertEqual(failed.status, "FAIL")
        self.assertEqual(failed.cases[0]["expected"], 2)
        self.assertEqual(failed.cases[0]["actual"], 3)

    def test_forged_identity_is_not_a_pass(self):
        result = self.run_backend(mutation="o['run_id']='stale-run'")
        self.assertEqual(result.status, "ERROR")

    def test_missing_case_is_not_a_pass(self):
        result = self.run_backend(mutation="o['cases']=[]")
        self.assertEqual(result.status, "ERROR")

    def test_nonfinite_json_numbers_are_operational_errors(self):
        for number in ("NaN", "Infinity", "-Infinity", "1e999", "-1e999"):
            with self.subTest(number=number):
                result = self.run_backend(actual={"nested": [123456789]}, raw_number=number)
                self.assertEqual(result.status, "ERROR")
                self.assertEqual(result.cases, [])
                self.assertIn("JSON number", result.details["reason"])
                json.dumps(result.details, allow_nan=False)

    def test_preexisting_cancellation_retains_cancelled_status_without_log(self):
        result = self.run_backend(cancelled=True)
        self.assertEqual(result.status, "CANCELLED")
        self.assertEqual(result.counts["executed"], 0)
        self.assertEqual([item["kind"] for item in result.artifacts], ["simulator-request"])

    def test_trace_identity_and_unknown_fields(self):
        expected = [{"hart": 0, "sequence": 0, "slot": 0, "valid_fields": ["pc"], "pc": 4}]
        actual = [{"hart": 0, "sequence": 0, "slot": 0, "valid_fields": [], "pc": 4}]
        result = first_trace_divergence(expected, actual)
        self.assertEqual(result["reason"], "missing_valid_field")
        actual[0]["valid_fields"] = ["pc"]
        self.assertIsNone(first_trace_divergence(expected, actual))
        actual[0]["hart"] = 1
        self.assertEqual(first_trace_divergence(expected, actual)["reason"], "identity_mismatch")

    def test_portable_elf_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image = root / "test.elf"
            ident = b"\x7fELF" + bytes([1, 1, 1]) + bytes(9)
            header = struct.pack("<HHIIIIIHHHHHH", 2, 243, 1, 0x80000000, 52, 0, 0, 52, 32, 1, 0, 0, 0)
            program = struct.pack("<IIIIIIII", 1, 84, 0x80000000, 0x80000000, 4, 4, 5, 4)
            image.write_bytes(ident + header + program + b"\x13\0\0\0")
            bundle = export_bundle(image, root / "bundle", target={"xlen": 32}, case_ids=["case-a"], oracle={"id": "independent-fixture"}, termination={"kind": "json-result"})
            data = json.loads(bundle.read_text())
            self.assertEqual(data["image"]["entry_point"], 0x80000000)
            self.assertEqual(data["image"]["segments"][0]["file_size"], 4)
            self.assertTrue((bundle.parent / "image.elf").exists())


if __name__ == "__main__":
    unittest.main()


def test_overflowing_response_finishes_run_with_durable_error(tmp_path, monkeypatch):
    from common.services.planning import create_plan
    from common.services.runs import run_plan

    monkeypatch.setenv("RISCV_TEST_CACHE", str(tmp_path / "cache"))
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "case.json").write_text(json.dumps({
        "schema_version": "1.0", "suite": "finite", "tests": [
            {"id": "result", "input": {}, "expected": 2}]}))
    script = tmp_path / "dut.py"
    script.write_text("""import hashlib,json,sys
from pathlib import Path
request_path=Path(sys.argv[1]); request=json.loads(request_path.read_text())
response={key:request[key] for key in ('run_id','attempt_id','plan_id','target_id')}
response.update(schema_version='1.0', request_sha256=hashlib.sha256(request_path.read_bytes()).hexdigest(),
                completion='completed', cases=[{'id':request['cases'][0]['id'],'actual':123456789}])
Path(sys.argv[2]).write_text(json.dumps(response).replace('123456789','1e999'))
""")
    target = TargetProfile("overflow-fixture", "simulator", {
        "command": [sys.executable, str(script), "{request}", "{result}"]})
    plan = create_plan("custom", target, {"root": str(data_dir)})
    result = run_plan(plan, tmp_path / "runs")
    assert result["status"] == "ERROR"
    assert "JSON number" in result["details"]["reason"]
    assert "report_error" not in result
    saved = json.loads((Path(result["run_dir"]) / "state.json").read_text())
    assert saved["status"] == "ERROR"
    assert saved["finished_at"]
