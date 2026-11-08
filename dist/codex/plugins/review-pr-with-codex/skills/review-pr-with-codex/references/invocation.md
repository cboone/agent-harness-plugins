# Invocation

How each entry point runs an aspect, and how a finished aspect is told apart from one that failed silently. The `codex exec` rules below were measured against the CLI versions they name; recheck them against a newer `codex` before relaxing one.

## Every aspect meets the same contract

1. Review aspects must not write. Standalone runs use a read-only sandbox; native subagents rely on instructions and the documented end-state checks.
1. It covers the whole scope that `review-scope` reported.
1. Its result is one JSON object matching `uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects schema`, naming its aspect and the snapshot it reviewed.
1. **A completed aspect is distinguishable from one that did not finish**, by every signal the entry point offers. A missing, empty, unparseable or non-matching result is a failed aspect, never an empty findings list.

## The `codex exec` path

`uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects run` builds this invocation for each aspect and runs them in parallel:

```bash
codex exec \
  --cd <external temporary working directory> \
  --skip-git-repo-check \
  --sandbox read-only \
  --config 'approval_policy="never"' \
  --config 'web_search="disabled"' \
  --ephemeral \
  --model <model> \
  --config 'model_reasoning_effort="<effort>"' \
  --config model_context_window=<window> \
  --output-schema <out-dir>/schema.json \
  --output-last-message <out-dir>/<aspect>.json \
  "<rendered prompt>" < /dev/null
```

Each part is there for a reason:

- **Plain `codex exec`, never `codex exec review` or `codex review`.** Measured against `codex-cli 0.155.1`, the review subcommands fail three ways at once. They accept `--output-schema` and ignore it, returning prose, so their output cannot be validated and a crash looks like a clean review. Their scope flags `--base`, `--uncommitted` and `--commit` exclude each other, so no single run covers committed and uncommitted work (`error: the argument '--base <BRANCH>' cannot be used with '--uncommitted'`). And the scope flags exclude a custom prompt, so the output contract cannot go in the instructions either (`error: the argument '--base <BRANCH>' cannot be used with '[PROMPT]'`). Do not switch to them as a simplification.
- **`< /dev/null`.** `codex exec` appends a non-terminal stdin to the prompt. An agent harness's stdin is a pipe that never closes, so without the redirect the run prints `Reading additional input from stdin...` and waits forever. Measured against `codex-cli 0.155.1`, it hung until a timeout stopped it and never created its output file, so the aspect produced nothing at all.
- **External `--cd` and `--skip-git-repo-check`.** The helper rejects repository-local `TMPDIR` to keep its working directory and prompt artifacts external. This excludes current checkout instructions from initial project-instruction discovery. Global instructions and user configuration remain active. The prompt supplies historical guidance and absolute reads with `git -C`; keep the session directory outside the checkout. `simplify` receives `--add-dir <repository root>` for authorized edits.
- **`--sandbox read-only`** makes the read-only rule structural. The four internal `cleanup-*` aspects also use `read-only`. `simplify` alone gets `workspace-write`, and the helper refuses to run it beside any other aspect, without passing the review gate, or when the scope changed after `--scope` was captured. The recheck runs immediately before launch but takes no lock, so a concurrent edit in that window is not prevented.
- **`--config 'approval_policy="never"'`**, on every run including `simplify`, keeps each run inside its sandbox. Without it, the user's Codex configuration supplies the approval policy. Under `on-request`, a run can request a command outside the sandbox, and an automatic approval reviewer may approve it. With `never`, the request fails and the command stays sandboxed. The sandbox holds only with this setting, so the helper always passes it and accepts no option that removes it.
- **`--config 'web_search="disabled"'`**, on every run, turns off Codex's built-in web search. It is a model tool that reaches the network without running a command, so neither the sandbox nor the approval policy governs it. Together the two settings keep each read-only run's commands and web search offline, and the helper always passes both. MCP servers in the user's Codex configuration are not covered and can still reach the network.
- **`--config 'sandbox_workspace_write.network_access=false'`**, on the `simplify` run only, turns off network access in its `workspace-write` sandbox, which the user's configuration could allow. A read-only sandbox has none to turn off.
- **`--ephemeral`** keeps each run from persisting a session.
- **`--model`, `--config model_reasoning_effort` and `--config model_context_window`** apply to that run only, so the user's Codex defaults are untouched and never fill in for an omitted option. The helper's defaults are `gpt-6.1-sol`, `high` and `872000`, that model's largest window; it refuses a `--window` that is not a positive whole number.
- **`--output-schema` is checked before the review starts, and not every keyword survives.** Measured against `codex-cli 0.157.1`, `pattern` and `minimum` are honored, and a `pattern` with lookaround is rejected with `Invalid JSON schema: regex lookaround is not supported` and HTTP 400, which fails the aspect with no output file. After editing the schema, run it through one real invocation rather than trusting that a valid JSON Schema is an acceptable one.
- **`--output-schema` and `--output-last-message` point outside the working tree.** A file written inside it would join the scope under review and move the snapshot. The helper refuses an `--out-dir` inside the repository.

