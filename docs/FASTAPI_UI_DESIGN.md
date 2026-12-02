> Implementation status, 2026-11-11: v0.2.0 implements the local console described in `WEB_CONSOLE.md`. This original design is retained for rationale; it is not verification evidence. See `VALIDATION.md` for software, hardware and platform-specific coverage.

# Historical FastAPI UI design — v0.1.0 proposal

At v0.1.0, the UI was deferred and the package contained no FastAPI server or frontend.
The following proposal is historical context; the current v0.2.0 implementation and
HTTP contracts are documented in `WEB_CONSOLE.md` and `WEB_CONSOLE_IMPLEMENTATION.md`.

A future thin FastAPI adapter will call the existing catalog/planning/run services.
Long builds, flashing, serial collection, and simulations run in a separately
supervised worker process. They must not run inside an HTTP request's event loop.
The CLI remains independently usable.

| Screen | Information and controls |
|---|---|
| Environment | Setup plans, installed tool identities, readiness and repair results |
| Targets | Device identity, profile, backend capabilities and ownership |
| Catalog | Provider/source identity, requirements, filters and exclusions |
| Run setup | Immutable plan, target selection, repeat policy and evidence settings |
| Live run | Phase timeline, actual task/case progress, logs and cancellation state |
| Results | Summary, per-case Detail, expected/actual, measurement definition, reports |
| Compare | Same-case/same-policy comparisons with changed-source/tool warnings |
| Simulator | Optional debug controls only when the backend advertises support |

Proposed API version: `/api/v1`.

| Method/path | Contract |
|---|---|
| `GET /capabilities` | Framework, plugin, and schema versions |
| `GET /targets`, `GET /tests` | Paginated target and test catalogs |
| `POST /plans` | Read-only plan validation, no hidden installation or flash |
| `POST /runs` | Submit a plan using an idempotency key; return run ID |
| `GET /runs/{run_id}` | Durable status and phase durations |
| `GET /runs/{run_id}/events` | SSE with sequence IDs and Last-Event-ID replay |
| `GET /runs/{run_id}/cases` | Paginated results with target and attempt identities |
| `GET /runs/{run_id}/case-results/{case_result_id}` | One unambiguous observation |
| `POST /runs/{run_id}/cancel` | Request cancellation; acknowledgment is separate |
| `GET /artifacts/{artifact_id}` | Verified files through opaque artifact IDs |
| `POST /environments/plans`, `POST /environments/jobs` | Setup planning and worker jobs |
| `POST /debug-sessions` | Optional separate simulator sessions |

Persist an event before publishing it. Reconnecting clients deduplicate by run ID
and sequence and replay missed events. Browser disconnects must not stop workers.
An API restart reads saved state; it must not resubmit uncertain jobs. Stream
coalesced progress, not every one of millions of timing samples.

Start with one local supervisor and file artifacts, optionally adding SQLite for
job metadata. Do not require Redis, Celery, or a Node build for the local UI.
Use SSE for progress and WebSocket only when interactive debug controls need it.
Batch runs and debug sessions hold separate explicit resource ownership.

The future service defaults to loopback with session authorization and controlled
origins. It must validate artifact access, forbid arbitrary filesystem/command
endpoints, and retain the existing immutable-plan and source-revalidation checks.
A shared deployment needs explicit user/role checks for hardware and installation.

Acceptance: reconnect and API restart do not duplicate jobs; log backpressure does
not alter measurements; cancellation truthfully distinguishes request/acknowledgment;
case results remain keyed by target/case/attempt; reports remain downloadable after
the browser closes. These future acceptance checks have not been executed.
