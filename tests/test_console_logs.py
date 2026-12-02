"""Bounded job log reads and the real ASGI route, without servers."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from web_console.app import create_app
from web_console.jobs import JobManager
from asgi_helpers import request


class JobLogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manager = JobManager(self.root, self.root / "private", launch_workers=False)
        self.job = self.manager.submit_maintenance("check", "native")
        self.directory = self.manager._directory(self.job["id"])

    def tearDown(self):
        self.temp.cleanup()

    def log(self, **kwargs):
        self.assertTrue(callable(getattr(self.manager, "get_log", None)), "Job log reader is missing")
        return self.manager.get_log(self.job["id"], **kwargs)

    def test_log_is_optional_and_scoped_to_an_existing_job(self):
        self.assertFalse(self.log()["available"])
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.manager.get_log("../outside")
        with self.assertRaises(ValueError):
            self.log(source="../../outside")

    def test_pages_complete_lines_and_redacts_credentials(self):
        secret_line = "https://user:secret-password@example.invalid/tool token=secret-token\n"
        (self.directory / "diagnostics.log").write_text("first\n" + secret_line + "last\n", encoding="utf-8")
        page = self.log(limit=256)
        self.assertTrue(page["available"])
        self.assertIn("first", page["text"])
        self.assertIn("last", page["text"])
        self.assertNotIn("secret-password", page["text"])
        self.assertNotIn("secret-token", page["text"])
        self.assertFalse(page["has_more"])
        remainder = self.log(after=8, limit=256)
        self.assertNotIn("secret-password", remainder["text"])
        self.assertNotIn("secret-token", remainder["text"])

    def test_long_line_is_explicitly_omitted_without_exposing_fragments(self):
        (self.directory / "diagnostics.log").write_text("password=" + "s" * 1000 + "\nlast\n")
        cursor = 0
        combined = ""
        for _ in range(10):
            page = self.log(after=cursor, limit=256)
            combined += page["text"]
            self.assertGreaterEqual(page["next_after"], cursor)
            cursor = page["next_after"]
            if not page["has_more"]:
                break
        self.assertIn("omitted", combined.lower())
        self.assertIn("last", combined)
        self.assertNotIn("s" * 20, combined)

    def test_real_log_api_enforces_bounds_and_returns_same_job(self):
        (self.directory / "worker.log").write_bytes(b"worker fixture\n")
        app = create_app(project_dir=self.root, state_dir=self.root / "private")
        endpoint = f"/api/jobs/{self.job['id']}/log"
        status, body = request(app, endpoint + "?source=worker&limit=256")
        self.assertEqual(status, 200)
        self.assertEqual(body["text"], "worker fixture\n")
        for query in ("source=unknown", "after=-1", "limit=1000000"):
            self.assertEqual(request(app, endpoint + "?" + query)[0], 422)
        self.assertEqual(request(app, endpoint, headers={"host": "evil.example"})[0], 400)

    def test_maintenance_failure_keeps_structured_environment_evidence(self):
        from toolchains.manager import NativeEnvironmentError
        from web_console.job_worker import execute_job
        failure = NativeEnvironmentError("MISSING_TOOLS", "SDK tools are missing",
                                         selection={"sdk": {"path": "fixture-sdk", "source": "config.idf_path"}})
        with patch("web_console.dependencies.DependencyManager.check", side_effect=failure):
            result = execute_job(self.root, self.root / "private", self.job["id"])
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["maintenance_result"]["code"], "MISSING_TOOLS")
        self.assertEqual(result["maintenance_result"]["selection"]["sdk"]["path"], "fixture-sdk")

    def test_credential_redaction_preserves_error_state_and_json_structure(self):
        from toolchains.manager import NativeEnvironmentError
        from web_console.job_worker import execute_job
        failure = NativeEnvironmentError("SDK_PROBE_FAILURE", 'A fixture token="quoted-secret" failed',
                                         selection={"sdk": {"path": "fixture-sdk", "source": "config"}},
                                         token="field-secret", nested={"password": "nested-secret"})
        with patch("web_console.dependencies.DependencyManager.check", side_effect=failure):
            result = execute_job(self.root, self.root / "private", self.job["id"])
        self.assertEqual(result["status"], "ERROR")
        serialized = json.dumps(result)
        for secret in ("quoted-secret", "field-secret", "nested-secret"):
            self.assertNotIn(secret, serialized)
        self.assertIsInstance(result["maintenance_result"]["nested"], dict)

    def test_replaced_log_resets_cursor_without_exposing_stale_data(self):
        path = self.directory / "worker.log"
        path.write_bytes(b"original output\n")
        cursor = self.log(source="worker")["next_after"]
        path.write_bytes(b"new\n")
        page = self.log(source="worker", after=cursor)
        self.assertTrue(page["reset"])
        self.assertEqual(page["next_after"], 0)
        self.assertEqual(page["text"], "")


if __name__ == "__main__":
    unittest.main()
