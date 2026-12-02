"""Source identity and startup feedback without starting a service."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import launch_ui
from web_console.app import create_app
from web_console.revision import source_revision
from asgi_helpers import request


class SourceRevisionTests(unittest.TestCase):
    def test_an_unrelated_service_health_body_is_not_our_console(self):
        for health in ([], ["ready"], "ready", None):
            self.assertFalse(launch_ui.is_same_project(health, "same", "current"))

    def test_revision_changes_for_static_source_but_ignores_private_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            static = root / "web_console" / "static"
            static.mkdir(parents=True)
            style = static / "app.css"
            style.write_text("title {color: blue}")
            initial = source_revision(root)
            private = root / "web_console" / "private"
            private.mkdir()
            (private / "connections.json").write_text('{"password":"private"}')
            (root / "RELEASE_MANIFEST.json").write_text('{"unrelated":"metadata"}')
            self.assertEqual(source_revision(root), initial)
            style.write_text("title {color: red}")
            self.assertNotEqual(source_revision(root), initial)

    def test_health_freezes_source_identity_at_app_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "launch_ui.py").write_text("original\n")
            app = create_app(project_dir=root, state_dir=root / "private")
            status, initial = request(app, "/api/health")
            self.assertEqual(status, 200)
            self.assertIn("source_revision", initial)
            self.assertRegex(initial["source_revision"], r"^[a-f0-9]{64}$")
            (root / "launch_ui.py").write_text("changed\n")
            self.assertEqual(request(app, "/api/health")[1]["source_revision"], initial["source_revision"])
            fresh = create_app(project_dir=root, state_dir=root / "private")
            self.assertNotEqual(request(fresh, "/api/health")[1]["source_revision"], initial["source_revision"])

    def test_existing_same_path_stale_or_legacy_service_blocks_duplicate_start(self):
        for extra in ({}, {"source_revision": "old"}):
            health = {"status": "ready", "access_scope": "local", "project_fingerprint": "same", **extra}
            with self.subTest(health=health), \
                 patch.object(launch_ui, "project_fingerprint", return_value="same"), \
                 patch.object(launch_ui, "source_revision", return_value="current", create=True), \
                 patch.object(launch_ui, "read_health", return_value=health):
                with self.assertRaisesRegex(RuntimeError, "revision|restart|Stop"):
                    launch_ui.select_port(8765)

    def test_startup_feedback_is_visible_before_port_discovery(self):
        captured = io.StringIO()
        def stop(_port):
            self.assertIn("Python", captured.getvalue())
            self.assertIn("port", captured.getvalue().lower())
            raise RuntimeError("offline stop")
        with contextlib.redirect_stdout(captured), patch.object(launch_ui, "select_port", side_effect=stop):
            with self.assertRaisesRegex(RuntimeError, "offline stop"):
                launch_ui.main(["--no-browser"])


if __name__ == "__main__":
    unittest.main()
