# Changes in 3.1.0

## Sampling and interpretation

- Default timing count: 10,000 samples of each individual case on each selected board. The configurable range is 1 through 1,000,000; zero remains correctness-only mode.
- The primary mean and sample SD continue to use all N samples from the same case. No pooling across cases or boards and no silent outlier deletion.
- Retain the first measured cycle count for each case. A separately labeled subsequent N-1 diagnostic can help investigate startup effects. Older case records without a first sample show this diagnostic as unavailable.
- Validate integer moments, extrema, first-sample consistency, sample counts and overflow. Preserve original integer sums and squared sums in evidence files; HTML uses decimal strings for exact large-counter display.

## Progress and the Waveshare LCD

- Show real Ninja progress counts with terminal bars, and elapsed activity for stages without a denominator. Preserve complete command logs and process timeout handling.
- Emit authenticated repetition-progress frames between timed intervals; show repetition and host validation bars per board/group.
- Automatically use Waveshare LCD firmware for the exact `waveshare` board label. Build a separate serial-only image for XIAO in the same invocation, with independent firmware identities and evidence.
- Preserve explicit `--waveshare-lcd` and add `--no-waveshare-lcd`. Update the screen during sampling while keeping PASS/FAIL counts host-verified.
- Scale the default hard group timeout with N; separately detect idle communication using current-run frames.

## Reports

- Replace the long landscape PDF and full case appendix with a compact portrait A4 summary of configuration, counts and host durations.
- Remove instruction-group Mean/SD tables from the report interface. Those raw diagnostic moments remain in the machine-readable evidence only.
- Show a searchable, paginated HTML case table with the actual N, mean and sample SD of each individual case. Detail opens the test description, operands, register choices, source, expected/actual result, full case statistics and first/subsequent diagnostics.
- Regenerating a historical 100-repeat report preserves N=100 and every original case result. It does not claim a new measurement.

## Validation boundary

See `VALIDATION.md`. Local development, protocol simulation and historical-data compatibility checks are separate from a fresh ESP-IDF link/flash and real 10,000-repeat execution. New physical validation with the LCD remains pending.
