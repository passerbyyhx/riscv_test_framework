# Local Web Console

Version 0.2.2 behavior and shared UI maintenance are described in
`CONSOLE_0.2.2.md`. The service's readiness, the SDK's readiness and physical-board
validation are independent results.

## Start

The launchers print feedback immediately and use unbuffered Python output.
The launcher compares the current runtime-source/static-resource digest with the
digest frozen when an existing same-project service started. A different digest,
or a legacy service without one, requires an explicit service restart; the
launcher does not terminate workers or quietly start a second same-project
service. This is local revision comparison, not online source-update checking.

Install Python 3.11 or later, extract the complete source package, and double-click `Start_UI.cmd` on Windows or `Start_UI.command` on macOS. On Linux run `Start_UI.sh`. The launcher creates its own `.web-venv` and installs `requirements-web.txt`; it refuses to adopt a symlink or an existing environment without its matching exclusive ownership marker. First launch needs package-registry access. Later launches reuse the managed environment unless the requirements change.

`Start_UI.cmd` and `Start_UI.command` pass `--background`. Preparation remains
visible in the startup terminal. The server then runs separately, using the
prepared project environment, and the launcher waits for ready health matching
both the full project fingerprint and the current source revision before opening
the browser. The startup script preserves the launcher's exit status, waits three
seconds and exits instead of waiting for a keypress. The macOS script ends its
own shell; actual Terminal-window behavior still requires platform acceptance.

The background server writes UTF-8 output to
`<state-dir>/service-logs/<project-fingerprint>/console-<unique-id>.log`; the
launcher prints the exact log path. A failed detached-server startup retains this
log and reports the error. A readiness timeout attempts bounded cleanup of only
the child created by that launch.
Windows background probes and execution commands do not open separate console
windows; detached server and job supervisors also run without a console.

The server binds only `127.0.0.1`. Repeated launch reopens the same project's
verified service. If the default port 8765 is occupied, the launcher checks the
next 19 ports. An IDE is unnecessary. Use Stop service to end a background
console. Backend jobs are separate worker processes; closing the browser does not
cancel them.

For a pre-provisioned development environment: `python launch_ui.py --no-bootstrap --no-browser --port 8765`. Direct Python invocation remains foreground by default, as does the unchanged Linux `Start_UI.sh`; keep that terminal open while using its service. Add `--background` explicitly to use verified detached startup. This does not skip dependency readiness checks. `--state-dir` changes private state storage for testing; ordinary users can use the default.

## Run workflow

1. Check the relevant Dependencies profile.
2. Open Devices & models. Choose a candidate profile and confirm each previously unknown physical board. Shared USB identifiers alone never prove a commercial model.
3. Return to Run tests. Select instruction groups with checkboxes, Select all/Clear, or comma-separated displayed numbers such as `1,5,11`. Numbers refer to the current catalog snapshot; the API rejects stale snapshots.
4. Select one or more boards independently from the device-details dropdown. Native execution builds and flashes test firmware onto the explicitly selected boards.

This first UI release requires a unique native-USB chip identity for destructive flashing. It freezes server-observed identity when Run is submitted, rechecks it after acquiring the port, and checks again at the flash boundary. The native adapter also compares chip probes before flashing. Generic USB bridges remain available for discovery and registration, but their USB serial number identifies the bridge rather than proving the attached board; flashing through them is blocked until a suitable physical-identity adapter exists. These software guards still require real-device validation and cannot make unplugging during an active flash safe.
5. Serial execution is the default. Parallel execution is optional; each board has resource exclusion and isolated build/run evidence. Per-case timing initially uses 100 repeats, configurable from 1 through 10,000. The CLI's existing 10,000-repeat default is unchanged.
6. Watch Activity. Each stage has responsive progress, with an indeterminate bar when there is no trustworthy numeric total. Events have persisted sequence numbers and are replayed after reconnecting the UI.
7. Open Reports to inspect individual cases, configuration and diagnostics, or export CSV/PDF/HTML.

An explicit Offline self-test mode exercises the job/report workflow without hardware. Its results carry `verification_scope: offline_fixture` and must not be presented as hardware verification.

