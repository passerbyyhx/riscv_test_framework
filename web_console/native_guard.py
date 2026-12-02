"""Guard the preserved native engine without modifying its pinned source."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from web_console.device_guard import _is_serial_candidate, verify_board
from web_console.devices import _physical_identity, _port_metadata


def install_guards(engine, board):
    """Check USB identity and re-probe chip identity at the flash boundary."""
    original_probe, original_command, original_ports = engine.probe_c6, engine.command, engine.list_ports
    probed = {}
    selected_identity = _physical_identity(board['device_snapshot'])

    def ports():
        # The preserved CLI uses "port", while USB metadata uses "device".
        # Keep valid vendor records intact and share the console guard's policy.
        records = list(original_ports())
        return [record for record in records if _is_serial_candidate(
            _port_metadata({**record, 'device': record.get('port')}), selected_identity)]

    def probe(port, directory, environment):
        if port != board["port"]:
            raise ValueError("Native engine requested an unselected serial interface")
        verify_board(board)
        mac = original_probe(port, directory, environment)
        probed[port] = (mac, directory, environment)
        return mac

    def command(argv, *args, **kwargs):
        if "flash" in argv:
            if "-p" not in argv:
                raise ValueError("Native flash has no explicit selected port")
            port = argv[argv.index("-p") + 1]
            if port != board["port"] or port not in probed:
                raise ValueError("Native flash has no verified selected chip probe")
            verify_board(board)
            mac, directory, environment = probed[port]
            if original_probe(port, directory, environment) != mac:
                raise ValueError("Chip identity changed before flashing; operation blocked")
            verify_board(board)
        return original_command(argv, *args, **kwargs)

    engine.probe_c6, engine.command, engine.list_ports = probe, command, ports


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 4 or args[0] != "--board-json" or args[2] != "--":
        raise ValueError("Expected a frozen device record and native arguments")
    board = json.loads(args[1])
    verify_board(board)
    vendor = ROOT / "vendor" / "native"
    sys.path.insert(0, str(vendor))
    specification = importlib.util.spec_from_file_location("console_guarded_native", vendor / "act4_dualboard.py")
    engine = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = engine
    specification.loader.exec_module(engine)
    install_guards(engine, board)
    return engine.main(args[3:])


if __name__ == "__main__":
    raise SystemExit(main())
