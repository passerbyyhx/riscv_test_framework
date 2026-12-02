from collections import deque
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

import act4_dualboard as runner
from source_vectors import SOURCE_SHA256, SourceVector, SourceVectors


TOKEN = "a1" * 16
NONCE = "12" * 16
STALE = "b2" * 16


def source_group(operation="ADD"):
    vectors = tuple(SourceVector(value, 0, value, 0, f"case_{i}", 1, 2, 3, None, i + 5)
                    for i, value in enumerate((1, 2)))
    return SourceVectors(operation, Path(f"I-{operation.lower()}-00.S"), SOURCE_SHA256[operation], vectors)


class MockPort:
    def __init__(self, response):
        self.response = response
        self.data = bytearray()
        self.writes = []

    def write(self, data):
        self.writes.append(data)
        for line in self.response(data.decode("ascii").strip()):
            self.data.extend(line.encode("ascii") + b"\r\n")
        return len(data)

    def read(self, size):
        size = min(size, 13)  # Read splits lines and tokens in the middle.
        part = bytes(self.data[:size])
        del self.data[:size]
        return part

    def flush(self):
        pass

    def reset_input_buffer(self):
        self.data.clear()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None


def frame(kind, tail="", token=TOKEN, nonce=NONCE, operation="ADD"):
    return f"ACT4_{kind} {token} {nonce} {operation}" + (" " + tail if tail else "")


class GroupProtocolTests(unittest.TestCase):
    def test_stale_frames_do_not_supply_current_group_evidence(self):
        collector = runner.GroupCollector(TOKEN, NONCE, "ADD", 2)
        for line in (frame("BEGIN", "2", nonce=STALE), frame("VALUE", "0 00000001", nonce=STALE),
                     "ESP-ROM noise", frame("BEGIN", "2"), frame("VALUE", "0 00000001"),
                     frame("END", "2", nonce=STALE), frame("VALUE", "1 ffffffff"), frame("END", "2")):
            collector.feed(line)
        self.assertTrue(collector.done)
        self.assertEqual(collector.values, [1, 0xFFFFFFFF])

    def test_current_nonce_rejects_bad_identity_framing_or_counts(self):
        begin = frame("BEGIN", "2")
        first = frame("VALUE", "0 00000001")
        cases = {
            "wrong-token": [frame("BEGIN", "2", token=STALE)],
            "wrong-op": [frame("BEGIN", "2", operation="SUB")],
            "wrong-begin-count": [frame("BEGIN", "1")],
            "duplicate-begin": [begin, begin],
            "malformed-current-frame": [begin, f"ACT4_VALUE {TOKEN} {NONCE}"],
            "missing-begin": [first],
            "wrong-index": [begin, frame("VALUE", "1 00000001")],
            "duplicate-index": [begin, first, first],
            "invalid-hex": [begin, frame("VALUE", "0 0123ABCG")],
            "premature-end": [begin, first, frame("END", "2")],
            "wrong-end-count": [begin, first, frame("VALUE", "1 00000002"), frame("END", "3")],
            "too-many-values": [begin, first, frame("VALUE", "1 00000002"), frame("VALUE", "2 00000003")],
        }
        for name, lines in cases.items():
            with self.subTest(name=name):
                collector = runner.GroupCollector(TOKEN, NONCE, "ADD", 2)
                with self.assertRaises(runner.RunError):
                    for line in lines:
                        collector.feed(line)
                self.assertFalse(collector.done)

    def test_overlong_complete_serial_line_is_rejected(self):
        chunks = deque([b"x" * 512] * 16 + [b"x\n"])
        connection = SimpleNamespace(read=lambda _: chunks.popleft() if chunks else b"")
        log = BytesIO()
        with self.assertRaises(runner.RunError):
            runner.SerialLines(connection, log).line(time.monotonic() + 1)
        self.assertEqual(log.getvalue(), b"x" * 8193 + b"\n")

    def test_group_timeout_preserves_received_row_without_completing(self):
        port = MockPort(lambda _: [])
        lines = deque([frame("BEGIN", "2"), frame("VALUE", "0 00000001")])
        reader = SimpleNamespace(line=lambda _: lines.popleft() if lines else None)
        rows = StringIO()
        with patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)):
            with self.assertRaisesRegex(runner.RunError, "1/2"):
                runner.run_group(port, reader, TOKEN, source_group(), 1, rows, "xiao")
        retained = [json.loads(line) for line in rows.getvalue().splitlines()]
        self.assertEqual(len(retained), 1)
        self.assertEqual(retained[0]["actual"], "0x00000001")
        self.assertEqual(retained[0]["index"], 0)
        self.assertEqual(port.writes, [f"RUN {NONCE} ADD\n".encode("ascii")])

    def test_handshake_rejects_wrong_scope(self):
        port = MockPort(lambda _: ["boot banner", f"ACT4_READY {TOKEN} 19 6709"])
        reader = runner.SerialLines(port, BytesIO())
        with self.assertRaisesRegex(runner.RunError, "identity/scope"):
            runner.handshake(port, reader, TOKEN, 19, 6710, timeout=0.2)
        self.assertEqual(port.writes, [b"HELLO\n"])


