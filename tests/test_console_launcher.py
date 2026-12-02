import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import launch_ui
from web_console import settings

class LauncherTests(unittest.TestCase):
    def test_macos_default_does_not_force_an_incompatible_native_path(self):
        with patch.object(settings.sys, 'platform', 'darwin'), patch.dict(settings.os.environ, {}, clear=True), patch.object(settings.Path, 'home', return_value=Path('/Users/tester')):
            state = settings.user_state_dir()
            self.assertEqual(state, Path('/Users/tester/Library/riscv-test-framework'))
            self.assertFalse(any(c.isspace() for c in str(state / 'jobs' / 'attempt' / 'native-runs')))

    def test_fingerprint_is_stable_and_project_specific(self):
        a = launch_ui.project_fingerprint(Path("/tmp/a"))
        self.assertEqual(a, launch_ui.project_fingerprint(Path("/tmp/a")))
        self.assertNotEqual(a, launch_ui.project_fingerprint(Path("/tmp/b")))
    def test_port_range_is_bounded(self):
        self.assertEqual(list(launch_ui.candidate_ports(8765)), list(range(8765,8785)))
        with self.assertRaises(ValueError): list(launch_ui.candidate_ports(0))
    def test_health_identity_rejects_other_project(self):
        self.assertTrue(launch_ui.is_same_project({"status":"ready","access_scope":"local","project_fingerprint":"abc"},"abc"))
        self.assertFalse(launch_ui.is_same_project({"status":"ready","access_scope":"local","project_fingerprint":"other"},"abc"))
    def test_bootstrap_does_not_adopt_an_unowned_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            (project / 'requirements-web.txt').write_text('')
            executable = project / '.web-venv' / ('Scripts/python.exe' if launch_ui.os.name == 'nt' else 'bin/python')
            executable.parent.mkdir(parents=True)
            executable.touch()
            with patch.object(launch_ui, 'PROJECT', project), patch.object(launch_ui.subprocess, 'run') as install:
                with self.assertRaises(RuntimeError):
                    launch_ui.bootstrap()
                install.assert_not_called()

if __name__ == "__main__": unittest.main()
