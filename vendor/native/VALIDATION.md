# Validation of v3.1.0

## Development checks completed

- The full Python unittest suite reported 68 checks: 67 passed and one optional native emulator class skipped because Unicorn/pyelftools and a GNU RISC-V toolchain were unavailable in this environment.
- The generated C console compiled with host GCC. A test executed 10,000 actual loop callbacks with stubbed ALU/counter values, checked 625 watchdog yields, monotonic progress through the final sample, correct first-sample retention, exact all-N sums/squared sums, unchanged results and complete END framing. Separate cases reject zero counter samples and squared-sum overflow.
- Full 19-group timed assembly assembled as ELF32 RV32 with LLVM. Its SHA-256 is `60a4042643b144617a80cb3b5a9d0d8bd76576ad792e6e16fff2bba9d4c55106`, identical to the assembly retained in the historical physical run. The native instruction sequence was not changed by the progress work.
- The LCD C renderer compiled with host ESP-IDF stubs. The `SAMPLES 1000000/1000000` strip fit the panel, left surrounding pixels unchanged, cleared during validation and disabled later transfers after a simulated DMA timeout. These are renderer/protocol tests, not a physical screen observation.
- The full two-board orchestration was exercised through simulated serial input for all 19 groups and 6,710 distinct cases per board, with N=10,000 final moments for every case. Separate firmware tokens, variant selection, LCD commands, record counts, first/subsequent statistics and report creation were checked. This feeds simulated moments; it does not execute 134,200,000 native instructions. An N=1 Waveshare LCD smoke also passed.
- Live progress tests used a real spawned child that emitted Ninja lines; measured progress bars and final status were checked alongside complete raw log preservation. Protocol tests reject stale/wrong/count-invalid progress and check idle/hard deadlines, incomplete results and failure isolation.
- For all 5,460 integer sample sequences of lengths 1 through 6 with values 1 through 4, primary and subsequent statistics matched Python's statistics functions. Additional tests cover the 100 / 10,000 / 1,000,000 one-outlier case, invalid first samples and N=1.
- The current parser replayed the historical hardware serial logs: 38 groups and 13,420 case records retained their exact primary sample counts and statistics. The regenerated HTML preserves those measurements and their N=100 scope, including exact moment strings.
- PDF summary tests cover a complete historical run and partial/mixed-count records. The actual historical report regenerated as one portrait A4 page and was rendered and visually checked. No per-case appendix or group Mean/SD table remains.
- Offline HTML interactions were exercised in a Node DOM fixture for filters, pagination, Detail, safe escaping, first/subsequent diagnostics and large counter strings. The actual 13,420-case report was checked for ADD case 133 on both boards. A separate Chromium visual launch could not run in the host environment; these HTML checks are functional DOM checks, not a completed browser visual inspection.

## Physical validation still required for this version

No complete v3.1.0 ESP-IDF application link/flash or physical 10,000-repeat run was performed here. The old v3.0.0 build and hardware results below validate the previous serial-only firmware. They do not establish new LCD appearance, target timing values or end-to-end duration. The package contains source and regenerates firmware in the user's ESP-IDF environment.

Increasing the sample count does not guarantee a small SD. Inclusive all-N statistics remain the primary result. LCD/progress work occurs outside the timing window but may indirectly change cache state and later observations. A first/subsequent split is a diagnostic, not proof of a cache cause or a guaranteed warmed-up interval.

# Historical validation of v3.0.1

- The Python test runner reports 53 tests with one optional Unicorn/pyelftools class skipped. New probe regression cases cover EUI-64 plus BASE MAC, complete legacy six-byte MAC values, EUI-64-only rejection, and ambiguous identities.
- The revised parser also read the two actual `probe.log` files from run `20261110T030406Z-12a32522` and returned base addresses matching their separate USB serial identities. This host-only change leaves the measured timing firmware unchanged.

## Physical timing evidence: v3.0.0, 2026-11-10 UTC

