#!/usr/bin/env bash
# Run the selected committed boundary fixtures inside the checked plant copy.
set -euo pipefail

export REPO_ROOT="${PWD}"
plugin="${REPO_ROOT}/plugins/review-pr-with-codex"
export CODEX_ASPECTS_BIN="${plugin}/scripts/codex-aspects"
export REVIEW_PR_WITH_CODEX_REVIEW_SCOPE_BIN="${plugin}/scripts/review-scope"
runner="${REPO_ROOT}/plugins/review-anti-patterns/scripts/run-codex-review"
cp -- "${runner}" "${plugin}/scripts/run-codex-review"
bash -n "${runner}"
bash -n "${CODEX_ASPECTS_BIN}"

cases="${REPO_ROOT}/docs/reviews/2026-11-30-738-codex-aspects-plants/cases.txt"
if grep -q '^runner:' "${cases}"; then
  mkdir -p tests/data
  sed -n 's/^runner://p' "${cases}" > tests/data/anti-patterns-runner-plant-cases
  tests/fixtures/check-anti-patterns-runner
fi
while IFS= read -r item; do
  if [[ "${item}" == aspect:* ]]; then
    tests/fixtures/check-aspect-boundaries "${item#aspect:}"
  fi
done < "${cases}"
printf '%s\n' 'PASS: selected boundary checks'
