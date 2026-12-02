"""Proof of durable local job execution, selection and cancellation boundaries."""
import json
import io
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

from web_console.jobs import JobManager, validate_run_request
from web_console.job_recovery import passive_reconnect


PROJECT = Path(__file__).resolve().parents[1]


class JobContractTests(unittest.TestCase):
    def test_native_adapter_uses_the_admitted_profile_snapshot(self):
        from web_console.job_worker import _native_adapter
        board = {'profile_id':'pinned-model','port':'COM9','snapshot':{
            'id':'pinned-model','runtime_adapter':{'backend':'native','board_type':'xiao','lcd':False}}}
        with tempfile.TemporaryDirectory() as temporary:
            with patch('web_console.devices.DeviceRegistry', side_effect=AssertionError('live catalog must not replace the admitted snapshot')):
                self.assertEqual(_native_adapter(board, Path(temporary), PROJECT)['board_type'],'xiao')

    def test_uploaded_python_executes_in_detached_job_and_keeps_failed_control(self):
        from web_console.assets import AssetStore
        with tempfile.TemporaryDirectory() as temporary:
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("manifest.json", json.dumps({"schema_version": "1.0", "kind": "python", "entry": "test.py", "data": "data.json", "target": {"backend": "host"}}))
                bundle.writestr("test.py", "def run_tests(data, context):\n    for row in data['cases']:\n        yield {'id': row['id'], 'actual': row['input']['a'] + row['input']['b']}\n")
                bundle.writestr("data.json", json.dumps({"cases": [{"id": "correct", "input": {"a": 2, "b": 3}, "expected": 5}, {"id": "negative", "input": {"a": 1, "b": 1}, "expected": 99}]}))
            asset = AssetStore(temporary, PROJECT).upload("tests.zip", archive.getvalue())
            manager = JobManager(PROJECT, temporary)
            job = manager.submit_run({"mode": "asset", "asset_id": asset["id"]})
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                job = manager.get_job(job["id"])
                if job["status"] in {"PASS", "FAIL", "ERROR", "CANCELLED", "BLOCKED", "UNKNOWN"}:
                    break
                time.sleep(0.05)
            self.assertEqual(job["status"], "FAIL", job)
            self.assertEqual(job["result"]["counts"]["passed"], 1)
            self.assertEqual(job["result"]["counts"]["failed"], 1)
            self.assertEqual(job["result"]["cases"][1]["expected"], 99)

    def test_idempotent_submission_does_not_start_duplicate_job(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            first = manager.submit_run({"mode": "demo", "request_key": "same-request"})
            second = manager.submit_run({"mode": "demo", "request_key": "same-request"})
            self.assertEqual(first["id"], second["id"])
            with self.assertRaises(ValueError):
                manager.submit_run({"mode": "demo", "request_key": "same-request", "demo_fail": True})

    def test_dependency_mutation_is_blocked_while_run_is_queued(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            manager.submit_run({"mode": "demo"})
            with self.assertRaises(RuntimeError):
                manager.submit_maintenance("clear", "core")

    def test_native_result_failure_continues_other_board(self):
        from web_console.job_worker import execute_job
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job = manager.submit_run({"mode": "native", "groups": ["ADD"], "boards": [
                {"profile_id": "xiao", "port": "COM4"}, {"profile_id": "waveshare", "port": "COM5"}]})
            seen = []
            def board(*arguments):
                seen.append(arguments[0]["port"])
                return {"status": "FAIL" if len(seen) == 1 else "PASS", "cases": [], "counts": {}}
            with patch("toolchains.manager.doctor", return_value={"status": "READY"}), patch("web_console.job_worker._one_native", side_effect=board):
                execute_job(PROJECT, temporary, job["id"])
            self.assertEqual(seen, ["COM4", "COM5"])
            self.assertEqual(manager.get_job(job["id"])["status"], "FAIL")

    def test_ready_native_check_completes_before_board_preparation_even_if_board_fails(self):
        from web_console.job_worker import execute_job
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job = manager.submit_run({"mode": "native", "groups": ["ADD"], "boards": [
                {"profile_id": "xiao", "port": "COM4"}]})
            observed = []
            def board(_board, _index, _request, journal, *_paths):
                journal.stage("preparation", board_id="board_1")
                observed.append(next(stage["status"] for stage in journal.state["stages"]
                                     if stage["phase"] == "check_environment"))
                return {"status": "ERROR", "cases": [], "counts": {},
                        "details": {"error": "synthetic board failure"}}
            with patch("toolchains.manager.doctor", return_value={"status": "READY"}), \
                 patch("web_console.job_worker._one_native", side_effect=board):
                execute_job(PROJECT, temporary, job["id"])
            self.assertEqual(observed, ["COMPLETED"])
            finished = manager.get_job(job["id"])
            self.assertEqual(finished["status"], "ERROR")
            self.assertEqual(next(stage["status"] for stage in finished["stages"]
                                  if stage["phase"] == "check_environment"), "COMPLETED")
            events = manager.events(job["id"])
            completed = [event for event in events if event["kind"] == "stage_progress"
                         and event["phase"] == "check_environment" and event["status"] == "COMPLETED"]
            self.assertEqual(len(completed), 1)
            preparation = next(event for event in events if event["kind"] == "stage_progress"
                               and event["phase"] == "preparation" and event.get("board_id") == "board_1")
            self.assertLess(completed[0]["sequence"], preparation["sequence"])

    def test_failed_native_check_never_completes_or_starts_a_board(self):
        from web_console.job_worker import execute_job
        for readiness in ("NOT_READY", "BLOCKED"):
            with self.subTest(readiness=readiness), tempfile.TemporaryDirectory() as temporary:
                manager = JobManager(PROJECT, temporary, launch_workers=False)
                job = manager.submit_run({"mode": "native", "groups": ["ADD"], "boards": [
                    {"profile_id": "xiao", "port": "COM4"}]})
                with patch("toolchains.manager.doctor", return_value={"status": readiness}), \
                     patch("web_console.job_worker._one_native", side_effect=AssertionError("must not execute")):
                    execute_job(PROJECT, temporary, job["id"])
                finished = manager.get_job(job["id"])
                self.assertEqual(finished["status"], "BLOCKED")
                self.assertEqual([stage["phase"] for stage in finished["stages"]], ["check_environment"])
                self.assertEqual(finished["stages"][0]["status"], "BLOCKED")
                self.assertFalse(any(event["kind"] == "stage_progress"
                                     and event["phase"] == "check_environment"
                                     and event["status"] == "COMPLETED"
                                     for event in manager.events(job["id"])))

    def test_recovery_defaults_preserve_three_attempts_and_no_reset(self):
        request = validate_run_request({"mode": "demo"})
        self.assertEqual(request["reconnect_attempts"], 3)
        self.assertFalse(request["auto_reset"])

    def test_passive_recovery_has_three_recorded_attempts_and_no_device_substitution(self):
        class Port:
            device = "COM9"
            serial_number = "other-unit"
            vid, pid = 0x303A, 0x1001

        opened = []
        result = passive_reconnect(
            {"serial_number": "expected-unit", "vid": 0x303A, "pid": 0x1001},
            "ACT4_READY build 1 1", attempts=3,
            enumerate_ports=lambda: [Port()], serial_factory=lambda: opened.append(True),
            retry_delay=0)
        self.assertEqual(len(result["attempts"]), 3)
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(opened, [])

    def test_passive_recovery_opens_with_reset_lines_inactive_and_verifies_firmware(self):
        class Port:
            device = "COM9"
            serial_number = "unit"
            vid, pid = 0x303A, 0x1001
        observations = []
        class Connection:
            def open(self): observations.append((self.port, self.dtr, self.rts))
            def write(self, data): observations.append(data)
            def flush(self): pass
            def readline(self): return b"ACT4_READY pinned 1 1\n"
            def close(self): pass
        result = passive_reconnect({"serial_number": "unit", "vid": 0x303A, "pid": 0x1001},
            "ACT4_READY pinned 1 1", enumerate_ports=lambda: [Port()], serial_factory=Connection,
            attempts=3, retry_delay=0)
        self.assertEqual(result["status"], "CONNECTED")
        self.assertEqual(observations[0], ("COM9", False, False))
        self.assertEqual(observations[1], b"HELLO\n")
        self.assertFalse(result["auto_reset"])
        self.assertFalse(result["can_resume_native_groups"])

    def test_rejects_duplicate_ports_and_invalid_sample_count(self):
        with self.assertRaises(ValueError):
            validate_run_request({"mode": "native", "groups": ["ADD"], "boards": [
                {"profile_id": "xiao", "port": "COM4"}, {"profile_id": "waveshare", "port": "com4"}]})
        for value in [0, 10001, True, "100"]:
            with self.assertRaises(ValueError):
                validate_run_request({"mode": "demo", "timing_repeats": value})

    def test_demo_survives_new_manager_and_retains_exact_observations(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, Path(temporary))
            job = manager.submit_run({"mode": "demo", "groups": ["ADD", "SUB"]})
            replacement = JobManager(PROJECT, Path(temporary))
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                job = replacement.get_job(job["id"])
                if job["status"] in {"PASS", "FAIL", "ERROR", "CANCELLED", "BLOCKED"}:
                    break
                time.sleep(0.05)
            self.assertEqual(job["status"], "PASS", job)
            report = job["result"]
            self.assertFalse(report["hardware_verified"])
            self.assertEqual(report["verification_scope"], "offline_fixture")
            self.assertGreater(report["counts"]["passed"], 0)
            self.assertTrue(all(row["actual"] == row["expected"] for row in report["cases"]))
            events = replacement.events(job["id"])
            self.assertEqual([row["sequence"] for row in events], list(range(1, len(events) + 1)))
            self.assertEqual(replacement.events(job["id"], events[-1]["sequence"]), [])

    def test_demo_failure_continues_remaining_groups(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary)
            job = manager.submit_run({"mode": "demo", "groups": ["ADD", "SUB"], "demo_fail": True})
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                job = manager.get_job(job["id"])
                if job["status"] in {"PASS", "FAIL", "ERROR", "CANCELLED", "BLOCKED"}:
                    break
                time.sleep(0.05)
            self.assertEqual(job["status"], "FAIL", job)
            self.assertEqual({row["group"] for row in job["result"]["cases"]}, {"ADD", "SUB"})
            self.assertGreater(job["result"]["counts"]["failed"], 0)
            self.assertGreater(job["result"]["counts"]["passed"], 0)

    def test_cancel_request_is_not_stop_acknowledgement(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job = manager.submit_run({"mode": "demo"})
            cancellation = manager.cancel(job["id"])
            self.assertEqual(cancellation["status"], "CANCELLATION_REQUESTED")
            self.assertFalse(cancellation["acknowledged"])
            self.assertEqual(manager.get_job(job["id"])["status"], "QUEUED")

    def test_bad_job_id_cannot_escape_state_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            with self.assertRaises(ValueError):
                manager.get_job("../outside")


if __name__ == "__main__":
    unittest.main()
