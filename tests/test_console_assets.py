"""Upload boundary and executable-asset integration tests."""
import io
import json
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from web_console.assets import AssetStore
from web_console.asset_worker import _idf_project, _serial_collect, execute


def bundle(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return output.getvalue()


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = Path(__file__).resolve().parents[1]
        self.store = AssetStore(Path(self.temporary.name), self.project)

    def test_static_upload_never_imports_python(self):
        marker = Path(self.temporary.name) / 'executed'
        source = f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\ndef run_tests(data, context):\n    return []\n"
        asset = self.store.upload('test.py', source.encode())
        result = self.store.validate(asset['id'])
        self.assertEqual(result['layers']['syntax']['status'], 'PASS')
        self.assertFalse(marker.exists())
        self.assertFalse(result['hardware_tested'])

    def test_zip_traversal_and_duplicate_case_names_rejected(self):
        for files in ({'../outside.py': 'x'}, {'Test.py': 'x', 'test.py': 'x'}):
            with self.assertRaises(ValueError):
                self.store.upload('bad.zip', bundle(files))
        self.assertFalse((Path(self.temporary.name) / 'outside.py').exists())

    def test_symlink_rejected(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            info = zipfile.ZipInfo('link.py')
            info.create_system = 3
            info.external_attr = 0o120777 << 16
            archive.writestr(info, '/etc/passwd')
        with self.assertRaises(ValueError):
            self.store.upload('bad.zip', output.getvalue())

    def test_invalid_syntax_has_own_failed_layer(self):
        asset = self.store.upload('broken.py', b'def broken(:\n')
        result = self.store.validate(asset['id'])
        self.assertEqual(result['layers']['syntax']['status'], 'FAIL')
        self.assertNotEqual(result['status'], 'PASS')

    def _structured_bundle(self, source, kind='python', name='test.py', backend='host'):
        return bundle({'manifest.json': json.dumps({'schema_version': '1.0', 'kind': kind,
            'entry': name, 'data': 'data.json', 'target': {'backend': backend}}),
            name: source, 'data.json': json.dumps({'cases': [
                {'id': 'add', 'input': {'a': 2, 'b': 3}, 'expected': 5},
                {'id': 'negative-control', 'input': {'a': 1, 'b': 1}, 'expected': 99}]})})

    def test_python_execution_roundtrip_preserves_independent_expected(self):
        asset = self.store.upload('python.zip', self._structured_bundle(
            "def run_tests(data, context):\n    for row in data['cases']:\n        yield {'id': row['id'], 'actual': row['input']['a'] + row['input']['b']}\n"))
        spec = self.store.execution_spec(asset['id'])
        result = subprocess.run(spec['argv'], cwd=spec['cwd'], env=spec['env'],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(Path(spec['report_path']).read_text())
        self.assertEqual(report['counts']['passed'], 1)
        self.assertEqual(report['counts']['failed'], 1)
        self.assertEqual(report['cases'][1]['expected'], 99)
        self.assertFalse(report['hardware_tested'])

    @unittest.skipUnless(shutil.which('cc'), 'Host C compiler unavailable')
    def test_host_c_compile_and_run(self):
        source = '#include <stdio.h>\nint main(void) { puts("{\\"id\\":\\"add\\",\\"actual\\":5}"); puts("{\\"id\\":\\"negative-control\\",\\"actual\\":2}"); return 0; }\n'
        asset = self.store.upload('native.zip', self._structured_bundle(source, 'c', 'test.c'))
        spec = self.store.execution_spec(asset['id'])
        result = subprocess.run(spec['argv'], cwd=spec['cwd'], env=spec['env'],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(Path(spec['report_path']).read_text())
        self.assertEqual([case['status'] for case in report['cases']], ['PASS', 'FAIL'])
        self.assertEqual(report['verification_scope'], 'host-process')

    def test_duplicate_case_ids_fail_and_native_board_is_not_auto_supported(self):
        content = self._structured_bundle('def run_tests(data, context): return []', backend='esp32c6-native')
        asset = self.store.upload('board.zip', content)
        result = self.store.validate(asset['id'])
        self.assertEqual(result['layers']['target']['status'], 'UNSUPPORTED')
        with self.assertRaises(ValueError):
            self.store.execution_spec(asset['id'])

    def test_stored_file_tampering_is_not_silently_executed(self):
        asset = self.store.upload('python.zip', self._structured_bundle('def run_tests(data, context): return []'))
        entry = Path(self.temporary.name) / 'assets' / asset['id'] / 'files' / 'test.py'
        entry.write_text('def run_tests(data, context): return []\n# modified\n')
        result = self.store.validate(asset['id'])
        self.assertEqual(result['layers']['files']['status'], 'FAIL')
        with self.assertRaises(ValueError):
            self.store.execution_spec(asset['id'])

    def test_duplicate_data_ids_are_rejected(self):
        files = {'manifest.json': json.dumps({'schema_version': '1.0', 'kind': 'python',
            'entry': 'test.py', 'data': 'data.json'}), 'test.py': 'def run_tests(data, context): return []',
            'data.json': json.dumps({'cases': [{'id': 'same', 'expected': 1}, {'id': 'same', 'expected': 1}]})}
        asset = self.store.upload('duplicate.zip', bundle(files))
        self.assertEqual(self.store.validate(asset['id'])['layers']['data']['status'], 'FAIL')

    def test_validation_explicit_execution_records_host_only_result(self):
        asset = self.store.upload('python.zip', self._structured_bundle(
            "def run_tests(data, context):\n    return [{'id': row['id'], 'actual': row['input']['a']+row['input']['b']} for row in data['cases']]\n"))
        result = self.store.validate(asset['id'], execute=True)
        self.assertEqual(result['layers']['offline']['status'], 'FAIL')
        self.assertEqual(result['status'], 'EXECUTED')
        self.assertEqual(result['layers']['hardware']['status'], 'NOT_RUN')
        self.assertFalse(result['hardware_tested'])

    def test_child_environment_does_not_inherit_database_secret(self):
        with patch.dict('os.environ', {'DATABASE_PASSWORD': 'not-for-uploaded-code'}):
            asset = self.store.upload('python.zip', self._structured_bundle('def run_tests(data, context): return []'))
            specification = self.store.execution_spec(asset['id'])
        self.assertNotIn('DATABASE_PASSWORD', specification['env'])

    @unittest.skipUnless(shutil.which('cc'), 'Host C compiler unavailable')
    def test_compile_only_is_not_a_hardware_or_architectural_pass(self):
        asset = self.store.upload('compile.zip', self._structured_bundle('int example(void) { return 1; }', 'c', 'test.c', 'compile-only'))
        specification = self.store.execution_spec(asset['id'])
        completed = subprocess.run(specification['argv'], cwd=specification['cwd'], env=specification['env'],
                                   capture_output=True, timeout=10)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(Path(specification['report_path']).read_text())
        self.assertEqual(report['status'], 'COMPLETED')
        self.assertEqual(report['verification_scope'], 'compile-only')
        self.assertEqual(report['cases'], [])
        self.assertFalse(report['hardware_tested'])

    @unittest.skipUnless(shutil.which('cc'), 'Host C compiler unavailable')
    def test_c_compiler_error_is_not_a_test_assertion_failure(self):
        asset = self.store.upload('broken.zip', self._structured_bundle('int main( {', 'c', 'test.c'))
        report = self.store.validate(asset['id'], execute=True)['report']
        self.assertEqual(report['status'], 'ERROR')
        self.assertEqual(report['validation']['compile']['status'], 'FAIL')
        self.assertEqual(report['counts']['passed'], 0)

    @unittest.skipUnless(hasattr(signal, 'setitimer'), 'Python in-worker alarm is POSIX-specific; Windows uses the outer job timeout')
    def test_python_timeout_produces_error_evidence(self):
        asset = self.store.upload('timeout.zip', self._structured_bundle('def run_tests(data, context):\n    while True: pass\n'))
        specification = self.store.execution_spec(asset['id'], {'timeout_s': 1})
        completed = subprocess.run(specification['argv'], cwd=specification['cwd'], env=specification['env'],
                                   capture_output=True, timeout=8)
        self.assertEqual(completed.returncode, 2)
        report = json.loads(Path(specification['report_path']).read_text())
        self.assertEqual(report['status'], 'ERROR')
        self.assertEqual(report['details']['error_type'], 'TIMEOUT')

    @unittest.skipUnless(shutil.which('cc'), 'Host C compiler unavailable')
    def test_generated_idf_glue_is_valid_c_and_contains_inputs_not_oracle(self):
        output = Path(self.temporary.name) / 'generated'
        root = output / 'source'
        root.mkdir(parents=True)
        (root / 'test.c').write_text('int asset_evaluate(void) { return 0; }')
        rows = [{'id': 'add', 'input': {'a': 2, 'b': 3}, 'expected': 99999999}]
        project = _idf_project(root, {'entry': 'test.c'}, rows, output, 'token', 'asset')
        vectors = (project / 'main/asset_vectors.h').read_text()
        self.assertNotIn('99999999', vectors)
        headers = output / 'include/freertos'
        headers.mkdir(parents=True)
        (headers / 'FreeRTOS.h').write_text('#define pdMS_TO_TICKS(x) (x)\n')
        (headers / 'task.h').write_text('void vTaskDelay(int ticks);\n')
        result = subprocess.run(['cc', '-I', str(headers.parent), '-c', str(project / 'main/console_adapter_main.c'),
                                 '-o', str(output / 'glue.o')], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_idf_validation_never_flashes_and_run_spec_requires_selected_port(self):
        data = self._structured_bundle('int asset_evaluate(void) { return 0; }', 'c', 'test.c', 'esp-idf-serial')
        asset = self.store.upload('idf.zip', data)
        with patch('web_console.assets.idf_dependency_status', return_value=(True, 'Fixture SDK')):
            self.assertEqual(self.store.validate(asset['id'])['status'], 'READY_FOR_EXECUTION')
            with self.assertRaisesRegex(ValueError, 'does not flash'):
                self.store.validate(asset['id'], execute=True)
            with self.assertRaisesRegex(ValueError, 'serial board'):
                self.store.execution_spec(asset['id'])
            specification = self.store.execution_spec(asset['id'], {'port': 'COMTEST'})
        self.assertIn('--board', specification['argv'])
        self.assertEqual(specification['verification_scope'], 'board-serial')
        self.assertGreaterEqual(specification['timeout_s'], 900)

    def test_idf_worker_contract_with_mocked_sdk_and_serial(self):
        asset = self.store.upload('idf.zip', self._structured_bundle('int asset_evaluate(void) { return 0; }', 'c', 'test.c', 'esp-idf-serial'))
        serial_module, tools_module = ModuleType('serial'), ModuleType('serial.tools')
        tools_module.list_ports = SimpleNamespace(comports=lambda: [SimpleNamespace(device='COMTEST', serial_number='10:20:30:40:50:60', vid=0x303a, pid=0x1001)])
        from web_console.device_guard import snapshot_device
        from hashlib import sha256
        chip_id = sha256(b'esp-native-mac:102030405060').hexdigest()
        board = {'port': 'COMTEST', 'identity_id': chip_id, 'device_snapshot': snapshot_device({
            'identity_id': chip_id, 'serial_number': '10:20:30:40:50:60', 'vid': 0x303a, 'pid': 0x1001}, 'COMTEST')}
        calls = []
        def results(port, token, count, accept, output_dir, timeout, **options):
            self.assertEqual(options['reconnect_attempts'], 3)
            self.assertEqual(options['expected_identity'][0], '10:20:30:40:50:60')
            accept({'id': 'add', 'actual': 5})
            accept({'id': 'negative-control', 'actual': 2})
            return {'completed': True, 'reconnect_attempts': 0, 'events': []}
        output = Path(self.temporary.name) / 'board-report.json'
        with patch.dict('sys.modules', {'serial': serial_module, 'serial.tools': tools_module}), \
             patch('web_console.asset_worker._idf_runtime', return_value=('python', {}, Path('/fixture/idf.py'))), \
             patch('web_console.asset_worker._idf_command', side_effect=lambda *args: calls.append(args)), \
             patch('web_console.asset_worker._serial_collect', side_effect=results):
            report = execute(Path(self.temporary.name) / 'assets' / asset['id'], self.project, output, 900,
                             board=board, trusted_root=self.temporary.name)
        self.assertEqual([call[4] for call in calls], ['set-target', 'build', 'flash'])
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['verification_scope'], 'board-serial')
        self.assertTrue(report['hardware_tested'])  # Fixture verifies report semantics; no real hardware was used.
        self.assertTrue(all(case['target_id'] == report['target']['id'] for case in report['cases']))
        self.assertNotEqual(report['target']['id'], 'host')
        self.assertEqual(report['target']['config']['auto_reset_recovery'], False)

    def test_serial_reconnect_preserves_partial_attempt_and_never_restarts(self):
        opened, connections = [], []
        sequence = [[b'{"kind":"asset_begin","token":"t"}\n', b'{"id":"a","actual":1}\n', OSError('gone')],
                    [b'{"id":"b","actual":2}\n', b'{"kind":"asset_end","token":"t","count":2}\n']]
        class Connection:
            def __init__(self, records):
                self.records, self.writes = list(records), []
            def open(self):
                self_test.assertFalse(self.dtr)
                self_test.assertFalse(self.rts)
                opened.append(self.port)
            def close(self):
                pass
            def write(self, data):
                self.writes.append(data)
            def readline(self, size):
                value = self.records.pop(0)
                if isinstance(value, Exception):
                    raise value
                return value
        self_test = self
        def factory(**kwargs):
            self.assertIsNone(kwargs['port'])
            connection = Connection(sequence[len(connections)])
            connections.append(connection)
            return connection
        def ports():
            return [SimpleNamespace(device='COM1' if len(connections) < 1 else 'COM2', serial_number='unit', vid=1, pid=2)]
        values = []
        result = _serial_collect('COM1', 't', 2, values.append, self.temporary.name, 5,
                                 serial_factory=factory, ports_provider=ports)
        self.assertEqual(opened, ['COM1', 'COM2'])
        self.assertEqual(result['reconnect_attempts'], 1)
        self.assertEqual([row['id'] for row in values], ['a', 'b'])
        self.assertEqual(connections[1].writes, [])

    def test_serial_reconnect_budget_is_three_and_missing_identity_is_blocked(self):
        class BrokenConnection:
            def open(self):
                raise OSError('offline')
            def close(self):
                pass
        attempts = []
        def factory(**kwargs):
            attempts.append(kwargs)
            return BrokenConnection()
        ports = lambda: [SimpleNamespace(device='COM1', serial_number='unit', vid=1, pid=2)]
        with patch('web_console.asset_worker.time.sleep'):
            with self.assertRaisesRegex(ValueError, 'attempts exhausted'):
                _serial_collect('COM1', 't', 1, lambda row: None, self.temporary.name, 5,
                    serial_factory=factory, ports_provider=ports)
        self.assertEqual(len(attempts), 4)  # Initial connection plus exactly three reconnects.
        recovery = json.loads((Path(self.temporary.name) / 'recovery.json').read_text())
        self.assertEqual(recovery['reconnect_attempts'], 3)
        self.assertFalse(recovery['auto_reset'])
        attempts.clear()
        ports_without_identity = lambda: [SimpleNamespace(device='COM1', serial_number=None, vid=1, pid=2)]
        with self.assertRaisesRegex(ValueError, 'no stable interface identity'):
            _serial_collect('COM1', 't', 1, lambda row: None, self.temporary.name, 1,
                serial_factory=factory, ports_provider=ports_without_identity)
        self.assertEqual(len(attempts), 1)

    def test_board_partial_output_without_end_stays_error(self):
        asset = self.store.upload('idf.zip', self._structured_bundle('int asset_evaluate(void) { return 0; }', 'c', 'test.c', 'esp-idf-serial'))
        tools_module = ModuleType('serial.tools')
        tools_module.list_ports = SimpleNamespace(comports=lambda: [])
        def interrupted(port, token, count, accept, output_dir, timeout, **options):
            accept({'id': 'add', 'actual': 5})
            raise TimeoutError('END missing')
        with patch.dict('sys.modules', {'serial': ModuleType('serial'), 'serial.tools': tools_module}), \
             patch('web_console.asset_worker._idf_runtime', return_value=('python', {}, Path('/fixture/idf.py'))), \
             patch('web_console.asset_worker._idf_command'), \
             patch('web_console.device_guard.verify_board', return_value={}), \
             patch('web_console.asset_worker._serial_collect', side_effect=interrupted):
            report = execute(Path(self.temporary.name) / 'assets' / asset['id'], self.project,
                Path(self.temporary.name) / 'partial.json', 900, board={'port': 'COMTEST'},
                trusted_root=self.temporary.name)
        self.assertEqual(report['status'], 'ERROR')
        self.assertEqual(report['cases'][0]['comparison_status'], 'PASS')
        self.assertEqual(report['cases'][0]['status'], 'ERROR')
        self.assertEqual(report['counts']['passed'], 0)


if __name__ == '__main__':
    unittest.main()
