# Upstream ACT4 compatibility

The framework retains the complete supplied `riscv-arch-test` source archive. It does not translate the upstream corpus into the 19-operation ESP32-C6 measurement engine.

## Source identity and inventory

| Property | Value |
|---|---|
| Original source | https://github.com/riscv/riscv-arch-test |
| Supplied archive SHA-256 | `af9ff9da902d8cf02805dbde3b4529e76f9cdff83c9e2a8c23953c3ed6127e12` |
| Exact Git commit | Unknown; the supplied ZIP has no Git metadata |
| Suite changelog version | 4.1.0 |
| ACT Python package version | 0.3.0 |
| Test generator version | 0.5.0 |
| Coverage generator version | 0.2.0 |
| Preserved files | 4,804 |
| Provided executable test source candidates | 2,174 assembly programs |
| Explicit upstream NORUN candidates | 8 |
| Target configuration profiles | 72 |
| Native command profiles in the original snapshot | 68 |

A program is a `.S` or `.c` source using the upstream boot, signature, linker, trap, and model contracts. It may contain multiple indivisible test chunks and many individual cases. These program counts cannot be added to the native runner's case counts or interpreted as instruction timing samples.

`vendor/upstream/source.zip` is the unchanged original archive. `snapshot.json` pins its digest, catalog digest, member-manifest digest, and component versions. `members.json` indexes every file and preserves the digest of both original link text and the content of its resolved target. `catalog.json` enables read-only discovery without extracting 700 MB or installing the upstream toolchain.

All generators, testplans, coverpoints, target definitions, documentation, CI scripts, and original notices remain in the archive. Vector generators and plans are supplied; generated vector assembly suites are not present in this snapshot. Generation availability is not executed coverage.

## Materialize the source

From the framework root:

```sh
python riscv_test.py materialize ./upstream-workspace
```

The resulting source root is `upstream-workspace/riscv-arch-test-act4`. The destination must not already exist. Extraction validates paths, duplicate/case-colliding names, file types, archive size, and the entire link graph before writing. The 96 internal file links become equivalent file copies. This avoids Windows symlink privilege requirements while retaining usable header and linker contents. The original ZIP retains the original link metadata.

The provisioning API can verify every materialized file:

```python
from pathlib import Path
from providers.upstream import verify_materialized

result = verify_materialized(Path("upstream-workspace/riscv-arch-test-act4"))
```

Verification rejects changed, missing, and additional files. Use an immutable extraction for toolchain image construction. Use a separate explicitly selected working checkout when generating or modifying tests; generation changes source provenance. Neither extraction nor discovery installs tools, invokes UDB, flashes hardware, or calls `act --dry-run`.

## Original command compatibility

Native flags are forwarded without rewriting or silently ignoring them. The upstream command, not the wrapper, owns their interpretation. Specify the outer `--root` before the operation name:

```sh
python riscv_test.py upstream --root ./upstream-workspace/riscv-arch-test-act4 act -- --help
python riscv_test.py upstream --root ./upstream-workspace/riscv-arch-test-act4 make -- help
python riscv_test.py upstream --root ./upstream-workspace/riscv-arch-test-act4 make -- tests EXTENSIONS=I
python riscv_test.py upstream --root ./upstream-workspace/riscv-arch-test-act4 make -- coverage COVERAGE_SIMULATOR=verilator
```

The upstream build environment must already be ready; `setup-plan --profile upstream` describes the provisioning route. Without `--python`, Python package commands use `uv run --frozen --package <package> <command>`. This preserves the snapshot lock instead of implicitly updating dependencies. With `--python`, the selected interpreter executes the native package module; it must contain the original package dependencies. The wrapper adds the three source package directories to that subprocess's `PYTHONPATH` for native placement only. The upstream Makefile retains its own mise/uv/activated-environment selection.

| Wrapper operation | Native interface |
|---|---|
| `act` | `act` / `python -m act.act` |
| `testgen` | `testgen` / `python -m testgen.cli` |
| `covergroupgen` | `covergroupgen` / `python -m covergroupgen.cli` |
| `run-tests` | `run_tests.py` with all original command/ELF/options arguments |
| `vector-testgen` | `generators/testgen/scripts/vector-testgen-priv.py` |
| `ci-config` | `.github/scripts/ci_config.py` |
| `make` | All original named and dynamically discovered Make targets and variables |

`make` exposes the upstream generation, ELF build, coverage, regression, clean, and dynamically discovered simulator/RTL target paths. The source tree also retains helper modules used internally by these workflows. They are not renamed into invented CLI commands.

Raw command completion is an operational outcome. Even a successful `make` command is not automatically converted to canonical architectural PASS. Original logs remain authoritative evidence for their native workflows. Typed batch execution below creates canonical per-program results.

Generated managed-container profiles declare `tool_environment: mise`. That setting
activates the image's pinned tools with `mise exec --`; Python helper scripts use
`uv run --frozen --all-packages python`. Generic container/SSH profiles retain their
own environment unless this setting is explicitly selected.

`act` prepares UDB and builds signature/reference/self-checking ELFs. It does not run the DUT. Its `--dry-run` can still prepare UDB and dependencies. Use the framework `plan` operation for a read-only plan.

The original runner and Make pipeline require POSIX facilities. Use native Linux, an explicitly configured Linux container, or an already shared SSH workspace for full upstream/RTL execution on Windows/macOS. Native Windows Python alone does not provide these tools. Container images must be digest-pinned. SSH mappings describe existing synchronized/shared files; the framework does not silently upload or resubmit unknown jobs.

## Read-only catalog and adding sources

