# Execution and simulator integration

Framework version: 0.1.0. Simulator request, result, bundle and trace contract version: 1.0.

This release implements a configurable external-process simulator backend and a Python bundle/trace interface. It does not include an implementation of the course simulator, a live debug server, or a FastAPI application. The optional `DebugSession` protocol defines a future plugin boundary only.

## Simulator as a device under test

Register/select the `simulator` backend and give its target profile an argument list. The launcher replaces the literal `{request}` and `{result}` tokens with per-attempt JSON file paths. It does not invoke a local shell or evaluate configuration expressions.

```yaml
schema_version: '1.0'
id: local-simulator
backend: simulator
capabilities:
  xlen: 32
  extensions: [I]
  requirements: [RV32I]
config:
  command:
    - /path/to/simulator
    - --request
    - '{request}'
    - --result
    - '{result}'
  timeout_s: 300
```

Configuration fields:

| Field | Meaning |
|---|---|
| `command` | Nonempty list of arguments, including both request and result tokens |
| `cwd` | Optional process working directory |
| `env` | String environment overrides; credentials should remain outside committed profiles |
| `timeout_s` | Positive wall-clock timeout; default 300 seconds |
| `execution` | Native, pinned-container, or explicitly mapped SSH placement |
| `bundle` | Optional path to a verified `bundle.json` |
| `max_result_bytes` | Positive result-size limit; default 16 MiB |

Run options are `timeout_s`, `seed`, `instruction_limit`, and `cycle_limit`. The core-owned `provider_options` field is accepted as discovery metadata. Unsupported options are rejected. In particular, native-board `timing_repeats` is not applicable to an arbitrary simulator program: a stateful test must establish its own reset and repetition policy.

Each selected case must provide an independent expected observation in `TestItem.metadata['expected']`. Input is taken from `metadata['input']`. The DUT request deliberately excludes the expected observations. The backend checks the returned actual values itself; a simulator-supplied PASS string or process exit status is insufficient.

Supported comparisons:

```json
{"kind": "exact", "value": 2}
```

```json
{"kind": "masked", "value": 2, "mask": 255}
```

```json
{"kind": "one_of", "values": [0, 1]}
```

An unwrapped JSON value means type-preserving exact equality. Booleans do not equal integers. Masks and values must be nonnegative integers. Alternative lists must be nonempty. Comparison policies are specified by the test/oracle author; the DUT cannot supply or alter them. A new comparison rule requires an independently reviewed plugin or implementation change, not an evaluated expression in YAML.

A request has the following shape:

```json
{
  "schema_version": "1.0",
  "run_id": "run-example",
  "attempt_id": "attempt-example",
  "plan_id": "plan-example",
  "target_id": "local-simulator",
  "target_capabilities": {"xlen": 32, "extensions": ["I"]},
  "limits": {"instruction_limit": 1000000},
  "seed": 123,
  "reset_policy": "fresh-process-per-attempt",
  "measurement_mode": "architectural-observation",
  "cases": [
    {
      "id": "custom:add-one-one",
      "source_sha256": "source-content-digest",
      "input": {"operation": "add", "left": 1, "right": 1},
      "requirements": ["I"]
    }
  ]
}
```

The simulator writes a fresh result file before exiting successfully:

```json
{
  "schema_version": "1.0",
  "run_id": "run-example",
  "attempt_id": "attempt-example",
  "plan_id": "plan-example",
  "target_id": "local-simulator",
  "request_sha256": "sha256-of-the-exact-request-file-bytes",
  "completion": "completed",
  "cases": [{"id": "custom:add-one-one", "actual": 2}]
}
```

Identity fields and the request digest must match. Case IDs must match the requested set exactly, with no duplicates. Missing cases, a missing summary/result, stale attempt identities, malformed JSON, changed requests, and out-of-directory result links produce ERROR. A valid response with a wrong actual value produces FAIL. Empty plans produce NO_TESTS. Cancellation and timeout are operational states; they do not become architectural failures. Additional response fields remain available in the raw artifact but are not silently accepted as verified timing or coverage.

The backend retains the request, complete process log, response, response hash, expected/actual values, and normalized outcome. The result identity includes run, target, attempt, and logical case. One attempt uses a fresh process; there is no automatic retry after an ambiguous completion.

## Simulator as a client

The simulator project can call the framework's `RiscvAuto` facade and services without importing the native board implementation. It can request a catalog/plan/run and consume the persisted events and results. HTTP routes and browser visualization remain deferred; see the API design documentation.

Use `export_bundle()` to export an already built RISC-V ELF:

```python
from backends.simulator import export_bundle

bundle_path = export_bundle(
    "build/test.elf",
    "exports/test-bundle",
    target={"xlen": 32, "abi": "ilp32", "linker_contract": "project-linker-v1"},
    case_ids=["program:example"],
    oracle={"id": "sail-reference", "revision": "selected-reference-revision"},
    termination={"kind": "project-exit-device", "address": 268435456},
)
```

The output is a new directory containing `image.elf` and `bundle.json`. The manifest contains the ELF class, byte order, entry point, load segments, file size, SHA-256, target, case/source identities, oracle and termination contract. Extended program-header numbering is rejected rather than guessed. `validate_bundle()` checks the manifest identity, image bytes, path confinement and load metadata. Exporting an ELF is not proof that its boot/trap/ABI/device behavior matches a selected target; that remains a backend/profile obligation.

