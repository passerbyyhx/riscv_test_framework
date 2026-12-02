# ACT4-derived timing on XIAO and Waveshare ESP32-C6

Version 3.1.0 runs the same pinned integer test cases on the Seeed Studio XIAO ESP32C6 and Waveshare ESP32-C6-LCD-1.47. It builds and flashes ESP-IDF firmware, compares native instruction results with an independent Python model, and creates a short portrait PDF plus an offline HTML report.

**The default is 10,000 measured executions of each individual case on each board.** Each case has its own mean, sample standard deviation, minimum and maximum. Timings from different cases or boards are never pooled to produce a case mean or SD.

## Quick start on Windows

Extract the complete ZIP into a new folder. Keep all modules and the `sources` directory together. Open **ESP-IDF PowerShell** with ESP32-C6 support (ESP-IDF 5.4 or newer); use its activated Python environment.

```powershell
python -m pip install -r requirements.txt
python .\act4_dualboard.py doctor
python .\act4_dualboard.py ports
python .\act4_dualboard.py run --board xiao=COM4 --board waveshare=COM5 --tests all
```

The last command uses 10,000 samples per case. Replace COM4 and COM5 with the verified port assignments. Both boards use their native USB Serial/JTAG connection and a data cable. Close other serial monitors before running.

The runner automatically enables the display on the Waveshare ESP32-C6-LCD-1.47. It builds a serial-only image for XIAO and a separate LCD image for Waveshare, then runs the boards sequentially. Two firmware variants require two configure/build stages. The LCD image is not flashed to XIAO. The supported display is the non-touch 172 x 320 Waveshare ESP32-C6-LCD-1.47; other models need their own pin and panel configuration.

**Running flashes test firmware and replaces the application currently on each selected board.** `doctor`, `list`, `ports`, `prepare`, and `report` do not flash a board. Arduino is unnecessary.

For a shorter smoke run:

```powershell
python .\act4_dualboard.py run --board xiao=COM4 --board waveshare=COM5 --tests ADD --timing-repeats 10
```

If a board does not enumerate, hold BOOT, press and release RST, then release BOOT. If it stays in download mode after flashing, press RST. Use `ports` again to verify the active COM ports.

## Repetition count and the statistical unit

`--timing-repeats N` accepts 1 through 1,000,000. The default is 10,000. Zero selects correctness-only execution without timing. With N=1, sample SD is unavailable because its denominator is N-1.

```powershell
python .\act4_dualboard.py run --board xiao=COM4 --board waveshare=COM5 --tests all --timing-repeats 10000
python .\act4_dualboard.py run --board xiao=COM4 --board waveshare=COM5 --tests all --timing-repeats 250
python .\act4_dualboard.py run --board xiao=COM4 --board waveshare=COM5 --tests all --timing-repeats 1
```

A case is identified by **board + instruction group + case index + source case ID**. It fixes the instruction, register choices, operands and expected result. For example, ADD case 133 tests `1 + 1 = 2`. At N=10,000, that exact case supplies 10,000 observations to its own mean and SD. A different ADD case has separate observations and separate statistics.

The firmware schedules a complete group on each repetition. For ADD, one pass executes 392 different cases and records an individual timing for each. Repeating that pass N times therefore gives every ADD case N samples. This scheduling does not mix the case statistics. Reports display individual-case timing statistics; group timing intervals retained in raw diagnostic records are not presented as individual-case latency.

| Full-suite quantity | Per board | Both boards |
| --- | ---: | ---: |
| Instruction groups | 19 | 38 board-group pairs |
| Distinct cases | 6,710 | 13,420 board-case pairs |
| Case executions at N=100 | 671,000 | 1,342,000 |
| Case executions at N=10,000 | 67,100,000 | 134,200,000 |

PASS counts refer to distinct cases, not the number of repetitions. A case passes only when its first result matches the independent host model and every later result matches the first. Missing samples, invalid protocol identity, overflow or changed results prevent a PASS.

## Timing meaning and SD greater than mean

Each individual observation uses two reads of the ESP32-C6 high-performance CPU performance counter around the exact tested instruction. The recorded interval includes counter-read and instruction-fetch effects. It is an instrumented execution interval, not an isolated architectural instruction latency. The board reports its actual CPU clock for conversion from cycles to nanoseconds.

For the same case's cycle observations x1 through xN:

- Mean = sum(x) / N.
- Sample variance = [N * sum(x squared) - sum(x) squared] / [N * (N - 1)].
- Sample SD = square root of the sample variance.

Integer sums and squared sums are retained. The host evaluates the variance numerator with exact Python integer arithmetic before taking a square root. Firmware uses checked 64-bit accumulators and reports an error instead of accepting overflow.

SD describes variation among observations. It is not the standard error of the mean, and it is not required to be smaller than the mean. In the historical 100-repeat run, ADD case 133 has moments equivalent to 99 observations of 2 cycles and one observation of 64 cycles: mean 2.62 cycles and sample SD 6.20 cycles. At 160 MHz, those are 16.375 ns and 38.75 ns. This is a single case's distribution, not a mix of different cases.

The primary statistics include **all N measured observations**, including the first and any slow samples. Version 3.1 also retains each case's first observation and provides a separate **subsequent N-1 observations** diagnostic. This helps investigate startup effects; it does not prove that the remaining observations are warmed up or that all outliers occur first. Historical v3.0 case records do not retain sample order, so their first/subsequent case diagnostics are unavailable. Increasing N does not guarantee SD below mean.

