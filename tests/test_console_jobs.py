"""Proof of durable local job execution, selection and cancellation boundaries."""
from contextlib import contextmanager
import errno
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

from web_console.jobs import JobManager, validate_run_request
from web_console.job_recovery import passive_reconnect


PROJECT = Path(__file__).resolve().parents[1]


class _DetachedJobOwner(JobManager):
    """Observe the admitting manager's reaper, which owns the real process handle."""

    def __init__(self, state_dir):
        super().__init__(PROJECT, state_dir)
        self.worker_reaped = threading.Event()
        self.deadline = None

    def submit_run(self, request):
        try:
            return super().submit_run(request)
        finally:
            self.deadline = time.monotonic() + 20

    def _reap(self, process, directory):
        super()._reap(process, directory)
        self.worker_reaped.set()

    def wait_for_reaper(self):
        return self.worker_reaped.wait(max(0, self.deadline - time.monotonic()))


@contextmanager
def _detached_job_directory():
    directory = Path(tempfile.mkdtemp(prefix="riscv-console-job-"))
    owner = _DetachedJobOwner(directory)
    try:
        yield owner
    finally:
        if owner.deadline is None or owner.wait_for_reaper():
            shutil.rmtree(directory)
        else:
            failure = f"Worker exit was not confirmed. Kept fixture evidence in {directory}."
            if current_error := sys.exception():
                current_error.add_note(failure)
            else:
                raise AssertionError(failure)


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
        with _detached_job_directory() as manager:
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("manifest.json", json.dumps({"schema_version": "1.0", "kind": "python", "entry": "test.py", "data": "data.json", "target": {"backend": "host"}}))
                bundle.writestr("test.py", "def run_tests(data, context):\n    for row in data['cases']:\n        yield {'id': row['id'], 'actual': row['input']['a'] + row['input']['b']}\n")
                bundle.writestr("data.json", json.dumps({"cases": [{"id": "correct", "input": {"a": 2, "b": 3}, "expected": 5}, {"id": "negative", "input": {"a": 1, "b": 1}, "expected": 99}]}))
            asset = AssetStore(manager.state_dir, PROJECT).upload("tests.zip", archive.getvalue())
            job = manager.submit_run({"mode": "asset", "asset_id": asset["id"]})
            while time.monotonic() < manager.deadline:
                job = manager.get_job(job["id"])
                if job["status"] in {"PASS", "FAIL", "ERROR", "CANCELLED", "BLOCKED", "UNKNOWN"}:
                    break
                time.sleep(0.05)
            self.assertEqual(job["status"], "FAIL", job)
            self.assertEqual(job["result"]["counts"]["passed"], 1)
            self.assertEqual(job["result"]["counts"]["failed"], 1)
            self.assertEqual(job["result"]["cases"][1]["expected"], 99)


    @unittest.skipUnless(os.name == "nt", "Windows denies deleting an active worker log")
    def test_detached_job_directory_waits_for_the_worker_holding_its_log(self):
        from web_console.assets import AssetStore

        with _detached_job_directory() as manager:
            directory = manager.state_dir
            script = """
from pathlib import Path
import time

def run_tests(data, context):
    gate = Path(data["cases"][0]["input"]["gate"])
    (gate / "ready").touch()
    deadline = time.monotonic() + 10
    while not (gate / "release").exists():
        if time.monotonic() >= deadline:
            raise RuntimeError("Test did not release the asset")
        time.sleep(0.01)
    yield {"id": "gated", "actual": 1}
"""
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("manifest.json", json.dumps({
                    "schema_version": "1.0", "kind": "python", "entry": "test.py",
                    "data": "data.json", "target": {"backend": "host"},
                }))
                bundle.writestr("test.py", script)
                bundle.writestr("data.json", json.dumps({
                    "cases": [{"id": "gated", "input": {"gate": str(directory)}, "expected": 1}],
                }))
            asset = AssetStore(directory, PROJECT).upload("gated.zip", archive.getvalue())
            job = manager.submit_run({"mode": "asset", "asset_id": asset["id"]})
            try:
                while not (directory / "ready").is_file() and time.monotonic() < manager.deadline:
                    if manager.worker_reaped.wait(0.01):
                        self.fail(f"Worker exited before reaching the barrier: {manager.get_job(job['id'])}")
                self.assertTrue((directory / "ready").is_file())
                self.assertEqual(manager.get_job(job["id"])["status"], "RUNNING")
                self.assertFalse(manager.worker_reaped.is_set())
                log = directory / "jobs" / job["id"] / "worker.log"
                with self.assertRaises(PermissionError) as blocked:
                    log.unlink()
                self.assertEqual(blocked.exception.winerror, 32)
                self.assertTrue(log.is_file())
            finally:
                (directory / "release").touch()
        self.assertTrue(manager.worker_reaped.is_set())
        self.assertFalse(directory.exists())

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_job_state_reads_retry_transient_windows_sharing_errors(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job_id = manager.submit_run({"mode": "demo"})["id"]
            state_path = manager.jobs_dir / job_id / "state.json"
            read_text = Path.read_text

            for method, error in (
                (lambda: manager.get_job(job_id), PermissionError(errno.EACCES, "CRT sharing error")),
                (lambda: manager.list_jobs()[0], PermissionError(13, "sharing error", None, 32)),
            ):
                with self.subTest(winerror=getattr(error, "winerror", None)):
                    reads = 0

                    def conflict_once(path, *args, **kwargs):
                        nonlocal reads
                        if path == state_path:
                            reads += 1
                            if reads == 1:
                                raise error
                        return read_text(path, *args, **kwargs)

                    with patch.object(Path, "read_text", conflict_once):
                        snapshot = method()
                    self.assertEqual(snapshot["id"], job_id)
                    self.assertEqual(snapshot["status"], "QUEUED")
                    self.assertEqual(reads, 2)

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_job_state_read_preserves_persistent_permission_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job_id = manager.submit_run({"mode": "demo"})["id"]
            state_path = manager.jobs_dir / job_id / "state.json"
            error = PermissionError(errno.EACCES, "persistent access denial")
            read_text = Path.read_text
            attempts = 0

            def deny_state(path, *args, **kwargs):
                nonlocal attempts
                if path == state_path:
                    attempts += 1
                    if attempts > 10:
                        self.fail("state retry exceeded the writer's retry budget")
                    raise error
                return read_text(path, *args, **kwargs)

            with patch.object(Path, "read_text", deny_state):
                with self.assertRaises(PermissionError) as failed:
                    manager.get_job(job_id)
            self.assertIs(failed.exception, error)
            self.assertEqual(attempts, 10)
            self.assertEqual(manager.get_job(job_id)["status"], "QUEUED")

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_reaper_recovers_state_read_after_confirmed_worker_exit(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = JobManager(PROJECT, temporary, launch_workers=False)
            job_id = manager.submit_run({"mode": "demo"})["id"]
            state_path = manager.jobs_dir / job_id / "state.json"
            read_text = Path.read_text
            reads = 0

            def conflict_once(path, *args, **kwargs):
                nonlocal reads
                if path == state_path:
                    reads += 1
                    if reads == 1:
                        raise PermissionError(13, "sharing error", None, 32)
                return read_text(path, *args, **kwargs)

            class ExitedWorker:
                def wait(self):
                    return 0

            with patch.object(Path, "read_text", conflict_once):
                manager._reap(ExitedWorker(), state_path.parent)
            self.assertEqual(reads, 2)
            finished = manager.get_job(job_id)
            self.assertEqual(finished["status"], "UNKNOWN")
            self.assertTrue(finished["reconciliation_required"])
            self.assertFalse(finished.get("cancellation_acknowledged", False))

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
        with _detached_job_directory() as manager:
            job = manager.submit_run({"mode": "demo", "groups": ["ADD", "SUB"]})
            replacement = JobManager(PROJECT, manager.state_dir)
            while time.monotonic() < manager.deadline:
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
            self.assertTrue(manager.wait_for_reaper(), "Worker exited without completing its journal")
            events = replacement.events(job["id"])
            self.assertEqual([row["sequence"] for row in events], list(range(1, len(events) + 1)))
            self.assertEqual(replacement.events(job["id"], events[-1]["sequence"]), [])

    def test_demo_failure_continues_remaining_groups(self):
        with _detached_job_directory() as manager:
            job = manager.submit_run({"mode": "demo", "groups": ["ADD", "SUB"], "demo_fail": True})
            while time.monotonic() < manager.deadline:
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
