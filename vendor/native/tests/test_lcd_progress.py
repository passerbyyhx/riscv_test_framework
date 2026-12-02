"""LCD must reflect host-verified results without changing the test protocol."""
from collections import deque
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import act4_dualboard as runner
from firmware_idf import generate_project
from source_vectors import SOURCE_SHA256, SourceVector, SourceVectors


TOKEN = "ac" * 16
NONCE = "21" * 16


def source_group(operation="ADD"):
    vectors = tuple(SourceVector(value, 0, value, 0, f"case_{index}",
                                 1, 2, 3, None, index + 5)
                    for index, value in enumerate((1, 2)))
    return SourceVectors(operation, Path(f"I-{operation.lower()}-00.S"),
                         SOURCE_SHA256[operation], vectors)


def frame(kind, tail, nonce=NONCE, token=TOKEN):
    return f"ACT4_{kind} {token} {nonce} ADD {tail}"


class Connection:
    def __init__(self, events, lcd_error=None, partial_lcd_write=False):
        self.events, self.writes = events, []
        self.lcd_error, self.partial_lcd_write = lcd_error, partial_lcd_write

    def write(self, data):
        self.writes.append(data)
        self.events.append(("write", data))
        if data.startswith(b"LCD "):
            if self.lcd_error:
                raise self.lcd_error
            if self.partial_lcd_write:
                return 0
        return len(data)

    def flush(self):
        return None


class HostLCDTests(unittest.TestCase):
    def collect(self, values=(1, 2), *, display=True, complete=True,
                lcd_error=None, partial_lcd_write=False, frames=None):
        events = []
        connection = Connection(events, lcd_error, partial_lcd_write)
        if frames is None:
            frames = [frame("BEGIN", "2")]
            frames += [frame("VALUE", f"{index} {value:08x}") for index, value in enumerate(values)]
            if complete:
                frames.append(frame("END", "2"))
        lines = deque(frames)

        def read_line(_deadline):
            line = lines.popleft() if lines else None
            events.append(("read", line))
            return line

        records, warnings = StringIO(), StringIO()
        with patch.object(runner.uuid, "uuid4", return_value=SimpleNamespace(hex=NONCE)), \
                redirect_stderr(warnings), redirect_stdout(StringIO()):
            result = runner.run_group(connection, SimpleNamespace(line=read_line), TOKEN,
                                      source_group(), 1, records, "waveshare",
                                      waveshare_lcd=display)
        return result, connection.writes, events, warnings.getvalue()

    def test_lcd_update_is_sent_only_after_complete_host_verified_results(self):
        result, writes, events, _ = self.collect()
        self.assertEqual((result["status"], result["passed"]), ("PASS", 2))
        self.assertEqual(writes, [f"\nRUN {NONCE} ADD\n".encode(), f"LCD {NONCE} 2\n".encode()])
        self.assertLess(events.index(("read", frame("END", "2"))),
                        events.index(("write", f"LCD {NONCE} 2\n".encode())))

    def test_actual_mismatch_is_not_displayed_as_full_pass(self):
        result, writes, _, _ = self.collect(values=(1, 0xFFFFFFFF))
        self.assertEqual((result["status"], result["passed"], result["failed"]), ("FAIL", 1, 1))
        self.assertEqual(writes[-1], f"LCD {NONCE} 1\n".encode())

    def test_default_path_emits_no_lcd_commands(self):
        result, writes, _, _ = self.collect(display=False)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(writes, [f"RUN {NONCE} ADD\n".encode()])

    def test_incomplete_group_never_sends_a_verified_lcd_count(self):
        writes = []
        original_write = Connection.write

        def record_write(connection, data):
            writes.append(data)
            return original_write(connection, data)

        with patch.object(Connection, "write", record_write):
            with self.assertRaises(runner.RunError):
                self.collect(values=(1,), complete=False)
        self.assertEqual(writes, [f"\nRUN {NONCE} ADD\n".encode()])

    def test_wrong_firmware_cannot_supply_a_display_pass(self):
        writes = []
        original_write = Connection.write

        def record_write(connection, data):
            writes.append(data)
            return original_write(connection, data)

        with patch.object(Connection, "write", record_write):
            with self.assertRaises(runner.RunError):
                self.collect(frames=[frame("BEGIN", "2", token="ff" * 16)])
        self.assertEqual(writes, [f"\nRUN {NONCE} ADD\n".encode()])

    def test_lcd_transport_failure_preserves_the_verified_test_verdict(self):
        result, writes, _, warnings = self.collect(lcd_error=OSError("LCD notification write failed"))
        self.assertEqual((result["status"], result["passed"]), ("PASS", 2))
        self.assertEqual(writes[-1], f"LCD {NONCE} 2\n".encode())
        self.assertTrue(warnings, "Optional LCD transport failure should be visible as a warning")

    def test_lcd_partial_write_does_not_reclassify_instruction_results(self):
        result, writes, _, warnings = self.collect(partial_lcd_write=True)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(writes[-1], f"LCD {NONCE} 2\n".encode())
        self.assertTrue(warnings, "A short LCD write should be reported")


