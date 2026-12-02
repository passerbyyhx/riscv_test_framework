"""Owned dependency cleanup must never expand to adopted SDKs."""
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from web_console.dependencies import DependencyManager


class DependencyOwnershipTests(unittest.TestCase):
    def test_clear_preview_exposes_only_the_actual_authorized_environment_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'project'
            root.mkdir()
            manager = DependencyManager(root, Path(temporary) / 'state')
            for profile, relative in (('core', '.venv'), ('native', '.toolchains/esp')):
                with self.subTest(profile=profile), patch('toolchains.manager.doctor', return_value={'status': 'READY', 'clear_target': '/stale/path'}), patch.object(manager, '_owned', return_value=True), patch.object(manager, '_runtime_uses', return_value=False), patch.object(manager, '_external_native', return_value=False):
                    result = manager.check(profile)
                    self.assertTrue(result['can_clear'])
                    self.assertEqual(result['clear_target'], str(manager.project_dir / relative))
            for owned, in_use in ((False, False), (True, True)):
                with patch('toolchains.manager.doctor', return_value={'status': 'READY', 'clear_target': '/stale/path'}), patch.object(manager, '_owned', return_value=owned), patch.object(manager, '_runtime_uses', return_value=in_use):
                    result = manager.check('core')
                    self.assertFalse(result['can_clear'])
                    self.assertIsNone(result.get('clear_target'))

    def test_new_exclusive_install_can_be_cleared_but_other_paths_survive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "project"
            root.mkdir()
            manager = DependencyManager(root, Path(temporary) / "state")
            def install(*args, **kwargs):
                (root / ".venv").mkdir()
                (root / ".venv" / "owned.txt").write_text("managed")
                return {"status": "READY"}
            outside = Path(temporary) / "external-sdk"
            outside.mkdir()
            with patch("toolchains.manager.setup", side_effect=install), patch.object(manager, "_ensure_uv"):
                manager.install("core")
            self.assertTrue(manager._owned("core"))
            result = manager.clear("core")
            self.assertEqual(result["status"], "COMPLETED")
            self.assertFalse((root / ".venv").exists())
            self.assertTrue(outside.exists())

    def test_clear_does_not_adopt_existing_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "project"
            environment = root / ".venv"
            environment.mkdir(parents=True)
            marker = environment / "user-file.txt"
            marker.write_text("preserve")
            manager = DependencyManager(root, Path(temporary) / "state")
            result = manager.clear("core")
            self.assertTrue(marker.exists())
            self.assertEqual(result["removed"], [])

    def test_external_sdk_install_is_blocked_before_modification(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = DependencyManager(Path(temporary) / "project", Path(temporary) / "state")
            with patch.dict("os.environ", {"IDF_PATH": "/external/sdk"}), patch("toolchains.manager.setup") as setup:
                result = manager.install("native")
            self.assertEqual(result["status"], "BLOCKED")
            setup.assert_not_called()

    def test_invalid_profile_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = DependencyManager(Path(temporary) / "project", Path(temporary) / "state")
            with self.assertRaises(ValueError):
                manager.clear("../../external")

    def test_internal_sdk_with_external_python_is_read_only(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {}, clear=True):
            root = Path(temporary) / "project"
            managed = root / ".toolchains"
            managed.mkdir(parents=True)
            (managed / "native-paths.json").write_text(json.dumps({
                "idf_path": str(managed / "esp/sdk"),
                "idf_tools_path": str(managed / "esp"),
                "idf_python": str(Path(temporary) / "external/python.exe")}))
            manager = DependencyManager(root, Path(temporary) / "state")
            with patch("toolchains.manager.setup") as setup, patch.object(manager, "_ensure_uv") as bootstrap:
                result = manager.install("native")
            self.assertEqual(result["status"], "BLOCKED")
            setup.assert_not_called()
            bootstrap.assert_not_called()

    def test_unowned_native_install_preserves_directory_and_never_bootstraps(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {}, clear=True):
            root = Path(temporary) / "project"
            sdk = root / ".toolchains/esp"
            sdk.mkdir(parents=True)
            (sdk / "keep.txt").write_text("user environment")
            manager = DependencyManager(root, Path(temporary) / "state")
            with patch("toolchains.manager.setup") as setup, patch.object(manager, "_ensure_uv") as bootstrap:
                result = manager.install("native")
            self.assertEqual(result["status"], "BLOCKED")
            setup.assert_not_called()
            bootstrap.assert_not_called()
            self.assertEqual((sdk / "keep.txt").read_text(), "user environment")
            self.assertEqual(manager.clear("native")["removed"], [])


if __name__ == "__main__":
    unittest.main()
