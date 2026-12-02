"""Generate an ESP-IDF ESP32-C6 application for native ACT4 vector replay."""

from pathlib import Path
import re
from string import Template

from source_vectors import SOURCE_OPERATIONS, SourceVectors


_HEX_TOKEN = re.compile(r"[0-9a-f]{32}")
_SAVED_REGISTERS = ("ra", "gp", "tp", *(f"s{i}" for i in range(12)))
_TIMING_SCRATCH_REGISTERS = (5, 6, 7, 28, 29)
_MAX_TIMING_REPEATS = 1_000_000

_PROJECT_CMAKE = """cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(act4_native_replay)
"""

_COMPONENT_CMAKE = """idf_component_register(SRCS "replay.c" "replay.S" INCLUDE_DIRS "." REQUIRES freertos)
"""

_LCD_COMPONENT_CMAKE = """idf_component_register(SRCS "replay.c" "replay.S" "lcd_progress.c"
    INCLUDE_DIRS "." PRIV_REQUIRES freertos esp_lcd esp_driver_spi esp_driver_gpio esp_driver_ledc)
"""

# Exact register replay temporarily uses x2 as an operand before restoring sp.
_SDKCONFIG = """CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y
CONFIG_ESP_CONSOLE_SECONDARY_NONE=y
CONFIG_ESPTOOLPY_FLASHMODE_DIO=y
CONFIG_ESPTOOLPY_FLASHSIZE_2MB=y
CONFIG_PARTITION_TABLE_SINGLE_APP=y
CONFIG_ESP_MAIN_TASK_STACK_SIZE=4096
CONFIG_ESP_SYSTEM_HW_STACK_GUARD=n
"""

_C_START = r'''#include <inttypes.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "sdkconfig.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#if !defined(CONFIG_IDF_TARGET_ESP32C6)
#error "Select esp32c6 as the ESP-IDF project target."
#endif

#define NONCE_LENGTH 32
#define LINE_CAPACITY 48

typedef struct {
    const char *name;
    unsigned count;
    void (*execute)(void);
} replay_group_t;

extern uint32_t act4_results[];
'''

_C_TIMING = Template(r'''
#if defined(CONFIG_PM_ENABLE) && CONFIG_PM_ENABLE
#error "Cycle timing requires dynamic power management to be disabled."
#endif

static const unsigned timing_repeats = $repeats;
static uint32_t cpu_hz;
extern uint32_t act4_cycles[];
extern uint32_t act4_measure_group(void (*execute)(void));

typedef struct {
    uint64_t sum;
    uint64_t sum_sq;
    uint32_t min;
    uint32_t max;
} cycle_moments_t;

typedef struct {
    cycle_moments_t cycles;
    uint32_t first_result;
    uint32_t first_cycles;
    unsigned changed;
} case_timing_t;

static case_timing_t case_timing[$max_cases];
static cycle_moments_t group_timing;
static uint32_t first_group_cycles;

static bool add_sample(cycle_moments_t *moments, uint32_t cycles)
{
    /* With at most 1,000,000 samples, the sum fits uint64_t even at UINT32_MAX.
       The square of one uint32_t fits as well, but its accumulated sum may not. */
    uint64_t square = (uint64_t)cycles * cycles;
    if (cycles == 0 || moments->sum_sq > UINT64_MAX - square) {
        return false;
    }
    moments->sum += cycles;
    moments->sum_sq += square;
    if (moments->min == 0 || cycles < moments->min) {
        moments->min = cycles;
    }
    if (cycles > moments->max) {
        moments->max = cycles;
    }
    return true;
}

static void report_sampling(const char *nonce, const char *operation, unsigned completed)
{
    printf("ACT4_PROGRESS %s %s %s %u %u\n", build_token, nonce, operation,
           completed, timing_repeats);
    fflush(stdout);
$lcd_sampling
}

static bool measure_group(const replay_group_t *group, const char *nonce)
{
    memset(case_timing, 0, group->count * sizeof(case_timing[0]));
    group_timing = (cycle_moments_t){0};
    const TickType_t progress_interval = pdMS_TO_TICKS(250) + 1;
    TickType_t last_progress = xTaskGetTickCount();
    for (unsigned repeat = 0; repeat < timing_repeats; ++repeat) {
        uint32_t group_cycles = act4_measure_group(group->execute);
        if (!add_sample(&group_timing, group_cycles)) {
            return false;
        }
        if (repeat == 0) {
            first_group_cycles = group_cycles;
        }
        for (unsigned i = 0; i < group->count; ++i) {
            case_timing_t *sample = &case_timing[i];
            if (!add_sample(&sample->cycles, act4_cycles[i])) {
                return false;
            }
            if (repeat == 0) {
                sample->first_result = act4_results[i];
                sample->first_cycles = act4_cycles[i];
            } else if (act4_results[i] != sample->first_result) {
                ++sample->changed;
            }
        }
        unsigned completed = repeat + 1;
        if (completed % 16 == 0) {
            TickType_t now = xTaskGetTickCount();
            if (completed < timing_repeats && now - last_progress >= progress_interval) {
                report_sampling(nonce, group->name, completed);
                last_progress = now;
            }
            vTaskDelay(1);
        }
    }
    return true;
}
''')

