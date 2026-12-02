"""Offline launcher lifecycle checks: no real service, sockets or installation."""
import contextlib
import io
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

import launch_ui


SOURCE_ROOT = Path(__file__).resolve().parents[1]


class BackgroundLauncherTests(unittest.TestCase):
    @contextlib.contextmanager
    def background_fixture(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.ExitStack() as stack:
            project = Path(temporary) / 'project'
            project.mkdir()
            state = Path(temporary) / 'private-state'
            output = io.StringIO()
            stack.enter_context(contextlib.redirect_stdout(output))
            stack.enter_context(contextlib.redirect_stderr(output))
            stack.enter_context(patch.object(launch_ui, 'PROJECT', project))
            stack.enter_context(patch.object(launch_ui, 'select_port', return_value=(9021, False)))
            stack.enter_context(patch.object(launch_ui, 'source_revision', return_value='current-source'))
            stack.enter_context(patch.object(launch_ui.importlib.util, 'find_spec', return_value=object()))
            child = Mock()
            child.poll.return_value = None
            child.wait.return_value = 0
            spawn = stack.enter_context(patch.object(launch_ui.subprocess, 'Popen', return_value=child))
            ready = {'status': 'ready', 'access_scope': 'local', 'project_fingerprint': launch_ui.project_fingerprint(project), 'source_revision': 'current-source'}
            health = stack.enter_context(patch.object(launch_ui, 'read_health', return_value=ready))
            sleep = stack.enter_context(patch.object(launch_ui.time, 'sleep'))
            browser = stack.enter_context(patch.object(launch_ui.webbrowser, 'open'))
            yield types.SimpleNamespace(project=project, state=state, output=output, child=child, spawn=spawn, ready=ready, health=health, sleep=sleep, browser=browser, stack=stack)

    def invoke_background(self, fixture, *extra):
        try:
            return launch_ui.main(['--background', '--no-bootstrap', '--state-dir', str(fixture.state), *extra])
        except SystemExit as error:
            return error.code

    def test_background_returns_only_after_full_identity_is_ready(self):
        with self.background_fixture() as f:
            events = []
            observations = iter([None, {**f.ready, 'project_fingerprint': 'another-project', 'token': 'do-not-print'}, {**f.ready, 'source_revision': 'old'}, f.ready])
            def read(_port):
                value = next(observations)
                events.append('ready' if value is f.ready else 'not-ready')
                return value
            f.health.side_effect = read
            f.browser.side_effect = lambda _url: events.append('browser')
            self.assertEqual(self.invoke_background(f), 0, 'the background launcher must accept its flag and return after validated readiness')
            self.assertEqual(events, ['not-ready', 'not-ready', 'not-ready', 'ready', 'browser'])
            command, options = f.spawn.call_args.args[0], f.spawn.call_args.kwargs
            self.assertIn('--no-bootstrap', command)
            self.assertIn('--no-browser', command)
            self.assertIn('--_serve', command)
            self.assertNotIn('--background', command, 'the server child cannot recursively detach another launcher')
            self.assertEqual(command[0], sys.executable)
            self.assertEqual(Path(options['cwd']), f.project)
            self.assertEqual(options['stdin'], subprocess.DEVNULL)
            self.assertEqual(options['stderr'], subprocess.STDOUT)
            self.assertEqual(options['env']['PYTHONIOENCODING'], 'utf-8:backslashreplace')
            self.assertEqual(options['env']['PYTHONUTF8'], '1')
            if launch_ui.os.name == 'nt':
                self.assertTrue(options['creationflags'] & subprocess.DETACHED_PROCESS)
                self.assertTrue(options['creationflags'] & subprocess.CREATE_NEW_PROCESS_GROUP)
                self.assertFalse(options['creationflags'] & subprocess.CREATE_NO_WINDOW)
            else:
                self.assertTrue(options['start_new_session'])
            logs = list(f.state.rglob('*.log'))
            self.assertEqual(len(logs), 1)
            self.assertIn(str(logs[0].resolve()).casefold(), f.output.getvalue().casefold())
            self.assertNotIn('do-not-print', f.output.getvalue())
            self.assertNotIn('Keep this terminal open', f.output.getvalue())
            f.child.terminate.assert_not_called()

    def test_background_no_browser_and_early_exit_keep_private_logs(self):
        with self.background_fixture() as f:
            self.assertEqual(self.invoke_background(f, '--no-browser'), 0)
            f.browser.assert_not_called()
        with self.background_fixture() as f:
            f.child.poll.return_value = 7
            with self.assertRaisesRegex(RuntimeError, '7.*log|log.*7'):
                self.invoke_background(f)
            f.health.assert_not_called()
            f.browser.assert_not_called()
            self.assertEqual(len(list(f.state.rglob('*.log'))), 1)
            f.child.terminate.assert_not_called()

    def test_readiness_timeout_cleans_only_its_own_child_with_bounded_waits(self):
        with self.background_fixture() as f:
            f.health.return_value = {**f.ready, 'source_revision': 'stale'}
            f.stack.enter_context(patch.object(launch_ui.time, 'monotonic', side_effect=itertools.count(0, 15).__next__))
            f.child.wait.side_effect = [subprocess.TimeoutExpired('owned-server', 3), 0]
            with self.assertRaisesRegex(RuntimeError, 'ready|identity|revision'):
                self.invoke_background(f)
            f.child.terminate.assert_called_once_with()
            f.child.kill.assert_called_once_with()
            self.assertEqual([call.kwargs['timeout'] for call in f.child.wait.call_args_list], [3, 3])
            f.browser.assert_not_called()
            self.assertEqual(len(list(f.state.rglob('*.log'))), 1)

    def test_background_spawn_failure_reports_the_preserved_log_location(self):
        with self.background_fixture() as f:
            f.spawn.side_effect = OSError('offline spawn failure')
            with self.assertRaisesRegex(RuntimeError, 'log'):
                self.invoke_background(f)
            f.browser.assert_not_called()
            self.assertEqual(len(list(f.state.rglob('*.log'))), 1)

    def test_bootstrap_reexec_preserves_background_and_all_original_options(self):
        output = io.StringIO()
        original = ['--background', '--no-browser', '--state-dir', 'a private runtime', '--port', '9020']
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output), \
             patch.object(launch_ui, 'select_port', return_value=(9021, False)), \
             patch.object(launch_ui, 'bootstrap', return_value=Path('prepared-env/python')), \
             patch.object(launch_ui.subprocess, 'call', return_value=17) as reexec:
            try:
                result = launch_ui.main(original)
            except SystemExit as error:
                result = error.code
            self.assertEqual(result, 17)
            command = reexec.call_args.args[0]
            start = command.index('--background')
            self.assertEqual(command[start:start + len(original)], original)
            self.assertEqual(command[-3:], ['--no-bootstrap', '--port', '9021'])

    def test_direct_cli_stays_foreground_and_internal_server_does_not_rescan(self):
        for arguments in (['--no-bootstrap', '--no-browser'], ['--no-bootstrap', '--no-browser', '--_serve', '--port', '9021']):
            with self.subTest(arguments=arguments), self.background_fixture() as f:
                server = Mock(should_exit=False)
                uvicorn = types.SimpleNamespace(Config=Mock(return_value=object()), Server=Mock(return_value=server))
                create_app = Mock(return_value=object())
                f.stack.enter_context(patch.dict(sys.modules, {'uvicorn': uvicorn, 'web_console.app': types.SimpleNamespace(create_app=create_app)}))
                f.stack.enter_context(patch.object(launch_ui.threading, 'Thread'))
                result = launch_ui.main(['--state-dir', str(f.state), *arguments])
                self.assertEqual(result, 0)
                server.run.assert_called_once_with()
                f.spawn.assert_not_called()
                if '--_serve' in arguments:
                    launch_ui.select_port.assert_not_called()

    def test_double_click_wrappers_request_background_and_exit_after_three_seconds(self):
        windows = (SOURCE_ROOT / 'Start_UI.cmd').read_text(encoding='utf-8')
        mac = (SOURCE_ROOT / 'Start_UI.command').read_text(encoding='utf-8')
        self.assertEqual(windows.count('launch_ui.py --background %*'), 2)
        self.assertIn('set "status=%errorlevel%"', windows)
        self.assertIn('timeout /t 3 /nobreak', windows.lower())
        self.assertIn('exit /b %status%', windows)
        self.assertNotRegex(windows.lower(), r'(?m)^\s*pause\s*$')
        self.assertIn('python3 -u launch_ui.py --background "$@"', mac)
        self.assertIn('status=$?', mac)
        self.assertIn('sleep 3', mac)
        self.assertIn('exit "$status"', mac)
        self.assertNotRegex(mac, r'(?m)^\s*read\b')
        self.assertNotIn('osascript', mac, 'the launcher never closes global Terminal windows')


if __name__ == '__main__':
    unittest.main()