Ordinary result mismatches do not stop the rest of the executable tests. Infrastructure failures stop their affected scope; unknown fault origin remains unknown. A disconnected board does not produce invented PASS rows. Cancellation is a request until the worker acknowledges a safe boundary; the original native runner can acknowledge only after its current invocation ends.

## Recovery policy

The user-confirmed default is at most **three automatic reconnect attempts**, with **automatic hardware restart disabled**. Reconnect checks the same stable physical identity and pinned firmware scope, deasserts control lines before opening, and records every attempt. OS-driver control-line behavior still needs real-device validation.

The preserved fixed-group native runner has no no-flash resume API. A recovered connection therefore retains the interrupted attempt's ERROR and NOT_RUN evidence; this release does not promise continuation from an arbitrary case or group after that runner has exited. Other unaffected boards can continue. Uploaded ESP32-C6 programs use a token-bound serial protocol and do not replay interrupted inputs. Recovery never deliberately reflashes. Normal explicitly requested test flashing can reset a board as required by the SDK.

## Upload scripts and test data

Upload Python, C, assembly, JSON/YAML data, or a ZIP bundle. Multiple files selected together are bundled automatically. Supply a manifest when there are multiple source files or a non-default backend. See `WEB_ASSET_CONTRACT.md` and `examples/web_assets/` for runnable examples and negative datasets.

Supported execution contracts:

- Python: `run_tests(data, context)` returning actual observations; arbitrary pytest files need an adapter and are not automatically compatible.
- Host C/assembly: compile with an installed compatible compiler and exchange JSON-lines observations. An explicit cross-compile-only mode produces COMPLETED, not a hardware PASS.
- ESP32-C6 C/assembly: a declared `esp-idf-serial` adapter generates an owned project and input-only vectors, builds/flashes on Run, and compares observations with independent host-side expected values. A working ESP-IDF installation is required.

Static validation does not import scripts, invoke a compiler or access hardware. Each validation layer remains separate: file/data, syntax, dependencies, contract, target, compile, offline and hardware. Uploads are bounded and versioned, and their hashes are checked again before execution. A subprocess is not a security sandbox; execute only trusted code under your account.

Managed execution uses a fresh owned workspace for each attempt and removes its
temporary files only after process exit is confirmed. Uploaded originals, SDKs,
shared caches, reports, logs and necessary generated firmware are retained.
Uncertain termination keeps both the workspace and the UNKNOWN result even when
cancellation was requested. See `TEMPORARY_FILES.md` for lifecycle and evidence
details.

## Reports and CSV restoration

The versioned CSV format contains checksummed typed records for the complete canonical report, configuration, case results and timing metadata. Exact large integers remain exact in CSV, local storage and databases. The browser receives integers beyond the JavaScript safe range as decimal strings. Formula-like display cells are escaped without modifying the canonical payload.

Importing the same run with the same evidence is idempotent. A conflicting body for the same run ID is reported and does not overwrite prior evidence. Legacy CSV files restore available columns only and are marked partial; missing configuration or statistics are never invented. CSV is limited to 64 MiB. Asset uploads have their own stricter bounds.

PDF is a paginated summary. CSV and HTML preserve more detail; a report cannot reconstruct raw timing samples that were never collected. The existing native per-case moment statistics remain per case and board, never pooled across unrelated cases.

## Separate data stores

| Store | Contents | Publication policy |
|---|---|---|
| Public board catalog | Model specifications, literal matching rules, sources, hardware revisions and validation scope | Versioned source data, independently updateable |
| Private device registry | Physical identities, aliases, confirmation records and local model rules | Local only |
| Test history | Canonical reports, configuration and pending synchronization | Local store plus optional SQLite/MySQL/MSSQL destination |
| Connection settings and secrets | Local connection profiles and OS-keyring references | Never public catalog, Git, reports or release packages |

Private state defaults to `%LOCALAPPDATA%/riscv-test-framework` on Windows, `~/Library/riscv-test-framework` on macOS, or `$XDG_STATE_HOME/riscv-test-framework` (default `~/.local/state/...`) on Linux. The first released macOS default avoids a mandatory space because the preserved ESP-IDF runner rejects whitespace in its work path. If the home path itself contains spaces, set `RISCV_UI_HOME` to an appropriate private path without whitespace for native execution. Paths and local configuration patterns are ignored by Git. The release packager also excludes private runtime files even if someone forcibly tracked them; Git ignore rules alone do not untrack existing files.

