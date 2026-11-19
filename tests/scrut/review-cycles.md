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
F1
fixed-tree
commit and regression test
F2
5
review-accounting: Critical findings must remain visible as unresolved or fixed
[1]
```

## Only final scope acceptance publishes findings

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" terminal 2>&1
review-accounting: record fields must belong to an object
review-accounting: accepted scope does not match the reserved snapshot
review-accounting: fallback requires an unsuccessful attempt in this pass
review-accounting: run requires an unfinished reservation and a terminal status
invalidated
edited
cancelled
failed
F1
```

## A fix holds the last slot across callers and releases it on a measured no-change outcome

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" reservations 2>&1
review-accounting: reserve and finish the fix batch before its review
review-accounting: stopped: combined cap
review-accounting: evidence must be a nonempty string
review-accounting: changed fix requires a new snapshot
held
no-change
review-accounting: fix requires a held reservation and a measured outcome
changed
```

## Recorded approval permits only the bounded extension

```scrut
$ "${REVIEW_CYCLES_CASE_BIN}" extension 2>&1
third cycle complete
review-accounting: stopped: combined cap
review-accounting: reviewer is outside the approved extension
completed
review-accounting: reviewer is outside the approved extension
review-accounting: stopped: combined cap
completed
```