Each `codex exec` runs in a separate process group created by a child-side Perl POSIX wrapper on macOS and Linux. Stopping `uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects run` repeatedly sends TERM to its registered leaders and groups, escalates to KILL, and polls the groups for active members. The wrapper forks an idle anchor that holds a lock in the helper's private directory, keeping the group ID allocated across leader exit. The anchor publishes its PID and acknowledges readiness before exec; setup failures or the five-second readiness timeout leave the anchor for helper cleanup without executing Codex. Only that lock authorizes group signals; parent ownership checks still cover cancellation before anchor setup. Only helper cleanup ends the anchor. It survives TERM through bounded escalation and is ended by group KILL when it is the only active member, including on normal completion. Cleanup permanently retires group-signalling authority before sending KILL; remaining members without continuity evidence make cancellation incomplete. This covers orphaned descendants and processes created during shutdown that remain in the group. Descendants that deliberately create another process group or session escape this boundary. An uncatchable stop of the helper also prevents cleanup. If inspection is unavailable or a process remains active, cleanup exits with status `4` and retains its temporary directory. Do not measure final state or simplify until launched workers are known to have stopped. Failed or cancelled runs are incomplete even with valid output.

`codex-aspects` refuses to run from inside the repository under review, because the change could then rewrite the aspect instructions its own review runs with. Run the installed copy of the plugin. Untracked file names and symlink targets go into the prompt as JSON strings, so a crafted name cannot start a line of its own.

The prompt goes in as one argument, because stdin must stay `/dev/null`. The helper refuses a prompt above 120,000 bytes, under Linux's per-argument limit. Only untracked files are listed one by one; committed, staged and unstaged changes take one diff command each. To shrink a prompt that is too large, commit the untracked files, which moves them into a diff, or add the ones that are not part of the change to `.gitignore`.

### Signals

`uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects run` checks each aspect in this order, and the first failure is its reason:

1. `codex` exited zero.
1. The output file exists. A failed run can still leave a complete, valid file, so the file never stands in for the exit status.
1. The file is not empty. `jq .` exits 0 on an empty file, so emptiness is checked by size.
1. The file parses as JSON and holds exactly one value. jq reads a file as a stream and `jq -e` reports on the last value, so without this an invalid object followed by a valid one would pass every check after it.
1. It matches the schema.
1. Its `aspect` is the one requested, and its `reviewed` is the snapshot in the scope file.

An unauthenticated `codex` fails at step 1. Report it as an authentication problem in the aspect's notes, still as a failed aspect, and do not try to authenticate.

## The subagent path

