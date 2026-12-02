"""Default console mode leaves database configuration dormant and preserves data."""
from contextlib import ExitStack
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from web_console.app import create_app


class DatabaseFeatureTests(unittest.TestCase):
    def test_default_lifespan_does_not_construct_database_manager_or_change_saved_settings(self):
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            root = Path(temporary)
            settings_file = root / 'connections' / 'connections.json'
            settings_file.parent.mkdir()
            preserved = b'{"schema_version":1,"connections":[{"id":"saved","name":"Preserved"}]}\n'
            settings_file.write_bytes(preserved)
            checked_jobs = threading.Event()
            jobs = Mock()
            jobs.list_jobs.side_effect = lambda: (checked_jobs.set() or [])
            stack.enter_context(patch('web_console.jobs.JobManager', return_value=jobs))
            database = stack.enter_context(patch('web_console.history.DatabaseManager', side_effect=AssertionError('database must remain dormant')))
            app = create_app(state_dir=root)
            with TestClient(app, base_url='http://127.0.0.1') as client:
                self.assertTrue(checked_jobs.wait(2), 'the background reconciliation loop actually ran')
                database.assert_not_called()
                self.assertEqual(client.get('/api/session').json().get('features'), {'database': False, 'all_dependencies': True})
                self.assertEqual(client.get('/api/health').json().get('features'), {'database': False, 'all_dependencies': True})
                self.assertEqual(settings_file.read_bytes(), preserved)

    def test_default_local_reports_and_exports_work_without_database_service(self):
        with tempfile.TemporaryDirectory() as temporary, patch('web_console.history.DatabaseManager') as database:
            app = create_app(state_dir=Path(temporary))
            report = {'run_id': 'local-evidence', 'status': 'PASS', 'cases': []}
            app.state.service('history').save(report)
            with TestClient(app, base_url='http://127.0.0.1') as client:
                self.assertEqual(client.get('/api/reports').json()['reports'][0]['run_id'], 'local-evidence')
                self.assertEqual(client.get('/api/report', params={'report_id': 'local-evidence'}).json(), report)
                for format in ('csv', 'html'):
                    response = client.get('/api/report/export', params={'report_id': 'local-evidence', 'format': format})
                    self.assertEqual(response.status_code, 200)
                    self.assertGreater(len(response.content), 20)
                database.assert_not_called()

    def test_explicit_enabled_feature_retains_background_sync_with_a_fake_database(self):
        with tempfile.TemporaryDirectory() as temporary:
            synced = threading.Event()
            database = Mock()
            database.status.return_value = {'active_id': 'saved'}
            database.sync.side_effect = lambda: synced.set()
            with patch('web_console.history.DatabaseManager', return_value=database):
                app = create_app(state_dir=Path(temporary), enable_database=True)
                with TestClient(app, base_url='http://127.0.0.1') as client:
                    self.assertTrue(synced.wait(2))
                    self.assertEqual(client.get('/api/session').json()['features'], {'database': True, 'all_dependencies': True})

    def test_hidden_database_navigation_and_refresh_behavior(self):
        node = shutil.which('node') or 'C:/Program Files/nodejs/node.exe'
        if not Path(node).is_file():
            self.skipTest('Node is required for the offline feature regression')
        result = subprocess.run([node, str(Path(__file__).with_name('console_database_feature.cjs'))],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('regressions passed', result.stdout)