class ProcessTests(unittest.TestCase):
    def test_timeout_retains_command_evidence_after_stopping_tree(self):
        process = Mock(pid=100, returncode=-9)
        process.wait.side_effect = subprocess.TimeoutExpired(["mock-idf"], 1)
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()), patch.object(
            runner.subprocess, "Popen", return_value=process,
        ), patch.object(runner, "stop_process_tree") as stop:
            directory = Path(tmp)
            log = directory / "flash.log"
            with self.assertRaisesRegex(runner.RunError, "timed out"):
                runner.command(["mock-idf", "flash"], directory, log, 1)
            record = json.loads((directory / "flash.log.command.json").read_text())
        stop.assert_called_once_with(process)
        self.assertEqual(record["returncode"], -9)
        self.assertEqual(record["error"], "timeout")
        self.assertTrue(record["stopped_process_tree"])

    def test_windows_tree_stop_timeout_aborts_further_flashes(self):
        with patch.object(runner.os, "name", "nt"), patch.object(
            runner.shutil, "which", return_value="taskkill",
        ), patch.object(runner.subprocess, "run", side_effect=subprocess.TimeoutExpired(["taskkill"], 20)):
            with self.assertRaises(runner.InfrastructureAbort):
                runner.stop_process_tree(Mock(pid=100))


class ChipProbeTests(unittest.TestCase):
    def test_c6_probe_selects_base_mac_after_eui64_and_accepts_repeated_identity(self):
        output = ("MAC:                12:34:56:ff:fe:78:9a:bc\r\n"
                  "BASE MAC:           12:34:56:78:9A:BC\r\n"
                  "Base MAC:           12:34:56:78:9a:bc\r\n")
        with patch.object(runner, "command", return_value=output) as command:
            self.assertEqual(runner.probe_c6("COM4", Path("."), {"esptool_version": "5.6.0"}),
                             "12:34:56:78:9a:bc")
        self.assertEqual(command.call_args.args[0][-1], "read-mac")

    def test_c6_probe_accepts_legacy_six_byte_mac(self):
        with patch.object(runner, "command", return_value="MAC: 12:34:56:78:9a:bc\n") as command:
            self.assertEqual(runner.probe_c6("COM4", Path("."), {"esptool_version": "4.11.0"}),
                             "12:34:56:78:9a:bc")
        self.assertEqual(command.call_args.args[0][-1], "read_mac")

    def test_c6_probe_rejects_eui64_without_base_mac(self):
        with patch.object(runner, "command", return_value="MAC: 12:34:56:ff:fe:78:9a:bc\n"):
            with self.assertRaisesRegex(runner.RunError, "no MAC identity"):
                runner.probe_c6("COM4", Path("."), {"esptool_version": "5.6.0"})

    def test_c6_probe_rejects_conflicting_identities(self):
        for label in ("BASE MAC", "MAC"):
            with self.subTest(label=label), patch.object(
                runner, "command", return_value=f"{label}: 12:34:56:78:9a:bc\n{label}: 12:34:56:78:9a:bd\n",
            ):
                with self.assertRaisesRegex(runner.RunError, "conflicting MAC identities"):
                    runner.probe_c6("COM4", Path("."), {"esptool_version": "5.6.0"})


