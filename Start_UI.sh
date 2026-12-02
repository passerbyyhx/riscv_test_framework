#!/usr/bin/env bash
cd -- "$(dirname -- "$0")" || exit 1
printf 'Starting the RISC-V Test Framework console. Please wait...\nLocating Python...\n'
exec python3 -u launch_ui.py "$@"
