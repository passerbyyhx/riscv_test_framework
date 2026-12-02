# Native ACT4 compatibility

The native adapter preserves the supplied ACT4 dual-board runner **3.1.0**. All 42 original files are stored unchanged under `vendor/native/`. The adapter verifies the original manifest, including its own pinned digest, and every one of its 41 member entries before invoking the engine. The original copyright and license files remain present. This does not select a license for the new framework.

## Scope

The provider exposes **6,710 individual RV32I integer cases in 19 instruction groups**. These are the exact source-derived cases from the previous XIAO and Waveshare workflow. They are not the complete upstream architectural-test suite. The separate upstream provider owns full ACT4 programs, configuration and reference-model behavior.

The statistical unit is one exact case on one physical board in one attempt. The default is **10,000 timing samples per case**. The firmware repeats each instruction group, measuring each member case on each repetition. Samples from different cases are never pooled into one latency mean or standard deviation.

The counter interval includes instrumentation and fetch effects. It is not a claim about pure architectural instruction latency. The native firmware retains moments and first-sample diagnostics, not a complete raw sequence. Median and percentiles cannot be reconstructed from those moments. Sample SD is unavailable for N=1. N=0 selects correctness-only execution.

## Original command line

The compatibility entry point accepts every original argument. Run it from the framework directory:

```powershell
python native_compat.py ports
python native_compat.py doctor
python native_compat.py list --tests all
python native_compat.py run --board xiao=COM4 --board waveshare=COM5 --tests all
python native_compat.py run --board xiao=COM4 --tests ADD --timing-repeats 100
python native_compat.py report --run-dir results/native/EXISTING_RUN
```

On macOS/Linux, substitute the actual serial device paths. The compatibility entry point defaults new run output to `results/native/` instead of writing inside the vendor tree. An explicit `--output` keeps its original meaning. The underlying commands, validation, native reports, return codes, LCD selection and serial protocol are unchanged. `prepare` generates firmware sources without compiling or flashing:

```text
python native_compat.py prepare --tests ADD --project generated_add --timing-repeats 1
```

The vendor's `run` and `prepare` still require a result/project path without spaces. This is an existing ESP-IDF backend restriction, not a general restriction on catalog or report locations. The compatibility command does not add an unsupported `--no-flash` or `smoke` flag. A smoke run selects ADD and a small explicit sample count.

`run` and `doctor` automatically adopt the managed ESP-IDF environment recorded by setup, or the available IDF environment. No global PATH or PowerShell profile is edited. A successful dependency installation alone does not establish board readiness; `doctor` and an actual board run establish different facts.

## Native provider configuration

`NativeProvider.discover(options)` accepts exactly:

| Field | Default | Meaning |
|---|---|---|
| `source` | Packaged pinned source directory | A checkout containing the identical original 19 source files |
| `tests` | `all` | Comma-separated group names or an ordered list of group names |

The provider rejects unknown or duplicate group names and changed source bytes. Every item has a stable ID `native:OPERATION:ORIGINAL_LABEL`, original input/expected value, registers, immediate, source line, source hash and original source commit. The native source commit identifies this subset only; it is not the identity of the separately supplied full upstream archive.

The native backend executes complete, ordered instruction groups. Filtering its plan down to a single case is rejected rather than silently executing additional cases outside the plan. Per-case browsing and statistics remain available. New custom data belongs in a separate provider/backend capability; do not edit pinned vendor assembly to bypass its integrity checks.

## Target configuration

A two-board target configuration can use independent human labels:

```yaml
id: lab-pair
backend: native
schema_version: '1.0'
capabilities:
  xlen: 32
config:
  boards:
    - label: tiny-board
      type: xiao
      port: COM4
    - label: display-board
      type: waveshare
      port: COM5
```

A single-board profile can use `port`, `type`, and optional `lcd` directly under `config`; its target ID becomes its human label. Do not combine the single-board fields with `boards`.

Each board accepts `label`, `port`, `type`, and optional `lcd`. `type` is `xiao` or `waveshare`. A Waveshare type enables its existing LCD implementation by default, independently of the human label. `lcd: false` disables it. The native engine internally uses its reserved `waveshare` alias; normalized records retain the human label. Multiple LCD-enabled targets require separate sequential native invocations because the original runner has one LCD alias. Device uniqueness checks within each invocation remain the original runner's responsibility.

