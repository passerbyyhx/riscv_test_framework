# Uploaded Test Asset Contract

The console accepts Python sources, C sources, assembly sources, JSON/YAML data, and ZIP bundles. Uploading is storage, not execution. Static validation never imports an uploaded Python module or runs a compiler. Executable validation is a separate explicit action. Hardware execution requires a Run with a selected board.

## Bundle format

Place `manifest.json` at the ZIP root. Its fields are:

| Field | Meaning |
|---|---|
| `schema_version` | `1.0` |
| `name` | Optional display name |
| `kind` | `python`, `c`, `assembly`, or `data` |
| `entry` | Relative program entry filename |
| `data` | Relative independent JSON/YAML expected dataset |
| `target` | Object with a supported `backend` and optional architecture/chip |
| `build` | Compiler, flags, or source files appropriate to the backend |
| `run` | Bounded timeout configuration |

When no manifest is supplied, exactly one program is inferred, together with a single JSON/YAML dataset when present. A standalone program without an independent dataset can be checked statically but cannot execute. Multiple program source files require a manifest to select the entry and source list.

A dataset is an object containing `cases`, or a case list. Each case contains a unique nonempty string `id`, an `input` object, and an `expected` JSON value. Expected values remain on the host and are not supplied to the program through its input contract. This reduces accidental oracle coupling; it does not prove the correctness or independence of user-supplied expectations.

Files are versioned by immutable uploaded content identity. Updating the same filename creates a new version. Existing files are hashed before execution. ZIP traversal, links, special files, encrypted archives, case-colliding paths, excessive member counts, expanded sizes and compression ratios are rejected. Limits are 16 MiB uploaded bytes, 32 MiB expanded bytes, and 128 ZIP members.

## Python structured protocol

The module declares `run_tests(data, context)`. The worker imports it only in a child process after an explicit action. `data` is `{"cases": [{"id": "...", "input": {...}}]}` without expected values. The function returns or yields records containing `id` and `actual`, or `id` and `error`. The context exposes `emit`, target information, the configured timeout and the owned output directory. Imports resolve at runtime; no upload dependency is automatically installed.

Output must cover each expected case once. Missing output, duplicate IDs, unknown IDs, invalid JSON values and runtime exceptions produce ERROR evidence. Comparisons use canonical JSON, preserving types and exact integers. Syntax success does not establish runtime availability, and runtime success does not establish hardware compatibility. Arbitrary pytest scripts are not automatically compatible with this structured interface.

## Host C and assembly

Use `target.backend: "host"`. The default compiler is `cc`; `build.compiler` may select an installed GCC/Clang-compatible command. `build.sources` selects up to 32 relative C/assembly source files. Supported bounded flags include optimization, warning, language-standard, architecture and simple define options. Output overrides, response files and compiler plugins are not accepted.

The worker compiles into an owned execution directory, then runs the host binary without a shell. Standard input contains compact JSON lines with `id` and `input`; the program writes one JSON object per line containing `id` and `actual`, or `id` and `error`. Do not print other text to stdout; diagnostics belong on stderr. The simple examples parse their documented input shape without a third-party JSON library.

For cross-compilation only, select `target.backend: "compile-only"` and configure the installed cross-compiler and flags. This produces an object file. The report status is COMPLETED with `verification_scope: "compile-only"`, no architectural PASS cases, and no hardware validation. A foreign binary is never automatically executed on the host.

## Explicit ESP32-C6 C/assembly adapter

Use `target.backend: "esp-idf-serial"`, `target.chip: "esp32c6"`, and C/assembly `build.sources`. The entry and sources expose the following C ABI function instead of defining `app_main`:

`int asset_evaluate(const char *case_id, const char *input_json, char *actual_json, size_t capacity);`

The function writes one JSON value into the provided buffer and returns zero on success. A nonzero return produces a per-case ERROR. The current actual-value buffer is 1024 bytes. The console generates owned CMake files, a USB Serial/JTAG console wrapper, and input-only vectors. Independent expected values are not embedded in firmware. The normal explicit Run configures the installed SDK for ESP32-C6, builds, flashes the selected port, and collects actual results. No SDK installation occurs here.

The normal flash phase can reset the board as required by ESP-IDF. Fault recovery never deliberately resets or reflashes. The worker opens serial with DTR/RTS deasserted before opening, attempts reconnect up to three times only when a stable interface identity is available, and rejects ambiguous identity matches. Driver behavior and hardware still require real-device validation.

Each generated firmware execution is bound to a new run token. The worker requires matching BEGIN and END records and the expected count. The firmware accepts its RUN request only once per boot; reconnect does not silently rerun the case sequence. A repeated BEGIN, missing completion, missing case output or exhausted reconnect budget leaves ERROR evidence. Existing observed values and recovery events are retained. No arbitrary case-level resume is promised.

`run` can configure `timeout_s` (default 900, maximum 1800), `set_target_timeout_s`, `build_timeout_s`, `flash_timeout_s`, and `serial_timeout_s` (each bounded to 1–1200 seconds). Default phase budgets are 60, 600, 120 and 60 seconds, subject to the remaining overall time budget.

ESP-IDF source paths use simple relative names. `console_adapter_main.c`, `asset_adapter.h` and `asset_vectors.h` are reserved. The component includes FreeRTOS and the SDK JSON component. Native fixed instruction-group replay remains a separate backend and does not automatically execute arbitrary uploads.

## Availability and verification

Validation layers are `files`, `data`, `syntax`, `dependencies`, `contract`, `target`, `compile`, `offline` and `hardware`. Their statuses remain separate. Host execution writes `hardware_tested: false`. Real ESP-IDF execution reports a board-serial scope and retains compile/flash/serial/recovery evidence. The release's generated-project and mocked SDK/serial tests do not establish real hardware validation.

The worker environment deliberately excludes unrelated database credentials and tokens. A child process is not a security sandbox: uploaded code must be trusted, because it runs under the local user's account. The console never claims static checks establish code safety.

## Programmatic facade

`AssetStore(state_dir, project_dir)` provides `upload(filename, bytes)`, `list_assets()`, `get_asset(id)`, `validate(id, execute=False, target=None)`, and `execution_spec(id, options=None)`. Validation returns a dictionary containing `id`, `status`, the named `layers`, and `hardware_tested`.

`execution_spec` returns `argv`, `cwd`, scrubbed `env`, `timeout_s`, and `report_path`. For ESP-IDF, `options.board` or `options.port` must identify the explicitly selected port. It forces reconnect attempts to three and automatic reset off. The worker emits newline JSON progress events and writes the complete report to `report_path`. Exit codes are 0 for PASS or compilation-only COMPLETED, 1 for FAIL, and 2 for ERROR. The job owner must gracefully interrupt and verify owned SDK command journals during cancellation.

Official references used for the adapter: [ESP32-C6 USB Serial/JTAG console](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/api-guides/usb-serial-jtag-console.html) and [ESP32-C6 standard I/O](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/api-guides/stdio.html).