Use subagents only in a Codex session, such as Codex CLI with `spawn_agent`; other harnesses' subagents use their own models. Schedule within available slots and preserve completed results. When slots cannot be released, run queued aspects sequentially or standalone. Supply each task's full rendered prompt and use fresh context when supported, particularly for model and reasoning-effort overrides. Fresh context does not guarantee isolation from project instructions or permissions; disclose those limits and prefer standalone runs when changed instructions require isolation. Native read-only access relies on instructions, not a sandbox. Step 5 checks for lasting edits, with the limits in [Checking the tree](#checking-the-tree).

There is no process here, so there is no exit status and no output file of the subagent's own. The signals that remain are the reply itself and the schema:

1. Save the subagent's final reply verbatim. A subagent that ended without a reply has failed.
1. `uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects validate` then applies checks 3 to 6 above to the saved reply.

Never transcribe a reply into the schema by hand. A subagent that did not return the JSON object it was asked for did not do what it was told, and its content is unknown.

On cancellation, stop and observe launched workers before measuring scope. If completion cannot be confirmed, report incomplete cancellation and skip simplification. Tasks are self-contained and need no `[agents.<role>]` entries in the user's `~/.codex/config.toml`.

## Checking the tree

`review-scope` records a full review-input `snapshot`, a normalized Git `tree` and a `raw_tree` that bypasses clean filters and EOL conversion. Initialized submodules carry recursive scope records with their own trees and indexes. Scope collection and rendered commands source one bundled `review-git.bash` policy that unconditionally overrides submodule ignore settings for each call. The rendered review prompt includes their staged and unstaged diff commands and uses expanded submodule diffs for gitlink changes. `uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" scripts/codex-aspects changes` unions each repository's normalized and raw tree comparisons and prefixes internal paths back to the root scope. It lists raw edits, additions and deletions, including edits normalized away by Git, and marks paths outside the first read's membership. If either side lacks `raw_tree`, that repository comparison uses both normalized trees; older captures cannot recover uncaptured bytes. Untracked files excluded by ignore rules are outside the digest. A tracked file stays covered even when its path matches an ignore rule.

The comparison detects lasting changes to that stored content between two scans, and nothing more. It cannot see:

- a write to an ignored, untracked file, because those are outside the digest;
- an edit reverted before the second scan, because only the two end states are compared.

Raw trees detect edits removed by normalization. Intentionally absent skip-worktree ordinary files and symlinks contribute no raw entry; materialization changes raw availability. Present sparse files and symlinks contribute current bytes or link text. Their normalized tree and file inventory retain existing Git-index semantics.

[Review scope validity](./scope-validity.md) defines how captured changes affect findings and edit eligibility. An empty disk-change result means no lasting content changes were found. On the `codex exec` path the read-only sandbox prevents writes, with comparison as a second check. On the subagent path comparison is the only check, with the blind spots above.

## Historical instruction discovery

The helper supplies one non-empty guide per relevant directory from the merge base, or HEAD when no base exists. Precedence is `AGENTS.override.md`, `AGENTS.md`, explicit `--guide-name` fallbacks, then `CLAUDE.md` for compatibility. Pass configured fallback basenames in their configured order; the helper does not inspect user configuration or credentials. It resolves historical relative symlinks, rejects cycles and links outside that tree, and never follows checkout symlinks. Treat changed instructions as review material.

External startup isolates initial checkout instruction discovery, not global policy, user configuration, plugins or tools that discover guidance independently. Native subagents inherit the host environment and cannot claim standalone isolation. Report these limits and verify stronger claims against the installed CLI and its rendered prompt.

The shared library computes canonical membership once. Prompts point at the captured membership records, which must remain available until review completes. Validation and run statuses expose the membership paths and `helper_bundle` they used. Review eligibility rejects a foreign scope or status producer independently of repository identity and membership; equal snapshot strings do not permit mixing bundles. Changes exposes its exact accepted paths and checks outside-scope edits against that list. Link descriptions use the same membership reader and rooted filesystem operands.

## Cleanup stage

The internal cleanup aspects use the ordinary read-only execution and validation
path. They never count as correctness review coverage. The editor accepts
`--cleanup-dir` only for `simplify`: the directory contains four exact reviewer
replies and their `statuses.json` array. All must succeed for the same snapshot
and membership, with the current helper bundle as producer for both replies and statuses. No cleanup findings or statuses replace the existing review
gate or its immediate scope recapture. Without that directory, the rendered
editor task includes every angle's checklist and requires an inline read-only
pass before edits plus fallback disclosure. Tests of these prompt requirements
measure instruction delivery, not model adherence to those instructions.