_C_TIMING_READY = r'''        if (esp_clk_tree_src_get_freq_hz(SOC_MOD_CLK_CPU, ESP_CLK_TREE_SRC_FREQ_PRECISION_CACHED,
                                        &cpu_hz) != ESP_OK) {
            cpu_hz = 0;
        }
        printf("ACT4_READY %s %u %u %u %" PRIu32 "\n",
               build_token, group_count, case_count, timing_repeats, cpu_hz);'''

_C_TIMING_EXECUTE = r'''        last_group = NULL;
        if (cpu_hz == 0 || !measure_group(group, last_nonce)) {
            printf("ACT4_TIMING_ERROR %s %s %s\n", build_token, last_nonce, operation);
            fflush(stdout);
            return;
        }'''

_C_TIMING_VALUE = r'''        const case_timing_t *sample = &case_timing[i];
        printf("ACT4_TIMING %s %s %s %u %u %" PRIu64 " %" PRIu64 " %" PRIu32
               " %" PRIu32 " %u %" PRIu32 "\n", build_token, last_nonce, operation, i, timing_repeats,
               sample->cycles.sum, sample->cycles.sum_sq, sample->cycles.min,
               sample->cycles.max, sample->changed, sample->first_cycles);
'''

_C_TIMING_GROUP = r'''    printf("ACT4_GROUP_TIMING %s %s %s %u %" PRIu64 " %" PRIu64 " %" PRIu32
           " %" PRIu32 " %" PRIu32 "\n", build_token, last_nonce, operation, timing_repeats,
           group_timing.sum, group_timing.sum_sq, group_timing.min, group_timing.max,
           first_group_cycles);
'''

_C_LCD_PROGRESS = r'''
/* Zero means unverified; a checked group stores its pass count plus one. */
static unsigned group_matches[sizeof(groups) / sizeof(groups[0])];
static unsigned groups_done;
static unsigned cases_passed;
static unsigned cases_failed;

static void show_progress(const char *status, const char *operation)
{
    lcd_progress_update(status, operation, groups_done, group_count,
                        cases_passed, cases_failed, case_count);
}

static void begin_progress(const replay_group_t *group, bool repeat)
{
    unsigned *matches = &group_matches[group - groups];
    if (!repeat && *matches != 0) {
        unsigned previous = *matches - 1;
        cases_passed -= previous;
        cases_failed -= group->count - previous;
        --groups_done;
        *matches = 0;
    }
    show_progress("RUNNING", group->name);
}

static bool handle_lcd_command(const char *line)
{
    if (strcmp(line, "LCD_ERROR") == 0) {
        show_progress("ERROR", last_group != NULL ? last_group->name : "");
        return true;
    }
    if (strncmp(line, "LCD ", 4) != 0) {
        return false;
    }
    const char *nonce = line + 4;
    if (last_group == NULL || strlen(nonce) <= NONCE_LENGTH + 1 ||
        nonce[NONCE_LENGTH] != ' ' || memcmp(nonce, last_nonce, NONCE_LENGTH) != 0) {
        return true;
    }
    unsigned passed = 0;
    for (const char *p = nonce + NONCE_LENGTH + 1; *p != '\0'; ++p) {
        if (*p < '0' || *p > '9') {
            return true;
        }
        unsigned digit = (unsigned)(*p - '0');
        if (digit > last_group->count || passed > (last_group->count - digit) / 10) {
            return true;
        }
        passed = passed * 10 + digit;
    }
    unsigned *matches = &group_matches[last_group - groups];
    if (*matches == 0) {
        *matches = passed + 1;
        ++groups_done;
        cases_passed += passed;
        cases_failed += last_group->count - passed;
    }
    const char *status = "RUNNING";
    if (groups_done == group_count) {
        status = cases_failed == 0 ? "PASS" : "FAIL";
    }
    show_progress(status, last_group->name);
    return true;
}
'''

