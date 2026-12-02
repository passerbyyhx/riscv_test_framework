#!/usr/bin/env python3
"""Forward the original ACT4 v3.1 CLI, retaining its vendor source unchanged."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from providers.native import VENDOR_ROOT, verify_vendor


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    verify_vendor()
    # Keep generated evidence outside the immutable vendor directory.
    if args and args[0] == 'run' and not any(x == '--output' or x.startswith('--output=') for x in args):
        args += ['--output', str(Path(__file__).resolve().parent / 'results' / 'native')]
    python, environment = sys.executable, dict(os.environ)
    if args and args[0] in {'run', 'doctor'}:
        from backends.native import resolve_runtime
        python, overrides = resolve_runtime({})
        environment.update(overrides)
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    if os.name == 'nt':
        # execve through a Windows virtualenv redirector can crash the parent
        # interpreter. Keep inherited stdio and return the original CLI's code.
        process = subprocess.Popen([python, '-u', str(VENDOR_ROOT / 'act4_dualboard.py'), *args], env=environment)
        while True:
            try:
                return process.wait()
            except KeyboardInterrupt:
                # The vendor process receives the same console Ctrl+C and owns
                # cleanup of its separate SDK process groups. Keep it alive.
                continue
    os.execve(python, [python, '-u', str(VENDOR_ROOT / 'act4_dualboard.py'), *args], environment)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