Espressif documents that flash-cache behavior can substantially affect short microbenchmarks. That is a plausible contributor, not a demonstrated cause for every slow sample here. No samples are silently removed. The compact records contain moments and the first sample, not the complete sample sequence; they cannot support exact medians, percentiles or histograms.

Serial progress, LCD drawing and moment accumulation run outside the measured assembly intervals. They can still indirectly affect the next interval through cache state. LCD-enabled and serial-only firmware also have different binary layouts. Use `--no-waveshare-lcd` when a serial-only comparison is desired, and retain that configuration with the results.

## Progress and display

- Configuration and commands show current activity and elapsed time. Build progress uses real Ninja completed/total counts when available; stages without a known denominator do not invent a percentage.
- The host shows each board's current instruction group, completed repetitions and result-validation progress. Complete logs are retained even when progress is shown in place.
- The Waveshare LCD shows sampling progress while a group runs. PASS and FAIL counts remain based on the host's completed comparisons.
- `--waveshare-lcd` remains accepted, including dual-board runs. `--no-waveshare-lcd` explicitly disables the Waveshare display.
- `--group-timeout` sets a hard per-group deadline in seconds; its default scales with the repeat count. `--group-idle-timeout` controls the maximum silence between accepted current-run frames. Build and flash deadlines remain configurable with `--build-timeout` and `--flash-timeout`.

## Reports

Every run creates a unique directory under `results/`. Add `--output C:\act4_results` to choose another root.

| File | Purpose |
| --- | --- |
| `timing_report.pdf` | Short portrait overview: configuration, coverage, pass/fail counts and host durations. No full case appendix or mixed-case mean/SD table. |
| `timing_report.html` | Offline searchable, paginated case table. Each row shows that case's actual sample count, mean and sample SD. Use **Detail** for operands, registers, expected/actual results, minimum/maximum and first/subsequent diagnostics. |
| `report.json`, `report.md`, `junit.xml` | Settings, phase durations, outcomes and machine-readable status. |
| `vectors.csv`, `<board>/vectors.jsonl` | Full collected per-case records, integer timing moments and sample counts. |
| `<board>/serial.log`, `probe.log`, `flash.log` | Raw evidence for each physical board. |
| Firmware project(s), configure/build logs, source manifests | Generated firmware, build evidence and pinned source identity. |

**Host elapsed time** includes source verification, configuration, compilation, flashing, serial replay and comparison. It ends before final PDF/HTML rendering. Per-board replay time includes protocol traffic and host work; it is not the mean execution time of one case. A single observed full-run duration has no mean or SD across repeated full runs.

The PDF intentionally omits per-case timing details. Open the HTML and select a board and instruction, search for `I_add_cg_cr_rs1_rs2_edges_rs1val_0x1_rs2val_0x1`, then choose **Detail** for ADD case **133** (zero-based index). Its sample count is taken from the saved data, not from the current software default.

Existing v3.0/v3.0.1 runs can be rendered with the new layout without rerunning the boards:

```powershell
$runDir = '.\results\YOUR_SAVED_RUN'
python .\act4_dualboard.py report --run-dir $runDir
```

This regenerates report presentation from the saved evidence. An old N=100 run remains N=100; it does not become a new 10,000-repeat measurement. Keep a copy of the old report files if their prior presentation is needed.

Infrastructure failures preserve partial evidence and leave unrun groups visible. A healthy second board can continue independently. A nonzero exit code signals a failed/incomplete run or a report-generation failure.

## Coverage and provenance

`--tests all` selects 19 groups and 6,710 vectors per board from RISC-V Architectural Certification Tests revision `6e6e76cf3e83e96c91aaa40e251b246eaa41d7d6`. All original source files are included and verified by SHA-256 before building.

| Groups | Cases in each group |
| --- | ---: |
| ADD, SUB, AND, OR, XOR, SLL, SRL, SRA | 392 |
| SLT, SLTU | 388 |
| ADDI, ANDI, ORI, XORI | 368 |
| SLLI, SRLI, SRAI | 198 |
| SLTI, SLTIU | 366 |

The replay preserves instruction/register aliases, x0 behavior and immediate operands. ESP-IDF provides startup and collection. This selected integer coverage does not represent complete RV32I coverage or full ACT4 certification.

To generate firmware without building or flashing:

```powershell
python .\act4_dualboard.py prepare --tests all --timing-repeats 10000 --project C:\act4_generated
```

## Validation and references

See `VALIDATION.md` for the exact development checks and historical physical evidence. The historical v3.0.0 serial-only run passed 6,710 cases at 100 repeats on each physical board. Version 3.1.0 changes firmware/progress/reporting and needs a new physical run; those historical results do not validate its 10,000-repeat LCD execution.

```powershell
python -m unittest discover -s tests -v
```

- [Pinned source revision](https://github.com/riscv/riscv-arch-test/tree/6e6e76cf3e83e96c91aaa40e251b246eaa41d7d6)
- [ESP-IDF Windows setup](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/get-started/windows-setup.html)
- [ESP32-C6 execution-speed measurement](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32c6/api-guides/performance/speed.html)
- [ESP32-C6 Technical Reference Manual](https://documentation.espressif.com/esp32-c6_technical_reference_manual_en.pdf)
- [Waveshare ESP32-C6-LCD-1.47](https://docs.waveshare.com/ESP32-C6-LCD-1.47)

Original upstream notices are retained; see `COPYING.APACHE` for the Apache 2.0 license.
