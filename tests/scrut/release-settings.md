# GitHub release settings

These checks read the scaffold instructions and parse the documented GitHub API payload. They run without calling GitHub.

```scrut {fail_fast: true}
$ reference="${REPO_ROOT}/plugins/scaffold-new-repo/skills/scaffold-new-repo/references/release-settings.md"
```

## Each setup and audit path links to the release settings

```scrut
$ for plugin in scaffold-new-repo scaffold-go-cli scaffold-go-library scaffold-lean-library \
>     scaffold-rust-cli scaffold-zig-cli set-up-installers refresh-project-scaffolding; do
>   skill="${REPO_ROOT}/plugins/${plugin}/skills/${plugin}/SKILL.md"
>   grep -Fq './references/release-settings.md' "${skill}" || exit 1
> done
> grep -Fq '../release-settings.md' \
>   "${REPO_ROOT}/plugins/set-up-installers/skills/set-up-installers/references/goreleaser/workflow.md"
```

## The reference enables immutable releases and posts a ruleset

```scrut
$ grep -F 'gh api --method PUT "repos/${RELEASE_REPO}/immutable-releases"' "${reference}" \
>   && grep -F 'gh api --method POST "repos/${RELEASE_REPO}/rulesets"' "${reference}"
gh api --method PUT "repos/${RELEASE_REPO}/immutable-releases"
gh api --method POST "repos/${RELEASE_REPO}/rulesets" --input /path/to/release-tag-ruleset.json
```

## Setup needs approval and refresh stays read-only

```scrut
$ refresh="${REPO_ROOT}/plugins/refresh-project-scaffolding/skills/refresh-project-scaffolding/SKILL.md"
> grep -Fq 'ask for explicit approval before changing settings' "${reference}" \
>   && grep -Fq 'For an existing GitHub repository, use the read-only checks' "${refresh}" \
>   && grep -Fq 'never apply settings from this skill, even when the user approves all local updates' "${refresh}"
```

## The ruleset protects matching tags and allows creating them

````scrut
$ set -o pipefail
> awk '/^```json$/ { payload = 1; next } /^```$/ { payload = 0 } payload' "${reference}" \
>   | jq -es 'length == 1 and (.[0] | .target == "tag" and .enforcement == "active"
>   and .bypass_actors == []
>   and .conditions == {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}}
>   and (.rules | sort_by(.type)) == [
>     {"type": "deletion"},
>     {"type": "update", "parameters": {"update_allows_fetch_and_merge": false}}
>   ])'
true
````
