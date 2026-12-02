#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=bin/lib/git-environment.bash
source bin/lib/git-environment.bash

function main() {
  export REPO_ROOT="${PWD}"
  export REVIEW_SKILL_EXAMPLES_BIN="${PWD}/tests/fixtures/review-skill-examples"
  local document=tests/scrut/review-skill-examples.md
  local selection="${BASH_SOURCE[0]%/*}/case.txt"
  if [[ ! -f "${selection}" ]]; then
    bin/run-scrut --shell bash test "${document}"
    return
  fi

  local plugin mode
  read -r plugin mode < "${selection}"
  case "${mode}" in
    refused | launch-failed) ;;
    *) return 2 ;;
  esac
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/review-plant.XXXXXX")"
  trap 'rm -r -- "${scratch}"' EXIT

  # Keep the original setup and the expected lines for the selected boundary.
  awk -v plugin="${plugin}" -v mode="${mode}" '
    NR == 1 { print; next }
    /^## Setup$/ { setup = 1 }
    setup && /^## / && $0 != "## Setup" { setup = 0 }
    setup { print; next }
    (mode == "refused" && /^## Preparation refuses /) ||
      (mode == "launch-failed" && /^## A failed runner /) {
      print
      print ""
      print "\x60\x60\x60scrut"
      print "$ \"${REVIEW_SKILL_EXAMPLES_BIN}\" " plugin " " mode
      selected = 1
      next
    }
    selected && /^prepared directory matched$/ { prepared = $0 }
    selected && index($0, plugin ": ") == 1 {
      if (prepared != "") print prepared
      print
      print "\x60\x60\x60"
      found = 1
      exit
    }
    END { if (!found) exit 1 }
  ' "${document}" > "${scratch}/case.md"
  bin/run-scrut --shell bash test "${scratch}/case.md"
}

main "$@"
