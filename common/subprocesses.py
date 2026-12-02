"""Creation flags for framework-managed background commands and workers."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess


def background_creation_flags(*, new_process_group=False, detached=False):
    """Hide Windows child consoles without changing stdio or process ownership.

    Detached supervisors already have no console. Windows ignores
    CREATE_NO_WINDOW when combined with DETACHED_PROCESS, so select one mode.
    Foreground launchers and commands entered by users do not use this helper.
    Callers retain their existing POSIX session and cancellation policy.
    """
    if os.name != 'nt':
        return 0
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if new_process_group else 0
    return flags | (subprocess.DETACHED_PROCESS if detached else subprocess.CREATE_NO_WINDOW)


def background_python_options(argv, *, env=None):
    """Bypass Windows venv redirectors while preserving their interpreter identity.

    CPython's redirector launches the real runtime again without the caller's
    creation flags. Reproduce its configured home and __PYVENV_LAUNCHER__ handoff
    directly, so the owned process handle and no-console policy reach Python.
    Unknown commands and missing/ambiguous configuration use the original path.
    Arguments and the caller's environment are never changed in place.
    """
    environment = dict(os.environ if env is None else env)
    options = {'env': environment}
    if os.name != 'nt' or not argv or not isinstance(argv[0], str):
        return options
    requested = Path(argv[0])
    if not requested.is_absolute() or requested.name.casefold() != 'python.exe' or requested.parent.name.casefold() != 'scripts':
        return options
    try:
        config = requested.parent.parent / 'pyvenv.cfg'
        homes = [line.partition('=')[2].strip() for line in config.read_text(encoding='utf-8-sig').splitlines()
                 if line.partition('=')[0].strip().casefold() == 'home']
        if len(homes) != 1 or not Path(homes[0]).is_absolute():
            return options
        runtime = Path(homes[0]) / requested.name
        if not requested.is_file() or not runtime.is_file() or runtime.resolve() == requested.resolve():
            return options
    except (OSError, ValueError):
        return options
    options['executable'] = str(runtime)
    environment['__PYVENV_LAUNCHER__'] = str(requested)
    return options
