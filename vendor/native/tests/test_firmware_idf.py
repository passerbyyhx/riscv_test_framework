import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from firmware_idf import generate_project
from source_vectors import SOURCE_CASE_COUNTS, SOURCE_OPERATIONS, SOURCE_SHA256, SourceVector, SourceVectors


TOKEN = "a1" * 16
FIRST = "12" * 16
SECOND = "23" * 16


def source_group(operation, vectors):
    return SourceVectors(
        operation,
        Path("/some/path") / f"I-{operation.lower()}-00.S",
        SOURCE_SHA256[operation],
        tuple(vectors),
    )


def vector(rd=5, rs1=2, rs2=2, immediate=None):
    return SourceVector(0x80000001, 0x80000001, 0x74657374, 0, "sample", rd, rs1, rs2, immediate, 17)


class FirmwareGeneratorTests(unittest.TestCase):
    def test_all_group_sizes_and_provenance(self):
        immediate_ops = {"ADDI", "ANDI", "ORI", "XORI", "SLLI", "SRLI", "SRAI", "SLTI", "SLTIU"}
        sources = []
        for operation in SOURCE_OPERATIONS:
            example = vector(rs2=None, immediate=1) if operation in immediate_ops else vector()
            sources.append(source_group(operation, (example,) * SOURCE_CASE_COUNTS[operation]))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "idf"
            generate_project(project, sources, TOKEN)
            c = (project / "main/replay.c").read_text()
            assembly = (project / "main/replay.S").read_text()
            sdkconfig = (project / "sdkconfig.defaults").read_text()
        self.assertIn("group_count = 19", c)
        self.assertIn("case_count = 6710", c)
        self.assertEqual(assembly.count("# case "), 6710)
        self.assertNotIn("/some/path", assembly)
        self.assertIn("CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y", sdkconfig)
        self.assertIn("CONFIG_ESP_CONSOLE_SECONDARY_NONE=y", sdkconfig)
        self.assertIn("CONFIG_ESPTOOLPY_FLASHSIZE_2MB=y", sdkconfig)
        self.assertIn("CONFIG_ESP_SYSTEM_HW_STACK_GUARD=n", sdkconfig)
        for operation in SOURCE_OPERATIONS:
            function = f"act4_{operation.lower()}"
            self.assertIn(f'{{"{operation}", {SOURCE_CASE_COUNTS[operation]}, {function}}}', c)
            body = assembly.split(f"{function}:\n", 1)[1].split(f".size {function},", 1)[0]
            self.assertEqual(body.count("# case "), SOURCE_CASE_COUNTS[operation])
            self.assertEqual(len(re.findall(rf"^    {operation.lower()} x", body, re.M)), SOURCE_CASE_COUNTS[operation])
        self.assertIn("act4_results:\n    .space 1568", assembly)
        self.assertNotIn("74657374", assembly + c)

    def test_exact_register_aliases_stack_and_interrupt_restore(self):
        source = source_group("ADD", (vector(), vector(rd=2, rs1=0, rs2=3), vector(rd=0, rs1=4, rs2=0)))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            generate_project(project, [source], TOKEN)
            assembly = (project / "main/replay.S").read_text()
        self.assertIn(".option norvc\n.option norelax", assembly)
        self.assertIn("csrrci t1, mstatus, 8", assembly)
        for register, offset in (("ra", 0), ("gp", 4), ("tp", 8), ("s0", 12), ("s11", 56)):
            self.assertIn(f"sw {register}, {offset}(sp)", assembly)
            self.assertIn(f"lw {register}, {offset}(sp)", assembly)
        self.assertIn("li x2, 0x80000001\n    add x5, x2, x2\n    la t1, act4_results + 0\n    sw x5, 0(t1)", assembly)
        self.assertIn("add x2, x0, x3\n    la t0, act4_results + 4\n    sw x2, 0(t0)", assembly)
        self.assertIn("add x0, x4, x0\n    la t0, act4_results + 8\n    sw x0, 0(t0)", assembly)
        self.assertIn("lw sp, 0(t0)", assembly)
        self.assertIn("lw t1, 60(sp)\n    addi sp, sp, 64\n    andi t1, t1, 8\n    csrs mstatus, t1\n    ret", assembly)

    def test_validation_runs_before_writing_files(self):
        source = source_group("ADD", (vector(),))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            with self.assertRaises(ValueError):
                generate_project(project, [source], "bad-token")
            with self.assertRaises(ValueError):
                generate_project(project, [source, source], TOKEN)
            for repeats in (-1, 1_000_001, 1.5, True):
                with self.subTest(repeats=repeats), self.assertRaises(ValueError):
                    generate_project(project, [source], TOKEN, timing_repeats=repeats)
            self.assertFalse(project.exists())

    def test_timing_reads_adjacent_to_exact_register_instruction(self):
        source = source_group("ADD", (vector(rd=5, rs1=6, rs2=7), vector(rd=2, rs1=0, rs2=3)))
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            generate_project(project, [source], TOKEN, timing_repeats=1_000_000)
            assembly = (project / "main/replay.S").read_text()
            c = (project / "main/replay.c").read_text()
            sdkconfig = (project / "sdkconfig.defaults").read_text()
        self.assertIn("csrr x28, 0x7e2\n    add x5, x6, x7\n    csrr x29, 0x7e2", assembly)
        self.assertIn("csrr x5, 0x7e2\n    add x2, x0, x3\n    csrr x6, 0x7e2", assembly)
        self.assertIn("csrr s0, 0x7e2\n    jalr ra, 0(a0)\n    csrr a0, 0x7e2", assembly)
        for csr in ("0x7e0", "0x7e1"):
            self.assertIn(f"csrrwi t0, {csr}, 1", assembly)
            self.assertIn(f"csrw {csr}, t0", assembly)
        self.assertIn("act4_cycles:\n    .space 8", assembly)
        self.assertIn("timing_repeats = 1000000", c)
        self.assertIn("CONFIG_PM_ENABLE=n", sdkconfig)

    def run_timing_console(self, sources, repeats, harness):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            generate_project(project, sources, TOKEN, timing_repeats=repeats)
            freertos = project / "freertos"
            freertos.mkdir()
            (freertos / "FreeRTOS.h").write_text("typedef unsigned TickType_t;\n#define pdMS_TO_TICKS(ms) (ms)\n")
            (freertos / "task.h").write_text("void vTaskDelay(unsigned);\nTickType_t xTaskGetTickCount(void);\n")
            (project / "sdkconfig.h").write_text("#define CONFIG_IDF_TARGET_ESP32C6 1\n")
            (project / "esp_clk_tree.h").write_text(
                "#define SOC_MOD_CLK_CPU 1\n#define ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED 2\n"
                "#define ESP_OK 0\nint esp_clk_tree_src_get_freq_hz(int, int, uint32_t *);\n"
            )
            (project / "harness.c").write_text(harness)
            executable = project / "harness"
            compiled = subprocess.run(
                ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(project),
                 str(project / "harness.c"), "-o", str(executable)],
                capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            completed = subprocess.run([str(executable)], check=True, capture_output=True, text=True, timeout=5)
            return completed.stdout.splitlines()

    @unittest.skipUnless(shutil.which("cc"), "a host C compiler is required")
    def test_timing_protocol_aggregates_replays_and_rejects_invalid_samples(self):
        sources = [source_group("ADD", (vector(), vector())), source_group("SUB", (vector(),))]
        harness = f'''#include "main/replay.c"
uint32_t act4_results[2];
uint32_t act4_cycles[2];
static unsigned runs;
static bool clock_available = true;
int esp_clk_tree_src_get_freq_hz(int source, int precision, uint32_t *hz) {{
    if (!clock_available || source != SOC_MOD_CLK_CPU || precision != ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED) {{
        return -1;
    }}
    *hz = 160000000;
    return ESP_OK;
}}
void act4_add(void) {{
    ++runs;
    act4_results[0] = runs == 2 ? 2 : 1;
    act4_results[1] = 9;
    act4_cycles[0] = runs + 2;
    act4_cycles[1] = 50000;
}}
void act4_sub(void) {{ act4_cycles[0] = UINT32_MAX; }}
uint32_t act4_measure_group(void (*execute)(void)) {{
    execute();
    return runs + 99;
}}
void vTaskDelay(unsigned ticks) {{ (void)ticks; }}
TickType_t xTaskGetTickCount(void) {{ return 0; }}
int main(void) {{
    replay_line("HELLO");
    replay_line("RUN {FIRST} ADD");
    replay_line("RUN {FIRST} ADD");
    if (runs != 3) {{
        return 1;
    }}
    replay_line("RUN {SECOND} SUB");
    replay_line("RUN {SECOND} SUB");
    clock_available = false;
    replay_line("HELLO");
    replay_line("RUN {FIRST} ADD");
    return 0;
}}
'''
        output = self.run_timing_console(sources, 3, harness)
        first = [
            f"ACT4_BEGIN {TOKEN} {FIRST} ADD 2",
            f"ACT4_PROGRESS {TOKEN} {FIRST} ADD 0 3",
            f"ACT4_PROGRESS {TOKEN} {FIRST} ADD 3 3",
            f"ACT4_VALUE {TOKEN} {FIRST} ADD 0 00000001",
            f"ACT4_TIMING {TOKEN} {FIRST} ADD 0 3 12 50 3 5 1 3",
            f"ACT4_VALUE {TOKEN} {FIRST} ADD 1 00000009",
            f"ACT4_TIMING {TOKEN} {FIRST} ADD 1 3 150000 7500000000 50000 50000 0 50000",
            f"ACT4_GROUP_TIMING {TOKEN} {FIRST} ADD 3 303 30605 100 102 100",
            f"ACT4_END {TOKEN} {FIRST} ADD 2",
        ]
        invalid = [f"ACT4_BEGIN {TOKEN} {SECOND} SUB 1", f"ACT4_PROGRESS {TOKEN} {SECOND} SUB 0 3",
                   f"ACT4_TIMING_ERROR {TOKEN} {SECOND} SUB"]
        self.assertEqual(output, [
            f"ACT4_READY {TOKEN} 2 3 3 160000000", *first, *first, *invalid, *invalid,
            f"ACT4_READY {TOKEN} 2 3 3 0", f"ACT4_BEGIN {TOKEN} {FIRST} ADD 2",
            f"ACT4_PROGRESS {TOKEN} {FIRST} ADD 0 3", f"ACT4_TIMING_ERROR {TOKEN} {FIRST} ADD",
        ])

    @unittest.skipUnless(shutil.which("cc"), "a host C compiler is required")
    def test_generated_console_executes_all_ten_thousand_samples(self):
        repeats = 10_000
        harness = f'''#include "main/replay.c"
uint32_t act4_results[1];
uint32_t act4_cycles[1];
static unsigned runs;
static TickType_t ticks;
int esp_clk_tree_src_get_freq_hz(int source, int precision, uint32_t *hz) {{
    (void)source;
    (void)precision;
    *hz = 160000000;
    return ESP_OK;
}}
void act4_add(void) {{
    act4_results[0] = 42;
    act4_cycles[0] = runs == 0 ? 67 : 7;
    ++runs;
}}
uint32_t act4_measure_group(void (*execute)(void)) {{
    execute();
    return runs == 1 ? 6000 : 500;
}}
void vTaskDelay(unsigned wait) {{ ticks += wait; }}
TickType_t xTaskGetTickCount(void) {{ return ticks; }}
int main(void) {{
    replay_line("HELLO");
    replay_line("RUN {FIRST} ADD");
    return runs == {repeats} && ticks == {repeats // 16} ? 0 : 1;
}}
'''
        lines = self.run_timing_console([source_group("ADD", (vector(),))], repeats, harness)
        self.assertEqual(lines[:2], [f"ACT4_READY {TOKEN} 1 1 {repeats} 160000000",
                                     f"ACT4_BEGIN {TOKEN} {FIRST} ADD 1"])
        self.assertEqual(lines[2:-4], [
            f"ACT4_PROGRESS {TOKEN} {FIRST} ADD {done} {repeats}" for done in (0, 4032, 8048, repeats)
        ])
        self.assertEqual(lines[-4:], [
            f"ACT4_VALUE {TOKEN} {FIRST} ADD 0 0000002a",
            f"ACT4_TIMING {TOKEN} {FIRST} ADD 0 {repeats} 70060 494440 7 67 0 67",
            f"ACT4_GROUP_TIMING {TOKEN} {FIRST} ADD {repeats} 5005500 2535750000 500 6000 6000",
            f"ACT4_END {TOKEN} {FIRST} ADD 1",
        ])

    @unittest.skipUnless(shutil.which("cc"), "a host C compiler is required")
    def test_c_console_protocol_including_retry(self):
        sources = [source_group("ADD", (vector(),)), source_group("SUB", (vector(),))]
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            generate_project(project, sources, TOKEN)
            freertos = project / "freertos"
            freertos.mkdir()
            (freertos / "FreeRTOS.h").touch()
            (freertos / "task.h").write_text("void vTaskDelay(unsigned);\n")
            (project / "sdkconfig.h").write_text("#define CONFIG_IDF_TARGET_ESP32C6 1\n")
            payloads = (
                "HELLO\r\n",
                "HELLO" + ("X" * 60) + "\n",
                f"RUN {'A' * 32} ADD\n",
                "HE\rLLO\n",
                f"RUN {FIRST} ADD\n",
                f"RUN {FIRST} ADD\r\n",
                f"RUN {FIRST} SUB\n",
                f"RUN {SECOND} ADD EXTRA\n",
                f"RUN {SECOND} SUB\n",
            )
            literals = "\n".join(json.dumps(line) for line in payloads)
            harness = f'''#include <stdio.h>
#include <stdlib.h>
static const unsigned char input[] =
{literals};
static size_t pos;
static int board_getchar(void) {{
    if (pos == sizeof(input) - 1) {{
        exit(0);
    }}
    return input[pos++];
}}
#define getchar board_getchar
#include "main/replay.c"
#undef getchar
uint32_t act4_results[1];
static uint32_t executions;
void act4_add(void) {{ act4_results[0] = UINT32_C(0xfffffff0) + ++executions; }}
void act4_sub(void) {{ act4_results[0] = UINT32_C(0x80000000) + ++executions; }}
void vTaskDelay(unsigned ticks) {{ (void)ticks; }}
int main(void) {{ app_main(); return 1; }}
'''
            (project / "harness.c").write_text(harness)
            executable = project / "harness"
            subprocess.run(
                ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(project),
                 str(project / "harness.c"), "-o", str(executable)],
                check=True, capture_output=True, text=True,
            )
            completed = subprocess.run([str(executable)], check=True, capture_output=True, text=True, timeout=5)
        first = [
            f"ACT4_BEGIN {TOKEN} {FIRST} ADD 1",
            f"ACT4_VALUE {TOKEN} {FIRST} ADD 0 fffffff1",
            f"ACT4_END {TOKEN} {FIRST} ADD 1",
        ]
        self.assertEqual(completed.stdout.splitlines(), [
            f"ACT4_READY {TOKEN} 2 2", *first, *first,
            f"ACT4_BEGIN {TOKEN} {SECOND} SUB 1",
            f"ACT4_VALUE {TOKEN} {SECOND} SUB 0 80000002",
            f"ACT4_END {TOKEN} {SECOND} SUB 1",
        ])


if __name__ == "__main__":
    unittest.main()
