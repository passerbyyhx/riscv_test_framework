from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reportlab.lib.pagesizes import A4

from timing_report import write_timing_pdf

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None


@unittest.skipUnless(PdfReader, "PDF text extraction requires pypdf")
class TimingPdfSummaryTests(unittest.TestCase):
    def render_text(self, summary, cases):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "timing_report.pdf"
            write_timing_pdf(path, summary, cases)
            pdf = PdfReader(path)
            self.assertEqual(len(pdf.pages), 1)
            page = pdf.pages[0]
            self.assertAlmostEqual(float(page.mediabox.width), A4[0], places=3)
            self.assertAlmostEqual(float(page.mediabox.height), A4[1], places=3)
            return " ".join(page.extract_text().split())

    def test_historical_repeat_count_and_summary_only(self):
        summary = {
            "status": "PASS",
            "runner_version": "3.0.0",
            "source_run_id": "20261110T030406Z-12a32522",
            "manifest": {"groups": [{"operation": "ADD"}], "total_vectors_per_board": 2},
            "timing": {
                "repeats": 100,
                "host_elapsed_seconds": 247.5492,
                "host_phases_seconds": {"configure": 38.742, "build": 164.164},
            },
            "boards": [{
                "board": "xiao",
                "status": "PASS",
                "timing_cpu_hz": 160_000_000,
                "groups": [{
                    "operation": "ADD",
                    "status": "PASS",
                    "timing": {"mean_cycles": 791_234.512, "stdev_cycles": 9901.1},
                }],
            }],
        }
        rows = [
            {"board": "xiao", "case_id": "case_detail_only", "status": "PASS", "timing_samples": 100}
            for _ in range(2)
        ]
        text = self.render_text(summary, rows)
        self.assertIn("Regenerated summary for source run 20261110T030406Z-12a32522", text)
        self.assertIn("Requested repeats per case 100", text)
        self.assertIn("Actual repeats per timed case 100", text)
        self.assertIn("2 timed / 2 retained cases. 200 total case samples.", text)
        self.assertIn("Run elapsed 247.549 s", text)
        self.assertIn("Configure 38.742 s | Build 164.164 s", text)
        self.assertIn("before final output generation", text)
        self.assertIn("timing_report.html", text)
        self.assertNotIn("case_detail_only", text)
        self.assertNotIn("791,234.512", text)
        self.assertNotIn("Group harness measurements", text)

    def test_partial_run_reports_observed_repeats_and_counts(self):
        summary = {
            "status": "ERROR",
            "error": "Replay interrupted",
            "timing": {"repeats": 10_000},
            "boards": [{"board": "waveshare", "status": "ERROR"}],
        }
        rows = [
            {"board": "waveshare", "status": "PASS", "timing_samples": 10_000},
            {"board": "waveshare", "status": "FAIL", "timing_samples": 100},
            {"board": "waveshare", "status": "UNVERIFIED"},
        ]
        text = self.render_text(summary, rows)
        self.assertIn("Run error Replay interrupted", text)
        self.assertIn("Requested repeats per case 10,000", text)
        self.assertIn("Actual repeats per timed case 100 to 10,000", text)
        self.assertIn("2 timed / 3 retained cases. 10,100 total case samples.", text)
