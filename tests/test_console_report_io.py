import csv
import io
import unittest

from web_console.report_io import export_csv, import_csv, render_report_html, export_pdf


class ReportIOTests(unittest.TestCase):
    def report(self):
        return {'schema_version': '1.0', 'run_id': 'unit-1', 'status': 'PASS',
                'options': {'repeats': 10000}, 'phase_durations': {'compile': 1.25},
                'cases': [{'case_id': '=1+1', 'status': 'PASS', 'actual': 2**64-1,
                           'measurement': {'sample_count': 10000, 'sum_sq': 2**100,
                                           'sum': 2**64, 'mean_cycles': 123.25}}]}

    def test_canonical_roundtrip_preserves_structure_and_integer_precision(self):
        report = self.report()
        encoded = export_csv(report)
        self.assertEqual(import_csv(encoded), report)
        rows = list(csv.DictReader(io.StringIO(encoded.decode('utf-8-sig'))))
        self.assertEqual(rows[1]['case_id'], "'=1+1")

    def test_corrupt_payload_and_missing_case_are_rejected(self):
        encoded = export_csv(self.report())
        with self.assertRaises(ValueError):
            import_csv(encoded.replace(b'123.25', b'123.26'))
        with self.assertRaises(ValueError):
            import_csv(encoded[:encoded.rfind(b'\n', 0, len(encoded)-2)+1])

    def test_legacy_csv_is_partial_and_apostrophe_is_not_removed(self):
        report = import_csv(b"case_id,status,expected,actual\n'=SUM(A1),PASS,1,1\n")
        self.assertTrue(report['import_metadata']['partial'])
        self.assertEqual(report['cases'][0]['case_id'], "'=SUM(A1)")

    def test_rendering_escapes_untrusted_data_and_preserves_large_values(self):
        report = self.report()
        report['cases'][0]['name'] = '</script><img src=x onerror=alert(1)>'
        html = render_report_html(report)
        self.assertNotIn('<img src=x onerror=alert(1)>', html)
        self.assertIn(str(2**100), html)
        self.assertTrue(export_pdf(report).startswith(b'%PDF-'))

    def test_secrets_and_nonfinite_values_cannot_be_exported(self):
        report = self.report()
        report['database'] = {'password': 'do-not-write-this'}
        with self.assertRaises(ValueError):
            export_csv(report)
        report.pop('database')
        report['cases'][0]['actual'] = float('nan')
        with self.assertRaises(ValueError):
            export_csv(report)

    def test_readable_formula_cells_with_whitespace_are_escaped_reversibly(self):
        report = self.report()
        report['cases'][0]['case_id'] = '  =1+1'
        encoded = export_csv(report)
        rows = list(csv.DictReader(io.StringIO(encoded.decode('utf-8-sig'))))
        self.assertTrue(rows[1]['case_id'].startswith("'"))
        self.assertEqual(import_csv(encoded), report)


if __name__ == '__main__':
    unittest.main()
