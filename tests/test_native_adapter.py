"""Native adapter contract checks without an ESP-IDF installation or hardware."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from common.models import RunContext, RunPlan, TargetProfile
from providers.native import NativeProvider, verify_vendor
from backends.native import NativeBackend, import_native_result


class NativeAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = NativeProvider().discover({"tests": "ADD"})

    def plan(self, config=None, options=None, items=None):
        return RunPlan("plan-1", "native", TargetProfile("desk", "native", config or {
            "boards": [{"label": "tiny", "type": "xiao", "port": "COM4"},
                       {"label": "display", "type": "waveshare", "port": "COM5"}]}),
            tuple(self.items if items is None else items), options or {}, {}, ())

    def test_full_catalog_and_integrity(self):
        self.assertEqual(len(verify_vendor()), 41)
        items = NativeProvider().discover({})
        self.assertEqual(len(items), 6710)
        self.assertEqual(len({x.id for x in items}), 6710)
        self.assertEqual(len({x.metadata['operation'] for x in items}), 19)
        self.assertTrue(all(x.source_sha256 for x in items))
        self.assertEqual(items[0].metadata['expected'], 0x3D120729)

    def test_reject_unknown_provider_options(self):
        with self.assertRaises(ValueError):
            NativeProvider().discover({"guess": True})
        with self.assertRaises(ValueError):
            NativeProvider().discover({"tests": "ADD,ADD"})

    def test_commands_preserve_arbitrary_labels_and_lcd(self):
        commands = NativeBackend().commands(self.plan(), Path('/tmp/native-output'))
        self.assertEqual(len(commands), 1)
        argv, aliases = commands[0]
        self.assertIn('tiny=COM4', argv)
        self.assertIn('waveshare=COM5', argv)
        self.assertEqual(aliases['waveshare'], 'display')
        self.assertEqual(argv[argv.index('--timing-repeats') + 1], '10000')

    def test_repeat_bounds_and_partial_group_rejected(self):
        backend = NativeBackend()
        for n in [0, 1, 100, 10000, 1000000]:
            commands = backend.commands(self.plan(options={'timing_repeats': n}), Path('/tmp/out'))
            argv = commands[0][0]
            self.assertEqual(argv[argv.index('--timing-repeats') + 1], str(n))
        for n in [-1, 1000001, True, '100']:
            with self.assertRaises(ValueError):
                backend.commands(self.plan(options={'timing_repeats': n}), Path('/tmp/out'))
        with self.assertRaises(ValueError):
            backend.commands(self.plan(items=self.items[:1]), Path('/tmp/out'))
        with self.assertRaises(ValueError):
            backend.commands(self.plan(options={'ignored': 1}), Path('/tmp/out'))

    def fixture(self, root, wrong=False, incomplete=False):
        (root/'xiao').mkdir()
        group = {'operation': 'ADD', 'status': 'ERROR' if incomplete else 'PASS',
                 'total': 392, 'received': 392, 'passed': 392, 'failed': 0, 'nonce': 'fixture'}
        summary = {'runner_version': '3.1.0', 'status': 'PASS',
                   'manifest': {'groups': [{'operation': 'ADD', 'count': 392,
                         'sha256': self.items[0].source_sha256}], 'total_vectors_per_board': 392},
                   'timing': {'repeats': 1},
                   'boards': [{'board': 'xiao', 'status': 'PASS', 'groups': [group],
                               'timing_cpu_hz': 160000000}]}
        (root/'report.json').write_text(json.dumps(summary))
        rows = []
        for item in self.items:
            m = item.metadata
            rows.append({'board': 'xiao', 'operation': 'ADD', 'index': m['index'],
                         'case_id': m['label'], 'expected': f"0x{m['expected']:08x}",
                         'actual': f"0x{(m['expected'] ^ (1 if wrong and m['index'] == 0 else 0)):08x}",
                         'status': 'PASS', 'nonce': 'fixture', 'timing_samples': 1,
                         'timing_sum_cycles': 2, 'timing_sum_sq_cycles': 4,
                         'timing_min_cycles': 2, 'timing_max_cycles': 2,
                         'timing_first_cycles': 2, 'timing_changed_results': 0})
        (root/'xiao/vectors.jsonl').write_text('\n'.join(json.dumps(x) for x in rows)+'\n')
        return rows

    def test_import_checks_actual_values_and_sample_sd(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); self.fixture(root, wrong=True)
            result = import_native_result(root, self.items, {'xiao':'my-board'}, 'run-a', 'attempt-a')
            self.assertEqual(result.status, 'FAIL')
            self.assertEqual(result.counts['failed'], 1)
            self.assertEqual(result.counts['passed'], 391)
            self.assertIsNone(result.cases[0]['measurement']['sample_sd_cycles'])
            self.assertEqual(result.cases[0]['target_id'], 'my-board')
            self.assertEqual(len({r['case_result_id'] for r in result.cases}), 392)

    def test_import_does_not_pass_incomplete_group(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); self.fixture(root, incomplete=True)
            result = import_native_result(root, self.items, {'xiao':'my-board'}, 'run-a', 'attempt-a')
            self.assertEqual(result.status, 'ERROR')
            self.assertEqual(result.counts['passed'], 0)

    def test_invalid_timing_moments_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); rows = self.fixture(root)
            rows[0]['timing_sum_sq_cycles'] = 1
            (root/'xiao/vectors.jsonl').write_text('\n'.join(json.dumps(x) for x in rows)+'\n')
            result = import_native_result(root, self.items, {'xiao':'my-board'}, 'run-a', 'attempt-a')
            self.assertEqual(result.status, 'ERROR')
            self.assertEqual(result.cases[0]['status'], 'ERROR')

    def test_real_backend_missing_idf_retains_error_evidence(self):
        with tempfile.TemporaryDirectory(prefix='native-error-') as td:
            events = []
            # Resolve the configured output base before deriving attempt paths,
            # as the normal run service does.
            output_root = Path(td).resolve(strict=True)
            context = RunContext('run-error', 'attempt-error', output_root,
                                 lambda kind, **payload: events.append({'kind': kind, **payload}) or {},
                                 output_root / 'cancel.request')
            plan = self.plan(config={'port': 'UNOPENED-TEST-PORT', 'type': 'xiao',
                                     'env': {'IDF_PATH': ''}}, options={'timing_repeats': 0})
            # A configured developer machine must not adopt its managed SDK in
            # an offline missing-SDK test or begin a real compiler invocation.
            with patch('backends.native.resolve_runtime', return_value=(sys.executable, {'IDF_PATH': ''})):
                result = NativeBackend().execute(plan, context)
            self.assertEqual(result.status, 'ERROR')
            self.assertEqual(result.counts['passed'], 0)
            self.assertEqual(result.counts['scheduled'], 392)
            self.assertTrue(list(Path(td).glob('native/batch-1/*/report.json')))
            self.assertTrue(any(e['kind'] == 'native_finished' for e in events))
            self.assertIn('Open an ESP-IDF terminal', result.details['native_runs'][0]['native_summary']['error'])

    def test_unfinished_native_command_requires_ownership_reconciliation(self):
        from backends.native import verify_command_cleanup
        from execution.process import ProcessCleanupError
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            journal = root / 'build.command.json'
            for record in ({'argv': ['compiler']}, {'returncode': None},
                           {'returncode': -9, 'stopped_process_tree': False}):
                journal.write_text(json.dumps(record))
                with self.assertRaises(ProcessCleanupError):
                    verify_command_cleanup(root)
            journal.write_text(json.dumps({'returncode': -9, 'stopped_process_tree': True}))
            verify_command_cleanup(root)

    def test_multiple_lcd_boards_get_distinct_invocations(self):
        plan = self.plan(config={'boards': [
            {'label': 'panel_a', 'type': 'waveshare', 'port': 'COM4'},
            {'label': 'panel_b', 'type': 'waveshare', 'port': 'COM5'}]})
        commands = NativeBackend().commands(plan, Path('/tmp/out'))
        self.assertEqual(len(commands), 2)
        self.assertEqual(commands[0][1], {'waveshare': 'panel_a'})
        self.assertEqual(commands[1][1], {'waveshare': 'panel_b'})

    def test_duplicate_serial_port_is_rejected(self):
        plan = self.plan(config={'boards': [
            {'label': 'a', 'type': 'xiao', 'port': 'COM4'},
            {'label': 'b', 'type': 'waveshare', 'port': 'com4'}]})
        with self.assertRaises(ValueError):
            NativeBackend().commands(plan, Path('/tmp/out'))

    def test_known_outlier_statistics_remain_per_case(self):
        from backends.native import _measurement
        row = {'timing_samples': 100, 'timing_sum_cycles': 262,
               'timing_sum_sq_cycles': 4492, 'timing_min_cycles': 2,
               'timing_max_cycles': 64, 'timing_first_cycles': 64,
               'timing_changed_results': 0}
        measured = _measurement(row, 100, 160000000)
        self.assertAlmostEqual(measured['mean_cycles'], 2.62)
        self.assertAlmostEqual(measured['sample_sd_cycles'], 6.2)
        self.assertEqual(measured['subsequent']['mean_cycles'], 2)
        self.assertEqual(measured['subsequent']['sample_sd_cycles'], 0)

    def test_compatibility_prepare_generates_original_firmware(self):
        entry = Path(__file__).resolve().parents[1]/'native_compat.py'
        with tempfile.TemporaryDirectory(prefix='native-prepare-') as td:
            proc = subprocess.run([sys.executable, str(entry), 'prepare', '--tests', 'ADD',
                                   '--project', str(Path(td)/'project'), '--timing-repeats', '1'],
                                  capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((Path(td)/'project/source_manifest.json').is_file())
            self.assertTrue((Path(td)/'project/main/CMakeLists.txt').is_file())


if __name__ == '__main__':
    unittest.main()
