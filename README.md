# RISC-V Test Framework

**Version 0.2.2 — integrated local-console corrections**

Version 0.2.2 integrates shared design tokens and page definitions, accessible help,
recent activities, dependency results on the Dependencies page, partial serial
discovery, complete dependency diagnostics, and source-aware launcher reuse.
See [CONSOLE_0.2.2.md](docs/CONSOLE_0.2.2.md) for behavior and validation boundaries.
The active UI component inventory, shared spacing roles and interaction conventions
are defined in [UI_COMPONENTS.md](docs/UI_COMPONENTS.md).
The [All dependencies profile](docs/ALL_DEPENDENCIES.md) combines checks and
eligible managed installations while retaining individual cleanup confirmation.
The authorized local XIAO full/subset runs and their exact tested source revision
are recorded in [VALIDATION.md](VALIDATION.md); other machines and boards retain
their own acceptance requirements.

Test database is temporarily hidden and automatic database loading/synchronization
is disabled by default. Its implementation, existing settings and data are retained
for later development. Local reports and CSV/PDF/HTML exports remain available.

A Python framework for native ESP32-C6 instruction testing, the complete supplied
`riscv-arch-test` ACT4 workflow, and configurable external simulator integration.
Its `common`, facade, target-manager, domain-object, scenario, and data structure
follows the organization of the original UI automation framework. The AI locator
module and browser dependencies are not required.

This release preserves the original ACT4 v3.1.0 board engine and the complete
upstream source snapshot. It adds shared plans, events, results, profiles, plugins,
managed setup, and reports. Version 0.2.0 adds a local FastAPI console while preserving the CLI.
New framework code, comments, documentation, command messages, and reports are English.
The root project license is intentionally left for the owner to select on GitHub;
existing third-party notices remain intact.

## Open the web console

Python 3.11 or later must be installed. Extract the complete package, then double-click
`Start_UI.cmd` on Windows or `Start_UI.command` on macOS. On Linux run `Start_UI.sh`.
The launcher creates a framework-owned `.web-venv`, installs `requirements-web.txt`,
starts a service bound to `127.0.0.1`, waits for readiness and opens the browser.
It reuses an existing service for the same project instead of starting another copy.
An IDE and manual virtual-environment activation are not required.

See [WEB_CONSOLE.md](docs/WEB_CONSOLE.md) for the complete workflow and limitations.
The UI, report round-trip and database adapters have separate validation scopes.
Source availability alone does not establish hardware acceptance; use the specific
execution evidence and source revisions recorded in VALIDATION.md.

Native test execution requires a working ESP-IDF environment. Installing UI packages
does not silently install or modify an adopted external SDK. The Dependencies page
distinguishes framework-owned installations from external environments.

The console initially selects **100 measurements per case**, configurable through
10,000. The existing CLI default described below remains unchanged.

## Start on Windows

Extract the complete archive into a short path without spaces, for example
`C:\riscv_test_framework`. ESP-IDF's preserved build path rejects spaces.
Open PowerShell in that directory. You do not need to activate `assignment_venv`.

```powershell
.\setup.ps1
.\run.ps1 --version
.\run.ps1 doctor --profile core
```

To adopt the already working ESP-IDF installation, create `environment.local.json`:

```json
{
  "schema_version": "1.0",
  "idf_path": "C:/esp/v6.1/esp-idf",
  "idf_tools_path": "C:/Espressif/tools",
  "idf_python": "C:/Espressif/tools/python/v6.1/venv/Scripts/python.exe",
  "idf_version": "v6.1"
}
```

These are example installation paths; edit them if yours differ.

```powershell
.\setup.ps1 -Profile native -Config .\environment.local.json
.\run.ps1 native -- doctor
.\run.ps1 native -- ports
```

Update `configs/targets/dualboard.yaml` if the ports differ from XIAO `COM4` and
Waveshare `COM5`. Those are editable profile defaults, not fixed backend paths.
Then create and execute the full plan:

```powershell
.\run.ps1 plan --provider native --target configs/targets/dualboard.yaml --output dualboard-plan.json
.\run.ps1 run dualboard-plan.json
```

**Execution flashes test firmware onto both boards and replaces their current
applications.** Planning performs no flash, install, or compile.

