# Upload examples

Upload the contents of one example directory as a ZIP with `manifest.json` at its root. Keep source files and datasets separate. The console also accepts multi-file upload and standalone sources/data; complete executable bundles need an independent expected dataset.

- `python_sum`: structured host Python execution.
- `host_c_sum`: host C compilation and execution using `cc`.
- `host_assembly_sum`: C driver and architecture-specific assembly; the selected compiler target must match the host.
- `esp32c6_sum`: explicit ESP-IDF build, flash and USB Serial/JTAG run. Requires an installed/configured native SDK, pyserial, and a selected ESP32-C6. This path has software fixture coverage but has not been tested on hardware in this release.

Each directory contains `data_negative.json`. To check the framework's failure detector, change the manifest's `data` from `data.json` to `data_negative.json`. The expected run outcome is FAIL, not PASS. Actual program inputs do not contain expected values.

An ESP-IDF example Run deliberately replaces the target firmware through its normal flash phase. Validation alone never flashes. Automatic fault recovery attempts reconnect up to three times, never intentionally resets or reflashes, and does not rerun interrupted cases. If required completion evidence is missing, the result remains ERROR.

For a complete protocol and limitations see `docs/WEB_ASSET_CONTRACT.md`.