```sh
python riscv_test.py catalog --provider upstream --output upstream-catalog.json
```

The provider also accepts `root` pointing at another complete upstream-compatible checkout. It recursively discovers `.S` and `.c` under `tests/`, excluding environment support files. New sources require the original strict header fields:

```c
// START_TEST_CONFIG
// REQUIRED_EXTENSIONS: [I]
// MARCH: rv32i
// params: {MXLEN: 32}
// END_TEST_CONFIG
```

The allowed fields are `REQUIRED_EXTENSIONS`, `FORBIDDEN_EXTENSIONS`, `MARCH`, `NEEDS_SIGNATURE`, `MIN_HARTS`, and `params`. Alternative extension groups, forbidden extensions, parameter constraints, and minimum harts are retained. Unknown or duplicate keys are rejected. Actual target eligibility is delegated to the original UDB selection pipeline; `MARCH` or a directory name is not a substitute for that evaluation. NORUN remains explicit and is never counted as passing.

An optional provider `elf_dir` filters discovery to sources whose relative paths match already built ELFs. It is a built-artifact filter, not a claim of UDB eligibility. `Provider.last_discovery` records the full discovered count, returned count, omitted identities, and filter reason. To add generators or coverpoints, use the upstream's documented formatter, privileged-generator, and coverpoint registries in a working checkout. No core scheduler change is needed for another supported source file.

## Canonical batch backend

A target profile with `backend: upstream` can execute already built self-checking ELFs. Its configurable fields are:

| Field | Meaning |
|---|---|
| `command` | DUT command template; the ELF is appended after tokenization |
| `elf_dir` | Root containing the upstream-built ELF hierarchy |
| `root` | Working directory; defaults to the ELF directory for typed batches |
| `jobs` | Positive parallel process count, default 1 |
| `timeout` | Positive finite per-program wall timeout in seconds, default 300 |
| `debug` | Expand `{debug:...}` command fragments |
| `verbose` | Enable debug fragments and serialize execution |
| `env` | Per-process environment overrides |
| `execution` | Native, digest-pinned container, or explicit shared-workspace SSH placement |

For typed batches, each selected source `rv32i/I/I-add-00.S` maps to `elf_dir/rv32i/I/I-add-00.elf`. A missing ELF is ERROR with a retained ledger entry. Its absence is not silently classified as unsupported. Select the already built eligible subset after the upstream UDB/build stage using `provider_options.elf_dir` or explicit program selection.

Leading `KEY=VALUE` assignments, `{debug:...}`, `__TRACEFILE__`, and `__SUMMARYFILE__` follow the upstream command semantics. Tokens are passed as argv without a local shell. The planning hook binds selected ELF and local DUT executable digests. Explicit working-source inputs for non-batch operations are bound as well. Each program's ELF digest is checked against the plan before launch and again after execution. An unbound or changed ELF requires a new plan. Logs, dedicated summaries, traces, target identity, attempt identity, and a unique result identity are retained.

A program is PASS only when exit status is zero, a recognized `RVCP-SUMMARY: TEST PASSED - Test File "..."` exists, and no FAILED or SIGRUN summary exists. A FAILED summary is FAIL. Missing summaries, abnormal exits, SIGRUN, missing artifacts, timeout, and cancellation remain separate operational statuses. The original upstream failure verdict remains in each executed record. Empty selection is NO_TESTS, never PASS. An interrupted SSH connection is UNKNOWN until the remote job is reconciled; automatic resubmission is prohibited.

Native DUT resolution uses the actual working directory, child PATH and debug
expansion during both planning and execution. Resolved executables and existing
file arguments are hashed; remote executable bytes are not claimed as locally
verified. Embedded CVW trace/summary placeholders are mapped before substitution
and SSH quoting. Standalone absolute Make assignments such as `CONFIG_FILES=/path`
are mapped as path values. Arbitrary nested shell expressions are not rewritten.
Ctrl+C cancels queued typed jobs and requests cancellation of active local commands
before joining workers; SSH completion still requires remote reconciliation.

`host_elapsed_s` measures process execution and collection on the host. It is not instruction latency, simulated cycle count, or an average across cases. The native 10,000-repeat timing policy is deliberately not applied to stateful upstream architecture programs.

For a non-batch operation, set `operation` and native `args` plus `root`, `python`, `env`, `execution`, and `timeout`. Batch-only settings are rejected in that mode. Successful build/generation/coverage completion returns COMPLETED with `architectural_verdict: NOT_EVALUATED`.

## Wally/CVW and coverage

The snapshot contains five CVW profiles and their model/linker/run-command contracts. They can use the same upstream Make workflow or typed ELF execution. The project's course-approved Wally revision and known-good invocation remain to be supplied. Included CI pins provide a reproducible candidate, not evidence that the course configuration has passed.

Coverage is exposed through original Make/ACT/generator options. Coverage generated from Sail traces remains reference-model coverage. It is not automatically DUT RTL coverage. The source's current RVVI replay and coverage consumer limitations, including hart/retirement slot handling and incomplete trace semantics, are unchanged.

## Verification boundary

The adapter tests verify full catalog counts and identities, custom C-source discovery, NORUN preservation, strict metadata, safe extraction/link handling, original argv construction, verdict classification, real subprocess PASS/FAIL/missing-artifact accounting, and empty selection. The complete original archive was extracted and all 4,804 materialized contents checked against its manifest during package construction.

No new compiler/Sail/UDB/RTL toolchain was executed here. No claim is made that all upstream programs, Wally, or every target profile has run successfully. Runtime parity requires the original and wrapped workflows to be tested with the same ready environment and selected target.
