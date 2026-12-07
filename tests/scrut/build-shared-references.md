# Shared reference copies

Tests for `bin/build-shared-references`, which copies a reference that skills
in two plugins read into the plugin that does not hold its source. Each
testcase runs in a throwaway tree holding every source path, so
the script's own list of copies applies unchanged.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash" \
>   && source "${REPO_ROOT}/tests/fixtures/review-fixture-paths.bash"
```

```scrut
$ function tree() {
>   local root
>   root="$(mktemp -d "${TMPDIR:-/tmp}/scrut.XXXXXX")"
>   mkdir -p -- "${root}/plugins/review-pr-with-codex/skills/review-pr-with-codex/references"
>   printf '%s\n' '# Review scope validity' > "${root}/plugins/review-pr-with-codex/skills/review-pr-with-codex/references/scope-validity.md"
>   mkdir -p -- "${root}/plugins/workmux/scripts"
>   printf '%s\n' '# Owner lock library' > "${root}/plugins/workmux/scripts/owner-lock.bash"
>   mkdir -p -- "${root}/plugins/publish-report-board/skills/publish-report-board/references"
>   printf '%s\n' '# Progress Model' > "${root}/plugins/publish-report-board/skills/publish-report-board/references/progress-model.md"
>   mkdir -p -- "${root}/plugins/review-anti-patterns/skills/review-anti-patterns/references"
>   printf '%s\n' '# Running a Skill Through codex exec' > "${root}/plugins/review-anti-patterns/skills/review-anti-patterns/references/codex-exec.md"
>   printf '%s\n' '# Codex override rule' > "${root}/plugins/review-anti-patterns/skills/review-anti-patterns/references/codex-overrides.md"
>   mkdir -p -- "${root}/plugins/review-anti-patterns/scripts"
>   printf '%s\n' '#!/usr/bin/env bash' > "${root}/plugins/review-anti-patterns/scripts/run-codex-review"
>   chmod +x "${root}/plugins/review-anti-patterns/scripts/run-codex-review"
>   mkdir -p -- "${root}/plugins/review-until-clean/scripts"
>   printf '%s\n' '# Shared review Git policy' > "${root}/plugins/review-until-clean/scripts/review-git.bash"
>   mkdir -p -- "${root}/plugins/notify/scripts"
>   printf '%s\n' 'def shows_refusal: false;' > "${root}/plugins/notify/scripts/claude-transcript.jq"
>   mkdir -p -- "${root}/plugins/scaffold-new-repo/skills/scaffold-new-repo/references"
>   printf '%s\n' '# GitHub release settings' > "${root}/plugins/scaffold-new-repo/skills/scaffold-new-repo/references/release-settings.md"
>   printf '%s\n' "${root}"
> }
> source_file=plugins/publish-report-board/skills/publish-report-board/references/progress-model.md
> copy_file=plugins/suggest-next-issue/skills/suggest-next-issue/references/progress-model.md
```

## Writes a missing copy, byte for byte

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" && cmp "${source_file}" "${copy_file}" && echo identical
Shared references: 24 copied (24 written).
identical
```

## A second run changes nothing

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" > /dev/null && "${BUILD_SHARED_REFERENCES_BIN}"
Shared references: 24 copied (0 written).
```

## Rewrites a copy edited by hand

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" > /dev/null && printf '%s\n' 'edited' >> "${copy_file}" && "${BUILD_SHARED_REFERENCES_BIN}" && cmp "${source_file}" "${copy_file}" && echo identical
Shared references: 24 copied (1 written).
identical
```

