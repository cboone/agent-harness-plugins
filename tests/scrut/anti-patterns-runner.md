# Shared Codex review runner

The fixture requires the committed Git and Codex stubs before invoking the runner. It covers the shipped executables for anti-patterns, comment trimming, text trimming, aspects, simplify and direct loop review without contacting a model service.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

```scrut
$ "${CHECK_ANTI_PATTERNS_RUNNER_BIN}" --bundled
PASS: repository
PASS: git-overrides
PASS: physical
PASS: cdpath
PASS: external-temp
PASS: worktree-temp
PASS: worktree-temp-alias
PASS: usage
PASS: profile
PASS: short-head
PASS: non-commit
PASS: wrong-head
PASS: settings
PASS: dependency
PASS: inside
PASS: parent
PASS: basename
PASS: reply-alias
PASS: prompt-as-capture
PASS: output-symlink
PASS: existing-output
PASS: missing-prompt
PASS: symlink-prompt
PASS: fifo
PASS: missing-scope
PASS: invalid-scope
PASS: invalid-base
PASS: uncommitted-path
PASS: literal-path
PASS: missing-schema
PASS: invalid-schema
PASS: missing-side
PASS: dirty
PASS: hidden-input
PASS: ignored-scope
PASS: detached
PASS: prepare-anti
PASS: run-anti
PASS: run-dirty
PASS: run-scope
PASS: run-scope-fifo
PASS: recovered
PASS: turn-failed
PASS: terminal-error
PASS: incomplete
PASS: malformed-event
PASS: bad-exit
PASS: child-signal
PASS: forward-term
PASS: missing-reply
PASS: reply-link
PASS: reply-fifo
PASS: empty-reply
PASS: staging-mode
PASS: digest-drift
PASS: writer-link-reply
PASS: writer-link-prompt.md
PASS: writer-link-scope.json
PASS: writer-link-paths
PASS: writer-link-schema.json
PASS: writer-link-pr-body.md
PASS: writer-link-events.jsonl
PASS: writer-link-codex.stderr
PASS: writer-link-receipt.pending
PASS: launch-link-reply
PASS: launch-link-events.jsonl
PASS: launch-link-codex.stderr
PASS: result-link-child-exit
PASS: result-link-receipt.pending
PASS: result-link-receipt.json
PASS: result-link-signal
PASS: review-anti-patterns-success
PASS: review-anti-patterns-empty
PASS: review-anti-patterns-hash
PASS: prepare-review-anti-patterns
PASS: run-review-anti-patterns
PASS: trim-comments-success
PASS: trim-comments-empty
PASS: trim-comments-hash
PASS: prepare-trim-comments
PASS: run-trim-comments
PASS: trim-text-success
PASS: trim-text-empty
PASS: trim-text-hash
PASS: prepare-trim-text
PASS: run-trim-text
PASS: aspect-success
PASS: aspect-empty
PASS: aspect-hash
PASS: prepare-aspect
PASS: run-aspect
PASS: writer-link-untracked
PASS: writer-link-edits
PASS: writer-link-patch
PASS: simplify-success
PASS: simplify-empty
PASS: simplify-hash
PASS: prepare-simplify
PASS: run-simplify
PASS: direct-success
PASS: direct-empty
PASS: direct-hash
PASS: prepare-direct
PASS: run-direct
PASS: direct-receipt
```

## Each bundled profile accepts omissions and independent settings

```scrut
$ "${CHECK_ANTI_PATTERNS_RUNNER_BIN}" --settings
PASS: review-anti-patterns-defaults
PASS: review-anti-patterns-model
PASS: review-anti-patterns-effort
PASS: review-anti-patterns-window
PASS: trim-comments-defaults
PASS: trim-comments-model
PASS: trim-comments-effort
PASS: trim-comments-window
PASS: trim-text-defaults
PASS: trim-text-model
PASS: trim-text-effort
PASS: trim-text-window
PASS: aspect-defaults
PASS: aspect-model
PASS: aspect-effort
PASS: aspect-window
PASS: simplify-defaults
PASS: simplify-model
PASS: simplify-effort
PASS: simplify-window
PASS: direct-defaults
PASS: direct-model
PASS: direct-effort
PASS: direct-window
```
