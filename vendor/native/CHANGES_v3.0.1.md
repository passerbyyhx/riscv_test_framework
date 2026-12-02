# Changes in v3.0.1

- ESP32-C6 probing now prefers esptool's six-byte `BASE MAC` and supports a complete six-byte legacy `MAC` line. EUI-64-only output and conflicting identities are rejected before flashing.
- In run `20261110T030406Z-12a32522`, v3.0.0 reported truncated MAC prefixes. The independent USB serial identities and the base MACs in both probe and flash logs identify two distinct chips. The two timing results and their verification are unaffected.