_C_PROTOCOL = Template(r'''
static const replay_group_t *last_group;
static char last_nonce[NONCE_LENGTH + 1];
$lcd_helpers

static bool is_lower_hex(char c)
{
    return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
}

static void replay_line(const char *line)
{
    if (strcmp(line, "HELLO") == 0) {
$ready
        fflush(stdout);
        return;
    }
$lcd_command
    if (strncmp(line, "RUN ", 4) != 0) {
        return;
    }
    const char *nonce = line + 4;
    if (strlen(nonce) <= NONCE_LENGTH + 1 || nonce[NONCE_LENGTH] != ' ') {
        return;
    }
    for (unsigned i = 0; i < NONCE_LENGTH; ++i) {
        if (!is_lower_hex(nonce[i])) {
            return;
        }
    }
    const char *operation = nonce + NONCE_LENGTH + 1;
    const replay_group_t *group = NULL;
    for (unsigned i = 0; i < group_count; ++i) {
        if (strcmp(operation, groups[i].name) == 0) {
            group = &groups[i];
            break;
        }
    }
    if (group == NULL) {
        return;
    }
    bool repeat = last_group != NULL && memcmp(last_nonce, nonce, NONCE_LENGTH) == 0;
    if (repeat && last_group != group) {
        return;
    }

    memcpy(last_nonce, nonce, NONCE_LENGTH);
    printf("ACT4_BEGIN %s %s %s %u\n", build_token, last_nonce, operation, group->count);
    fflush(stdout);
$lcd_running
$sampling_start    if (!repeat) {
$execute
        last_group = group;
    }
$sampling_done    for (unsigned i = 0; i < group->count; ++i) {
        printf("ACT4_VALUE %s %s %s %u %08" PRIx32 "\n",
               build_token, last_nonce, operation, i, $value);
$timing_value        if ((i + 1) % 32 == 0) {
            fflush(stdout);
            vTaskDelay(1);
        }
    }
$timing_group    printf("ACT4_END %s %s %s %u\n", build_token, last_nonce, operation, group->count);
    fflush(stdout);
$lcd_verifying
}

void app_main(void)
{
    char line[LINE_CAPACITY];
    size_t length = 0;
    bool discard = false;
    bool saw_cr = false;
    setvbuf(stdin, NULL, _IONBF, 0);
    setvbuf(stdout, NULL, _IOLBF, 0);
$lcd_init

    for (;;) {
        int byte = getchar();
        if (byte == EOF) {
            // The ESP-IDF console may signal that no input is available yet.
            clearerr(stdin);
            vTaskDelay(1);
        } else if (byte == '\n') {
            if (!discard) {
                line[length] = '\0';
                replay_line(line);
            }
            length = 0;
            discard = false;
            saw_cr = false;
        } else if (byte == '\r' && !saw_cr) {
            saw_cr = true;
        } else if (!discard) {
            if (saw_cr || byte < 32 || byte > 126 || length == sizeof(line) - 1) {
                discard = true;
            } else {
                line[length++] = (char)byte;
            }
        }
    }
}
''')


def _write(path: Path, body: str) -> None:
    path.write_text(body, encoding="ascii", newline="\n")


def _c_source(sources: list[SourceVectors], build_token: str, waveshare_lcd: bool,
              timing_repeats: int) -> str:
    declarations = "".join(f"extern void act4_{source.operation.lower()}(void);\n" for source in sources)
    rows = "".join(
        f'    {{"{source.operation}", {len(source.vectors)}, act4_{source.operation.lower()}}},\n'
        for source in sources
    )
    total = sum(len(source.vectors) for source in sources)
    return (
        _C_START + ('#include "lcd_progress.h"\n' if waveshare_lcd else "")
        + ('#include "esp_clk_tree.h"\n' if timing_repeats else "") + declarations
        + f'\nstatic const char build_token[] = "{build_token}";\n'
        + f"static const unsigned group_count = {len(sources)};\n"
        + f"static const unsigned case_count = {total};\n"
        + "static const replay_group_t groups[] = {\n" + rows + "};\n"
        + (_C_TIMING.substitute(
               repeats=timing_repeats,
               max_cases=max(len(source.vectors) for source in sources),
               lcd_sampling="    lcd_progress_sampling(completed, timing_repeats);" if waveshare_lcd else "",
           )
           if timing_repeats else "")
        + _C_PROTOCOL.substitute(
            ready=_C_TIMING_READY if timing_repeats else
            r'        printf("ACT4_READY %s %u %u\n", build_token, group_count, case_count);',
            execute=_C_TIMING_EXECUTE if timing_repeats else "        group->execute();",
            sampling_start="    report_sampling(last_nonce, operation, 0);\n" if timing_repeats else "",
            sampling_done="    report_sampling(last_nonce, operation, timing_repeats);\n" if timing_repeats else "",
            value="case_timing[i].first_result" if timing_repeats else "act4_results[i]",
            timing_value=_C_TIMING_VALUE if timing_repeats else "",
            timing_group=_C_TIMING_GROUP if timing_repeats else "",
            lcd_helpers=_C_LCD_PROGRESS if waveshare_lcd else "",
            lcd_command="    if (handle_lcd_command(line)) {\n        return;\n    }" if waveshare_lcd else "",
            lcd_running="    begin_progress(group, repeat);" if waveshare_lcd else "",
            lcd_verifying='    show_progress("VERIFYING", operation);' if waveshare_lcd else "",
            lcd_init='    lcd_progress_init();\n    show_progress("READY", "");' if waveshare_lcd else "",
        )
    )


