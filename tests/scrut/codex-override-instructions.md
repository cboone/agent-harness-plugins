# Codex override instructions

These checks verify delivery of the shared rule at execution and reporting
sites in the canonical skill and reference text. Checking model adherence
requires running a separate evaluation.

## Execution, reporting and early returns carry their override instructions

```scrut
$ checked=0
> while IFS=$'\t' read -r site path instruction; do
>   if ! grep -Fq -- "${instruction}" "${REPO_ROOT}/${path}"; then
>     printf 'override instruction missing: %s\n' "${site}"
>     exit 1
>   fi
>   checked=$((checked + 1))
> done < "${REPO_ROOT}/tests/data/codex-override-instructions.tsv"
> printf '%s override instructions checked\n' "${checked}"
53 override instructions checked
```