The default is **10,000 timing samples for each individual case on each board**.
The original 19 instruction groups contain 6,710 cases per board. Two boards produce
13,420 case results and, when all samples arrive, 134,200,000 timing samples.
A Mean/SD always describes one case on one board. Different cases are not pooled.

Change repetitions or select an entire instruction group:

```powershell
.\run.ps1 plan --provider native --target configs/targets/dualboard.yaml --select ADD --timing-repeats 100 --output add-plan.json
.\run.ps1 run add-plan.json
```

`--timing-repeats 0` selects correctness-only mode; `1` has no sample SD; the maximum
is 1,000,000. The preserved engine executes whole groups, so a partial case selection
is rejected. The Waveshare LCD is enabled by its board profile independently of its
human-readable label. Native cancellation waits for the current invocation to finish.

## macOS and Linux

```sh
sh ./setup.sh
sh ./setup.sh --profile native
sh ./run.sh native -- ports
```

Set actual `/dev/cu.*` or `/dev/tty*` ports in a local target profile, then use the same
`plan` and `run` commands through `sh ./run.sh`. Native SDK setup uses EIM or an
explicit existing SDK configuration. macOS/Linux system prerequisites, USB permissions,
Docker installation, and any required administrator approval remain platform actions.
See [INSTALLATION.md](docs/INSTALLATION.md) for exact behavior and the validation matrix.

## Original command compatibility

The original native CLI remains available without translating its flags:

```powershell
.\run.ps1 native -- run --board xiao=COM4 --board waveshare=COM5 --tests all --timing-repeats 10000
.\run.ps1 native -- report --run-dir C:\path\to\old\run
```

The compatibility command writes the original reports and retains original semantics.
The shared `plan`/`run` path adds canonical events/results and combined reports.
See [NATIVE_COMPATIBILITY.md](docs/NATIVE_COMPATIBILITY.md).

## Complete upstream ACT4 source and operations

The archive includes all **4,804** files of the supplied upstream snapshot, stored
as an unchanged compressed ZIP plus verified manifests. The catalog contains
**2,174** provided assembly program candidates, including eight explicit NORUN
entries. Programs and native individual cases are different counting units.
Generators, test plans, coverage, target configurations, and their original commands
are preserved. Vector-related generators are present; generated vector program suites
are not claimed to be present when absent from this snapshot.

```powershell
.\run.ps1 catalog --provider upstream --output upstream-catalog.json
.\run.ps1 materialize .cache\upstream
.\run.ps1 upstream --root .cache\upstream\riscv-arch-test-act4 act -- --help
.\run.ps1 upstream --root .cache\upstream\riscv-arch-test-act4 make -- help
```

Materialization restores link content as equivalent files so extracted headers and
linker scripts work on Windows without developer-mode symlink privileges. Repeating
materialization into an existing directory fails rather than overwriting changes.

After upstream setup, the CLI automatically selects the recorded container profile. Use `upstream --native --root DIR OPERATION -- ARGS` only when those tools are installed in the current host environment.

Full upstream execution needs its Linux compiler, Ruby/UDB, Sail, and selected DUT
runtime. `setup.ps1 -Profile upstream` / `setup.sh --profile upstream` can build the
provided upstream Dockerfile when a Linux Docker engine is available, or acquire an
explicit digest-pinned image. Original commands run in their selected environment;
the native board subset is never silently substituted for unsupported upstream tests.
Wally's actual course-approved revision and passing baseline still need selection.
See [UPSTREAM_COMPATIBILITY.md](docs/UPSTREAM_COMPATIBILITY.md).

## Custom tests and simulator integration

Add supported test data under `test_data/`; the custom provider discovers YAML/JSON
manifests. Add Python scenarios under `test_cases/` using `RiscvAuto` and `TestSuite`.
New hardware/simulator implementations register a backend plugin; no central driver
rewrite is required. ISA-specific generators or independent expected-value logic may
still require a plugin rather than just a data row.

```python
from common.riscv_auto import RiscvAuto
from test_objects.suite import TestSuite

auto = RiscvAuto("configs/targets/dualboard.yaml")
suite = TestSuite("native", selection=("ADD",))
plan = suite.plan(auto, timing_repeats=100)
# The next line performs the planned firmware flash and hardware run.
result = auto.run(plan, idempotency_key="my-explicit-run-001")
assert result["status"] == "PASS", result["run_dir"]
```