def _group_assembly(source: SourceVectors, timing: bool) -> list[str]:
    mnemonic = source.operation.lower()
    function = f"act4_{mnemonic}"
    lines = [
        f"// Original test: {source.source_path.name}",
        f"// Original test SHA-256: {source.source_sha256}",
        f".section .text.{function},\"ax\",@progbits",
        ".balign 4",
        f".global {function}",
        f".type {function}, @function",
        f"{function}:",
        "    addi sp, sp, -64",
        "    csrrci t1, mstatus, 8",
    ]
    lines.extend(f"    sw {register}, {4 * i}(sp)" for i, register in enumerate(_SAVED_REGISTERS))
    lines.extend(("    sw t1, 60(sp)", "    la t0, .Lsaved_stack", "    sw sp, 0(t0)"))

    # Each tested instruction may borrow any GPR, including sp, gp and tp.
    # All inputs are independently loaded and no test instruction branches.
    for index, vector in enumerate(source.vectors):
        lines.append(f"    # case {index}, upstream line {vector.source_line}")
        if vector.rs1:
            lines.append(f"    li x{vector.rs1}, 0x{vector.a:08x}")
        if vector.rs2 and vector.rs2 != vector.rs1:
            lines.append(f"    li x{vector.rs2}, 0x{vector.b:08x}")
        rhs = f"x{vector.rs2}" if vector.rs2 is not None else str(vector.immediate)
        instruction = f"    {mnemonic} x{vector.rd}, x{vector.rs1}, {rhs}"
        if timing:
            operands = {vector.rd, vector.rs1, vector.rs2}
            available = (register for register in _TIMING_SCRATCH_REGISTERS if register not in operands)
            start, elapsed = f"x{next(available)}", f"x{next(available)}"
            # The HP CPU's MPCCR (0x7e2) delta is modulo 2**32.
            # The raw sample includes the cost of the adjacent counter reads.
            lines.extend((f"    csrr {start}, 0x7e2", instruction, f"    csrr {elapsed}, 0x7e2",
                          f"    sub {elapsed}, {elapsed}, {start}",
                          f"    la {start}, act4_results + {index * 4}",
                          f"    sw x{vector.rd}, 0({start})",
                          f"    la {start}, act4_cycles + {index * 4}",
                          f"    sw {elapsed}, 0({start})"))
        else:
            scratch = "t1" if vector.rd == 5 else "t0"
            lines.extend((instruction, f"    la {scratch}, act4_results + {index * 4}",
                          f"    sw x{vector.rd}, 0({scratch})"))

    lines.extend(("    la t0, .Lsaved_stack", "    lw sp, 0(t0)"))
    lines.extend(f"    lw {register}, {4 * i}(sp)" for i, register in enumerate(_SAVED_REGISTERS))
    lines.extend(("    lw t1, 60(sp)", "    addi sp, sp, 64", "    andi t1, t1, 8",
                  "    csrs mstatus, t1", "    ret", f".size {function}, .-{function}", ""))
    return lines


