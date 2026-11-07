#!/usr/bin/env bash
# check.sh -- Run the isolated sample trial.
set -euo pipefail

function main() {
  local subject_root
  subject_root="$(pwd -P)"
  export TRANSCRIPT_SEARCH_BIN="${subject_root}/plugins/transcript-search/scripts/transcript-search"
  uv run --no-project tests/transcript_search_test.py -q
}

main "$@"
