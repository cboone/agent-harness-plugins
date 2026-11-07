#!/usr/bin/env bash
set -euo pipefail

function main() {
  source "${PWD}/bin/lib/git-environment.bash"
  export CHECKED_GATE_BIN="${PWD}/plugins/plant-defects/scripts/checked-gate"
  export CHECKED_GATE_PUMP_ERROR_BIN="${PWD}/tests/fixtures/checked-gate-pump-error.py"
  uv run --no-project --python '>=3.13' \
    docs/reviews/2026-11-07-checked-gate-environment-plants/judge.py "$@"
}

main "$@"
