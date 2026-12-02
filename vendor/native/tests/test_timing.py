import json
from io import BytesIO, StringIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import act4_dualboard as runner
from test_runner import MockPort, NONCE, STALE, TOKEN, frame, source_group


class TimingProtocolTests(unittest.TestCase):
    def test_cli_defaults_to_10000_and_accepts_an_explicit_repeat_count(self):
        for extra, expected in (([], 10000), (["--timing-repeats", "250"], 250),
                                (["--timing-repeats", "0"], 0)):
            with self.subTest(extra=extra), patch.object(runner, "do_run", return_value=0) as run:
                self.assertEqual(runner.main(["run", "--board", "xiao=COM4", *extra]), 0)
                self.assertEqual(run.call_args.args[0].timing_repeats, expected)

    def test_moments_keep_integer_precision_and_use_sample_standard_deviation(self):
        result = runner.timing_moments("100 300 1000 2 4 0".split(), 100, 160_000_000)
        self.assertEqual(result["mean_cycles"], 3)
        self.assertAlmostEqual(result["stdev_cycles"], (100 / 99)**0.5)
        self.assertAlmostEqual(result["mean_ns"], 18.75)
        result = runner.timing_moments("1 5 25 5 5 5".split(), 1, 160_000_000, group=True)
        self.assertEqual(result["first_cycles"], 5)
        self.assertIsNone(result["stdev_ns"])
        base = 100_000_000
        precise = runner.timing_moments(
            [str(x) for x in (2, 2 * base + 1, base**2 + (base + 1)**2, base, base + 1, 0)],
            2, 160_000_000,
        )
        self.assertAlmostEqual(precise["stdev_cycles"], 2**-0.5)

    def test_first_sample_diagnostic_keeps_all_samples_in_primary_statistics(self):
        for n in (100, 10000, 1000000):
            with self.subTest(samples=n):
                # One slow observation and identical later observations of the same case.
                fields = [n, (n - 1) * 2 + 64, (n - 1) * 4 + 4096, 2, 64, 0, 64]
                result = runner.timing_moments(list(map(str, fields)), n, 160_000_000)
                self.assertEqual(result["samples"], n)
                self.assertAlmostEqual(result["mean_cycles"], 2 + 62 / n)
                self.assertAlmostEqual(result["stdev_cycles"], 62 / n**0.5)
                self.assertEqual(result["first_cycles"], 64)
                self.assertEqual(result["subsequent"]["samples"], n - 1)
                self.assertEqual(result["subsequent"]["mean_cycles"], 2)
                self.assertEqual(result["subsequent"]["stdev_cycles"], 0)
        old = runner.timing_moments("100 262 4492 2 64 0".split(), 100, 160_000_000)
        self.assertNotIn("first_cycles", old)
        self.assertNotIn("subsequent", old)
        self.assertAlmostEqual(old["mean_ns"], 16.375)
        self.assertAlmostEqual(old["stdev_ns"], 38.75)

    def test_invalid_first_sample_cannot_create_plausible_but_false_diagnostics(self):
        for first in (0, 3, 65):
            with self.subTest(first=first), self.assertRaises(runner.RunError):
                runner.timing_moments(f"100 262 4492 2 64 0 {first}".split(), 100, 160_000_000)
        one = runner.timing_moments("1 2 4 2 2 0 2".split(), 1, 160_000_000)
        self.assertEqual(one["subsequent"]["samples"], 0)
        self.assertIsNone(one["subsequent"]["mean_cycles"])
        self.assertIsNone(one["subsequent"]["stdev_cycles"])

    def test_handshake_validates_repeat_count_and_cpu_frequency(self):
        ready = f"ACT4_READY {TOKEN} 1 2 100 160000000"
        for reply in (ready, ready.replace(" 100 ", " 1 "), ready.replace("160000000", "0")):
            with self.subTest(reply=reply):
                conn = MockPort(lambda _: [reply])
                reader = runner.SerialLines(conn, BytesIO())
                if reply == ready:
                    self.assertEqual(runner.handshake(conn, reader, TOKEN, 1, 2, repeats=100), 160_000_000)
                else:
                    with self.assertRaises(runner.RunError):
                        runner.handshake(conn, reader, TOKEN, 1, 2, repeats=100)

    def test_timing_frames_cannot_be_missing_duplicate_stale_or_overflowed(self):
        good = [
            frame("BEGIN", "1"),
            frame("VALUE", "0 00000001"),
            frame("TIMING", "0 2 6 20 2 4 0"),
            frame("GROUP_TIMING", "2 300 50000 100 200 100"),
            frame("END", "1"),
        ]
        bad = [
            good[:2] + good[-1:],
            good[:2] + [frame("TIMING", "0 2 6 20 2 4 0", nonce=STALE)] + good[3:],
            good[:3] + good[2:],
            good[:3] + good[-1:],
            good[:2] + [frame("TIMING", "0 1 6 20 2 4 0")] + good[3:],
            good[:2] + [frame("TIMING", "0 2 6 18446744073709551616 2 4 0")] + good[3:],
            good[:2] + [frame("TIMING_ERROR")],
        ]
        for lines in (good, *bad):
            with self.subTest(lines=lines):
                collector = runner.GroupCollector(TOKEN, NONCE, "ADD", 1, repeats=2, cpu_hz=160_000_000)
                if lines is good:
                    for line in lines:
                        collector.feed(line)
                    self.assertTrue(collector.done)
                else:
                    with self.assertRaises(runner.RunError):
                        for line in lines:
                            collector.feed(line)

    def test_repeated_result_change_fails_case_even_if_first_result_matches(self):
        frames = [
            frame("BEGIN", "2"),
            frame("VALUE", "0 00000001"), frame("TIMING", "0 2 6 20 2 4 1"),
            frame("VALUE", "1 00000002"), frame("TIMING", "1 2 6 20 2 4 0"),
            frame("GROUP_TIMING", "2 300 50000 100 200 100"), frame("END", "2"),
        ]
        reader = SimpleNamespace(line=lambda _: frames.pop(0) if frames else None)
        records = StringIO()
        with patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)):
            report = runner.run_group(MockPort(lambda _: []), reader, TOKEN, source_group(), 1,
                                      records, "xiao", repeats=2, cpu_hz=160_000_000)
        rows = [json.loads(line) for line in records.getvalue().splitlines()]
        self.assertEqual([row["status"] for row in rows], ["FAIL", "PASS"])
        self.assertEqual(rows[0]["timing_changed_results"], 1)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["timing"]["first_cycles"], 100)

    def test_timeout_retains_first_result_but_marks_it_unverified(self):
        frames = [frame("BEGIN", "2"), frame("VALUE", "0 00000001")]
        reader = SimpleNamespace(line=lambda _: frames.pop(0) if frames else None)
        records = StringIO()
        with patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)):
            with self.assertRaises(runner.RunError):
                runner.run_group(MockPort(lambda _: []), reader, TOKEN, source_group(), 1,
                                 records, "xiao", repeats=2, cpu_hz=160_000_000)
        row = json.loads(records.getvalue())
        self.assertEqual(row["status"], "UNVERIFIED")
        self.assertIsNone(row["timing_samples"])


if __name__ == "__main__":
    unittest.main()
