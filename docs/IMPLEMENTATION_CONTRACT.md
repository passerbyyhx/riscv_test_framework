# Implementation contracts

Framework 0.1.0, Python 3.11+. Core contracts are in common/models and common/base_classes.
Plugins expose Provider.discover(options) or Backend.execute(plan, context). Built-in registration belongs in common/registry.py, maintained by the integrating author. No plugin modifies the registry itself.

context.emit(kind, phase="execution", **payload) persists an English JSON event. context.cancel_path exists when cancellation is requested. Backends return BackendResult and preserve raw evidence. Never map exit zero alone to architectural PASS. Counts always declare their unit. Unsupported means not executed, never passed.

Process service contract (execution/process.py): run_command(argv, *, cwd=None, env=None, timeout=None, log_path=None, emit=None, cancel_path=None) returns ProcessResult with returncode, elapsed_s, timed_out, cancelled. argv is a list, env is a mapping of overrides, emit uses the event signature above. Raises OSError if spawn fails. No shell=True.

Provider options contain explicitly selected source/root/data paths. RunPlan.options contains execution options. Every plugin validates its supported options rather than ignoring unknown fields. Test source paths are absolute at planning time; source_sha256 identifies their exact bytes. All new code, docs, comments, messages and examples are English. Root license intentionally deferred to the user; preserve third-party notices.

Vendor source is immutable. The native entry point remains independently runnable. Upstream ZIP is materialized with safe internal links or equivalent resolved copies, never with text substitutes. Environment tool installation and firmware flashing do not occur during planning.

Process supervisors can request `interrupt_before_terminate=True` with a finite
`interrupt_grace_s` to allow a cooperating child to clean up its own detached
commands. The native adapter verifies its command journals after this handshake.
`ProcessCleanupError` means ownership cannot be safely released; the run service
records `UNKNOWN` and retains resource locks until reconciliation.

Reports display `execution_elapsed_s` as the interval after lock acquisition and
before reporting. `end_to_end_elapsed_s` ends after initial report generation and
before final result persistence. It is stored in the final JSON and is available
when regenerating visual reports. Neither metric is per-instruction latency.
