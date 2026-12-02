# Per-attempt cleanup follow-up — 2026-11-15

The final offline suite passed **425 tests, 14 skipped**, in 59.28 seconds using
the existing `.toolchains/offline_guard.ps1` runner and cached dependency wheels.
No dependency was installed. Windows process-tree and junction checks ran outside
the restricted execution sandbox; the offline network, serial and real SDK-command
guards remained enabled. The earlier full run encountered a transient Windows
state-file read conflict in the existing detached-demo test. Its isolated rerun
and the final complete suite passed; that unrelated test and state-reader code
were not changed.

The runtime source revision is
`260aaa17d17e13576f097bc61179c665de970239727d993f226e067a55ddb712`.
Regression coverage includes per-attempt workspace ownership, independent runs,
success/failure, launch/report/output errors, timeout/cancellation, unfinished
command journals, failed process-tree termination, UNKNOWN precedence, firmware
preservation after worker termination, receipt errors and Windows junctions.
Generated firmware and build logs are checked with SDK fixtures, not real builds.

The 14 skips comprise four unavailable host-compiler cases, nine POSIX-specific
cases and one native symbolic-link case without host permission. Actual Windows
junction tests and the deterministic reparse-point cleanup guard passed. The
existing Starlette/httpx deprecation warning remains; no runtime upgrade was made.

All 41 pinned Native manifest entries still match. The manifest, native provider
and upstream source archive retain their pre-change SHA-256 values. Cleanup acts
only on newly owned execution output and preserves SDKs, shared caches, uploaded
originals, reports/logs and necessary firmware. See
[`docs/TEMPORARY_FILES.md`](docs/TEMPORARY_FILES.md) for exact retention and deferred
cleanup boundaries.

No console service or browser acceptance was started or resumed, no physical
serial port was opened, and no flashing was performed. The existing UI run
`0.2.2/20261113_094754` remains `PAUSED_USER`. Framework version 0.2.2 and the
original release manifest remain unchanged; this is an unreleased source update.

---

# Version 0.2.2 integrated-source validation — 2026-11-11

## All dependencies acceptance — 2026-11-12

The final concise-cause renderer passed the complete suite again: **345 passed,
13 skipped**, in 38.61 seconds. Its running source revision is
`9dc96a5bc434227925e012e2d9a88e22191cef9348caa333a4dc27f9263edbba`.
After the user started Docker Desktop, live browser check
`4cac28c01f0647378556213c5440ab10` again retained four profile results and the
same parent-job provenance. Core, Native and Console were READY; Upstream was
NOT_READY. Independent read-only Docker CLI inspection succeeded with
`docker info --format {{.OSType}}` returning `linux`. No framework upstream image
record existed at `.toolchains/upstream-image.txt`, and the local image inventory
contained no framework upstream image. Starting the engine therefore resolved
the connection prerequisite but did not install the ACT4 tool environment.

The final browser run verified the concise missing-image cause, disabled All
cleanup, individual Core dialog cancellation and zero new terminal windows.
It recorded one All check POST and no install/clear POSTs. Container setup was
not executed; downloading/building that additional environment requires a
separate installation decision. The user explicitly chose not to build it in
this session; Upstream remains NOT_READY by that choice. The earlier aggregate
checkpoint follows.

The final aggregate-profile source passed **345 offline tests, 13 skipped**, in
37.71 seconds. The running version remains **0.2.2**, binding **COMP 554-001**,
with revision
`2afa804eeb60d6e67b0b2f23f4c8f20bfdf4861c15e1ac4c2b1af33af1cfa286`.
Both health/session advertise the new capability; older services hide and reject
the unsupported browser selection. Source resources, both document routes and
the four original canonical report hashes were verified after normal restart.

An isolated real browser selected All dependencies with trusted keyboard input
and clicked Check readiness using trusted mouse input. Parent job
`0c1d0a47ce6345399dc1bd6b94ce9286` retained four actual per-profile results:

| Profile | Readiness | Check action |
| --- | --- | --- |
| Core framework | READY | COMPLETED |
| Native board execution | READY | COMPLETED |
| Upstream ACT4 | NOT_READY | COMPLETED |
| Console environment | READY | COMPLETED |

