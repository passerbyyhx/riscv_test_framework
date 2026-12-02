"""Verify a selected native-USB chip before destructive console operations.

USB bridge descriptors do not identify the board behind the bridge. Discovery
and model registration accept them, but this first console release cannot prove
their physical identity sufficiently for automatic flashing.
"""
from __future__ import annotations

import hashlib

from web_console.devices import _physical_identity, _port_metadata


def _is_serial_candidate(metadata, selected_identity):
    """Isolate non-serial interfaces without hiding an ambiguous selected chip."""
    if metadata['device']:
        return True
    if selected_identity and _physical_identity(metadata) == selected_identity:
        raise ValueError('The selected physical chip has an interface without a port; flashing was blocked')
    return False


def snapshot_device(device, port):
    """Freeze only server-observed evidence; never trust a request snapshot."""
    if not isinstance(device, dict) or device.get("identity_conflict"):
        raise ValueError("Selected device identity is ambiguous; rediscover before running")
    identity = _physical_identity(device)
    expected_id = hashlib.sha256(identity.encode()).hexdigest() if identity else None
    if not expected_id or device.get("identity_id") != expected_id:
        raise ValueError("Flashing requires a unique native-USB chip identity. USB bridge devices remain available for discovery and registration.")
    return {"identity_id": expected_id, "port": port,
            "serial_number": device.get("serial_number"), "vid": device.get("vid"),
            "pid": device.get("pid"), "identity_scope": "chip"}


def verify_board(board, *, ports_provider=None):
    """Re-enumerate the exact selected interface and reject port substitution."""
    snapshot = board.get("device_snapshot") if isinstance(board, dict) else None
    if not isinstance(snapshot, dict) or snapshot.get("identity_scope") != "chip":
        raise ValueError("No server-verified physical device snapshot is available; select the connected board again")
    expected = _physical_identity(snapshot)
    digest = hashlib.sha256(expected.encode()).hexdigest() if expected else None
    if not digest or digest != snapshot.get("identity_id") or board.get("identity_id") != digest:
        raise ValueError("Physical device snapshot does not match the selected chip")
    port = board.get("port")
    if not isinstance(port, str) or port != snapshot.get("port"):
        raise ValueError("Selected port changed after admission; select the connected board again")
    if ports_provider is None:
        from serial.tools import list_ports
        ports_provider = list_ports.comports
    # Finish enumeration first: a provider failure must not become a partial
    # identity observation. Only non-target records without a port are isolated.
    raw_ports = list(ports_provider())
    observed = []
    for item in raw_ports:
        metadata = _port_metadata(item)
        if _is_serial_candidate(metadata, expected):
            observed.append(metadata)
    matches = [item for item in observed if item["device"].casefold() == port.casefold()]
    physical = [item for item in observed if _physical_identity(item) == expected]
    if len(matches) != 1 or _physical_identity(matches[0]) != expected:
        raise ValueError("The selected chip is missing or its serial port belongs to another device; flashing was blocked")
    # Multiple interfaces on one native device are valid only at one USB location.
    locations = {item.get("location", "").split(":", 1)[0] if item.get("location") else None for item in physical}
    if len(physical) > 1 and (len(locations) != 1 or None in locations):
        raise ValueError("The selected physical chip identity is duplicated or ambiguous; flashing was blocked")
    return {"serial_number": matches[0]["serial_number"], "vid": matches[0]["vid"], "pid": matches[0]["pid"]}
