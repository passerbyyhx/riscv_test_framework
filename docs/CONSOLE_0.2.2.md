# Integrated console corrections, version 0.2.2

This document describes source behavior. It is not a record of Windows launcher,
browser, SDK installation or hardware acceptance. See `../VALIDATION.md` for the
checks actually run. The standalone 0.2.1 startup patch is not applied first.

All dependencies combines four per-profile readiness checks and eligible managed
installations within one Activity job. Cleanup remains profile-specific and
requires confirmation. See `ALL_DEPENDENCIES.md` for scope, cancellation,
ownership and verification boundaries.

## Shared appearance and copy

`web_console/static/tokens.css` owns shared colors, font families, typography,
spacing, widths, radii and theme overrides. `app.css` consumes those tokens in
public classes and page layouts. Page headings use `.page-title` with shared
`--page-title-size`, `--page-title-weight`, `--page-title-tracking` and
`--page-title-line-height`. The initial values are responsive 28-36px, weight 600,
tracking 0 and line height 1.25. Adjust a shared role rather than adding a local
heading override. Numeric scale tokens are primitives; semantic aliases describe
component roles. Responsive breakpoints remain explicit media-query conditions.

Public role tokens include `--body-font-family/size/weight`,
`--body-line-height/tracking`, `--section-title-font-family/size/weight`,
`--section-title-line-height/tracking`, `--control-font-family/size/weight`,
`--control-height/radius`, `--sidebar-width`, `--content-max-width` and
`--content-gutter`. The slash notation here abbreviates separate property names.
Shared `.page-title`, `.section-title`, `.body-text`, `.button-text`,
`.label-text` and `.text-help` classes consume those roles. Mobile role overrides
live in the token file; page-local rules should not duplicate them.

Page definitions and common dependency actions/help live together in `app.js`.
They synchronize navigation, h1, breadcrumb and browser title. The seven names
are Run tests, Activity, Reports, Devices & models, Test assets, Dependencies and
Test database. Page-title periods and decorative eyebrow text are removed;
meaningful field/report labels remain. Configuration steps are 01, 02 and 03.
Import CSV remains a file-selection action without its former arrow.

Shared help is available by pointer, keyboard focus and touch. Escape and outside
interaction close it. Important operation consequences stay visible. Actual
font rendering, zoom, viewport clipping and assistive-technology behavior still
require real-browser acceptance.

## Activities and dependency evidence

Latest activities initially collapses the five newest tasks. Its summaries
include action/type, applicable profile, time and status. Polling retains
disclosure and focus state. View activities is the common explicit navigation
action; the navigation page itself remains Activity.

Dependency submissions stay on their page. Per-profile job identity and request
generations prevent an old response from replacing a newer result. Operation
state and readiness are shown separately; COMPLETED never supplies missing READY
evidence. Backend ownership and admission rules remain authoritative even when
a frontend button is disabled. Reconnection only reads existing job evidence.

Clear installed dependencies first opens a confirmation showing the selected
profile and the exact `clear_target` supplied by its recorded readiness result.
An eligible target requires complete current evidence, exclusive ownership,
clear permission and an idle framework. Cancel and Escape send no clear POST.
Confirmation rechecks the profile, target, result identity/generation and active
job state; changed or missing evidence closes the dialog and requires a fresh
readiness check. Backend ownership and resource guards remain the final removal
authority. Reports, logs, registrations, credentials, adopted SDKs and shared
external tools are preserved. This dialog is separate from Activity's Clear jobs,
which only changes browser list visibility.

The primary operation summary uses its readable action/profile and separate task
and readiness labels. The job ID remains in Dependency result metadata for
technical traceability. All framework-managed background probes request
`CREATE_NO_WINDOW` on Windows; dependency commands and execution children use the
same shared process helper. Detached supervisors and the background server use
`DETACHED_PROCESS` instead, without combining the two flags. Output remains in
the owned job/service logs, and process-group cancellation policies are retained.

Complete subprocess streams are redacted before their bounded diagnostic records
are written. Pagination never authorizes arbitrary file access. Logs, device
registrations, credentials and reports remain private runtime data.