Overall readiness was correctly NOT_READY and the parent task BLOCKED. The
browser verified All cleanup remained disabled, then switched to Core and used
the real Core subresult under the same parent job. Its exact removal target and
readiness were retained without inventing a child task ID. The individual cleanup
dialog opened and was cancelled using Escape and the Cancel button.

Network observation recorded exactly one All check POST, zero install POSTs and
zero clear POSTs. Desktop Console/CASCADIA observation found zero newly visible
terminal windows. Aggregate installation, permission refusal, failure retention,
post-install checks, cancellation boundaries, stale-evidence protection and
cleanup rejection were tested with fixtures, not actual dependency changes.
Upstream readiness probes explicitly prohibit automatic image pulls.

This follow-up did not install or clear dependencies, open serial ports, flash
boards, generate a package or resume project archiving.

## Completed interface and Windows-process follow-up — 2026-11-12

The final merged source passed **328 offline tests, 13 skipped**, in 38.12 seconds.
The skipped host-compiler/POSIX checks do not establish acceptance on those hosts.
No dependency installation, cleanup, serial access or hardware test was performed
by this follow-up. The user's separate Core cleanup and reinstall jobs retain
their own records; the cleanup result names only the project `.venv` directory.

The restarted service is version **0.2.2**, project binding **COMP 554-001**, with
runtime source revision
`6598c7276df1e00c8f096ec93b183787a036cf17056b0cee0efd1be6adf81e0b`.
Its verified background launcher returned successfully after health matched the
project/source identity. API/static checks verify the revisioned resources
against on-disk bytes and retain no-store headers on both document entries.
All four original canonical report hashes remain unchanged. Later user-created
maintenance jobs are additional records, not lost or renumbered history.

An initial flags-only Windows fix passed mocked checks but still opened a real
Terminal window. The detached CPython 3.13 virtual-environment redirector spawned
another interpreter without the outer flags. Background Python invocation now
uses that virtual environment's configured runtime with its launcher identity;
real web/core tests preserve executable, prefixes and site-package paths and
confirm that the owned PID is the interpreter and GetConsoleWindow is zero.

After restart, an isolated real browser used trusted mouse events to click
**Check readiness** on the actual Dependencies page. Job
`ca33fd83da174eea8a54b5c3dac15506` completed with readiness READY and the expected
project `.venv` cleanup target. Desktop Console/CASCADIA window observation found
**zero newly visible terminal windows** during the check. The browser then opened
the real cleanup dialog twice and cancelled using Escape and Cancel. Network
observation recorded one check POST, zero clear POSTs and zero install POSTs.
The Confirm and Install controls were not activated. This validates that browser
flow and that observed check, not every external command or operating system.

Independent Blink layout probes cover the fluid workspace, both rail widths,
fixed vertical icon/button positions, normal/reduced motion, and all ten help
definitions at small and large viewports. A 40-frame footer animation probe
measured zero vertical displacement after reproducing the recorded defect.
See `docs/TYPOGRAPHY_VALIDATION.md` for measurements and their boundaries.

Archiving remains paused; no archive identity or repair package was created.

## Authorized XIAO live acceptance and interface follow-up

Project binding remains **COMP 554-001**. Project archiving remains paused;
no repair package or new archive identity was created. Later user authorization
allowed native dependency installation, console restart and the two physical runs.
The earlier restricted offline snapshots below retain their original scope.

Both runs used the user-confirmed XIAO ESP32-C6 on COM7, registered to
`xiao-esp32c6`, with 100 timing samples per case and automatic reset disabled.
They were submitted through the running console's authenticated `/api/runs`
endpoint, using its normal admission, snapshots, locks and worker path. The
browser's start-button click itself was not used for these submissions.

| Run | Job ID | Scheduled / executed / passed | Failed / error / not run | Timing samples |
| --- | --- | --- | --- | --- |
| All 19 groups | `4253675334a54b1ea77036a97ff01225` | 6,710 / 6,710 / 6,710 | 0 / 0 / 0 | 671,000 |
| AND, SLL, ADDI | `29f42cc87a194ed088ac1cbdb2bba892` | 1,152 / 1,152 / 1,152 | 0 / 0 / 0 | 115,200 |

