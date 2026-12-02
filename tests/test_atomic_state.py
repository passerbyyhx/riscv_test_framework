"""Atomic state replacement tolerates brief Windows reader sharing conflicts."""
import errno
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from common.services.runs import write_json


class AtomicStateTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.path = self.directory / "state.json"
        self.original = '{"status": "RUNNING"}\n'
        self.path.write_text(self.original, encoding="utf-8")

    def windows_error(self, code):
        error = PermissionError(errno.EACCES, "state file is briefly open")
        error.winerror = code
        return error

    def pending_files(self):
        return list(self.directory.glob("state.json.pending-*"))

    def test_transient_windows_replace_errors_retry_then_publish_complete_state(self):
        real_replace = os.replace
        for code in (5, 32, 33):
            with self.subTest(winerror=code):
                self.path.write_text(self.original, encoding="utf-8")
                attempts = []

                def replace(source, target):
                    attempts.append(Path(source))
                    self.assertEqual(self.path.read_text(encoding="utf-8"), self.original)
                    self.assertEqual(Path(target), self.path)
                    self.assertEqual(json.loads(Path(source).read_text(encoding="utf-8")),
                                     {"status": "PASS", "counts": {"passed": 2}})
                    if len(attempts) <= 2:
                        raise self.windows_error(code)
                    return real_replace(source, target)

                with patch("common.services.runs.os.replace", side_effect=replace), \
                        patch("common.services.runs.time.sleep"):
                    write_json(self.path, {"status": "PASS", "counts": {"passed": 2}})

                self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")),
                                 {"status": "PASS", "counts": {"passed": 2}})
                self.assertEqual(len(attempts), 3)
                self.assertEqual(len(set(attempts)), 1)
                self.assertEqual(self.pending_files(), [])

    def test_persistent_windows_conflict_is_bounded_and_cleans_only_own_pending_file(self):
        unrelated = self.directory / "state.json.pending-other-writer"
        unrelated.write_text("other writer", encoding="utf-8")
        error = self.windows_error(32)
        with patch("common.services.runs.os.replace", side_effect=error) as replace, \
                patch("common.services.runs.time.sleep"):
            with self.assertRaises(PermissionError) as raised:
                write_json(self.path, {"status": "PASS"})

        self.assertIs(raised.exception, error)
        self.assertGreater(replace.call_count, 1)
        self.assertLessEqual(replace.call_count, 10)
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.original)
        self.assertEqual(self.pending_files(), [unrelated])
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "other writer")

    def test_unrelated_replace_errors_propagate_without_retry(self):
        errors = [OSError(errno.ENOSPC, "disk full"),
                  PermissionError(errno.EACCES, "non-Windows permission failure"),
                  self.windows_error(87)]
        for error in errors:
            with self.subTest(error=error, winerror=getattr(error, "winerror", None)):
                with patch("common.services.runs.os.replace", side_effect=error) as replace, \
                        patch("common.services.runs.time.sleep") as sleep:
                    with self.assertRaises(OSError) as raised:
                        write_json(self.path, {"status": "PASS"})

                self.assertIs(raised.exception, error)
                self.assertEqual(replace.call_count, 1)
                sleep.assert_not_called()
                self.assertEqual(self.path.read_text(encoding="utf-8"), self.original)
                self.assertEqual(self.pending_files(), [])

    def test_invalid_json_preserves_original_and_cleans_partial_pending_file(self):
        with self.assertRaises(ValueError):
            write_json(self.path, {"status": "PASS", "invalid": float("nan")})

        self.assertEqual(self.path.read_text(encoding="utf-8"), self.original)
        self.assertEqual(self.pending_files(), [])

    def test_temp_creation_collision_does_not_remove_another_writers_file(self):
        class FixedUUID:
            hex = "existing"

        unrelated = self.directory / "state.json.pending-existing"
        unrelated.write_text("other writer", encoding="utf-8")
        with patch("common.services.runs.uuid.uuid4", return_value=FixedUUID()):
            with self.assertRaises(FileExistsError):
                write_json(self.path, {"status": "PASS"})

        self.assertEqual(unrelated.read_text(encoding="utf-8"), "other writer")
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.original)


if __name__ == "__main__":
    unittest.main()
