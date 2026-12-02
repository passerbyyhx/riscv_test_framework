"""Run regression fixtures with existing packages and explicit offline boundaries.

Optional --wheel arguments add existing pure-Python wheel ZIPs to this process's
import path. Nothing is extracted, installed, downloaded or removed. The runner
does not provide an SDK, hardware or browser acceptance result.

The guards apply to the parent test process. Existing subprocess fixtures must
remain explicitly offline; this runner is not a subprocess security sandbox.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import zipfile


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", action="append", default=[], type=Path,
                        help="Existing importable pure-Python wheel ZIP (read only)")
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    wheels = []
    for path in args.wheel:
        if not path.is_file() or not zipfile.is_zipfile(path):
            parser.error("An existing wheel ZIP is required: " + str(path))
        wheels.append(str(path.resolve()))
    sys.path[:0] = [str(root), str(root / "tests"), *wheels]
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    sys.dont_write_bytecode = True
    if wheels:
        os.environ["PYTHONPATH"] = os.pathsep.join([*wheels, os.environ.get("PYTHONPATH", "")])
    try:
        import pytest
        from asgi_helpers import configure_socket_free_loop
    except ImportError as error:
        parser.error("Offline test dependency unavailable; no installation attempted: " + str(error))
    configure_socket_free_loop()

    def forbidden(*_args, **_kwargs):
        raise RuntimeError("Live network or serial access is disabled in offline regression tests")
    for name in ("bind", "listen", "connect", "connect_ex"):
        setattr(socket.socket, name, forbidden)
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        pass
    else:
        serial.Serial = forbidden
        list_ports.comports = forbidden

    original_popen = subprocess.Popen
    def offline_process(command, *process_args, **options):
        if isinstance(command, (list, tuple)):
            words = [str(item).casefold() for item in command]
            names = {Path(item).name for item in words}
            installs = "install" in words and any("pip" in word or Path(word).stem == "eim" for word in words)
            sdk = names.intersection({"idf.py", "idf_tools.py", "esptool", "esptool.py", "esptool.exe"})
            if installs or sdk:
                raise RuntimeError("Real dependency/SDK commands are disabled in offline regression tests")
        return original_popen(command, *process_args, **options)
    subprocess.Popen = offline_process
    selected = args.pytest_args
    if selected and selected[0] == "--":
        selected = selected[1:]
    return pytest.main(["-p", "no:cacheprovider", *(selected or ["tests", "-q"])])


if __name__ == "__main__":
    raise SystemExit(main())
