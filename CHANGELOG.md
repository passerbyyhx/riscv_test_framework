# Changelog

## Unreleased

- Reclaim owned per-attempt uploaded-asset workspaces and Native compiler
  intermediates after confirmed process exit, preserving SDKs, shared caches,
  uploaded originals, report/log evidence and required firmware.
- Retain workspaces when termination or firmware preservation is uncertain;
  keep UNKNOWN results and reconciliation requirements when cancellation is
  requested. Normalize failed process-tree termination as ProcessCleanupError.
- Add offline regression coverage for cleanup ownership, lifecycle failures,
  Windows junctions, artifact preservation and cancellation precedence.

## 0.2.2 - 2026-11-11

- Add All dependencies for sequential per-profile checks and eligible managed installations, retaining individual readiness, outcomes and parent-job evidence; keep cleanup profile-specific and prevent readiness probes from pulling container images.
- Start the Windows/macOS double-click launchers with explicit background mode, verify project/source health before opening the browser, retain private UTF-8 service logs and exit the startup scripts after three seconds; keep direct Python and the Linux launcher foreground by default.
- Suppress separate Windows consoles for managed background probes, dependency commands and execution children while preserving their logs, process groups and cancellation behavior.
- Require confirmation of the selected dependency profile and authoritative owned target before clearing installed dependencies; cancel without a clear request and reject changed evidence or active-job state. Keep technical job IDs in metadata instead of the primary summary.
- Show In progress for running phases without a reliable total, retaining actual counts when available and distinct waiting/terminal status labels.
- Fill the available workspace width, widen the desktop sidebar and add a remembered accessible icon-only collapse mode; keep instruction cards in a grid with number, instruction and case count in a wrapping line.
- Prevent stale interface assets with revisioned script/style URLs and no-store responses for both console document entries and static resources; label the in-page action Refresh data to distinguish it from browser reload.
- Present dependency checks as readable version summaries with expandable technical evidence; use high-contrast shared log surfaces, fixed-width status labels, full-width operation controls and a solid danger variant for clearing dependencies.
- Keep dependency permission facts vertically aligned with right-side Yes/No labels, group device connection details below its name, and align current and per-stage progress tracks with shared containers.
- Temporarily hide Test database and stop automatic connection loading and synchronization by default, retaining its implementation, settings, data and protected API for later development.
- Show saved reports as a row-based list with its own combined filters, preserving search, pagination and source IDs; display the recorded start time rather than history insertion time.
- Adopt the supplied ACT4 timing report's readable typography scale through shared semantic roles: larger body/table/control text, clearer secondary text and consistent line heights, with wrapping layouts instead of tiny mobile text.
- Standardize the existing console component inventory and spacing roles, retain the instruction-card grid, and add report collapse controls without discarding search/filter context.
- Use a locale-independent local date/time format, compact circular help controls beside field labels, inset select indicators and consistent status-marker alignment.

- Add report Board/Instruction/Outcome filters, a failed-case shortcut and reset, and a keyboard-accessible Export menu for CSV/PDF while retaining HTML.
- Display English report names with underscore separators, board and group scope plus recorded local start time; keep outcomes in status labels and retain original IDs for search and traceability.
- Add Activity status/type/search filters and a confirmation dialog for hiding only finished matching jobs in the current browser/project; preserve reports, logs and running or unresolved jobs.
- Replace unknown-total operation counters with phase states, distinguish current progress from event history, and complete a successful native environment check before board preparation.
- Shorten partial discovery notices, render model-rule validation objects as readable states, use Confirm physical board, and explain native run evidence separately from public model-rule validation.
- Record the two authorized COM7 XIAO runs: 6,710 and 1,152 actual passing cases, with 100 timing samples per case; retain their tested source revision separately from the later interface follow-up.

- Centralize console design tokens, shared page names and action/help definitions; align headings with navigation and clarify the three configuration steps.
- Add keyboard, pointer and touch help; show a collapsible recent-activities list with consistent View activities links.
- Keep dependency operations on their page with per-profile job tracking, readiness evidence and paged diagnostic logs.
- Preserve valid serial devices when individual interfaces lack a port; distinguish partial discovery, malformed-only enumeration and an empty scan. Isolate unrelated portless USB records in execution checks and the console's preserved-runner adapter while still rejecting portless records carrying the selected chip identity, port substitution and duplicate identity.
- Diagnose SDK/tools/Python selection and tool versions, retain complete redacted subprocess output, and protect explicit installation targets and ownership boundaries.
- Keep setup-plan free of environment bootstrap when the core environment is absent.
- Add immediate unbuffered startup feedback and reject reuse of a different or unverified running source revision.
- Retry transient Windows state-file replacement conflicts without losing atomicity, and retain vendor cleanup ownership when forwarding the original CLI on Windows.
- Declare the existing ASGI tests' httpx requirement as a development-only dependency; runtime requirements are unchanged.
- Record offline verification separately from service, SDK, browser and hardware acceptance. No repair archive is produced by this source change.

## 0.2.0 - 2026-11-11

- Add a local-only FastAPI console with responsive instruction-group selection, durable worker jobs and stage progress.
- Add separate public model catalogs, private device registrations, manual versioned catalog updates and explicit model-validation provenance.
- Add uploaded Python/C/assembly test assets and layered validation with independent expected data.
- Add lossless CSV report restoration, PDF/HTML exports, private test-history database connections and a local synchronization outbox.
- Add root double-click launchers and framework-owned dependency management; preserve external SDKs.
- Default to serial execution with optional per-board parallel workers; retain first failures and bound reconnect attempts to three with automatic reset disabled.
- Software, hardware, remote database and operating-system verification scopes are reported separately in VALIDATION.md.

## 0.1.0 - 2026-11-10

Initial modular integration release. Adds shared versioned plans/results/events,
a Python facade, configuration profiles, plugin registration, custom data tests,
upstream source catalog and passthrough operations, managed setup launchers,
external simulator contracts, and offline reports. Preserves the native ACT4
3.1.0 implementation and its third-party notices.

The new framework version is independent of the native engine version and the
upstream source snapshot. Full hardware, RTL, and clean-machine acceptance are
not established by offline tests. See VALIDATION.md for observed evidence.

The FastAPI UI is specified but not implemented. The repository's top-level
license selection is intentionally left to the owner before GitHub publication.
