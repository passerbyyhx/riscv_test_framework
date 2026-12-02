# Web Console Implementation Contract

The user authorized implementation after the design discussion. This contract records scope, not verification success. Original CLI behavior must remain usable. All code, UI copy, comments and documentation are in English.

## Settled requirements

- Local-host-only FastAPI UI, double-click root launchers for Windows/macOS/Linux.
- Check/install/clear framework-owned exclusive dependencies only. Adopted external SDKs are never deleted.
- Instruction-group checkboxes plus comma-separated group numbers, select-all/clear; responsive honest stage progress.
- Durable jobs, default serial with optional parallel independent boards, per-device exclusion. Non-framework test failures continue other executable tests. Unknown failure cause stays unknown.
- HTML-like result viewer; PDF and versioned CSV export; CSV import restores reports including exact large integers and timing metadata.
- Optional MySQL/MSSQL/SQLite TEST HISTORY connections, local outbox when disconnected. Never mix history with board catalog storage.
- Database connection settings are local; secrets use an available secure OS keyring and never plaintext fallback. Secrets excluded from Git, logs, reports and release packages.
- Separate public versioned board catalog, local user model rules and physical-unit registrations. Weak shared USB identifiers produce candidates. First match by unvalidated rules requires unit confirmation. Confirmation does not validate the general rule.
- Public catalog updates are checked and notified, applied manually, with version pinning for running jobs and local data preserved. Updates never import or execute Python.
- Upload Python scripts and C/assembly programs with data; static/contract/capability/compile/offline/real-hardware validation states stay separate. Never import uploaded scripts inside the API server. Execution requires an explicit action.
- User-confirmed recovery defaults: at most three automatic reconnect attempts, automatic hardware reset disabled. Never automatically reflash to recover.
- Implemented, software-tested and hardware-tested are separate statuses; there is no hardware in this workspace.

## Shared module contracts

Modules are under web_console, root owns app.py and settings.py. No worker changes another worker files, packaging metadata, shared environment, or Git index.

- jobs.py: JobManager(project_dir, state_dir). submit_run(request), submit_maintenance(action, profile), cancel(job_id), list_jobs(), get_job(job_id), events(job_id, after=0). Job dictionaries include id, kind, status, phase, progress, stages, created_at and error; event dictionaries include sequence/kind/phase. Local job worker processes must survive a browser disconnect. Maintenance actions check/install/clear. Native run request: {mode:'native', groups:[names], boards:[{profile_id,port,identity_id?}], parallel:false, timing_repeats:100}; asset mode additionally asset_id. Explicit offline demo mode exercises reports without representing a hardware pass. Native groups: discover from NativeProvider and preserve full-group selection. Keep per-case timing semantics.
- history.py: HistoryStore(state_dir). save(report, source='run'), list_reports(), get_report(id). DatabaseManager(state_dir) manages local nonsecret settings + keyring, test/save/list connections, sync pending/history. SQLite via stdlib is acceptable; remote drivers are optional and missing requirements must be explicit. Public facade names can be adapted by root but document actual signatures.
- report_io.py: export_csv(report)->bytes, import_csv(bytes)->dict, export_pdf(report)->bytes, render_report_html(report)->str. Export/import must round-trip canonical nested report and 64-bit statistics. Legacy CSV is partial and marked so. Untrusted report text HTML-escaped.
- devices.py: DeviceRegistry(state_dir, project_dir). discover(), list_profiles(), save_profile(data), confirm(device_id, profile_id, alias=''), check_updates(), apply_update(data). Bundled public catalog files under web_console/catalog/. Passive USB discovery by default; optional pyserial absence is explicit. Stable identity is separate from port and bridge identity. User local data is never written to public catalog. Updating catalog cannot silently override user models; validate schema and preserve rollback snapshot.
- assets.py: AssetStore(state_dir, project_dir). upload(filename, bytes), list_assets(), get_asset(id), validate(id, execute=False, target=None), execution_spec(id, options=None). Uploads stored outside source, versioned, safe ZIP handling with size/member/path/symlink limits. Python/C/assembly + JSON/YAML data; explicit supported execution contracts, separate capabilities/status. Child worker may be in asset_worker.py. Never claim subprocesses are security sandboxes. Provide usable examples + contract documentation in owned docs/example files.

## API contract for the plain HTML/CSS/JS frontend

All JSON responses return actual backend data. GET /api/session -> {token,version}; mutating requests carry X-Console-Token, same-origin only. GET /api/groups -> {groups:[{id,name,index,case_count}], catalog_id}; group numeric input maps to displayed snapshot. GET /api/jobs -> {jobs}; POST /api/runs -> job; GET /api/jobs/{id}; GET /api/jobs/{id}/events?after=N -> {events}; POST /api/jobs/{id}/cancel. SSE optional; polling with persisted sequences acceptable.
GET /api/reports -> {reports}; GET /api/reports/{id}; GET /api/reports/{id}/export?format=csv|pdf|html; POST /api/reports/import multipart file.
GET /api/devices -> {devices}; GET /api/board-profiles -> {profiles}; POST /api/board-profiles; POST /api/devices/confirm JSON; GET /api/catalog/update; POST /api/catalog/update JSON.
GET /api/assets -> {assets}; POST /api/assets/upload multipart; POST /api/assets/{id}/validate JSON.
POST /api/dependencies/{check|install|clear} JSON {profile:'core'|'native'|'upstream'|'ui'} -> durable job. UI own running environment cannot be removed online.
GET /api/database/connections -> {connections}; POST /api/database/test JSON; POST /api/database/connect JSON; POST /api/database/sync JSON; GET /api/database/history. Secret values never returned.
GET /api/health -> project fingerprint, state/version. All supported operations visible; unsupported/unverified operations honestly labelled with reasons.

## Version 0.2.2 additions

GET /api/health additionally returns source_revision, a SHA-256 runtime/static
source identity frozen at service creation. Project identity alone does not
authorize launcher reuse of a different or unverified source revision.

GET /api/jobs/{id}/log accepts source=diagnostics|worker, a nonnegative byte
cursor after, and a limit from 256 through 65536 bytes. It returns source, after,
next_after, text, has_more and available; reset signals that a replaced log must
be read again from zero. Reads are confined to fixed filenames in an existing
job directory. Unsafe partial/oversized worker lines are explicitly omitted.
Maintenance subprocess diagnostics are written in bounded redacted records.

GET /api/devices can return PARTIAL when valid devices survive malformed
interfaces. skipped_count and bounded index/reason diagnostics explain omitted
records. All-malformed enumeration remains DISCOVERY_ERROR and an empty scan is
not a driver failure. Physical identity checks at destructive boundaries remain
strict.

The dependency UI reads maintenance_result from the durable job and keeps its
readiness separate from task completion. Page changes and reconnects do not
resubmit the dependency action.

## Validation

Use focused unittest tests for data boundaries, CSV roundtrip, private-data exclusion, device identity conflicts, worker failure isolation, local database backfill/idempotence, API local-only/token protections. Run existing suite, offline full UI flow and desktop/mobile browser checks if available. Do not execute actual board flash, install external SDKs or delete user environments during verification.
