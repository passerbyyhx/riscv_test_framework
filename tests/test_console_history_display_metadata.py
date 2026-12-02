"""Read-time report names use recorded metadata without rewriting evidence."""
from copy import deepcopy
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from web_console import history
from web_console.history import HistoryStore


class HistoryDisplayMetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = HistoryStore(Path(self.temp.name) / 'state')

    def report(self, run_id='native-run', groups=None):
        return {'run_id': run_id, 'status': 'PASS', 'cases': [],
                'started_at': '2026-11-11T22:21:00+00:00',
                'configuration': {
                    'groups': ['AND', 'SLL', 'ADDI'] if groups is None else groups,
                    'catalog_id': 'catalog-123', 'timing_repeats': 100,
                    'boards': [{'profile_id': 'xiao-esp32c6', 'port': 'COM7',
                                'serial_number': 'private-device-id',
                                'snapshot': {'model': 'XIAO ESP32C6', 'name': 'My XIAO',
                                             'runtime_adapter': {'backend': 'native'}}}]}}

    def expected(self, groups=None):
        return {'groups': ['AND', 'SLL', 'ADDI'] if groups is None else groups,
                'catalog_id': 'catalog-123',
                'boards': [{'profile_id': 'xiao-esp32c6',
                            'snapshot': {'model': 'XIAO ESP32C6', 'name': 'My XIAO'}}],
                'started_at': '2026-11-11T22:21:00+00:00'}

    def rows(self):
        with closing(sqlite3.connect(self.store.path)) as connection:
            return connection.execute('SELECT run_id,report_json,payload_sha256,summary_json '
                                      'FROM reports ORDER BY run_id').fetchall()

    def make_legacy(self):
        """Reproduce summaries written before display metadata was introduced."""
        with closing(sqlite3.connect(self.store.path)) as connection:
            with connection:
                for run_id, _, _, encoded in self.rows():
                    summary = json.loads(encoded)
                    summary.pop('display_metadata', None)
                    connection.execute('UPDATE reports SET summary_json=? WHERE run_id=?',
                                       (json.dumps(summary), run_id))

    def test_new_summary_keeps_only_recorded_compact_naming_fields(self):
        report = self.report()
        original = deepcopy(report)
        summary = self.store.save(report)
        self.assertEqual(summary.get('display_metadata'), self.expected())
        self.assertEqual(self.store.list_reports()[0].get('display_metadata'), self.expected())
        self.assertEqual(report, original)
        self.assertEqual(self.store.get_report('native-run'), original)
        stored = self.rows()[0]
        self.assertEqual(sha256(stored[1].encode()).hexdigest(), stored[2])
        self.assertNotIn('COM7', json.dumps(summary))
        self.assertNotIn('private-device-id', json.dumps(summary))
        self.assertNotIn('runtime_adapter', json.dumps(summary))
        self.assertNotIn('timing_repeats', json.dumps(summary))

    def test_legacy_summaries_gain_metadata_on_read_without_loading_case_payload_or_writes(self):
        full_groups = [f'GROUP_{index:02}' for index in range(19)]
        for run_id, groups in [('full', full_groups), ('random', ['AND', 'SLL', 'ADDI']),
                               ('other', ['SUB'])]:
            report = self.report(run_id, groups)
            report['cases'] = [{'case_id': 'sample', 'details': 'EVIDENCE_PAYLOAD_SENTINEL' * 50000}]
            self.store.save(report)
        self.store.save({'run_id': 'imported', 'status': 'PASS', 'cases': []}, source='csv')
        self.make_legacy()
        before_rows = self.rows()
        before_bytes = self.store.path.read_bytes()
        real_loads = json.loads

        def compact_loads(value, *args, **kwargs):
            self.assertNotIn('EVIDENCE_PAYLOAD_SENTINEL', value,
                             'listing must project naming fields inside SQLite instead of loading full reports')
            return real_loads(value, *args, **kwargs)

        with patch.object(history.json, 'loads', side_effect=compact_loads):
            listed = {row['run_id']: row for row in self.store.list_reports()}
        self.assertEqual(listed['full'].get('display_metadata'), self.expected(full_groups))
        self.assertEqual(listed['random'].get('display_metadata'), self.expected())
        self.assertEqual(listed['other'].get('display_metadata'), self.expected(['SUB']))
        self.assertEqual(listed['imported'].get('display_metadata'), {})
        self.assertEqual(self.rows(), before_rows, 'canonical JSON, hashes and legacy summaries stay byte-for-byte unchanged')
        self.assertEqual(self.store.path.read_bytes(), before_bytes, 'listing does not migrate the history database')

    def test_imported_missing_fields_are_not_inferred_from_cases_outcome_or_save_time(self):
        report = {'run_id': 'partial-import', 'status': 'PASS',
                  'finished_at': '2026-11-11T23:00:00+00:00',
                  'cases': [{'group': 'ADD', 'target_id': 'XIAO', 'status': 'PASS'}]}
        summary = self.store.save(report, source='csv')
        self.assertEqual(summary.get('display_metadata'), {})
        self.make_legacy()
        self.assertEqual(self.store.list_reports()[0].get('display_metadata'), {})

    def test_malformed_optional_metadata_is_ignored_consistently_for_new_and_legacy_rows(self):
        report = self.report()
        report.pop('started_at')
        report['configuration'] = {'groups': 'ADD', 'catalog_id': None, 'boards': {'untrusted': {'profile_id': 'guessed'}}}
        self.assertEqual(self.store.save(report).get('display_metadata'), {})
        self.make_legacy()
        self.assertEqual(self.store.list_reports()[0].get('display_metadata'), {})


if __name__ == '__main__':
    unittest.main()
