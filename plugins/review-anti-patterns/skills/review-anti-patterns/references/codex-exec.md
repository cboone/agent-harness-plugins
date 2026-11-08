# Running a Skill Through `codex exec`

How to run a skill's read-only work through `codex exec` and check that it finished. Each consuming skill names its model, effort, context window, prompt and fallback.

## When to use it

Use the Codex path only when all of these hold:

- This session is not itself Codex. A Codex session takes the skill's fallback.
- The skill was not given `--no-codex`.
- `command -v codex` succeeds.
- With an output schema, `command -v jq` succeeds.
- When `TMPDIR` is set, `realpath "${TMPDIR}"` must be outside the working tree: neither the path `git rev-parse --show-toplevel` prints nor under it.

If these preconditions are unavailable before invocation, take the skill's fallback. After attempting an invocation, allow fallback only with successful pinned verification and the nonce-bound start, backend and, for a rejected reply, reply-failure records below. Snapshot verification refusal is terminal, never a fallback trigger. The launcher reserves status 78 for refusal; conservatively treat that status as terminal even if a backend returns it. Before allowing any other nonzero result to enter fallback, verify the pinned bundle again and stop if verification cannot run or fails. uv or Python startup failures cannot report the launcher's reserved status. Never retry the Codex run.

## The invocation

Make a capture directory outside the working tree, and note the path it prints:

```bash
mktemp -d "${TMPDIR:-/tmp}/codex-exec.XXXXXX"
```

First create and pin the complete bundle using `./helper-snapshots.md`. Keep the snapshot record beside the captured results and read this skill and every reference from its `bundle/` directory. Write the prompt to `<codex_tmp>/prompt.md` with the harness's file-writing tool, then run these lines from the repository root, with the printed path in place of `<codex_tmp>` and the skill's settings in place of `<model>`, `<effort>` and `<window>`:

```bash
tmp='<codex_tmp>'
uv run --script "${launcher}" verify "${snapshot}" "${snapshot_hash}" > /dev/null || exit 1
invocation_dir="$(mktemp -d "${tmp}/invocation.XXXXXXXX")" || exit 1
invocation_dir="$(cd "${invocation_dir}" && pwd -P)" || exit 1
invocation_nonce="$(uv run --no-project python -B -c 'import secrets; print(secrets.token_hex(32))')" || exit 1
(set -C; umask 077; printf '%s\n' "${invocation_nonce}" > "${invocation_dir}.nonce") || exit 1
if uv run --script "${launcher}" exec-recorded "${snapshot}" "${snapshot_hash}" \
  "${invocation_dir}" "${invocation_nonce}" \
  codex exec \
  --cd "$(git rev-parse --show-toplevel)" \
  --sandbox read-only \
  --config 'approval_policy="never"' \
  --config 'web_search="disabled"' \
  --ephemeral \
  --model '<model>' \
  --config 'model_reasoning_effort="<effort>"' \
  --config 'model_context_window=<window>' \
  --output-last-message "${tmp}/reply" \
  "$(cat "${tmp}/prompt.md")" \
  < /dev/null > "${tmp}/log" 2>&1; then
  codex_status=0
else
  codex_status=$?
  if [[ "${codex_status}" -eq 78 ]]; then
    printf 'snapshot launcher refused; see %s/log\n' "${tmp}" >&2
    exit "${codex_status}"
  fi
  uv run --script "${launcher}" verify "${snapshot}" "${snapshot_hash}" > /dev/null || exit 1
  uv run --script "${launcher}" allow-fallback "${snapshot}" "${snapshot_hash}" \
    "${invocation_dir}" "${invocation_nonce}" "${codex_status}" > /dev/null || exit 1
fi
printf 'codex_status=%s\n' "${codex_status}"
```

The caller reserves a fresh private directory and random nonce for every invocation. The launcher writes `started.json` before verifying the bundle, then writes `backend.json` only after the verified backend exits normally. A nonzero invocation can fall back only after pinned verification and `allow-fallback` validate the current nonce and the exact backend status. Missing, stale, foreign or malformed evidence is terminal, including startup failures before the launcher can write anything.

If execution succeeds but the completion checks below reject an empty or invalid reply, record that decision and check fallback eligibility before taking the skill's fallback:

```bash
uv run --script "${launcher}" reply-failure "${snapshot}" "${snapshot_hash}" \
  "${invocation_dir}" "${invocation_nonce}" empty || exit 1
uv run --script "${launcher}" allow-fallback "${snapshot}" "${snapshot_hash}" \
  "${invocation_dir}" "${invocation_nonce}" 0 || exit 1
```

