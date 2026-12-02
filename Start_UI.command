#!/usr/bin/env bash
cd -- "$(dirname -- "$0")" || exit 1
printf 'Starting the RISC-V Test Framework console. Please wait...\nLocating Python...\n'
python3 -u launch_ui.py --background "$@"
status=$?
if [ "$status" -ne 0 ]; then
  printf '\nConsole startup failed. Review the error above.\n'
fi
printf 'This startup shell will exit in 3 seconds.\n'
sleep 3
exit "$status"