The observation protocol does not reinterpret upstream programs into scalar cases. Upstream self-checking ELF execution retains its own ACT4 adapter and verdict conventions. A simulator integrating those programs must implement the appropriate ELF/boot/device and termination contracts, or provide a compatible upstream run command.

## Commit traces

`first_trace_divergence(reference, dut)` compares architectural events by `(hart, sequence, slot)`. All three identity fields must be explicit nonnegative integers. Duplicate identities are errors. Cross-hart interleaving is not compared; establish the common ordering domain and asynchronous-input policy before comparison.

```json
{
  "hart": 0,
  "sequence": 5,
  "slot": 0,
  "valid_fields": ["pc", "instruction", "register_write"],
  "pc": 2147483668,
  "instruction": 1048723,
  "register_write": {"index": 1, "value": 1}
}
```

Only declared reference fields are compared, and the corresponding DUT fields must also be valid. An unavailable field is not zero. Missing/extra events and missing valid fields are reported explicitly. A reference field may use an exact/masked/alternative comparator. No automatic ignoring of traps, interrupts, I/O or nondeterministic fields is performed. The trace interface does not claim support for translating every upstream Sail/RVVI extension.

`DebugCommand` carries session, generation and command identities. A future debug plugin must deduplicate state-changing commands; a lost step reply must not trigger another step. No batch backend is required to implement interactive debug capabilities.

## Process execution and cancellation

`execution.process.run_command()` accepts an argument vector, optional working directory, environment overrides, timeout, full-log path, event callback and cancellation-file path. It streams combined stdout/stderr, emits process lifecycle/log events, and retains at most a 1 MiB output tail in memory. Full logs are preserved when a log path is supplied.

Environment variables are overlaid only in the child process. The parent environment, shell profiles and global PATH are not modified. A pre-existing cancellation file prevents process creation. During execution, cancellation and timeout stop the owned process group on POSIX and use Windows process-tree termination. These routines have local subprocess tests; Windows tree termination still requires Windows execution validation. An exception during event handling also triggers cleanup.

Cancellation is an operation outcome, not a guarantee that a flash or remote job has rolled back. A backend whose operation cannot safely stop mid-flash must defer cancellation to a safe boundary. Hardware-specific safety is owned by that backend.

## Execution locations

`execution.placement.command_for()` constructs placement commands. It does not install runtimes, copy source trees, open network sessions or run the command by itself.

- `native` uses the selected host executable and environment.
- `container` requires `image@sha256:<64-hex-digest>` or a locally built immutable `sha256:<64-hex-id>`, explicit bind mounts, and a container runtime. Optional fields are platform and user. No floating image tags are accepted.
- `ssh` requires an existing host alias/user@host and explicit workspace mappings. Credentials stay in the SSH agent/configuration or a locally configured identity file. Batch mode is enabled.

```yaml
kind: container
image: example/tools@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
mounts:
  - local: /absolute/host/workspace
    remote: /workspace
```

The digest above is a format illustration, not a downloadable image or a verified release. Use an actual approved image digest.

```yaml
kind: ssh
host: my-clear-host-alias
mounts:
  - local: /absolute/shared-or-synchronized/workspace
    remote: /home/user/workspace
```

Absolute data arguments and the working directory require matching mappings. Executable names refer to the destination runtime. Paths embedded in a simulator request, such as the bundle path, are mapped explicitly. Paths inside arbitrary custom input objects are application data; their schema must define any required mapping.

SSH mappings describe an already shared or synchronized filesystem. Automatic source transfer, durable remote job submission, reattachment and cancellation acknowledgment are not implemented in this release. A lost SSH connection, local timeout or cancellation yields UNKNOWN remote completion. Do not resubmit that attempt until the remote process and artifacts have been reconciled. An ordinary zero SSH exit does not itself imply a passing test.

## Resource ownership and build reuse

`ResourceLock(path, metadata, timeout_s=0)` atomically claims a local lock file. Each record includes host, PID, token and creation time. Cleanup checks the token before removing the file. Stale locks are not automatically removed: an operator must verify owner/process/hardware state before recovery. Locks coordinate cooperating framework processes on a shared local filesystem; they are not distributed leases for independent machines.

`BuildCache` stores deterministic build products only. Required fingerprint dimensions are sources, generator, target, toolchain, flags, measurement and display. Include ordered cases, SDK/linker configuration, compiler/dependency identities and every build-affecting setting in those dimensions. Lookup rechecks every output size/hash. Publication uses a per-key lock and a temporary directory renamed into place. Corrupted entries are preserved and rejected until explicitly relocated or removed. A caller must not substitute an unspecified tool version for a verified identity.

This cache utility is available to build adapters. Its existence does not mean that every native legacy build already uses it. No physical execution, timing samples or observed result are reused as a fresh run.

## Validation scope

Tests exercise actual local Python subprocesses, literal argument/environment handling, nonzero exit propagation, timeout, cancellation before and during execution, lock exclusion, cache corruption detection, path mapping, shell quoting, expected-value policies, ELF export, stale result rejection, missing-case rejection, valid observations and an intentionally wrong DUT result. They use synthetic test fixtures, not a passing Wally implementation or hardware measurement. Container runtime execution, live SSH/CLEAR behavior, Windows/macOS process behavior, the course simulator and interactive debugging remain unverified in this environment.