Optional target configuration:

| Field | Meaning |
|---|---|
| `python` or `idf_python` | Explicit ESP-IDF Python executable; select only one |
| `env` | String-valued environment overrides for the child, not global changes |
| `toolchain` | The validated setup manager configuration, including `idf_path`, `idf_python`, `idf_tools_path`, and `idf_version` where applicable |

Managed path discovery reads `.toolchains/native-paths.json`. Environment export runs only at execution/doctor time, never while constructing a pure plan. The complete inherited environment is not written into normalized results.

## Run options

| Field | Default | Constraint |
|---|---:|---|
| `timing_repeats` | 10,000 | Integer 0 through 1,000,000; boolean values are rejected |
| `build_timeout` | Original runner default | Positive integer seconds |
| `flash_timeout` | Original runner default | Positive integer seconds |
| `group_timeout` | Original runner scaling policy | Positive integer seconds |
| `group_idle_timeout` | Original runner default | Positive integer seconds |
| `process_timeout` | None | Optional hard wall limit for the complete invocation |
| `provider_options` | None | Catalog provenance supplied by the shared service |

Unknown options are rejected. The adapter derives the native `--source` and `--tests` from the complete validated plan, not from an independent second selection.

Cancellation is acknowledged at the end of the current native invocation, which may include configuration, build and both boards. It does not promise immediate cancellation or interrupt flashing in response to the ordinary cancel request. An explicit hard process timeout or operating-system termination can interrupt the invocation; its result is operationally incomplete and may require a fresh flash. The original per-phase timeouts and child containment remain active.

## Evidence and result normalization

Original result evidence is retained: JSON, Markdown, CSV, JSONL, JUnit, raw logs, firmware sources, binaries, the portrait PDF summary, and the interactive HTML report. The normalized result references those artifacts by relative path, size and SHA-256. Native reports are generated by the existing renderer; generic framework reports provide an additional view.

The framework Native backend now removes recognized compiler intermediates from
its newly owned batch after process-tree exit is confirmed, recording the result
in `cleanup.json`. Referenced artifacts, unknown files and all report evidence
remain. Uncertain termination defers cleanup. The original compatibility entry
point and historical directories retain their existing behavior; see
`TEMPORARY_FILES.md` for the exact scope.

The importer supports the saved report versions 3.0.0, 3.0.1 and 3.1.0. It checks the source manifest, board/group identities, duplicate/missing rows, ordered case indices and group nonce. It independently compares actual RV32 values with the source oracle and recomputes statistics from exact integer moments. It does not trust a printed PASS or precomputed mean/SD alone. Missing group completion cannot become PASS. Missing historical first-sample diagnostics remain absent.

Each case record includes `case_result_id`, `case_id`, `target_id`, `run_id`, `attempt_id`, input, expected, actual, status, measurement definition, and the original row. `timing` aliases `measurement` for report compatibility. Result IDs include target and attempt identity; the same logical case on two boards remains two observations.

Importing an old directory is report processing, not a new hardware run or a cryptographic proof that an externally edited report is authentic. Keep original files and provenance alongside comparisons.

## Build reuse boundary

The native adapter deliberately preserves the original fresh firmware generation and compilation path. It does **not** claim to reuse native build outputs. Safe native caching needs a separately validated bridge for artifact tokens, source/toolchain/display fingerprints, binary hashes and fresh runtime nonces. A generic cache service elsewhere in the framework does not mean this adapter already uses it.

## Verification evidence

During this implementation:

- The final original regression run reported `Ran 68 tests` and `OK (skipped=3)`: optional emulator and PDF extraction checks lacked their optional development dependencies.
- Adapter tests cover the full catalog, source integrity, exact default and repetition boundaries, arbitrary labels with LCD mapping, duplicate ports, incomplete and incorrect results, exact outlier statistics, original firmware generation, and an actual child process failing before hardware access when ESP-IDF is absent.
- Both existing physical-run datasets were imported: 13,420 case observations each, all passing. The v3.1 dataset retains 10,000 samples per case (134,200,000 total); the historical v3.0 dataset retains 100 per case (1,342,000 total). These are existing measurements, not new runs.

A new complete ESP-IDF build and physical acceptance on XIAO/Waveshare have not been performed in this environment. That remains necessary before declaring the migrated execution path hardware-validated.
