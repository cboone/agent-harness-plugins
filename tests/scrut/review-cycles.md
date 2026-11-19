# Shared review accounting

The fixture uses a disposable Git repository and stub reviewer outcomes. Every
accounting operation starts a fresh process.

## Setup

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Cycle three may complete cleanly, and report-only confirmation still needs a cycle

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" clean 2>&1
third cycle complete
review-accounting: stopped: combined cap
```

## The cap survives a branch advance and preserves the third pass's unresolved Critical finding

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" outstanding 2>&1
review-accounting: stopped: combined cap
F1
```

## Failed and partial attempts stay visible with their fallback, duplicates and unknown usage

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" attempts 2>&1
failed
partial
partial
F1
fixed-tree
commit and regression test
F2
5
review-accounting: Critical findings must remain visible as unresolved or fixed
[1]
```

## Recorded approval permits only the bounded extension

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" extension 2>&1
third cycle complete
review-accounting: stopped: combined cap
review-accounting: stopped: combined cap
completed
```