## Device discovery

Missing or empty port records are isolated during discovery. A mixed scan
returns PARTIAL and retains valid devices. All-malformed interfaces return
DISCOVERY_ERROR; a genuinely empty scan remains an ordinary empty result. The
response reports skipped_count and at most twenty index/reason diagnostics.
Driver absence and provider failure are still separate failures. No old scan is
substituted for the current observation.

Before execution and at probe/flash boundaries, enumeration must finish before
any identity decision. Records without a port that do not carry the selected
chip's identity are excluded from serial candidates. A portless record carrying
that identity still blocks execution, as do a missing/substituted target, a
duplicate selected port or a conflicting physical identity. An enumeration
failure is never accepted as a partial observation.

The console-only native adapter applies the same candidate rule to the preserved
engine's port list, including missing fields, None and empty strings. Valid
vendor records retain their original fields. The vendor source and its plain
CLI remain unchanged. This follow-up is covered by synthetic-interface tests;
the later authorized full/subset physical runs are recorded in VALIDATION.md.

Shared USB IDs still produce candidates, not proof of a XIAO commercial model.
Registration, chip identity, resource locking and flash-boundary verification
remain strict. Discovery success alone does not establish serial or flash safety.

## Source and environment identity

The root document and `/static/index.html` both reference scripts and styles
with the running source revision in their URL. Console documents and static
responses use `Cache-Control: no-store`, as API responses already do. A normal
in-page Refresh data action updates data only; browser reload loads interface
changes. When recovering a page cached by an earlier version, a fresh root URL
with a new `?ui=` value can obtain the revisioned entry without deleting browser
cache, profiles or private console state.

Health reports a runtime/static-source digest frozen at app creation. The digest
ignores Git, timestamps, private state and virtual environments. Launcher reuse
requires both the same project and the same known source revision. Legacy or
different revisions produce a restart explanation without terminating a service.

The UI Python, core Python and SDK Python have different responsibilities. Native
diagnostics report actual selected paths and their sources, manifest-required
tools, supported target, versions and interpreter identity. Source repairs and
mocked checks do not turn an absent SDK into an installed one.

## Verification layers

The offline runner can use an explicit existing development interpreter and
read-only `--wheel PATH` arguments for already cached pure-Python test packages.
It never installs or extracts those packages. Example with an already prepared
development environment: `.dev-venv/Scripts/python.exe -B scripts/run_offline_tests.py`.
Its parent-process guards are not inherited security controls for subprocesses;
the checked-in subprocess fixtures themselves must remain offline.

- Offline: deterministic Python fixtures, in-process ASGI requests, synthetic
  serial records and Node DOM/API substitutes. No HTTP service or board is needed.
- Browser/platform: real rendering, mouse/keyboard/touch and actual launcher use.
- SDK: approved real installation/recovery, doctor and a build without flashing.
- Hardware: separately scoped passive enumeration, serial communication and flash.

Keep each layer's result explicit. A skipped layer remains unverified.

## Live-feedback interface follow-up

Typography follows the readable scale of the supplied ACT4 timing report. Shared
roles set body/table/control/label text to 1.125rem (18px at the browser default),
help/code/metadata and small buttons to 1rem, badges to .875rem and section titles
to 1.375rem. Controls have a 3rem minimum height. Functional content fills the
available viewport with shared gutters; the desktop sidebar is 18rem expanded
and 4.5rem collapsed. Small-screen layouts wrap or stack instead of reducing reading text to
6–11px. Group cards adapt to the available width, tables scroll inside their own
containers, and the lighter theme uses stronger muted-text and placeholder color.
Original pixel primitives retain their literal meaning; components consume
semantic roles so these scales can be changed together from tokens.css. Static
breakpoint checks establish these constraints, not rendered visual acceptance.
The help trigger remains an independent 24px circle with a 13px question mark.
The connection dot and title share one centered heading row; the version occupies
its own following line, aligned using marker-size and action-gap roles.