class LCDSelectionTests(unittest.TestCase):
    def test_default_generated_project_has_no_lcd_driver_or_dependency(self):
        with TemporaryDirectory() as temporary:
            project = Path(temporary) / "default"
            generate_project(project, [source_group()], TOKEN)
            self.assertFalse((project / "main/lcd_progress.c").exists())
            self.assertFalse((project / "main/lcd_progress.h").exists())
            self.assertNotIn("lcd_progress", (project / "main/replay.c").read_text())
            self.assertNotIn("esp_lcd", (project / "main/CMakeLists.txt").read_text())

    def test_opt_in_generates_lcd_driver_and_keeps_native_test_frames(self):
        with TemporaryDirectory() as temporary:
            project = Path(temporary) / "lcd"
            generate_project(project, [source_group()], TOKEN, waveshare_lcd=True)
            self.assertTrue((project / "main/lcd_progress.c").is_file())
            self.assertTrue((project / "main/lcd_progress.h").is_file())
            source = (project / "main/replay.c").read_text()
            for name in ("ACT4_READY", "ACT4_BEGIN", "ACT4_VALUE", "ACT4_END"):
                self.assertIn(name, source)
            self.assertIn("lcd_progress", source)
            self.assertIn("esp_lcd", (project / "main/CMakeLists.txt").read_text())
            self.assertIn("CONFIG_ESP_SYSTEM_HW_STACK_GUARD=n",
                          (project / "sdkconfig.defaults").read_text())

    def test_prepare_accepts_explicit_lcd_opt_in_without_a_physical_port(self):
        with TemporaryDirectory() as temporary, patch.object(runner, "load_sources", return_value=[source_group()]), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            project = Path(temporary) / "lcd"
            result = runner.main(["prepare", "--tests", "ADD", "--project", str(project), "--waveshare-lcd"])
            self.assertEqual(result, 0)
            self.assertTrue((project / "main/lcd_progress.c").is_file())

    def test_explicit_lcd_requires_exact_waveshare_label_before_any_build(self):
        board_cases = [
            ["--board", "xiao=COM4"],
            ["--board", "waveshare2=COM6"],
            ["--board", "xiao=COM4", "--board", "waveshare2=COM6"],
        ]
        for boards in board_cases:
            with self.subTest(boards=boards), TemporaryDirectory() as temporary, \
                    patch.object(runner, "idf_environment") as environment, \
                    patch.object(runner, "command") as command, \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()) as errors:
                code = runner.main(["run", *boards, "--tests", "ADD", "--output", temporary,
                                    "--waveshare-lcd", "--timing-repeats", "0"])
                self.assertNotEqual(code, 0)
                self.assertIn("--waveshare-lcd requires --board waveshare=PORT.", errors.getvalue())
                environment.assert_not_called()
                command.assert_not_called()
                self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_explicit_lcd_accepts_mixed_run_and_matches_label_case_insensitively(self):
        with TemporaryDirectory() as temporary, \
                patch.object(runner, "load_sources", return_value=[source_group()]), \
                patch.object(runner, "idf_environment", side_effect=runner.RunError("stop before build")) as env, \
                patch.object(runner, "command") as command, \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = runner.main(["run", "--board", "xiao=COM4", "--board", "WAVESHARE=COM5",
                                  "--tests", "ADD", "--output", temporary, "--waveshare-lcd",
                                  "--timing-repeats", "0"])
            self.assertEqual(result, 1)
            env.assert_called_once_with()
            command.assert_not_called()
            report = json.loads((next(Path(temporary).iterdir()) / "report.json").read_text())
        self.assertEqual(report["error"], "stop before build")
        self.assertEqual([(b["board"], b["firmware_variant"], b["waveshare_lcd"]) for b in report["boards"]],
                         [("xiao", "serial", False), ("WAVESHARE", "waveshare_lcd", True)])


