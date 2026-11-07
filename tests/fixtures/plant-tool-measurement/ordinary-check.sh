#!/usr/bin/env bash
set -euo pipefail

function main() {
  local value
  value="$(cat docs/reviews/2026-11-07-plant-tool-measurement-plants/subject.txt)"
  if [[ "${value}" != valid ]]; then
    echo 'ASSERT ordinary-subject'
    return 1
  fi
  echo 'OK ordinary-subject'
}

main "$@"