## Check mode passes on current copies

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" > /dev/null && "${BUILD_SHARED_REFERENCES_BIN}" --check && echo passed
passed
```

## Check mode reports a missing copy and writes nothing

```scrut
$ cd "$(tree)" && { "${BUILD_SHARED_REFERENCES_BIN}" --check; echo "exit ${?}"; } && test ! -e "${copy_file}" && echo "not written"
::error::Shared reference copy 'plugins/review-until-clean/skills/review-until-clean/references/scope-validity.md' is missing; run make build
::error::Shared reference copy 'plugins/review-anti-patterns/skills/review-anti-patterns/references/scope-validity.md' is missing; run make build
::error::Shared reference copy 'plugins/attention-log/scripts/owner-lock.bash' is missing; run make build
::error::Shared reference copy 'plugins/publish-report-board/scripts/owner-lock.bash' is missing; run make build
::error::Shared reference copy 'plugins/review-pr-with-codex/scripts/review-git.bash' is missing; run make build
::error::Shared reference copy 'plugins/suggest-next-issue/skills/suggest-next-issue/references/progress-model.md' is missing; run make build
::error::Shared reference copy 'plugins/trim-comments/skills/trim-comments/references/codex-exec.md' is missing; run make build
::error::Shared reference copy 'plugins/trim-text/skills/trim-text/references/codex-exec.md' is missing; run make build
::error::Shared reference copy 'plugins/review-pr-with-codex/skills/review-pr-with-codex/references/codex-overrides.md' is missing; run make build
::error::Shared reference copy 'plugins/trim-comments/skills/trim-comments/references/codex-overrides.md' is missing; run make build
::error::Shared reference copy 'plugins/trim-text/skills/trim-text/references/codex-overrides.md' is missing; run make build
::error::Shared reference copy 'plugins/review-until-clean/skills/review-until-clean/references/codex-overrides.md' is missing; run make build
::error::Shared reference copy 'plugins/trim-comments/scripts/run-codex-review' is missing; run make build
::error::Shared reference copy 'plugins/trim-text/scripts/run-codex-review' is missing; run make build
::error::Shared reference copy 'plugins/review-pr-with-codex/scripts/run-codex-review' is missing; run make build
::error::Shared reference copy 'plugins/review-until-clean/scripts/run-codex-review' is missing; run make build
::error::Shared reference copy 'plugins/attention-log/scripts/claude-transcript.jq' is missing; run make build
::error::Shared reference copy 'plugins/scaffold-go-cli/skills/scaffold-go-cli/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/scaffold-go-library/skills/scaffold-go-library/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/scaffold-lean-library/skills/scaffold-lean-library/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/scaffold-rust-cli/skills/scaffold-rust-cli/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/scaffold-zig-cli/skills/scaffold-zig-cli/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/set-up-installers/skills/set-up-installers/references/release-settings.md' is missing; run make build
::error::Shared reference copy 'plugins/refresh-project-scaffolding/skills/refresh-project-scaffolding/references/release-settings.md' is missing; run make build
24 shared reference error(s) found.
exit 1
not written
```

## Check mode reports a stale copy

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" > /dev/null && printf '%s\n' 'edited' >> "${source_file}" && "${BUILD_SHARED_REFERENCES_BIN}" --check
::error::Shared reference copy 'plugins/suggest-next-issue/skills/suggest-next-issue/references/progress-model.md' does not match its source 'plugins/publish-report-board/skills/publish-report-board/references/progress-model.md'; edit the source, not the copy, and run make build
1 shared reference error(s) found.
[1]
```

## A missing source stops the build before any copy is written

```scrut
$ cd "$(tree)" && rm -- "${source_file}" && { "${BUILD_SHARED_REFERENCES_BIN}"; echo "exit ${?}"; } && test ! -e "${copy_file}" && echo "not written"
::error::Shared reference source 'plugins/publish-report-board/skills/publish-report-board/references/progress-model.md' is missing; restore it, or remove its entry from bin/build-shared-references
1 shared reference error(s) found.
exit 1
not written
```

## Usage errors

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" --write 2>&1
build-shared-references: unknown argument '--write'
Usage: build-shared-references [--check]
[2]
```

```scrut
$ cd "$(mktemp -d "${TMPDIR:-/tmp}/scrut.XXXXXX")" && "${BUILD_SHARED_REFERENCES_BIN}" 2>&1
build-shared-references: no plugins/ directory in * (glob)
[2]
```

## Repairs a copy with the wrong executable mode

```scrut
$ cd "$(tree)" && "${BUILD_SHARED_REFERENCES_BIN}" > /dev/null \
>   && chmod -x plugins/trim-comments/scripts/run-codex-review \
>   && "${BUILD_SHARED_REFERENCES_BIN}" \
>   && test -x plugins/trim-comments/scripts/run-codex-review
Shared references: 24 copied (1 written).
```
