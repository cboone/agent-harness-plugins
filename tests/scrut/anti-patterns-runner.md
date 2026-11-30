# Shared Codex review runner

The fixture requires the committed Git and Codex stubs before invoking the runner. It covers the shipped executables for anti-patterns, comment trimming and text trimming without contacting a model service.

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
PASS: empty-reply
PASS: reply-link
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
```