Use `invalid` instead of `empty` only after the skill's shape or schema check rejects the reply. The caller owns that classification; the record does not replace the completion check. Keep the invocation directory and its caller-written `.nonce` sibling with the captured result for the handoff. Use that caller record as the expected nonce; never derive the expected value from `started.json`.

A skill that ships an output schema adds `--output-schema <absolute path to the schema>` before `--output-last-message`.

Each part is there for a reason:

- **`--sandbox read-only`** makes the run unable to write, so the skill's read-only rule no longer rests on instructions alone. It also blocks network access; see [What the run cannot reach](#what-the-run-cannot-reach).
- **`--config 'approval_policy="never"'`** keeps the run inside that sandbox. Without it, the user's Codex configuration supplies the approval policy. Under `on-request`, the run can request a command outside the sandbox, and an automatic approval reviewer may approve it. With `never`, the request fails and the command stays sandboxed. The sandbox holds only with this setting; never drop it.
- **`--config 'web_search="disabled"'`** turns off Codex's built-in web search. It is a model tool that reaches the network without running a command, so neither the sandbox nor the approval policy governs it. Together with the approval setting, it keeps the run's commands and web search offline. MCP servers in the user's Codex configuration are not covered and can still reach the network.
- **`--model` and the two model `--config` settings** apply to this run only. The skill's settings always win, an omitted one never falls back to the user's interactive Codex configuration, and that configuration stays unchanged.
- **`--ephemeral`** keeps the run from persisting a session.
- **`< /dev/null`.** `codex exec` appends a non-terminal stdin to the prompt. An agent harness's stdin is a pipe that never closes, so without the redirect the run waits forever and writes nothing.
- **The prompt from a file.** The prompt holds paths and arguments with quotes of their own; a file-writing tool takes it as data, so no quoting rule applies.
- **`codex_status`, not `status`.** zsh reserves `status` as a read-only variable, so assigning it fails and loses the exit status.
- **A long timeout.** Give the call the longest timeout the tool allows, or run it in the background and wait for it. A timeout is a failed run.

## The prompt

Point the prompt at the skill's own file so the run does not require the plugin to be installed in Codex:

```text
Follow the skill at <absolute path to this skill's SKILL.md>, reading its
references from the same directory, with these arguments: <arguments> --no-codex
Run it in this session. Do not hand it to `codex exec` or to a subagent.

<the skill's additions>
```

- **Always pass `--no-codex` and tell the run to do the work itself.** It reads the same `SKILL.md`; these instructions prevent it from starting another Codex run or its own fallback.
- **The Codex run starts at the repository root**, not in the caller's working directory, so pass every path root-relative. A path the calling session has already resolved is passed as a literal file name, and the skill names how the run must treat it, so the run does not expand it as a pattern again. Each skill says which arguments it passes; anything it does not name passes through unchanged.
- **Include the user's context as one plain sentence in the prompt**, such as that the scope is a fix for review feedback.

## What the run cannot reach

The read-only sandbox blocks network access and web search is off, so a step that calls `gh` or another network service fails inside the run, and the run cannot ask the user anything. Before starting it, the calling session performs any such read or question the skill names, such as finding the base branch, writes the result into the capture directory or the prompt, and names it as data for the step that needs it.

## Completion checks

A run is finished only when every check passes, in this order. The first failure is the reason the report gives:

1. `codex_status` is 0.
1. `<codex_tmp>/reply` exists and holds at least one non-whitespace character. A run that exits 0 having written nothing is a failure, never a clean result.
1. With an output schema: the reply parses as exactly one JSON value (`jq -s 'length == 1' <reply>` prints `true`), and it matches the schema, by the check the skill names.
1. The reply has the shape the skill names for a finished run. A reply that is only an error, ends partway, asks a question, or says the skill could not run fails here.

Do not repair a reply that fails, and do not read it as prose instead: its content is unknown. For a backend or reply failure after successful verification, record the status and the last lines of `<codex_tmp>/log`, then take the skill's fallback. A launcher refusal is final, even if Codex never started: stop and never render or load references from the refused bundle. An unauthenticated `codex` fails at check 1; report it as an authentication problem and do not try to authenticate.

Remove the capture directory once the reply and the log are reported, using only the exact path `mktemp` printed for this run. Never remove capture directories by a pattern, such as `codex-exec.*`, because other sessions share the same temporary directory. If the recorded path is lost, leave the directory in place.

## Reporting

Say in the skill's report which path ran: Codex, with the model, effort and window actually passed; or the fallback, with the failed check or the condition that ruled Codex out.
