# Standalone Codex aspect boundaries

The fixture asserts that Codex, Git and the allocation probe resolve to
committed stubs. Git delegates ordinary operations to the real binary inside
a disposable repository. No test contacts a model service.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Batch refusals keep all workers stopped

```scrut
$ for scenario in preflight preflight-drift dirty temp output parent-swap; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: preflight
PASS: preflight-drift
PASS: dirty
PASS: temp
PASS: output
PASS: parent-swap
```

## Results require current scope and a matching receipt

```scrut
$ for scenario in scope-drift receipt publish-reply-link publish-log-link; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: scope-drift
PASS: receipt
PASS: publish-reply-link
PASS: publish-log-link
```

## Base-tip movement with the same merge base preserves the run

```scrut
$ "${CHECK_ASPECT_BOUNDARIES_BIN}" base-tip
PASS: base-tip
```

## A merge-base change with the same trees and paths refuses the run

```scrut
$ "${CHECK_ASPECT_BOUNDARIES_BIN}" merge-base
PASS: merge-base
```

## Batch and flat input files require fresh destinations

```scrut
$ for scenario in batch-link-scope.json batch-link-schema.json batch-link-code.prompt.md flat-link-schema.json flat-link-code.prompt.md; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: batch-link-scope.json
PASS: batch-link-schema.json
PASS: batch-link-code.prompt.md
PASS: flat-link-schema.json
PASS: flat-link-code.prompt.md
```

```scrut
$ for scenario in worker-link-code.receipt-path worker-link-code.log inspect-anchor-link; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: worker-link-code.receipt-path
PASS: worker-link-code.log
PASS: inspect-anchor-link
```

## The private editor cannot expand scope or bypass the source gate

```scrut
$ for scenario in outside untracked stage mode-change gate-drift; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: outside
PASS: untracked
PASS: stage
PASS: mode-change
PASS: gate-drift
```

## Apply checks the clean source and preserves concurrent edits

```scrut
$ for scenario in apply-before apply-after apply-edit-line apply-no-reverse apply-success; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: apply-before
PASS: apply-after
PASS: apply-edit-line
PASS: apply-no-reverse
PASS: apply-success
```

```scrut
$ for scenario in apply-quote-path apply-raw-drift apply-raw-reverse; do "${CHECK_ASPECT_BOUNDARIES_BIN}" "${scenario}" || exit; done
PASS: apply-quote-path
PASS: apply-raw-drift
PASS: apply-raw-reverse
```
