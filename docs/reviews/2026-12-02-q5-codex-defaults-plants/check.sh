#!/usr/bin/env bash
set -euo pipefail

export NO_COLOR=1 REPO_ROOT="${PWD}"
bin/run-scrut --shell bash test tests/scrut/codex-override-instructions.md
tests/fixtures/check-anti-patterns-runner --settings review-anti-patterns
