"""Mock Windows launches without running dependency checks, SDKs or hardware."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from common import subprocesses as background_subprocesses
from execution import process as execution_process
from toolchains import manager
from web_console.assets import AssetStore
from web_console.job_worker import _asset_process
from web_console.jobs import JobManager


PROJECT = Path(__file__).resolve().parents[1]


class LaunchObserved(Exception):
    """Stop at Popen: tests never execute the captured command."""


class BackgroundCreationPolicyTests(unittest.TestCase):
    def test_non_windows_never_receives_windows_creation_flags(self):
        with patch.object(background_subprocesses, 'os', SimpleNamespace(name='posix')):
            for group in (False, True):
                for detached in (False, True):
                    self.assertEqual(background_subprocesses.background_creation_flags(
                        new_process_group=group, detached=detached), 0)

    def test_windows_preserves_group_and_chooses_compatible_no_console_modes(self):
        with patch.object(background_subprocesses, 'os', SimpleNamespace(name='nt')), \
             patch.object(subprocess, 'CREATE_NO_WINDOW', 0x08000000, create=True), \
             patch.object(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0x00000200, create=True), \
             patch.object(subprocess, 'DETACHED_PROCESS', 0x00000008, create=True):
            flags = background_subprocesses.background_creation_flags
            self.assertEqual(flags(), subprocess.CREATE_NO_WINDOW)
            self.assertEqual(flags(new_process_group=True),
                             subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
            self.assertEqual(flags(new_process_group=True, detached=True),
                             subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)


@unittest.skipUnless(os.name == 'nt', 'Windows process-creation contract')
class WindowsBackgroundTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def assert_hidden(self, options, *, group=False):
        flags = options.get('creationflags', 0)
        self.assertTrue(flags & subprocess.CREATE_NO_WINDOW,
                        'a console command launched by a detached worker must not create its own window')
        self.assertFalse(flags & subprocess.DETACHED_PROCESS,
                         'CREATE_NO_WINDOW is ignored when combined with DETACHED_PROCESS')
        if group:
            self.assertTrue(flags & subprocess.CREATE_NEW_PROCESS_GROUP,
                            'hiding a window must preserve owned process groups')

    def test_configured_venv_runtime_handoff_never_mutates_arguments_or_environment(self):
        requested = self.root / 'environment/Scripts/python.exe'
        requested.parent.mkdir(parents=True)
        requested.touch()
        runtime = self.root / 'selected-runtime/python.exe'
        runtime.parent.mkdir()
        runtime.touch()
        config = requested.parent.parent / 'pyvenv.cfg'
        config.write_text(f'home = {runtime.parent}\n', encoding='utf-8')
        argv, environment = [str(requested), '-c', 'inert fixture'], {'FIXTURE': 'preserved'}
        original = list(argv)
        options = background_subprocesses.background_python_options(argv, env=environment)
        self.assertEqual(options['executable'], str(runtime))
        self.assertEqual(options['env']['__PYVENV_LAUNCHER__'], str(requested))
        self.assertEqual(options['env']['FIXTURE'], 'preserved')
        self.assertEqual(environment, {'FIXTURE': 'preserved'})
        self.assertEqual(argv, original)
        self.assertIsNot(options['env'], environment)
        for content in ('home = relative-runtime\n', 'home = C:/absent-runtime-fixture\n',
                        f'home = {runtime.parent}\nhome = {runtime.parent}\n'):
            config.write_text(content, encoding='utf-8')
            self.assertEqual(background_subprocesses.background_python_options(argv, env=environment),
                             {'env': environment}, 'unverified configuration never selects a different Python')
        config.unlink()
        self.assertEqual(background_subprocesses.background_python_options(argv, env=environment), {'env': environment})
        for command in (['python', '-c', 'fixture'], ['cmake', '--version'], [str(runtime), '-V']):
            self.assertEqual(background_subprocesses.background_python_options(command, env=environment), {'env': environment})

    def test_real_web_and_core_interpreters_retain_exact_recorded_venv_identity(self):
        for folder, package in (('.web-venv', 'fastapi'), ('.venv', 'serial')):
            with self.subTest(environment=folder):
                requested = PROJECT / folder / 'Scripts/python.exe'
                config = requested.parent.parent / 'pyvenv.cfg'
                if not requested.is_file() or not config.is_file():
                    continue
                home = next(line.partition('=')[2].strip() for line in config.read_text().splitlines()
                            if line.partition('=')[0].strip() == 'home')
                code = ("import ctypes,importlib.util,json,sys; "
                        "ctypes.windll.kernel32.GetConsoleWindow.restype=ctypes.c_void_p; "
                        "print(json.dumps({'console':ctypes.windll.kernel32.GetConsoleWindow() or 0,"
                        "'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,"
                        f"'package':importlib.util.find_spec({package!r}).origin}}))")
                result = manager.probe([str(requested), '-c', code])
                self.assertTrue(result['ok'], result['stderr'])
                observed = json.loads(result['stdout'])
                self.assertEqual(observed['console'], 0)
                self.assertEqual(Path(observed['executable']), requested)
                self.assertEqual(Path(observed['prefix']), requested.parent.parent)
                self.assertEqual(Path(observed['base_prefix']), Path(home))
                self.assertEqual(Path(observed['package']), requested.parent.parent / f'Lib/site-packages/{package}/__init__.py')

    def test_dependency_probe_hides_window_and_retains_separate_diagnostic_streams(self):
        command = [sys.executable, '-c', 'inert dependency-version fixture']
        completed = subprocess.CompletedProcess(command, 0, stdout='3.12.12\n', stderr='diagnostic detail\n')
        with patch.object(manager.subprocess, 'run', return_value=completed) as run, \
             patch.object(manager, 'record_subprocess') as record:
            result = manager.probe(command)
        self.assert_hidden(run.call_args.kwargs)
        self.assertEqual(run.call_args.kwargs['stdout'], subprocess.PIPE)
        self.assertEqual(run.call_args.kwargs['stderr'], subprocess.PIPE)
        self.assertEqual(result['stdout'], completed.stdout)
        self.assertEqual(result['stderr'], completed.stderr)
        self.assertEqual(result['returncode'], 0)
        self.assertEqual(record.call_args.kwargs['stderr'], completed.stderr)

    def test_probe_timeout_keeps_hidden_flags_and_complete_failure_evidence(self):
        command = [sys.executable, '-c', 'inert timeout fixture']
        timeout = subprocess.TimeoutExpired(command, 2, output=b'partial output', stderr=b'partial error')
        with patch.object(manager.subprocess, 'run', side_effect=timeout) as run, \
             patch.object(manager, 'record_subprocess') as record:
            with self.assertRaises(subprocess.TimeoutExpired) as raised:
                manager._run(command, timeout=2)
        self.assert_hidden(run.call_args.kwargs)
        self.assertEqual(raised.exception.stdout, 'partial output')
        self.assertEqual(raised.exception.stderr, 'partial error')
        self.assertTrue(record.call_args.kwargs['timeout'])

    def test_streamed_execution_hides_window_without_losing_output_or_process_group(self):
        output = tempfile.TemporaryFile()
        output.write(b'captured worker output\n')
        output.seek(0)
        child = SimpleNamespace(pid=654321, stdout=output, poll=lambda: 0, wait=lambda **_: 0)
        log = self.root / 'streamed.log'
        events = []
        with patch.object(execution_process.subprocess, 'Popen', return_value=child) as spawn:
            result = execution_process.run_command(['inert-worker'], log_path=log,
                                                   emit=lambda kind, **fields: events.append((kind, fields)))
        self.assert_hidden(spawn.call_args.kwargs, group=True)
        self.assertEqual(spawn.call_args.kwargs['stdin'], subprocess.DEVNULL)
        self.assertIn('captured worker output', result.output)
        self.assertEqual(log.read_bytes(), b'captured worker output\n')
        self.assertEqual(events[-1][0], 'process_finished')
        self.assertTrue(output.closed)

    def test_process_tree_cleanup_hides_taskkill_and_keeps_tree_termination(self):
        child = Mock(pid=654321)
        with patch.object(execution_process.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run:
            execution_process._terminate(child)
        self.assert_hidden(run.call_args.kwargs)
        self.assertEqual(run.call_args.args[0], ['taskkill', '/PID', '654321', '/T', '/F'])
        child.wait.assert_called_once_with(timeout=10)

    def test_uploaded_asset_worker_keeps_utf8_pipes_and_group_when_hidden(self):
        journal = SimpleNamespace(directory=self.root, stage=Mock(), emit=Mock())
        spec = {'argv': ['inert-asset-worker'], 'env': {'FIXTURE': 'preserved'},
                'report_path': str(self.root / 'report.json'), 'timeout_s': 2}
        with patch.object(AssetStore, 'execution_spec', return_value=spec), \
             patch('web_console.job_worker.subprocess.Popen', side_effect=LaunchObserved) as spawn:
            with self.assertRaises(LaunchObserved):
                _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, self.root)
        self.assert_hidden(spawn.call_args.kwargs, group=True)
        self.assertEqual(spawn.call_args.kwargs['stdout'], subprocess.PIPE)
        self.assertEqual(spawn.call_args.kwargs['stderr'], subprocess.STDOUT)
        self.assertEqual(spawn.call_args.kwargs['encoding'], 'utf-8')
        self.assertEqual(spawn.call_args.kwargs['env'], spec['env'])

    def asset_fixture(self):
        store = AssetStore(self.root / 'assets-state', PROJECT)
        asset = store.upload('fixture.py', b'def run_tests(data, context):\n    return []\n')
        spec = {'argv': ['inert-validation-worker'], 'cwd': str(self.root), 'env': {},
                'report_path': str(self.root / 'validation-report.json'), 'timeout_s': 2}
        return store, asset, spec

    def test_explicit_host_validation_worker_is_hidden_and_retains_its_log(self):
        store, asset, spec = self.asset_fixture()
        with patch.object(store, 'execution_spec', return_value=spec), \
             patch('web_console.assets.subprocess.Popen', side_effect=LaunchObserved) as spawn:
            with self.assertRaises(LaunchObserved):
                store.validate(asset['id'], execute=True)
        self.assert_hidden(spawn.call_args.kwargs, group=True)
        self.assertTrue(str(spawn.call_args.kwargs['stdout'].name).endswith('validation-worker.log'))
        self.assertEqual(spawn.call_args.kwargs['stderr'], subprocess.STDOUT)

    def test_host_validation_timeout_uses_hidden_taskkill(self):
        store, asset, spec = self.asset_fixture()
        child = Mock(pid=654321)
        child.wait.side_effect = [subprocess.TimeoutExpired(spec['argv'], 7), 0]
        with patch.object(store, 'execution_spec', return_value=spec), \
             patch('web_console.assets.subprocess.Popen', return_value=child), \
             patch('web_console.assets.subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
            result = store.validate(asset['id'], execute=True)
        self.assert_hidden(run.call_args.kwargs)
        self.assertEqual(run.call_args.args[0], ['taskkill', '/PID', '654321', '/T', '/F'])
        self.assertEqual(result['layers']['offline']['status'], 'TIMEOUT')

    def test_durable_job_worker_remains_detached_with_its_original_log_and_group(self):
        jobs = JobManager(PROJECT, self.root / 'jobs-state')
        with patch('web_console.jobs.subprocess.Popen', return_value=SimpleNamespace(pid=654321)) as spawn, \
             patch('web_console.jobs.threading.Thread.start'):
            job = jobs.submit_maintenance('check', 'core')
        options = spawn.call_args.kwargs
        self.assertTrue(options['creationflags'] & subprocess.DETACHED_PROCESS)
        self.assertTrue(options['creationflags'] & subprocess.CREATE_NEW_PROCESS_GROUP)
        self.assertFalse(options['creationflags'] & subprocess.CREATE_NO_WINDOW,
                         'the already-detached supervisor does not use an ignored flag combination')
        self.assertEqual(options['stdin'], subprocess.DEVNULL)
        self.assertEqual(options['stderr'], subprocess.STDOUT)
        self.assertTrue(str(options['stdout'].name).endswith('worker.log'))
        self.assertEqual(options['env']['PYTHONUNBUFFERED'], '1')
        self.assertEqual(json.loads((jobs._directory(job['id']) / 'worker.json').read_text())['pid'], 654321)
        self.assertEqual(job['worker_pid'], None, 'the supervisor never overwrites state owned by the worker')

    def test_real_venv_worker_has_no_second_console_and_keeps_venv_identity(self):
        executable = PROJECT / '.web-venv/Scripts/python.exe'
        if not executable.is_file():
            self.skipTest('the local managed web virtual environment is not available')
        code = ("import ctypes,importlib.util,json,os,sys; "
                "ctypes.windll.kernel32.GetConsoleWindow.restype=ctypes.c_void_p; "
                "print(json.dumps({'pid':os.getpid(),'console':ctypes.windll.kernel32.GetConsoleWindow() or 0,"
                "'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,"
                "'package':importlib.util.find_spec('fastapi').origin}),flush=True)")
        actual_spawn, children = subprocess.Popen, []
        def probe_only(argv, **options):
            # Exercise the real managed launch options, replacing only the worker
            # program with an inert identity print. No dependency check runs.
            child = actual_spawn([argv[0], '-c', code], **options)
            children.append(child)
            return child
        jobs = JobManager(PROJECT, self.root / 'redirector-state')
        with patch('web_console.jobs.sys.executable', str(executable)), \
             patch('web_console.jobs.subprocess.Popen', side_effect=probe_only), \
             patch('web_console.jobs.threading.Thread.start'):
            job = jobs.submit_maintenance('check', 'core')
        children[0].wait(timeout=10)
        observed = json.loads((jobs._directory(job['id']) / 'worker.log').read_text(encoding='utf-8'))
        self.assertEqual(observed['console'], 0, 'venv redirectors must not reopen a console in the real Python child')
        self.assertEqual(observed['pid'], children[0].pid, 'the owned handle must address the interpreter, not an extra redirector')
        self.assertEqual(Path(observed['executable']), executable)
        self.assertEqual(Path(observed['prefix']), executable.parent.parent)
        self.assertTrue(Path(observed['package']).is_relative_to(executable.parent.parent / 'Lib/site-packages'))


if __name__ == '__main__':
    unittest.main()
