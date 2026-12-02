from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import act4_dualboard as runner
from test_runner import MockPort, NONCE, STALE, TOKEN, frame, source_group


class InteractiveOutput(StringIO):
    def isatty(self):
        return True


class LiveCommandProgressTests(unittest.TestCase):
    def test_real_child_ninja_counts_are_streamed_and_raw_log_preserved(self):
        script = (
            "import os, time; "
            "os.write(1, b'noise\\r\\n[1/2] first\\r'); "
            "time.sleep(0.7); "
            "os.write(1, b'[2/2] final\\n')"
        )
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(InteractiveOutput()) as console:
            log = Path(tmp) / "build.log"
            runner.command([sys.executable, "-c", script], tmp, log, timeout=5)
            self.assertEqual(log.read_bytes(), b"noise\r\n[1/2] first\r[2/2] final\n")
            self.assertEqual(json.loads(log.with_suffix(".log.command.json").read_text())["returncode"], 0)
        output = console.getvalue()
        self.assertIn("Ninja [#####-----] 1/2 (50%)", output)
        self.assertIn("done | Ninja [##########] 2/2 (100%)", output)

    def test_progress_parser_does_not_manufacture_ninja_counts(self):
        progress = runner.NinjaProgress()
        progress._feed(b"Downloading 20%\r[7/")
        self.assertEqual(progress.counter, "")
        progress._feed(b"12] compile\r[99/9] invalid\n")
        self.assertEqual(progress.counter, "Ninja [#####-----] 7/12 (58%)")


class BoardProgressTests(unittest.TestCase):
    def test_strict_progress_scope_and_order(self):
        invalid = [
            [frame("PROGRESS", "0 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 4")],
            [frame("BEGIN", "1"), frame("PROGRESS", "1 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3"), frame("PROGRESS", "0 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3"), frame("PROGRESS", "4 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3"), frame("PROGRESS", "2 3"),
             frame("PROGRESS", "1 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3"), frame("VALUE", "0 00000001")],
            [frame("BEGIN", "1"), frame("VALUE", "0 00000001"),
             frame("TIMING", "0 3 12 56 2 6 0 4")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3"), frame("PROGRESS", "3 3"),
             frame("VALUE", "0 00000001"), frame("PROGRESS", "3 3")],
            [frame("BEGIN", "1"), frame("PROGRESS", "0 3", token=STALE)],
        ]
        for lines in invalid:
            with self.subTest(lines=lines):
                collector = runner.GroupCollector(TOKEN, NONCE, "ADD", 1, repeats=3, cpu_hz=160_000_000)
                with self.assertRaises(runner.RunError):
                    for line in lines:
                        collector.feed(line)
                self.assertFalse(collector.done)

    def test_cases_remain_independent_and_terminal_uses_measured_denominators(self):
        frames = [
            frame("BEGIN", "2"), frame("PROGRESS", "0 3"), frame("PROGRESS", "2 3", nonce=STALE),
            frame("PROGRESS", "1 3"), frame("PROGRESS", "3 3"),
            frame("VALUE", "0 00000001"), frame("TIMING", "0 3 12 56 2 6 0 4"),
            frame("VALUE", "1 00000002"), frame("TIMING", "1 3 27 245 8 10 0 9"),
            frame("GROUP_TIMING", "3 600 140000 100 300 200"), frame("END", "2"),
        ]
        reader = SimpleNamespace(line=lambda _: frames.pop(0))
        records = StringIO()
        with patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)), redirect_stdout(StringIO()) as console:
            result = runner.run_group(MockPort(lambda _: []), reader, TOKEN, source_group(), 1,
                                      records, "xiao", repeats=3, cpu_hz=160_000_000,
                                      group_number=(1, 19), board_number=(1, 2))
        rows = [json.loads(line) for line in records.getvalue().splitlines()]
        self.assertEqual([row["timing_mean_cycles"] for row in rows], [4, 9])
        self.assertEqual([row["timing_first_cycles"] for row in rows], [4, 9])
        self.assertEqual([row["timing_subsequent"]["samples"] for row in rows], [2, 2])
        self.assertEqual([row["timing_subsequent"]["mean_cycles"] for row in rows], [4, 9])
        self.assertEqual([row["timing_stdev_cycles"] for row in rows], [2, 1])
        self.assertEqual(result["timing"]["first_cycles"], 200)
        self.assertIn("repeats per case [----------] 0/3", console.getvalue())
        self.assertIn("repeats per case [##########] 3/3", console.getvalue())
        self.assertIn("cases matched 2/2", console.getvalue())

    def test_only_current_group_frames_extend_idle_deadline_and_never_total_deadline(self):
        base = [(0.05, frame("BEGIN", "2")), (0.10, frame("PROGRESS", "0 9"))]
        for stale, expected in ((True, "no current-group progress"), (False, "total timeout")):
            events = iter(base + [
                (step / 10, frame("PROGRESS", f"{step - 1} 9", nonce=STALE if stale else NONCE))
                for step in range(2, 9)
            ])
            now = 0.0
            pending = next(events, None)

            def read_until(deadline):
                nonlocal now, pending
                if pending is None or pending[0] >= deadline:
                    now = deadline
                    return None
                now, value = pending
                pending = next(events, None)
                return value

            with self.subTest(stale=stale), redirect_stdout(StringIO()), patch.object(
                runner.time, "monotonic", side_effect=lambda: now,
            ), patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)):
                with self.assertRaisesRegex(runner.RunError, expected):
                    runner.run_group(MockPort(lambda _: []), SimpleNamespace(line=read_until), TOKEN,
                                     source_group(), 0.85, StringIO(), "xiao",
                                     repeats=9, cpu_hz=160_000_000, idle_timeout=0.25)
                self.assertAlmostEqual(now, 0.35 if stale else 0.85)


if __name__ == "__main__":
    unittest.main()