_ASSEMBLY_MEASURE_GROUP = """.section .text.act4_measure_group,"ax",@progbits
.balign 4
.global act4_measure_group
.type act4_measure_group, @function
act4_measure_group:
    addi sp, sp, -32
    sw ra, 0(sp)
    sw s0, 4(sp)
    csrrci t0, mstatus, 8
    sw t0, 8(sp)
    // ESP32-C6 high-performance core: MPCER selects only clock cycles.
    csrrwi t0, 0x7e0, 1
    sw t0, 12(sp)
    // MPCMR enables the counter with wrapping (saturation disabled).
    csrrwi t0, 0x7e1, 1
    sw t0, 16(sp)
    csrr s0, 0x7e2
    jalr ra, 0(a0)
    csrr a0, 0x7e2
    sub a0, a0, s0
    lw t0, 12(sp)
    csrw 0x7e0, t0
    lw t0, 16(sp)
    csrw 0x7e1, t0
    lw t0, 8(sp)
    lw ra, 0(sp)
    lw s0, 4(sp)
    addi sp, sp, 32
    andi t0, t0, 8
    csrs mstatus, t0
    ret
.size act4_measure_group, .-act4_measure_group
"""


def _assembly(sources: list[SourceVectors], timing: bool) -> str:
    lines = [
        "// Test inputs derived from RISC-V Architectural Certification Tests.",
        "// Copyright (C) 2025 Harvey Mudd College & Oklahoma State University,",
        "// UET Lahore, Habib University. SPDX-License-Identifier: Apache-2.0",
        "// Changes: translate ALU test cases for the ESP-IDF serial replay application.",
        ".option push",
        ".option norvc",
        ".option norelax",
        ".option nopic",
        "",
    ]
    if timing:
        lines.append(_ASSEMBLY_MEASURE_GROUP)
    for source in sources:
        lines.extend(_group_assembly(source, timing))
    result_bytes = 4 * max(len(source.vectors) for source in sources)
    lines.extend((".option pop", ".section .bss.act4_results,\"aw\",@nobits", ".balign 4",
                  ".Lsaved_stack:", "    .space 4", ".global act4_results", ".type act4_results, @object",
                  "act4_results:", f"    .space {result_bytes}",
                  ".size act4_results, .-act4_results", ""))
    if timing:
        lines.extend((".global act4_cycles", ".type act4_cycles, @object", "act4_cycles:",
                      f"    .space {result_bytes}", ".size act4_cycles, .-act4_cycles", ""))
    return "\n".join(lines)


def generate_project(project_dir: Path, sources: list[SourceVectors], build_token: str,
                     *, waveshare_lcd: bool = False, timing_repeats: int = 0) -> None:
    """Write an ESP-IDF project for the supplied, already parsed ACT4 groups."""
    if _HEX_TOKEN.fullmatch(build_token) is None:
        raise ValueError("The build token must contain 32 lowercase hexadecimal characters.")
    if type(timing_repeats) is not int or not 0 <= timing_repeats <= _MAX_TIMING_REPEATS:
        raise ValueError(f"Timing repeats must be an integer from 0 through {_MAX_TIMING_REPEATS}.")
    if not sources:
        raise ValueError("At least one source group is required.")
    operations = set()
    for source in sources:
        if source.operation not in SOURCE_OPERATIONS or source.operation in operations:
            raise ValueError(f"Unsupported or duplicate source operation: {source.operation!r}")
        if not source.vectors:
            raise ValueError(f"Source operation has no test vectors: {source.operation}")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", source.source_path.name):
            raise ValueError(f"Invalid source basename: {source.source_path.name!r}")
        if not re.fullmatch(r"[0-9a-f]{64}", source.source_sha256):
            raise ValueError(f"Invalid SHA-256 for source operation: {source.operation}")
        operations.add(source.operation)

    project_dir = Path(project_dir)
    component_dir = project_dir / "main"
    component_dir.mkdir(parents=True, exist_ok=True)
    _write(project_dir / "CMakeLists.txt", _PROJECT_CMAKE)
    _write(project_dir / "sdkconfig.defaults", _SDKCONFIG + ("CONFIG_PM_ENABLE=n\n" if timing_repeats else ""))
    component_cmake = _LCD_COMPONENT_CMAKE if waveshare_lcd else _COMPONENT_CMAKE
    if timing_repeats:
        component_cmake = component_cmake.replace("freertos", "freertos esp_hw_support", 1)
    _write(component_dir / "CMakeLists.txt", component_cmake)
    _write(component_dir / "replay.c", _c_source(sources, build_token, waveshare_lcd, timing_repeats))
    _write(component_dir / "replay.S", _assembly(sources, bool(timing_repeats)))
    if waveshare_lcd:
        for name in ("lcd_progress.c", "lcd_progress.h"):
            _write(component_dir / name, Path(__file__).with_name(name).read_text(encoding="ascii"))
