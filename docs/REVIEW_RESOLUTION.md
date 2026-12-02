# Release review resolution

Version: 0.1.0. Review date: 2026-11-10.

The initial integration review identified 16 actionable issues. Each was corrected
and independently checked again against the final implementation. Four upstream
fixes needed an additional pass to preserve original argument semantics and handle
interruption during task submission. No actionable findings remained in that review.

| Area | Resolution | Regression evidence |
|---|---|---|
| Native child lifetime | Cooperative interrupt, command-journal verification, retained locks when cleanup is uncertain | `test_native_adapter.py`, `test_execution.py`, `test_run_service.py` |
| Non-finite simulator values | Reject constants and overflowing exponents before comparison; validate plugin evidence inside the run error boundary | `test_simulator.py`, `test_run_service.py` |
| Native DUT provenance | Resolve against actual cwd, PATH and debug settings; pin bytes while preserving non-executable arguments | `test_upstream_review.py` |
| Contradictory summaries | Parse every PASS/FAILED/SIGRUN token, including adjacent tokens on one line | `test_upstream_review.py` |
| Remote output paths | Map active placeholders in argv and environment before quoting; preserve disabled debug and stdout-only commands | `test_upstream_review.py` |
| Batch interruption | Cancel active and queued work, including interruption during submission; record unsubmitted cases | `test_upstream_review.py` |
| Managed upstream tools | Activate mise explicitly; use locked workspace Python only for implicit helper defaults | `test_upstream_review.py` |
| POSIX SDK virtualenv | Preserve the executable's virtualenv path rather than resolving its final symlink | `test_bootstrap.py` |
| Aggregate JUnit outcome | Add a run-level failure/error when passing observations do not represent the unsuccessful run | `test_reports.py`, `test_run_service.py` |
| Serial ownership | Use the same trimmed port identity as native invocation | `test_run_service.py` |
| Pre-spawn cancellation | Preserve CANCELLED without requiring a nonexistent process log | `test_simulator.py` |
| Idempotent replay | Return the saved run after source removal; new executions still verify live inputs | `test_run_service.py` |
| Console disconnection | Disable a failed subscriber after durable append and retain its warning | `test_run_service.py` |
| Report time boundaries | Display execution-before-report duration; retain original through-report duration in final JSON | `test_reports.py`, `test_run_service.py` |
| Release source identity | Verify upstream ZIP, catalog and member-manifest digests plus archive size | `test_upstream_review.py` |
| Offline SDK regression | Stub runtime selection so a configured user's SDK cannot trigger a real build during this test | `test_native_adapter.py` |

Test filenames above are relative to `tests/`. The final integrated run passed 116
tests and seven additional subtests. Full native vendor source hashes remained
unchanged. Report layout checks include a one-page A4 portrait summary with full
accounting fields; no cross-case Mean/SD is introduced.

These are local software checks. The review does not establish clean Windows/macOS
installation, live Docker or SSH execution, new board measurements, Wally correctness,
or equivalence of all upstream runtime results. See `../VALIDATION.md` for the
remaining acceptance gates and intentionally deferred features.
