"""Aggregate dependency behavior with fake probes/installers only."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from web_console.app import create_app

from toolchains import manager as toolchains
from web_console.dependencies import DependencyManager
from web_console.job_worker import execute_job
from web_console.jobs import JobManager


ORDER = ['core', 'native', 'upstream', 'ui']


class AllDependenciesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        self.project.mkdir()
        self.manager = DependencyManager(self.project, self.root / 'state')
        self.states = {profile: 'READY' for profile in ORDER}
        self.calls = []
        self.engine_ready = True
        self.error_profile = None
        self.cancelled = False
        self.probe_hook = lambda profile: None
        self.setup_hook = lambda profile: None

    def doctor(self, profile, **_):
        self.calls.append(('check', profile))
        self.probe_hook(profile)
        if self.error_profile == profile:
            raise RuntimeError('probe failed api_key=private-fixture-value')
        checks = [{'ok': True, 'name': profile + ' fixture'}]
        if profile == 'upstream':
            checks = [{'argv': ['docker', 'info', '--format', '{{.OSType}}'], 'ok': self.engine_ready,
                       'output': 'linux' if self.engine_ready else 'engine unavailable'}]
        return {'profile': profile, 'status': self.states[profile], 'checks': checks}

    def setup(self, profile, **_):
        self.calls.append(('install', profile))
        self.setup_hook(profile)
        candidate = self.manager._candidate(profile)
        if candidate:
            candidate.mkdir(parents=True, exist_ok=True)
        self.states[profile] = 'READY'
        return {'profile': profile, 'status': 'READY', 'installed_fixture': True}

    def fake_environment(self):
        self.addCleanup(patch.stopall)
        patch('toolchains.manager.doctor', side_effect=self.doctor).start()
        setup = patch('toolchains.manager.setup', side_effect=self.setup).start()
        patch.object(self.manager, '_ensure_uv').start()
        patch.object(self.manager, '_external_native', return_value=False).start()
        patch('web_console.dependencies.importlib.util.find_spec', return_value=object()).start()
        return setup

    def test_check_all_keeps_four_real_results_and_has_no_clear_target(self):
        setup = self.fake_environment()
        result = self.manager.check('all')
        self.assertEqual([row['profile'] for row in result['results']], ORDER)
        self.assertEqual(result['status'], 'READY')
        self.assertEqual(result['operation_status'], 'COMPLETED')
        self.assertFalse(result['can_clear'])
        self.assertIsNone(result['clear_target'])
        self.assertFalse(result['can_install'])
        for row in result['results']:
            for field in ('checks', 'owned', 'can_install', 'can_clear', 'clear_target', 'operation'):
                self.assertIn(field, row)
            self.assertEqual(row['operation']['status'], 'COMPLETED')
        setup.assert_not_called()
        self.assertEqual(self.calls, [('check', name) for name in ORDER[:-1]])

    def test_check_failure_is_redacted_and_does_not_prevent_other_profiles(self):
        self.fake_environment()
        self.error_profile = 'core'
        result = self.manager.check('all')
        self.assertEqual(result['status'], 'ERROR')
        self.assertEqual(result['operation_status'], 'ERROR')
        self.assertEqual([row['status'] for row in result['results']], ['ERROR', 'READY', 'READY', 'READY'])
        self.assertNotIn('private-fixture-value', str(result))
        self.assertFalse(result['results'][0]['can_install'])

    def test_install_skips_ready_launcher_and_external_or_missing_engine(self):
        setup = self.fake_environment()
        self.states.update(native='NOT_READY', upstream='NOT_READY')
        self.engine_ready = False
        with patch.object(self.manager, '_external_native', return_value=True):
            result = self.manager.install('all')
        self.assertEqual(result['status'], 'NOT_READY')
        self.assertEqual(result['operation_status'], 'BLOCKED')
        self.assertEqual([row['operation']['status'] for row in result['results']], ['SKIPPED', 'BLOCKED', 'BLOCKED', 'SKIPPED'])
        self.assertIn('launcher', result['results'][3]['operation']['reason'].lower())
        self.assertRegex(result['results'][2]['operation']['reason'], r'Docker|container|WSL')
        setup.assert_not_called()

    def test_install_only_eligible_missing_profiles_and_rechecks_actual_owned_results(self):
        setup = self.fake_environment()
        self.states.update(core='NOT_READY', native='NOT_READY')
        progress = []
        result = self.manager.install('all', progress=lambda *args: progress.append(args))
        self.assertEqual([call.args[0] for call in setup.call_args_list], ['core', 'native'])
        self.assertEqual(result['status'], 'READY')
        self.assertEqual(result['operation_status'], 'COMPLETED')
        for row in result['results'][:2]:
            self.assertEqual(row['operation']['status'], 'COMPLETED')
            self.assertTrue(row['owned'])
            self.assertTrue(row['can_clear'])
            self.assertIsNotNone(row['clear_target'])
            self.assertTrue(row['operation']['result']['installed_fixture'])
        self.assertEqual(self.calls[:3], [('check', 'core'), ('install', 'core'), ('check', 'core')])
        self.assertTrue(progress)

    def test_install_error_retains_postcheck_and_does_not_hide_action_failure(self):
        self.fake_environment()
        self.states['core'] = 'NOT_READY'
        def late_failure(profile):
            if profile == 'core':
                self.states['core'] = 'READY'
                raise RuntimeError('late installer error')
        self.setup_hook = late_failure
        result = self.manager.install('all')
        self.assertEqual(result['status'], 'READY', 'readiness comes from the actual post-check')
        self.assertEqual(result['operation_status'], 'ERROR', 'a ready environment cannot erase an installer error')
        self.assertEqual(result['results'][0]['operation']['status'], 'ERROR')
        self.assertIn('late installer error', result['results'][0]['operation']['reason'])
        self.assertEqual([row['profile'] for row in result['results']], ORDER)

    def test_check_cancellation_keeps_completed_evidence_and_lists_not_run_profiles(self):
        self.fake_environment()
        self.probe_hook = lambda profile: setattr(self, 'cancelled', profile == 'core')
        result = self.manager.check('all', cancelled=lambda: self.cancelled)
        self.assertEqual(result['status'], 'CANCELLED')
        self.assertEqual([row['status'] for row in result['results']], ['READY', 'NOT_RUN', 'NOT_RUN', 'NOT_RUN'])
        self.assertEqual([row['operation']['status'] for row in result['results']], ['COMPLETED', 'NOT_RUN', 'NOT_RUN', 'NOT_RUN'])

    def test_cancellation_after_precheck_prevents_installation(self):
        setup = self.fake_environment()
        self.states['core'] = 'NOT_READY'
        self.probe_hook = lambda profile: setattr(self, 'cancelled', True)
        result = self.manager.install('all', cancelled=lambda: self.cancelled)
        setup.assert_not_called()
        self.assertEqual(result['status'], 'CANCELLED')
        self.assertEqual(result['results'][0]['status'], 'NOT_READY')
        self.assertEqual(result['results'][0]['operation']['status'], 'NOT_RUN')

    def test_cancellation_after_install_keeps_postcheck_and_skips_remaining_profiles(self):
        setup = self.fake_environment()
        self.states['core'] = 'NOT_READY'
        self.setup_hook = lambda profile: setattr(self, 'cancelled', True)
        result = self.manager.install('all', cancelled=lambda: self.cancelled)
        self.assertEqual(result['status'], 'CANCELLED')
        self.assertEqual([row['status'] for row in result['results']], ['READY', 'NOT_RUN', 'NOT_RUN', 'NOT_RUN'])
        self.assertTrue(result['results'][0]['owned'])
        self.assertEqual(result['results'][0]['operation']['status'], 'COMPLETED')
        self.assertEqual([call.args[0] for call in setup.call_args_list], ['core'])
        self.assertEqual(self.calls, [('check', 'core'), ('install', 'core'), ('check', 'core')])

    def test_install_rechecks_native_external_permission_after_precheck(self):
        setup = self.fake_environment()
        self.states['native'] = 'NOT_READY'
        with patch.object(self.manager, '_external_native', side_effect=[False, True, True]):
            result = self.manager.install('all')
        setup.assert_not_called()
        native = result['results'][1]
        self.assertEqual(native['operation']['status'], 'BLOCKED')
        self.assertEqual(native['operation']['result']['status'], 'BLOCKED')
        self.assertFalse(native['can_install'])

    def test_unverified_readiness_cannot_authorize_installation(self):
        setup = self.fake_environment()
        self.states['core'] = 'UNKNOWN'
        result = self.manager.install('all')
        setup.assert_not_called()
        self.assertEqual(result['results'][0]['status'], 'UNKNOWN')
        self.assertEqual(result['results'][0]['operation']['status'], 'BLOCKED')
        self.assertFalse(result['can_install'])

    def test_all_clear_is_rejected_before_job_creation_or_owner_inspection(self):
        jobs = JobManager(self.project, self.root / 'state', launch_workers=False)
        with self.assertRaises(ValueError):
            jobs.submit_maintenance('clear', 'all')
        self.assertEqual(jobs.list_jobs(), [])
        with patch.object(self.manager, '_owned') as owned:
            with self.assertRaises(ValueError):
                self.manager.clear('all')
            owned.assert_not_called()

    def test_worker_accepts_one_all_job_and_keeps_operation_failure_separate(self):
        jobs = JobManager(self.project, self.root / 'state', launch_workers=False)
        job = jobs.submit_maintenance('install', 'all')
        result = {'profile': 'all', 'action': 'install', 'status': 'READY', 'operation_status': 'ERROR',
                  'results': [], 'can_install': False, 'can_clear': False, 'clear_target': None}
        with patch.object(DependencyManager, 'install', return_value=deepcopy(result)) as install:
            finished = execute_job(self.project, self.root / 'state', job['id'])
        self.assertEqual(finished['status'], 'ERROR')
        self.assertEqual(finished['maintenance_result']['status'], 'READY')
        self.assertEqual(len(jobs.list_jobs()), 1, 'the batch does not submit nested maintenance jobs')
        self.assertEqual(install.call_args.args[0], 'all')
        self.assertIn('cancelled', install.call_args.kwargs)
        self.assertIn('progress', install.call_args.kwargs)

    def test_cancelled_before_worker_start_returns_all_unprocessed_rows(self):
        jobs = JobManager(self.project, self.root / 'state', launch_workers=False)
        job = jobs.submit_maintenance('check', 'all')
        jobs.cancel(job['id'])
        with patch('toolchains.manager.doctor') as doctor:
            finished = execute_job(self.project, self.root / 'state', job['id'])
        doctor.assert_not_called()
        self.assertEqual(finished['status'], 'CANCELLED')
        self.assertEqual([row['status'] for row in finished['maintenance_result']['results']], ['NOT_RUN'] * 4)

    def test_worker_does_not_mark_a_cancelled_before_install_stage_completed(self):
        setup = self.fake_environment()
        self.states['core'] = 'NOT_READY'
        jobs = JobManager(self.project, self.root / 'state', launch_workers=False)
        job = jobs.submit_maintenance('install', 'all')
        self.probe_hook = lambda _profile: (jobs._directory(job['id']) / 'cancel.request').touch()
        finished = execute_job(self.project, self.root / 'state', job['id'])
        setup.assert_not_called()
        stage = next(row for row in finished['stages'] if row['phase'] == 'dependency_install_core')
        self.assertEqual(stage['status'], 'NOT_RUN')
        self.assertEqual(finished['maintenance_result']['results'][0]['operation']['status'], 'NOT_RUN')

    def test_capabilities_advertise_all_and_api_rejects_all_clear_before_submission(self):
        app = create_app(project_dir=self.project, state_dir=self.root / 'api-state')
        endpoint = lambda path: next(route.endpoint for route in app.routes if getattr(route, 'path', None) == path)
        session = endpoint('/api/session')()
        self.assertTrue(session['features']['all_dependencies'])
        self.assertTrue(endpoint('/api/health')()['features']['all_dependencies'])
        with patch.object(JobManager, '_submit') as submit:
            with self.assertRaises(ValueError):
                endpoint('/api/dependencies/{action}')('clear', {'profile': 'all'})
        submit.assert_not_called()

    def test_upstream_doctor_never_implicitly_pulls_container_images(self):
        def probe(argv, *_args, **_kwargs):
            values = {'riscv64-unknown-elf-gcc': 'gcc 15.1.0', 'sail_riscv_sim': 'Sail 0.16',
                      'uv': 'uv 0.13.7', 'ruby': 'ruby 3.4.12', 'bundle': 'Bundler 4.0.23', 'mise': 'mise 2026.1'}
            output = 'linux' if argv[1] == 'info' else next(value for key, value in values.items() if key in argv)
            return {'ok': True, 'output': output, 'argv': argv}
        with patch('toolchains.manager.probe', side_effect=probe) as run, \
             patch('toolchains.manager.acquire') as acquire, patch('toolchains.manager._checked') as checked:
            toolchains.doctor('upstream', root=self.project,
                              config={'image': 'example/fixture@sha256:' + 'a' * 64})
        commands = [call.args[0] for call in run.call_args_list if 'run' in call.args[0]]
        self.assertTrue(commands)
        for command in commands:
            self.assertIn('--pull=never', command)
        acquire.assert_not_called()
        checked.assert_not_called()


if __name__ == '__main__':
    unittest.main()