@unittest.skipUnless(shutil.which("cc"), "A C compiler is required for the console harness")
class FirmwareLCDProtocolTests(unittest.TestCase):
    """Compile the actual generated parser; stub only hardware and native ALU calls."""

    def execute_console(self, commands, operations=("ADD", "SUB"), timing_repeats=0):
        with TemporaryDirectory() as temporary:
            project = Path(temporary)
            generate_project(project, [source_group(op) for op in operations], TOKEN,
                             waveshare_lcd=True, timing_repeats=timing_repeats)
            (project / "freertos").mkdir()
            (project / "freertos/FreeRTOS.h").write_text(
                "typedef unsigned TickType_t;\n#define pdMS_TO_TICKS(ms) (ms)\n", encoding="ascii")
            (project / "freertos/task.h").write_text(
                "void vTaskDelay(unsigned ticks);\nTickType_t xTaskGetTickCount(void);\n", encoding="ascii")
            (project / "sdkconfig.h").write_text("#define CONFIG_IDF_TARGET_ESP32C6 1\n", encoding="ascii")
            (project / "esp_clk_tree.h").write_text(
                "#define SOC_MOD_CLK_CPU 1\n#define ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED 2\n"
                "#define ESP_OK 0\nint esp_clk_tree_src_get_freq_hz(int, int, uint32_t *);\n", encoding="ascii")
            harness = r'''#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <stdint.h>
#include "esp_clk_tree.h"
static const char input[] = ''' + json.dumps(commands) + r''';
static size_t input_position;
static unsigned add_calls, sub_calls;
static int board_getchar(void)
{
    if (input_position == sizeof(input) - 1) {
        fprintf(stderr, "CALLS %u %u\n", add_calls, sub_calls);
        exit(0);
    }
    return (unsigned char)input[input_position++];
}
#define getchar board_getchar
#include "main/replay.c"
#undef getchar
uint32_t act4_results[2];
uint32_t act4_cycles[2] = {4, 5};
static TickType_t now;
static bool measuring;
void act4_add(void) { ++add_calls; act4_results[0] = 1; act4_results[1] = 2; }
void act4_sub(void) { ++sub_calls; act4_results[0] = 9; act4_results[1] = 10; }
uint32_t act4_measure_group(void (*execute)(void))
{
    measuring = true;
    execute();
    measuring = false;
    return 100;
}
void vTaskDelay(unsigned ticks) { assert(!measuring); now += 100 * ticks; }
TickType_t xTaskGetTickCount(void) { assert(!measuring); return now; }
int esp_clk_tree_src_get_freq_hz(int source, int precision, uint32_t *hz)
{
    assert(source == SOC_MOD_CLK_CPU && precision == ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED);
    *hz = 160000000;
    return ESP_OK;
}
void lcd_progress_init(void) { fputs("LCD_INIT\n", stderr); }
void lcd_progress_sampling(unsigned completed, unsigned total)
{
    assert(!measuring);
    fprintf(stderr, "SAMPLING %u %u\n", completed, total);
}
void lcd_progress_update(const char *status, const char *operation,
                         unsigned done, unsigned groups_total,
                         unsigned passed, unsigned failed, unsigned total)
{
    assert(!measuring);
    fprintf(stderr, "SCREEN %s %s %u %u %u %u %u\n", status,
            operation[0] ? operation : "-", done, groups_total, passed, failed, total);
}
int main(void) { app_main(); return 1; }
'''
            harness_path = project / "harness.c"
            harness_path.write_text(harness, encoding="ascii")
            executable = project / "console_harness"
            built = subprocess.run([shutil.which("cc"), "-std=c11", "-Wall", "-Wextra", "-Werror",
                                    "-I", str(project), str(harness_path), "-o", str(executable)],
                                   capture_output=True, text=True, timeout=20)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            result = subprocess.run([str(executable)], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        screens = []
        for line in result.stderr.splitlines():
            if line.startswith("SCREEN "):
                fields = line.split()
                screens.append((fields[1], fields[2], *(int(field) for field in fields[3:])))
            elif line.startswith("SAMPLING "):
                screens.append(("SAMPLING", "-", *(int(field) for field in line.split()[1:])))
        calls = next(line for line in result.stderr.splitlines() if line.startswith("CALLS "))
        return result.stdout.splitlines(), screens, tuple(map(int, calls.split()[1:]))

    def test_ready_and_host_confirmed_success_use_distinct_states(self):
        second = "34" * 16
        serial, screens, calls = self.execute_console(
            f"HELLO\nRUN {NONCE} ADD\nLCD {NONCE} 2\n"
            f"RUN {second} SUB\nLCD {second} 2\n")
        self.assertEqual(serial[0], f"ACT4_READY {TOKEN} 2 4")
        self.assertEqual(screens, [
            ("READY", "-", 0, 2, 0, 0, 4),
            ("RUNNING", "ADD", 0, 2, 0, 0, 4),
            ("VERIFYING", "ADD", 0, 2, 0, 0, 4),
            ("RUNNING", "ADD", 1, 2, 2, 0, 4),
            ("RUNNING", "SUB", 1, 2, 2, 0, 4),
            ("VERIFYING", "SUB", 1, 2, 2, 0, 4),
            ("PASS", "SUB", 2, 2, 4, 0, 4),
        ])
        self.assertEqual(calls, (1, 1))
        self.assertEqual(len([line for line in serial if line.startswith("ACT4_VALUE ")]), 4)
        self.assertIn(f"ACT4_VALUE {TOKEN} {second} SUB 1 0000000a", serial)

    def test_execution_without_host_verification_never_displays_pass(self):
        serial, screens, calls = self.execute_console(f"RUN {NONCE} ADD\n", operations=("ADD",))
        self.assertEqual(screens[-1], ("VERIFYING", "ADD", 0, 1, 0, 0, 2))
        self.assertFalse(any(screen[0] == "PASS" for screen in screens))
        self.assertEqual(serial[-1], f"ACT4_END {TOKEN} {NONCE} ADD 2")
        self.assertEqual(calls, (1, 0))

    def test_sampling_heartbeat_and_lcd_do_not_verify_or_repeat_cached_execution(self):
        serial, screens, calls = self.execute_console(
            f"HELLO\nRUN {NONCE} ADD\nRUN {NONCE} ADD\nLCD {NONCE} 2\n",
            operations=("ADD",), timing_repeats=80)
        progress = [line for line in serial if line.startswith("ACT4_PROGRESS ")]
        self.assertEqual(progress, [f"ACT4_PROGRESS {TOKEN} {NONCE} ADD {completed} 80"
                                    for completed in (0, 64, 80, 0, 80)])
        self.assertEqual([screen for screen in screens if screen[0] == "SAMPLING"],
                         [("SAMPLING", "-", completed, 80) for completed in (0, 64, 80, 0, 80)])
        self.assertEqual([screen for screen in screens if screen[0] == "PASS"],
                         [("PASS", "ADD", 1, 1, 2, 0, 2)])
        self.assertEqual(screens[-1][0], "PASS")
        self.assertEqual(calls, (80, 0))

    def test_malformed_stale_or_premature_display_commands_are_ignored(self):
        invalid_counts = ("", "-1", "3", "1 extra", "99999999999999999999999999", "1.0")
        commands = f"LCD {NONCE} 2\nRUN {NONCE} ADD\n"
        commands += "".join(f"LCD {NONCE} {count}\n" for count in invalid_counts)
        commands += f"LCD {'ff' * 16} 2\nLCD {NONCE[:-1]} 2\n"
        _, screens, calls = self.execute_console(commands, operations=("ADD",))
        self.assertEqual(screens, [("READY", "-", 0, 1, 0, 0, 2),
                                   ("RUNNING", "ADD", 0, 1, 0, 0, 2),
                                   ("VERIFYING", "ADD", 0, 1, 0, 0, 2)])
        self.assertEqual(calls, (1, 0))

    def test_duplicate_nonce_replay_and_ack_do_not_execute_or_count_twice(self):
        serial, screens, calls = self.execute_console(
            f"RUN {NONCE} ADD\nLCD {NONCE} 2\nLCD {NONCE} 1\n"
            f"RUN {NONCE} ADD\nLCD {NONCE} 0\n", operations=("ADD",))
        self.assertEqual(calls, (1, 0))
        self.assertEqual(len([line for line in serial if line.startswith("ACT4_END ")]), 2)
        self.assertEqual(screens[-1], ("PASS", "ADD", 1, 1, 2, 0, 2))
        self.assertTrue(all(screen[2] <= 1 and screen[4] <= 2 for screen in screens))

    def test_new_nonce_revalidation_replaces_previous_group_verdict(self):
        second = "34" * 16
        _, screens, calls = self.execute_console(
            f"RUN {NONCE} ADD\nLCD {NONCE} 2\n"
            f"RUN {second} ADD\nLCD {NONCE} 2\nLCD {second} 0\nLCD {second} 2\n",
            operations=("ADD",))
        self.assertEqual(calls, (2, 0))
        self.assertEqual(screens, [
            ("READY", "-", 0, 1, 0, 0, 2),
            ("RUNNING", "ADD", 0, 1, 0, 0, 2),
            ("VERIFYING", "ADD", 0, 1, 0, 0, 2),
            ("PASS", "ADD", 1, 1, 2, 0, 2),
            ("RUNNING", "ADD", 0, 1, 0, 0, 2),
            ("VERIFYING", "ADD", 0, 1, 0, 0, 2),
            ("FAIL", "ADD", 1, 1, 0, 2, 2),
            ("FAIL", "ADD", 1, 1, 0, 2, 2),
        ])

    def test_host_mismatch_and_transport_error_preserve_confirmed_counters(self):
        second = "34" * 16
        _, screens, calls = self.execute_console(
            f"RUN {NONCE} ADD\nLCD {NONCE} 2\nRUN {second} SUB\n"
            f"LCD {second} 1\nLCD_ERROR\n")
        self.assertEqual(calls, (1, 1))
        self.assertEqual(screens[-2:], [("FAIL", "SUB", 2, 2, 3, 1, 4),
                                      ("ERROR", "SUB", 2, 2, 3, 1, 4)])

    def test_newline_prefix_recovers_after_a_partial_lcd_command(self):
        serial, screens, calls = self.execute_console(
            f"LCD {NONCE[:6]}\nRUN {NONCE} ADD\nLCD {NONCE} 2\n", operations=("ADD",))
        self.assertEqual(calls, (1, 0))
        self.assertEqual(screens[-1], ("PASS", "ADD", 1, 1, 2, 0, 2))
        self.assertEqual(serial[-1], f"ACT4_END {TOKEN} {NONCE} ADD 2")


if __name__ == "__main__":
    unittest.main()