class RunReportTests(unittest.TestCase):
    def run_fixture(self, bad_stage=None, two_boards=False, lcd_option=None):
        group = source_group()
        tokens = {}
        flashed = {}
        command_calls = []

        def fake_command(argv, _cwd, log, _timeout):
            stage = argv[-1] if argv[-1] != "esp32c6" else "configure"
            project = Path(argv[argv.index("-C") + 1])
            command_calls.append(stage)
            if bad_stage == stage or (bad_stage == "lcd-build" and stage == "build" and project.name == "waveshare_lcd"):
                raise runner.RunError(f"fixture {stage} error")
            if stage == "build":
                c_source = (project / "main/replay.c").read_text()
                tokens[project] = re.search(r'build_token\[\] = "([0-9a-f]{32})"', c_source)[1]
                build = project / "build"
                build.mkdir()
                (build / "act4_native_replay.bin").write_bytes(b"fixture binary")
            if stage == "flash":
                port = argv[argv.index("-p") + 1]
                if two_boards and lcd_option is not False:
                    self.assertEqual((project / "main/lcd_progress.c").is_file(), port == "COM7")
                flashed[port] = tokens[project]
            Path(log).write_text(f"fixture {stage}\n")
            return ""

        def respond(text, port):
            result_token = flashed[port]
            if text == "HELLO":
                return [f"ACT4_READY {STALE if bad_stage == 'handshake' else result_token} 1 2"]
            if text.startswith("LCD"):
                self.assertEqual(port, "COM7")
                return []
            _run, nonce, operation = text.split()
            response = [frame("BEGIN", "2", result_token, nonce, operation),
                        frame("VALUE", "0 00000001", result_token, nonce, operation)]
            if bad_stage == "partial":
                return response + [frame("END", "2", result_token, nonce, operation)]
            actual = "00000003" if bad_stage == "mismatch" else "00000002"
            return response + [frame("VALUE", f"1 {actual}", result_token, nonce, operation),
                               frame("END", "2", result_token, nonce, operation)]

        def fixture_port(port):
            return {"port": port, "vid": 0x303A, "pid": 0x1001, "serial_number": f"fixture-{port}",
                    "location": f"1-{port[-1]}"}

        def fixture_mac(port, *_args):
            return "00:00:00:00:00:01" if port == "COM4" or bad_stage == "same-chip" else "00:00:00:00:00:02"

        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()), patch.multiple(
            runner,
            load_sources=lambda *_: [group], idf_environment=lambda: {"idf_entry": "fake-idf.py"},
            command=fake_command, port_record=fixture_port,
            probe_c6=fixture_mac, resolve_port=lambda record, **_: record["port"],
            open_serial=lambda port: MockPort(lambda text: respond(text, port)),
        ):
            boards = [("xiao", "COM4"), ("waveshare", "COM7")] if two_boards else [("xiao", "COM4")]
            args = SimpleNamespace(tests="ADD", source="unused", board=boards,
                                   output=tmp, build_timeout=1, flash_timeout=1, group_timeout=0.2,
                                   waveshare_lcd=lcd_option)
            code = runner.do_run(args)
            directory = next(Path(tmp).iterdir())
            report = json.loads((directory / "report.json").read_text())
            junit = ET.parse(directory / "junit.xml").getroot()
            vectors = []
            for label, _ in boards:
                path = directory / label / "vectors.jsonl"
                if path.is_file():
                    vectors.extend(path.read_text().splitlines())
        return code, report, junit, vectors, command_calls

    def test_success_reports_actual_rows_and_zero_error(self):
        code, report, junit, vectors, commands = self.run_fixture()
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["boards"][0]["groups"][0]["passed"], 2)
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(junit.findall(".//testcase")), 1)
        self.assertFalse(junit.findall(".//error"))
        self.assertEqual(commands, ["configure", "build", "flash"])

    def test_build_flash_and_handshake_errors_fail_junit(self):
        for stage in ("configure", "build", "flash", "handshake"):
            with self.subTest(stage=stage):
                code, report, junit, vectors, _ = self.run_fixture(stage)
                self.assertNotEqual(code, 0)
                self.assertNotEqual(report["status"], "PASS")
                self.assertEqual(vectors, [])
                self.assertTrue(junit.findall(".//error"), f"missing JUnit infrastructure error at {stage}")
                self.assertGreater(int(junit.get("errors", "0")), 0)

    def test_partial_protocol_error_keeps_evidence_and_fails_junit(self):
        code, report, junit, vectors, _ = self.run_fixture("partial")
        self.assertNotEqual(code, 0)
        group = report["boards"][0]["groups"][0]
        self.assertEqual((group["status"], group["received"], group["total"]), ("ERROR", 1, 2))
        self.assertEqual(len(vectors), 1)
        self.assertTrue(junit.findall(".//error"))

    def test_real_value_mismatch_is_failure_not_error(self):
        code, report, junit, vectors, _ = self.run_fixture("mismatch")
        self.assertNotEqual(code, 0)
        self.assertEqual(report["boards"][0]["groups"][0]["status"], "FAIL")
        self.assertEqual([json.loads(row)["status"] for row in vectors], ["PASS", "FAIL"])
        self.assertTrue(junit.findall(".//failure"))
        self.assertFalse(junit.findall(".//error"))

    def test_two_distinct_chips_get_the_correct_firmware_variants(self):
        code, report, junit, vectors, commands = self.run_fixture(two_boards=True)
        self.assertEqual(code, 0)
        self.assertEqual([board["status"] for board in report["boards"]], ["PASS", "PASS"])
        self.assertEqual([json.loads(line)["board"] for line in vectors], ["xiao", "xiao", "waveshare", "waveshare"])
        self.assertEqual(len(junit.findall(".//testcase")), 2)
        self.assertEqual(commands, ["configure", "build", "configure", "build", "flash", "flash"])
        self.assertEqual([board["firmware_variant"] for board in report["boards"]], ["serial", "waveshare_lcd"])
        self.assertEqual([board["waveshare_lcd"] for board in report["boards"]], [False, True])
        self.assertNotEqual(*(board["build_token"] for board in report["boards"]))
        self.assertEqual(set(report["firmware_variants"]), {"serial", "waveshare_lcd"})

    def test_explicit_lcd_disable_shares_serial_build(self):
        code, report, _, _, commands = self.run_fixture(two_boards=True, lcd_option=False)
        self.assertEqual(code, 0)
        self.assertEqual(commands, ["configure", "build", "flash", "flash"])
        self.assertEqual([board["firmware_variant"] for board in report["boards"]], ["serial", "serial"])
        self.assertEqual(*(board["build_token"] for board in report["boards"]))

    def test_bad_lcd_build_does_not_prevent_serial_board(self):
        code, report, junit, vectors, commands = self.run_fixture("lcd-build", two_boards=True)
        self.assertNotEqual(code, 0)
        self.assertEqual([board["status"] for board in report["boards"]], ["PASS", "ERROR"])
        self.assertEqual(report["firmware_variants"]["waveshare_lcd"]["status"], "ERROR")
        self.assertEqual([json.loads(line)["board"] for line in vectors], ["xiao", "xiao"])
        self.assertTrue(junit.findall(".//error"))
        self.assertEqual(commands, ["configure", "build", "configure", "build", "flash"])

    def test_duplicate_physical_chip_does_not_pass_as_second_board(self):
        code, report, junit, vectors, commands = self.run_fixture("same-chip", two_boards=True)
        self.assertNotEqual(code, 0)
        self.assertEqual([board["status"] for board in report["boards"]], ["PASS", "ERROR"])
        self.assertEqual([json.loads(line)["board"] for line in vectors], ["xiao", "xiao"])
        self.assertTrue(junit.findall(".//error"))
        self.assertEqual(commands, ["configure", "build", "configure", "build", "flash"])


if __name__ == "__main__":
    unittest.main()
