#!/bin/sh
set -eu
project_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python="$project_root/.venv/bin/python"
if [ ! -x "$python" ]; then
    planning=false
    for argument in "$@"; do
        if [ "$argument" = setup-plan ]; then planning=true; fi
    done
    if [ "$planning" = true ]; then
        python="$project_root/.web-venv/bin/python"
        if [ ! -x "$python" ]; then
            python=$(command -v python3 || command -v python || true)
        fi
        if [ -z "$python" ]; then
            echo 'setup-plan requires an existing Python 3.11+ interpreter; no environment was created.' >&2
            exit 1
        fi
        if ! "$python" -B -S -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 2)'; then
            echo 'setup-plan requires an existing Python 3.11+ interpreter; no environment was created.' >&2
            exit 1
        fi
        exec "$python" -B "$project_root/riscv_test.py" "$@"
    fi
    sh "$project_root/setup.sh"
fi
exec "$python" -B "$project_root/riscv_test.py" "$@"
