# Plugin validator: count-free prose

The validator rejects the original numeric claims after a mirror rebuild.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Stale reviewer skill count

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" stale-reviewer-count
Codex skill inventory: * (glob)
::error::Hand-maintained skill-set counts must be removed from .github/copilot-instructions.md and bin/build-codex-marketplace
1 plugin validation error(s) found.
[1]
```

## Stale generator catalog count

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" stale-generator-count
Codex skill inventory: * (glob)
::error::Hand-maintained skill-set counts must be removed from .github/copilot-instructions.md and bin/build-codex-marketplace
1 plugin validation error(s) found.
[1]
```