- Original evidence: `20261110T030406Z-12a32522.zip`, 38,112,181 bytes, SHA-256 `233550e2ea19bceb84973de0cc9176d559d6c93925efcf4abcf49ef70316edb6`. The archive retains the ESP-IDF project, build products, flash/probe/serial logs, raw records, and reports.
- ESP-IDF v6.1 completed configuration, application linking, and flashing on physical XIAO and Waveshare ESP32-C6 boards. Each board passed 19 groups and 6,710 cases at 100 samples per case, with zero changed repeat results. The run used serial-only firmware and a reported 160 MHz CPU clock.
- All 13,420 case records and 38 group records were checked. Means and sample standard deviations were recomputed from exact integer sums and squared sums with denominator n - 1. The PDF and embedded HTML data agree with the original records at displayed precision.
- All retained firmware-source hashes and binary hashes/sizes match the run summary. Generated source was reproduced from the v3.0.0 package. The 6,710 instruction encodings in the linked ELF match the pinned test operands and are bracketed by the intended counter reads; the corresponding ELF code occurs in the flashed image.
- Host elapsed time was 247.5492262 seconds before final report generation, including shared configure/build and both boards. These are observations from one run, not a repeated benchmark of total host elapsed time.
- Every group's first sample was its maximum. The statistics intentionally include the first sample; they do not isolate warmed-up instruction latency. Both boards returned identical target cycle aggregates in this run. All timings retain counter-read and instruction-fetch effects.
- The original `chip_mac` fields contain truncated EUI-64 prefixes due to the v3.0.0 parser bug. Probe/flash logs and independent USB serial identities identify XIAO as `[REDACTED_XIAO_MAC]` and Waveshare as `[REDACTED_WAVESHARE_MAC]`. Device identifiers are redacted in this public document. The distinct chips and firmware/nonce checks establish that the two results were collected separately. Original evidence has not been modified.
- This evidence supersedes the pre-release statement below that full v3 linking/flashing was pending for serial-only mode. Physical timing validation with the Waveshare LCD remains pending.

## Historical pre-release validation

# Validation of v3.0.0 timing mode

- Python regression tests exercised legacy correctness, LCD protocol, timing framing, integer-moment variance, missing timing, result changes during repeated execution, and CLI defaults/overrides. The test runner reported 49 tests and one skip for the optional Unicorn toolchain.
- Both complete generated timing firmware variants assembled as RV32 objects. No complete ESP-IDF application link or flash was performed for this version here. The older ESP-IDF and physical-board results below are v2 baseline evidence.
- A host C firmware harness with simulated counter samples verified the timing protocol and LCD path, including same-nonce cache replay, mismatch and overflow handling.
- Simulated serial runs exercised a full 19 groups and 6,710 cases per board at 100 samples per case, plus a one-sample Waveshare LCD smoke. All outputs were checked against those simulated inputs. These checks do not establish v3 physical timings.
- Full PDF appendix coverage was checked at 6,710 cases per board. The offline HTML interactions were exercised with a 13,420-row JavaScript DOM fixture. Synthetic previews are marked throughout.

## Previous v2.0.0 validation

## v2 build and development checks

- Both full 19-group ESP32-C6 firmware projects built with ESP-IDF v6.1 (`fff9895c82d744c7237be8847347bdd1b07c6643`) and Espressif GCC 15.2.0 in a temporary Linux environment. The build selected the `main` dependency closure and disabled the managed-component step. This package uses built-in ESP-IDF components.
- Both builds produced app, bootloader, and partition-table images. The LCD app was 384,016 bytes and the serial-only app was 311,840 bytes. Both fit the 1,048,576-byte app partition. The LCD driver linked only into the LCD build.
- Both builds used byte-identical generated replay assembly and an effective SDK configuration with the native USB Serial/JTAG console on and the hardware stack guard off. Some test vectors deliberately use x2 (SP) as a register operand. The assembly restores SP and ABI state before returning to C.
- All 19 pinned upstream sources matched their SHA-256 values and parsed to 6,710 vectors. The generated RV32 assembly was assembled and linked with GNU RISC-V binutils and executed in Unicorn 2.1.4. All 6,710 actual destination values agreed with host expectations with the machine-interrupt-enable bit initially clear and set. Each group restored SP, the return address, GP, TP, the callee-saved registers and the interrupt-enable state. The earlier eight groups also matched 3,136 archived Sail-derived fixtures.
- The host and C protocol checks exercised complete and incomplete result streams, wrong identity, retries, stale LCD nonces, mismatches, and optional LCD write failures. The LCD numbers come from the completed host comparison. A repeated notification for the same group does not count twice.
- The C display renderer was exercised with simulated SPI/DMA transfers. The rendered 172×320 English screens fit the full counts and show separate PASS and FAIL totals. A simulated DMA timeout stopped LCD drawing and allowed the serial path to continue.

## Hardware evidence

- The preceding XIAO run `20261109T030023Z-364e13e3`, using the same stack-guard configuration fix, passed 19 groups and 6,710 vectors on the physical board. That run predates v2.
- The later Waveshare v2 physical run `20261109T041131Z-51960c39` passed 19 groups and 6,710 cases. Its raw logs and retained firmware artifacts were reviewed separately from the original offline package.

## Reproduce development checks

```text
python -m unittest discover -s tests -v
```

C protocol tests use a host GCC when available. The native assembly test requires `unicorn`, `pyelftools`, and GNU RISC-V assembler/linker. Point `RISCV_AS` and `RISCV_LD` to those executables if they are outside PATH. These development tools are separate from the board runner's activated ESP-IDF environment and `requirements.txt`.