The hardware-tested source revision was
`b3893e40b854a167f41bd1a6dfed0854e1ead8730f46b1ed8c719e9806f9a6ff`.
The runs ended at 23:20 and 23:25 on November 11 in America/Chicago.
Their canonical `report.json`, command journals, serial logs, raw vectors and
firmware artifacts remain under the respective jobs in the local console state
directory (`%LOCALAPPDATA%/riscv-test-framework/jobs`). Local receipts in
`.toolchains/xiao-live-full-<job-id>.json` and
`.toolchains/xiao-live-random-<job-id>.json` retain the counts and source identity.

Read-only audit confirmed unique case identities, expected/actual equality,
100 samples for every case, a 160 MHz hardware-counter domain and zero changed
results. Serial evidence contains 6,710/1,152 VALUE and TIMING records and 19/3
group END markers respectively, without build-token or nonce mismatch. Configure,
build, probe and flash command journals completed successfully; frozen identity
and probed chip identity agree. Recorded firmware file sizes and SHA-256 hashes
match the retained files. These are new physical observations, not imported old
ACT4 results. CMake long-object-path and SDK private-include warnings remain
non-fatal and are retained in the logs.

The legacy aggregate report sets `hardware_verified` to false independently of
its child execution evidence. Its original JSON is preserved. The console now
uses the native execution scope and recorded per-case hardware-counter evidence
for a neutral execution explanation instead of treating that blanket field as
proof that no hardware ran. This does not promote public catalog model rules to
hardware tested, certify the general model, or turn unexecuted cases into passes.

The later interface follow-up adds report filters and an Export menu, readable
English/underscore report names without an outcome suffix, Activity filters and
confirmed browser-local hiding of finished jobs, concise discovery summaries,
readable model-rule states and clearer phase/history progress. It does not
change the firmware, native case selection or preserved vendor engine. Acceptance
for these changes is recorded separately from the physical source revision.

The first merged interface checkpoint passed **282 offline tests, 13 skipped**
in 35.69 seconds. Its restarted service reported source revision
`ba5d536f90fa8a6b33ed17d80203b307ca709999f04566daca8077f440003d37`.
Read-only HTTP checks confirmed that it served the exact on-disk new JavaScript
and retained all four report summaries. Windows browser automation then stopped
because it could not establish the current browser URL with sufficient confidence;
the old already-loaded page was observed, but no browser reload or live interface
acceptance was claimed. Later user screenshots supplied additional feedback.

The stale-interface investigation confirmed missing cache-control headers on
documents and static assets, while API responses already used no-store. Both
document entry routes now use revisioned script/style URLs and no-store headers.
Offline regression first reproduced the missing policy/URL behavior, then passed
after correction, including the direct `/static/index.html` entry. This prevents
reuse of old resource URLs after a service revision; it does not establish what
was cached in the user's particular browser or whether an in-page data refresh
was used instead of a browser reload.

## Portless-interface execution correction — 2026-11-11

- Corrected execution admission and the console-only preserved-runner adapter
  so a Brother-like USB interface without a serial port does not block the
  selected native-USB chip. Bounded metadata extraction is shared with discovery;
  strict `_port_data` normalization remains unchanged for its callers.
- Portless records carrying the selected chip identity still block execution.
  Missing/substituted targets, duplicate selected ports, conflicting chip
  identities and incomplete enumeration remain rejected. Probe and flash
  identity rechecks remain in place.
- Test-first verification reproduced **8 failures with 20 passing tests** before
  the correction. After the correction the focused discovery/guard suite passed
  **28 tests**. Tests exercise the actual preserved vendor `port_record` and
  `resolve_port`, with synthetic port records and no target access.
- Fresh complete offline pytest run: **272 passed, 13 skipped in 37.96 seconds**,
  exit code 0. The same 13 platform/compiler skips and existing Starlette
  deprecation warning remain. Missing test packages were read from existing
  wheel ZIPs; no dependencies were installed for this correction.
- Independent review found no blocking safety or logic regression. The preserved
  native vendor hash verification passed. Its source was not edited.