The external simulator backend sends versioned input requests and independently
checks the returned observations. It supports ELF bundle export, strict request/result
identity, exact/masked/alternative comparisons, and first trace divergence. It does
not ship a replacement RISC-V simulator. See [CUSTOM_TESTS.md](docs/CUSTOM_TESTS.md)
and [SIMULATOR_INTERFACE.md](docs/SIMULATOR_INTERFACE.md).

## Reports, progress, and evidence

Each shared run creates `results/<run-id>/` with:

- `plan.json`, `state.json`, `events.jsonl`: immutable request identity and durable state.
- `report.json`, `report.csv`, `junit.xml`: machine-readable canonical results.
- `report.html`: offline filtering, pagination, and per-case Detail views.
- `summary.pdf`: concise portrait summary, when ReportLab is available.
- Backend logs, requests/responses, hashes, and preserved native report artifacts.

Reports can be regenerated offline with `run.ps1 report <run-dir>` or
`sh run.sh report <run-dir>`. Use the compatibility `native -- report` command for
old ACT4 run directories. The native instruction window includes its documented
counter-reading and fetch effects. First/subsequent samples do not prove cold/warm
cache states, and moments alone do not provide median or percentile values.

Build/output logs are streamed; native progress bars remain visible. Event progress
names its unit and uses known totals only. An unknown phase duration is not turned
into a fabricated percentage. `events <run-dir> --after N` replays saved progress.
`cancel <run-dir>` requests cancellation; inspect final state for acknowledgment.

## No-hardware protocol example

After core setup, run `.venv\Scripts\python.exe examples/run_protocol_demo.py` on
Windows, or `.venv/bin/python examples/run_protocol_demo.py` on macOS/Linux. It
exercises the real custom-provider, planner, external-process protocol, independent
comparison, event journal, and report generation using a Python arithmetic fixture.
It does not execute RISC-V instructions or establish hardware/simulator correctness.

## Development and version management

Create an explicit development environment, then always name its interpreter.
These are installation commands for a future development setup; reviewing or
testing an existing installation does not require running them.

```powershell
py -3 -m venv .dev-venv
.\.dev-venv\Scripts\python.exe -m pip install -e ".[dev,web,native]"
.\.dev-venv\Scripts\python.exe -m pytest tests -q
```

On POSIX, create the same environment with `python3 -m venv .dev-venv` and
use `.dev-venv/bin/python` for subsequent commands. Bare `pip` or `python -m pip`
targets whichever interpreter the shell selects; it does not select `.web-venv`
or `.venv` automatically. Do not change the running console environment to run
development tests.

In a Git source checkout, the read-only release checker is:

```powershell
.\.dev-venv\Scripts\python.exe scripts/release.py --check
```

An extracted source directory without `.git` cannot satisfy that checker's Git
inventory requirement. Do not initialize or invent Git history merely to pass it.

The first release is `0.1.0`. Framework, schema, plugin, native firmware, upstream
source, and toolchain identities remain separate. See [VERSIONING.md](docs/VERSIONING.md)
for branching, tags, compatibility rules, source upgrades and release packaging.
See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for module boundaries and plugin contracts.
CI configuration is included; hosted CI is not claimed to have run before upload.

## Validation and remaining acceptance

The [browser UI regression baseline](docs/testing/ui/README.md) contains the
standardized test plan, complete cases, negative scenarios, data recipes and
coverage matrix for reuse across versions. It is a test-design artifact; all
cases are currently NOT_RUN and no browser execution is claimed.

See [VALIDATION.md](VALIDATION.md) for observed checks. Offline software tests and
retrospective imports of previously measured board data do not establish a new
physical run. Clean Windows/macOS/Linux installation, new ESP-IDF builds, real-board
runs, Sail/UDB execution, and Wally RTL acceptance remain environment-dependent gates.

The preserved native engine still creates fresh builds. The shared build-cache utility
is available to adapters, but this release does not claim native cache reuse or a
measured compilation speedup. SSH placement requires shared/synchronized files and
manual reconciliation after uncertain remote completion; durable remote job recovery
is not implemented. The local FastAPI server and frontend are implemented in v0.2.0;
see [WEB_CONSOLE.md](docs/WEB_CONSOLE.md) for their supported workflows and acceptance limits.
