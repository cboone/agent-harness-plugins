# Codex aspects committed checkpoint

The standalone runner accepts a committed-only scope when the raw tree matches
HEAD. The fixture commits a CRLF blob before enabling `text=auto`.

## Setup

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash" \
>   && fixture="$(mktemp -d "${TMPDIR:-/tmp}/scrut.XXXXXX")" \
>   && mkdir -- "${fixture}/bin" "${fixture}/out" \
>   && ln -s -- "${CODEX_STUB_BIN}" "${fixture}/bin/codex" \
>   && export PATH="${fixture}/bin:${PATH}" \
>   && unset CODEX_STUB_MODES CODEX_STUB_LOG_DIR CODEX_STUB_SENTINEL \
>   && test "$(command -v codex)" = "${fixture}/bin/codex" \
>   && test "${fixture}/bin/codex" -ef "${CODEX_STUB_BIN}" \
>   && git init -q --template= -- "${fixture}/repo" && cd "${fixture}/repo" \
>   && git config user.email t@t && git config user.name t && git config commit.gpgsign false \
>   && git config core.autocrlf false && git config core.safecrlf false \
>   && printf 'legacy\r\n' > legacy.txt \
>   && blob="$(git hash-object -w --no-filters -- legacy.txt)" \
>   && git update-index --add --cacheinfo "100644,${blob},legacy.txt" && git commit -qm base \
>   && git branch base \
>   && printf '*.txt text=auto\n' > .gitattributes && printf 'review\n' > review.txt \
>   && git add -- .gitattributes review.txt && git commit -qm review \
>   && git config core.autocrlf input \
>   && head_tree="$(git rev-parse 'HEAD^{tree}')"
```

## Admit committed CRLF bytes that Git normalizes

```scrut
$ "${REVIEW_PR_WITH_CODEX_REVIEW_SCOPE_BIN}" --base base > "${fixture}/scope.json" \
>   && jq -e --arg head_tree "${head_tree}" '.tree != $head_tree and .raw_tree == $head_tree' "${fixture}/scope.json" \
>   && "${CODEX_ASPECTS_BIN}" run --aspect code --scope "${fixture}/scope.json" --out-dir "${fixture}/out" \
>     > "${fixture}/status.json" \
>   && jq -er '.[0].status' "${fixture}/status.json"
true
ok
```

## Refuse dirty tracked bytes that Git normalizes away

```scrut
$ printf 'review\r\n' > review.txt \
>   && "${REVIEW_PR_WITH_CODEX_REVIEW_SCOPE_BIN}" --base base > "${fixture}/scope.json" \
>   && jq -e --arg head_tree "${head_tree}" '.raw_tree != $head_tree and .unstaged == []' "${fixture}/scope.json" \
>   && "${CODEX_ASPECTS_BIN}" run --aspect code --scope "${fixture}/scope.json" --out-dir "${fixture}/out" 2>&1 # error-output-allow: testcase asserts the guard diagnostic
true
codex-aspects: scope requires a committed checkpoint or a disclosed fallback
[1]
```

## Refuse a staged change with committed bytes on disk

```scrut
$ printf 'review\n' > review.txt \
>   && blob="$(printf 'index only\n' | git hash-object -w --stdin)" \
>   && git update-index --cacheinfo "100644,${blob},review.txt" \
>   && "${REVIEW_PR_WITH_CODEX_REVIEW_SCOPE_BIN}" --base base > "${fixture}/scope.json" \
>   && jq -e --arg head_tree "${head_tree}" '.raw_tree == $head_tree and .staged == ["review.txt"]' "${fixture}/scope.json" \
>   && "${CODEX_ASPECTS_BIN}" run --aspect code --scope "${fixture}/scope.json" --out-dir "${fixture}/out" 2>&1 # error-output-allow: testcase asserts the guard diagnostic
true
codex-aspects: scope requires a committed checkpoint or a disclosed fallback
[1]
```

## Refuse untracked input in scope

```scrut
$ git restore --staged -- review.txt && printf 'untracked\n' > fresh.txt \
>   && "${REVIEW_PR_WITH_CODEX_REVIEW_SCOPE_BIN}" --base base > "${fixture}/scope.json" \
>   && jq -e '.staged == [] and .unstaged == [] and .untracked == ["fresh.txt"]' "${fixture}/scope.json" \
>   && "${CODEX_ASPECTS_BIN}" run --aspect code --scope "${fixture}/scope.json" --out-dir "${fixture}/out" 2>&1 # error-output-allow: testcase asserts the guard diagnostic
true
codex-aspects: scope requires a committed checkpoint or a disclosed fallback
[1]
```