- This correction changed code, tests and documentation only. No service was
  restarted, physical serial port opened, firmware built/flashed, repair package
  generated or project archive resumed. Project binding remains COMP 554-001;
  source version remains 0.2.2.

The initial offline implementation snapshot below predates later authorized SDK
installation and browser inspection. Before this correction, two real console
jobs passed the SDK check but stopped at the portless-interface guard: all 6,710
full-run cases and all 1,152 AND/SLL/ADDI cases were NOT_RUN. Those errors are
historical evidence, not post-correction hardware acceptance. Hardware instruction
execution and timing after this change were unverified at that checkpoint; the
later authorized physical acceptance is recorded above. Separate Windows SDK
logging, Python discovery and executable PATH issues found during installation
are outside this narrow guard correction and are not claimed fixed here.

## Initial offline implementation snapshot

This source revision was implemented directly over the extracted 0.2.0 source.
The separate 0.2.1 startup patch was not applied. Code, documentation and offline
regressions were authorized; dependency installation/cleanup, HTTP service
startup, physical serial access, flashing and repair-package creation were not.

## Observed 0.2.2 checks

- Final complete offline pytest run: **264 passed, 13 skipped in 32.27 seconds**,
  exit code 0, on Windows x64 with the existing Python 3.13.3 web interpreter.
- pytest 8.4.2, httpx 0.28.1 and their missing pure-Python test dependencies were
  imported directly from existing wheel ZIPs in the local cache. They were not
  extracted or installed; the running environment's dependency set was not changed.
- `scripts/run_offline_tests.py` supports explicit read-only wheel paths, disables
  pytest cache/plugin autoload and applies parent-process network/serial/real
  installation-command guards. Subprocess fixtures remain explicitly offline;
  this runner is not a subprocess security sandbox.
- API tests use real in-process ASGI requests. The test-only polling selector
  avoids Windows asyncio's loopback self-pipe; no HTTP listener or application
  lifespan service is started.
- Both Node frontend regression scripts and JavaScript syntax checks passed.
  The frontend test module includes a parsed-HTML assertion that Import CSV
  remains visibly associated with its file input. DOM/API substitutes exercise
  titles, tooltip interaction/bounds, recent activities, focus retention,
  per-profile response races, log pagination and reset behavior.
- Synthetic serial records verify mixed/all-invalid/empty discovery, provider
  failure and unchanged strict physical-identity guards. No actual USB/COM scan
  or port opening was performed.
- SDK subprocesses are mocked. Tests cover coherent environment selection,
  default roots, PATH/supported-version compatibility, EIM layout evidence,
  exact installation targets, ownership, timeouts and complete redacted streams.
  A stream larger than 64 KiB is reconstructed from bounded diagnostic records.
- Credential-bearing nested error evidence retains valid structured JSON and a
  terminal ERROR state. Authorization headers, quoted argv and timeout/failure
  exceptions have redaction regressions.
- The initial Windows run exposed a real atomic-state replacement race and
  fixture portability issues. State replacement now retries only Windows errors
  5/32/33 with a bounded delay, preserves existing state on failure and cleans
  only its own pending file. Fixtures explicitly close their SQLite connections,
  use valid host paths and distinguish taskkill helpers from owned workers.
- The original native compatibility entry reproduced a Windows access violation
  in `os.execve`. Windows now forwards with Popen and waits through parent
  interrupts so the vendor runner retains cleanup ownership and its exit code.
  The real no-SDK firmware-prepare fixture and mocked cancellation regression pass.
  The preserved vendor source was not edited.
- Independent static reviews covered frontend/discovery, SDK/diagnostics and the
  final backend/launcher changes. Reported actionable findings were fixed and
  re-reviewed.

The existing Starlette TestClient emits a deprecation warning for its httpx
integration. Tests pass with the available runtime; no dependency upgrade was
attempted to suppress that warning.

## Skipped or unverified 0.2.2 scopes

Four tests require an unavailable host C compiler. Nine tests are POSIX-specific
(interpreter symlinks, permissions, alarms, process sessions or executable
fixtures). They are skips, not passing platform results.

