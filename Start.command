#!/bin/zsh
set -e
cd "${0:A:h}"
if ! curl -fsS http://127.0.0.1:43822/state >/dev/null 2>&1; then
  launchctl submit -l local.roboos.vision -o "$PWD/work/runtime.log" -e "$PWD/work/runtime.err" -- "$PWD/work/env/bin/python" -u "$PWD/core/robo.py"
  sleep 1
fi
open -a "Google Chrome" http://127.0.0.1:43822/
