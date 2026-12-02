# Architecture

`RiscvAuto` is the test-author facade. It exposes catalog, plan, and run operations
without acquiring hardware in its constructor. `TestSuite` supplies a readable
scenario object, and `TargetManager` resolves backend profiles.

| Module | Responsibility |
|---|---|
| `common/models` | Typed versioned plan, target, case, context, and result contracts |
| `common/services` | Pure planning, source revalidation, durable runs and event replay |
| `providers` | Native source vectors, full upstream catalog, and custom test manifests |
| `backends` | Native board engine, upstream process boundary, external simulator |
| `execution` | Process control, placement, ownership locks, immutable build cache |
| `toolchains` | Pinned managed setup, environment adoption, readiness verification |
| `reporters` | Canonical JSON, CSV, JUnit, portrait PDF, offline detailed HTML |
| `test_objects`, `test_cases`, `test_data` | Familiar scenario structure and extensions |
| `vendor` | Preserved source snapshots and their existing notices |

Providers and backends are resolved lazily by `common.registry`. External packages
register `riscv_test_framework.providers` or `riscv_test_framework.backends` entry
points. Classes implement `discover(options)` or `execute(plan, context)` and should
declare `api_version = "1.0"`. Use composition; a new backend does not require editing
a central driver conditional. Unknown backend fields are rejected.

Plans capture exact source hashes, resolved target settings, selections, and options.
They have a canonical digest. Execution verifies the digest and source bytes again
after acquiring resources. Changes require a new plan. API clients cannot treat a
mutable Python dictionary as an approved plan after modifying it.

A run has a unique run ID and attempt ID. Reusing an idempotency key returns the
existing state and never reruns a flash. A retry uses a new key and attempt. Event
sequence and JSONL persistence precede console publication. Interrupted workers and
stale locks require reconciliation, not automatic resubmission. Resource locks share
the configured cache root across result directories; independent installations must
use the same `RISCV_TEST_CACHE` to coordinate the same physical devices.

Replay of an existing idempotency key validates the immutable plan identity but does
not require the old source files to remain present. A new execution always rechecks
live inputs. A failing console subscriber is disabled after durable event append;
its failure is retained as a delivery warning rather than aborting the worker.
If dependent process termination cannot be verified, the run becomes `UNKNOWN` and
resource locks remain in place with a reconciliation reason. Inspect the recorded
process and device state before manually recovering those locks.

Correctness and execution completion are distinct: `PASS` requires backend evidence;
`COMPLETED` is only successful build/generation; `FAIL` is an observed mismatch;
`ERROR`, `TIMEOUT`, `CANCELLED`, `INTERRUPTED`, and `NO_TESTS` are not passes. Counts
always name their unit. Upstream program counts and native individual-case counts
are never added into a single case denominator.

The native integration preserves its firmware, instruction measurements, serial
protocol and reports. Generic cache primitives are available to build-provider
plugins; the native compatibility engine still builds fresh firmware. Cache support
alone does not establish native build reuse or a measured speedup.

The upstream integration preserves original generators, configuration, UDB/Sail,
self-checking ELF, simulator, and coverage workflows behind a subprocess boundary.
It exposes their commands rather than porting upstream internals into the new core.
Full catalog inclusion does not mean every target supports every test. Stateful
privileged tests are not automatically repeated like isolated arithmetic cases.

See `SIMULATOR_INTERFACE.md`, `UPSTREAM_COMPATIBILITY.md`, `NATIVE_COMPATIBILITY.md`,
and `FASTAPI_UI_DESIGN.md` for adapter and future UI details.