Actual browser rendering, desktop/mobile/zoom/assistive-technology acceptance,
double-click launchers, real SDK installation/export/doctor/build, live remote
databases, physical XIAO discovery, serial communication and flashing remain
unverified. The project's core and managed native SDK environments were absent;
source repair and mocked tests do not establish that they are installed or READY.

No service was started or restarted, no actual dependencies were installed or
cleaned, and no repair archive was generated. The original RELEASE_MANIFEST.json
is retained as the 0.2.0 distribution record. The Git-dependent release checker
and packaging procedure were not run in this directory without .git; no Git
identity was invented. Earlier release records follow within their original scope.

---

# Version 0.2.0 validation scope — 2026-11-11

This release contains implemented code. Design acceptance and software test success do not establish hardware, operating-system or remote-server verification.

## Observed software checks

- Full pytest suite: 216 tests and 27 subtests passed in 15.28 seconds after the console review fixes. Two dependency deprecation warnings did not fail the run.
- Focused API, storage, report, upload, device, launcher, job and dependency tests cover successful and failing paths with temporary private state.
- End-to-end API workflow: 19-group catalog, a detached offline ADD/SUB job with an intentional mismatch, 784 retained case results, persisted event replay, CSV and PDF export, idempotent CSV reimport, SQLite connection and history readback passed. This is an offline fixture, not a hardware result.
- Valid 34,603,348-byte CSV export/import was verified, covering the former 32 MiB API limit mismatch.
- Python, host C and host assembly example bundles each passed with their independent expected data and failed with their negative dataset (six actual worker runs).
- Generated ESP32-C6 adapter C was compiled against fixture SDK headers. Mocked SDK/serial tests cover completion tokens, incomplete observations and the three-attempt no-reset recovery policy.
- JavaScript syntax, group-number helper behavior, unique HTML IDs and referenced element/label targets were checked. No untrusted `innerHTML` sinks were introduced.
- Native vendor hashes and upstream snapshot hashes passed the release checker. Wheel package data includes HTML/CSS/JS, the public catalog and launcher.
- External SQLite parent permissions, unowned launcher environments, malformed selections, slash-containing report IDs, CSV limits and exact large integers have regression coverage.
- Review regressions also cover the macOS default path, server-pinned physical identities and flash-boundary substitution guards, history pagination, immutable database destinations, per-board uploaded evidence, NOT_RUN accounting, host descendant cleanup, exceptional output handling, cached job reselection and reversed report responses. Node VM tests execute the actual frontend functions with controlled DOM/API substitutes; they are separate from browser acceptance.

## Not verified in this workspace

- Actual ESP-IDF build/flash, target instruction execution, hardware timing, LCD output, USB hotplug and serial-driver reset-line behavior.
- Live MySQL/MSSQL servers and real operating-system credential services. SQLite/outbox uses real temporary database files; secret-store boundary tests use an explicit test backend.
- Windows/macOS double-click execution. The launchers were code-reviewed and launcher logic was tested under Linux; ZIP executable permissions are verified separately.
- Desktop/mobile visual acceptance: the connected browser extension was unavailable, and the cloud browser could not reach the isolated coding server (connection refused). No browser UI pass or screenshot is claimed. Responsive styling and JavaScript were checked at source level; API/static serving checks passed.
- Actual SDK/bootstrap downloads or deletion of real user environments. Ownership/cleanup tests use temporary test-only directories.
- Public GitHub deployment or public catalog publication. No repository has been published by this task.

## Known behavior boundaries

- The legacy native runner has no no-flash resume entrypoint after an interrupted invocation. Passive reconnect preserves the original error and explicit unsupported continuation status; it never silently reflashes or converts partial rows into PASS results.
- Python uploads use the documented structured interface; arbitrary pytest scripts need an adapter.
- Public catalogs remain unverified unless scoped evidence is provided. Registering one physical unit does not validate a generic model rule.
- Running UI runtime removal and adopted external SDK mutation are blocked. The root launcher owns its web environment.
- Incremental event replay currently scans the persisted log from its beginning. Pagination bounds each response; very large logs may benefit from a future offset index. This is a performance limitation, not a loss of event evidence.