## Optional test-history databases

SQLite, MySQL and MSSQL are test-history options, separate from board identification. Enter connection details in Test database. Test connection checks reachability and the compatible scoped table; Save & connect may initialize only the `riscv_test_reports` table. It does not create arbitrary databases or modify unrelated tables.

SQLite uses the standard library. MySQL requires SQLAlchemy/PyMySQL. MSSQL additionally requires `pyodbc` and an installed matching system ODBC driver; use the optional `database-mssql` package extra. Remote TLS defaults to encryption and certificate verification.

Saved passwords use an available secure OS keyring backend only. If no secure backend is available, remembered-password storage is blocked; disable Remember password for a memory-only session. No plaintext fallback is used. Connection profiles contain a credential reference, never a saved password. After restarting a memory-only session, re-enter its password.

All completed results are retained locally first. A connected test-history database receives pending records through an idempotent outbox. During an outage, tests continue, the pending state remains visible, and reconnecting backfills the records. Identity conflicts retain both sides without overwriting. Browse database history and import a selected report into the same viewer/export workflow.

## Dependency ownership

Check, install and clear stay on Dependencies. Each profile tracks its own job;
the page displays task status separately from dependency readiness, missing items,
selected paths, ownership and permitted actions. View activities opens the full
activity view explicitly. Results and complete-line diagnostic pages are read
from the same durable job after navigation or reconnection.

Maintenance subprocess stdout/stderr, arguments, return codes and timeouts are
retained as redacted, bounded JSONL records in the private job's `diagnostics.log`.
The log API accepts only an existing job ID, a fixed diagnostics/worker source and
a bounded cursor/page size. Partial or oversized untrusted worker-log lines are
explicitly omitted instead of exposing credential fragments. Raw log text is
rendered as text, never HTML. No diagnostic operation installs missing tools.

On Windows, framework-managed dependency commands and execution children run
without opening separate console windows. Their output stays in the same job
logs, and process groups and cancellation remain active. Explicit startup
terminals and commands entered manually retain their foreground behavior.

Windows virtual-environment Python launchers can spawn a second interpreter.
Background launches use only that environment's configured runtime directly,
preserving its executable identity, prefixes and installed packages. Missing or
ambiguous configuration never selects another Python installation.

The Dependencies page checks, installs and clears the selected profile. Only environments newly installed and exclusively marked by this console can be removed. Existing external SDKs and shared container engines/images are preserved. Reports, device registrations and connection settings are not dependency-cleanup targets. Changes are blocked while active jobs own the relevant framework resources.

The running UI environment is owned by the root launcher and cannot remove itself online. Its check result explains this boundary. To use an already working external ESP-IDF installation, preserve or create the local `.toolchains/native-paths.json` mapping with `idf_path`, `idf_tools_path` and `idf_python` after verifying the actual installation. This file is local and excluded from releases. The original CLI setup/adoption workflow remains available, with its existing documented behavior.

## Public catalog maintenance

Public model records have independent versions, sources and validation status. User confirmation registers one physical unit; it does not make a general model rule hardware-verified. Unknown or ambiguous model matches remain candidates. Local records survive public updates.

A public GitHub repository has not been configured or published by this task. Update checking reports UNCONFIGURED until an owner configures an approved HTTPS source in the local `devices/update-source.json`. The format is `{"manifest_url":"https://raw.githubusercontent.com/OWNER/REPO/TAG/catalog.json"}`. Only configured GitHub public HTTPS hosts and bounded JSON data are accepted; catalog fields cannot execute code.

The UI checks for updates and prompts; the user applies them manually. A complete catalog JSON file can also be imported offline. Version guards reject conflicting changes. Previous snapshots support explicit rollback. Running jobs pin their starting catalog data; historical report metadata is not rewritten by later catalog updates.

## Verification boundaries

See `../VALIDATION.md`. Software fixtures, mocked serial communication and generated C compilation do not establish real board validation. Windows/macOS double-click behavior, live remote database services and OS credential services need acceptance on those actual systems. The coding workspace's browser cannot reach its isolated local server; API/static checks are separate from an actual visual browser acceptance.
