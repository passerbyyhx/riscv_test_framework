# Custom tests and offline reports

The custom provider discovers data without changes to the scheduler, facade or
report templates. Each source file is JSON, YAML or YML and has schema version
`1.0`. The provider scans the selected directory recursively. Keep target and
host profiles outside that directory because every matching file is interpreted
as a test manifest.

The supplied `test_data/rv32_add.yaml` contains two independent RV32 ADD
observations. These are data inputs for a compatible backend, not evidence of a
hardware run. They do not extend the pinned native ACT4 19-group parser. Use a
simulator or a backend that implements the declared data contract for custom
operand rows.

## Data contract

```yaml
schema_version: "1.0"
suite: rv32_add
description: Independent architectural addition examples.
tests:
  - id: one_plus_one
    name: One plus one
    description: The 32-bit architectural result of adding one to one.
    input:
      instruction: ADD
      lhs: 1
      rhs: 1
      xlen: 32
    expected: 2
    requirements: [RV32I]
    tags: [arithmetic, smoke]
```

The stable identity is `custom:rv32_add:one_plus_one`. Reordering rows or moving
one within the selected source tree does not change this identity. Changing
source bytes changes `source_sha256`. Duplicate case identities are rejected,
including duplicates across different files. Suite and test IDs use letters,
digits, dots, underscores or hyphens and start with a letter or digit.

Required manifest fields are `schema_version`, `suite` and `tests`.
`description` is optional. Every test requires `id` and `expected`; optional
fields are `name`, `description`, `input`, `requirements`, `measurement` and
`tags`. Unknown fields are rejected. Data must be JSON-compatible, including
finite numbers. YAML object constructors and arbitrary expressions are not
executed. `measurement` records a requested policy; it does not make a backend
support a counter, reset operation or repetition mode that it lacks.

`expected` must come from a separately specified oracle or architectural rule.
It is not taken from the observed simulator response. A raw value means exact
comparison. The external simulator adapter additionally supports:

```json
{"kind": "exact", "value": 2}
```

```json
{"kind": "masked", "value": 2, "mask": 4294967295}
```

```json
{"kind": "one_of", "values": [0, 1]}
```

Masks and allowed alternatives need a test-specific architectural justification.
They are not a general workaround for mismatches. Refer to
[SIMULATOR_INTERFACE.md](SIMULATOR_INTERFACE.md) for the executable protocol and
capability requirements. Add executable Python scenarios in `test_cases/` and
run them through pytest; the data loader intentionally never imports Python
from a manifest.

## Provider API

```python
from providers.custom import CustomProvider

items = CustomProvider().discover({"root": "test_data"})
for item in items:
    print(item.id, item.source_sha256, item.metadata["expected"])
```

The only provider option is `root`. Its default is the repository's `test_data`
directory. A missing directory, invalid schema or duplicate ID is an error.
An empty valid directory returns an empty catalog, which must remain `NO_TESTS`
in the run service, not `PASS`.

## Canonical reports

`reporters.generate(result, run_dir)` reads a version `1.0` canonical result and
creates the following files without hardware or compiler dependencies:

| File | Purpose |
| --- | --- |
| `report.json` | Complete canonical result and retained raw per-observation evidence |
| `report.csv` | One row per observation with identity, verdict and available timing fields |
| `junit.xml` | CI-friendly verdicts; mismatches are failures and operational faults are errors |
| `report.html` | Offline search, target/status filters, pagination and a Detail dialog |
| `summary.pdf` | Concise portrait summary of configuration, counts and phase durations |

PDF generation requires the optional ReportLab dependency. If it is missing,
other reports are generated and `report_warnings.json` explains why the PDF was
not generated. Install the reporting dependencies through the setup launcher and
regenerate the report from its saved JSON. A missing PDF dependency is never
reported as a successful PDF export.

The HTML table shows only case/program, target, verdict, received N, mean cycles
and sample SD cycles. Detail contains the original inputs, expected and actual
values, description, timing domain, retention mode and raw evidence. Rendering
uses text nodes for supplied values; embedded JSON is escaped so a case label
cannot introduce executable HTML. The document loads no remote scripts, fonts
or styles.

Timing statistics are scoped to one case, target, attempt, artifact and policy.
Sample SD uses `N - 1`; for `N = 1`, SD is unavailable. No mean or SD pools
different cases. N is the received count, not the number of test programs or
pytest items. The native path defaults to 10,000 timing samples per case, but
custom/stateful tests are not automatically repeated 10,000 times. Means do not
imply median or percentiles, and retained aggregate moments cannot reconstruct
an ordered sample sequence.

CSV fields beginning with spreadsheet formula prefixes are escaped for safe
spreadsheet opening. JSON retains the unmodified underlying values. JUnit's
`tests` count is the number of observation records; the canonical counts keep
explicit units such as cases, programs and samples. Exclusions, missing backends
and unsupported tests are never converted to passing observations.

Target profiles explicitly list the custom requirement tokens they support under
`capabilities.requirements`, for example `[RV32I]`. Every case requirement must be
present; unknown requirements remain visible as `UNSUPPORTED_REQUIREMENT` exclusions.
Strict planning rejects those exclusions. The framework does not infer arbitrary
custom-extension support from an ISA-like name or a simulator process exit code.