The earlier v0.1.0 record follows unchanged for historical context.

---

# Validation record

Release: 0.1.0. This record distinguishes implementation checks, historical evidence,
and acceptance that requires the user's machines and targets.

## Observed checks

- Integrated offline test suite: 116 tests passed, with seven additional subtests.
- Original preserved native regression suite: unittest reported `Ran 68 tests` and
  `OK (skipped=3)`. Skips cover the optional native-emulator class and PDF text
  extraction checks whose optional dependencies are absent in the development venv.
- Native source preservation: all 42 original files match the supplied archive.
- Native catalog: 19 instruction groups, 6,710 independently identified cases.
- Full upstream source: all 4,804 files materialized and matched their expected hashes.
- Upstream catalog: 2,174 program candidates, including eight explicit NORUN entries.
- Historical v3.1 hardware evidence imported: 13,420 PASS case results and
  134,200,000 timing samples across the two boards, with N=10,000 per case.
- Historical v3.0 evidence imported: 13,420 PASS case results and 1,342,000 timing
  samples, with N=100 per case. These are imports of previous runs, not new runs.
- Real local subprocess fixtures exercise successful responses, intentional mismatches,
  stale and missing results, timeout, cancellation, and literal arguments/environment.
- Offline report checks cover HTML filtering/pagination/Detail, escaping, per-case SD,
  CSV/JUnit outcomes and empty runs. A one-page portrait PDF was rendered and inspected.
- POSIX launchers passed shell syntax checks. Python modules passed syntax checks.
- Review regressions cover same-line contradictory verdicts, non-finite simulator
  evidence, broken console delivery, idempotent replay after source removal, POSIX
  virtual-environment symlinks, relative DUT provenance, queued-job cancellation,
  detached native child cleanup, retained ownership on uncertain cleanup, and
  aggregate errors in JUnit. See `docs/REVIEW_RESOLUTION.md`.
- Local development used Python 3.12.14. The managed environment pins Python 3.12.12;
  its doctor correctly reports the local version difference. This is not evidence
  of a clean installation through the managed setup launcher.

## Unverified acceptance gates

No new ESP-IDF compilation, firmware flash, board run, Sail/UDB run, Wally RTL run,
Docker image build, live SSH/CLEAR run, or clean-machine installation was performed.
Windows/macOS process behavior and the clean OS/architecture installation matrix
remain unverified. The GitHub Actions workflow is supplied but has not run remotely.
The optional emulator, actual course simulator and Wally baseline remain external
acceptance requirements.

## Explicit implementation limits

- Native firmware builds remain fresh per run; shared cache primitives are not wired
  into that engine. No compilation speedup is claimed.
- Native cancellation is deferred to the end of the current legacy invocation.
- Native execution preserves complete groups; it does not execute arbitrary partial
  selections of individual cases.
- Upstream capability selection remains UDB/target-specific. Indexing the complete
  source does not mean an ESP32-C6 can execute every upstream extension.
- Linux container setup requires an existing working container engine. Its supplied
  source Dockerfile has some mutable OS/bootstrap layers; the resulting image ID is
  recorded, but the build is not claimed to be fully reproducible.
- SSH placement assumes synchronized/shared files. Durable remote job reattachment
  and confirmed remote cancellation are not implemented.
- Debug interfaces and FastAPI UI remain design contracts, not deployed features.

  Update for v0.2.0, 2026-11-11: the local FastAPI UI is now implemented; its verification boundaries are recorded above. The debug-interface acceptance gate is unchanged.

## Acceptance on the target machines

Start with core and native doctor checks, verify physical port/board mapping, then
run one complete ADD group before the full 19-group plan. Confirm LCD output,
requested/received N, independent expected/actual values, and report readability.
Compare the complete run with the original engine's 6,710-case baseline per board.
Retain raw logs and artifacts for any difference; a timeout or incomplete run must
remain an operational error rather than a passing case count.

For upstream/Wally, first choose the project-approved checkout, target configuration,
execution command and one known-good self-checking ELF. Validate PASS and deliberate
mismatch handling before a full target-eligible run. Do not infer Wally correctness
from the earlier GCC, lint, or Spike infrastructure smoke checks.