The report library is a row-based table with Report, Started, Status, Cases and
Source columns. Its Filter disclosure offers Status, Source, Board and Instruction
group; Search reports stays visible outside it. Conditions combine, and Clear
filters resets them. Board/group choices come from saved report metadata. Started
uses the actual recorded start, including compact history metadata; missing start
time is Not recorded, never the report's insertion or finish time. Original IDs
remain available as secondary text and search keys.

Dependency checks show readable check names and versions. Per-check Technical
details retains the raw structured evidence, with disclosure/focus state preserved
during updates. Diagnostics, worker output, events and result metadata use the
same foreground/background roles in both themes. Permission facts use right-aligned
Yes/No/Unverified labels; they describe policy, not executed outcomes. The operation
help is consolidated above the three full-width buttons. Clear installed dependencies
uses the shared solid danger variant and the target-specific confirmation above.

Reports has a Filter disclosure with Board, Instruction and Outcome conditions.
Search combines with these conditions; Failed test cases only selects FAIL,
without treating ERROR, TIMEOUT or NOT_RUN as passing or as assertion failures.
Clear filters resets conditions and pagination. Mean and standard deviation
display their recorded cycles or ns unit; exact integer evidence remains text.

Export opens a keyboard-operable menu containing CSV and PDF. HTML remains a
separate action. Arrow keys, Escape, Tab and outside interaction are supported;
format activation restores focus to Export. UI downloads use a readable report
name and a short ID suffix. These controls do not change export data or the
existing generic exported HTML's interaction features.

Display names use English words and underscores:
`Board_TestScope_YYYYMMDD_HHMMSS`, using recorded start time in the viewer's local
timezone. Examples: `XIAO_ESP32_C6_AND_SLL_ADDI_20261111_232132` and
`XIAO_ESP32_C6_All_19_Groups_20261111_231616`. All-groups is used only when the
recorded catalog ID and complete group set match the loaded catalog. Longer
partial selections use a group count. The outcome stays in its status label;
the original ID remains available in details and search. Missing board/scope/time
fields are omitted rather than reconstructed. Old history summaries receive
compact naming metadata only in read responses; their JSON and hashes stay intact.

Activity's Jobs header has a Filter button showing the number of applied
conditions. Its panel starts collapsed and offers Status, Type, Profile and
Instruction group selections; profile and group choices come from actual
recorded job requests. Search jobs is the final, supplementary field. Status and
Type both use All as their default option label.
Clear filters resets these selections without restoring hidden job IDs.
Clear jobs first shows a
modal with the current matching finished-job count, filter scope and recorded
date range. Cancel and Escape leave visibility unchanged. Confirm rechecks only
the approved snapshot and excludes active, unknown and unresolved tasks. It
hides IDs only in browser localStorage keyed by project fingerprint, preserving
reports, logs and original job data. Other browsers retain their own lists.
Storage failure is explicitly labelled Session only. UI verification must not
clear the user's actual history merely to test this behavior.

Running phases without a reliable total show only In progress with an
indeterminate track; waiting and terminal phases retain their own status labels.
Known totals retain actual counts and readable units. Current stage and Event
history are labelled separately; log following remains conditional on the user's
scroll position. A READY native environment stage completes before board
preparation.

Partial discovery with usable devices has a concise neutral result and ignored
interface count. Actual failure diagnostics remain visible, while generic model
identity guidance moves into help. Model-rule states are readable labels, empty
scopes are omitted, and the registration heading is Confirm physical board.
Device cards keep Port and Chip together directly below the device name, with
explicit labels and shared spacing rather than a detached metadata paragraph.
Native hardware-counter case observations are explained separately from public
catalog model-rule validation; the legacy aggregate false flag is retained in
original evidence rather than used to negate an observed native run.

Shared UI date/time labels use `YYYY-MM-DD HH:mm:ss` in the browser's local time
zone, independently of its display language. Reports and event history therefore
use the same numeric format. Original ISO timestamps and report naming evidence
remain unchanged; missing or invalid dates are not replaced with invented times.

The preserved native engine still generates its richer timing_report.html with
Board/Instruction/search/Detail controls for each actual native run. The generic
console HTML export remains a separate renderer; full parity with that native
report, including structured Detail and group browsing, is not claimed here.
