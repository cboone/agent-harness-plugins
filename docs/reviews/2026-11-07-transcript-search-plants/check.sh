#!/usr/bin/env bash
# check.sh -- Run the isolated sample trial.
set -euo pipefail

function main() {
  uv run --no-project tests/transcript_search_test.py -q
}

main "$@"
