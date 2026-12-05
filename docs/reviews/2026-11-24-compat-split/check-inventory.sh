#!/usr/bin/env bash
set -euo pipefail

function main() (
  local checkout path
  local -r history='docs/reviews/2026-10-28-error-output-fix-plants.json'
  local -r manifest='docs/reviews/review-scope-727/review-scope-plants.json'
  checkout="$(mktemp -d "${TMPDIR:-/tmp}/compat-inventory.XXXXXXXX")"
  trap 'rm -r -- "${checkout}"' EXIT
  mkdir -p "${checkout}/tests/data" "${checkout}/docs/reviews"
  cp -- tests/checked_plant_inventory_test.py tests/checked_manifest_discovery.py "${checkout}/tests/"
  jq --arg history "${history}" --arg manifest "${manifest}" \
    '.historical_records |= map(select(. == $history)) | .rows |= map(select(.manifest == $manifest))' \
    tests/data/checked-verdict-compatibility.json > "${checkout}/tests/data/checked-verdict-compatibility.json"
  shopt -s nullglob
  for path in ./*.json; do
    cp -- "${path}" "${checkout}/"
  done
  for path in "${history}" "${manifest}"; do
    if [[ -f "${path}" ]]; then
      mkdir -p "${checkout}/${path%/*}"
      cp -- "${path}" "${checkout}/${path}"
    fi
  done
  PYTHONDONTWRITEBYTECODE=1 uv run --no-project "${checkout}/tests/checked_plant_inventory_test.py" -q
)

main "$@"
