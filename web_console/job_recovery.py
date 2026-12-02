"""Bounded same-identity reconnects, without esptool, reset or reflashing."""
from __future__ import annotations

from datetime import datetime, timezone
import time


def passive_reconnect(identity, expected_ready, *, attempts=3, enumerate_ports=None,
                      serial_factory=None, handshake_timeout=3, retry_delay=0.5, emit=None):
    """Reopen a matching serial interface and verify the pinned firmware handshake.

    No reset command or esptool operation is issued. Some operating-system serial
    drivers can change control lines while opening; that physical behavior still
    requires verification on each supported board/connection.
    """
    if type(attempts) is not int or not 0 <= attempts <= 10:
        raise ValueError("Invalid reconnect attempt count")
    result = {"status": "ERROR", "requested_attempts": attempts, "attempts": [],
              "auto_reset": False, "automatic_reflash": False,
              "hardware_verified": False, "can_resume_native_groups": False}
    if not identity.get("serial_number") or not expected_ready:
        result.update(status="UNSUPPORTED", reason="A stable serial identity and pinned firmware handshake are required for passive reconnect.")
        return result
    try:
        if enumerate_ports is None or serial_factory is None:
            import serial
            from serial.tools import list_ports
            enumerate_ports = enumerate_ports or list_ports.comports
            serial_factory = serial_factory or (lambda: serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=1))
    except ImportError:
        result.update(status="UNSUPPORTED", reason="pyserial is unavailable; no recovery was attempted.")
        return result
    for index in range(1, attempts + 1):
        row = {"attempt": index, "timestamp": datetime.now(timezone.utc).isoformat(),
               "action": "passive_reconnect", "status": "ERROR", "reset": False}
        connection = None
        try:
            matches = [port for port in enumerate_ports()
                       if port.serial_number == identity["serial_number"]
                       and port.vid == identity.get("vid") and port.pid == identity.get("pid")]
            if len(matches) != 1:
                raise RuntimeError("The same physical serial identity is absent or ambiguous")
            row["port"] = matches[0].device
            connection = serial_factory()
            # Assign the inactive states before opening; never pulse reset lines.
            connection.dtr = False
            connection.rts = False
            connection.port = matches[0].device
            connection.open()
            connection.write(b"HELLO\n")
            connection.flush()
            deadline = time.monotonic() + handshake_timeout
            while time.monotonic() < deadline:
                raw = connection.readline()
                line = raw.decode("ascii", errors="replace").strip()
                if line.startswith("ACT4_READY "):
                    if line != expected_ready:
                        raise RuntimeError("Reconnected firmware identity or test scope does not match")
                    row["status"] = "CONNECTED"
                    result.update(status="CONNECTED", port=matches[0].device,
                                  reason="Connection recovered. The interrupted native attempt remains an error; resumable group replay is not implemented.")
                    break
            else:
                raise TimeoutError("Pinned firmware HELLO response was not received")
        except (OSError, RuntimeError, TimeoutError, ValueError) as error:
            row["error"] = str(error)
        finally:
            if connection is not None:
                try:
                    connection.close()
                except OSError as error:
                    row["close_error"] = str(error)
            result["attempts"].append(row)
            if emit:
                emit("recovery_attempt", phase="recovery", **row)
        if result["status"] == "CONNECTED":
            break
        if index < attempts and retry_delay:
            time.sleep(retry_delay)
    return result
