# Invocation

How each entry point runs an aspect, and how a finished aspect is told apart from one that failed silently. The `codex exec` rules below were measured against the CLI versions they name; recheck them against a newer `codex` before relaxing one.

## Every aspect meets the same contract

1. Review aspects must not write. Standalone runs use a read-only sandbox; native subagents rely on instructions and the documented end-state checks.
1. It covers the whole scope that `review-scope` reported.
1. Its result is one JSON object matching `codex-aspects schema`, naming its aspect and the snapshot it reviewed.
1. **A completed aspect is distinguishable from one that did not finish**, by every signal the entry point offers. A missing, empty, unparseable or non-matching result is a failed aspect, never an empty findings list.

## The `codex exec` path

1. Resolve scope and allocate artifacts with `codex-aspects prepare` from the source worktree. The bundled runner resolves `TMPDIR` physically before creating the directory. Keep each output directory outside Git repositories.
1. The aspect helper forwards only explicitly supplied settings and passes the `aspect` profile for review and cleanup or the `simplify` profile for the authorized editor. The runner maps the settings to Codex CLI options. Codex resolves omitted settings.
1. The helper checks the committed snapshot, renders and hashes all prompts, then asks its bundled `run-codex-review` to validate each launch before starting any worker. Each worker rechecks its inputs and uses the pinned HEAD and base. Prompts carry the captured membership, structured output schema and trusted historical guides. Reads are rooted in the private detached checkout.
1. The runner closes stdin and starts Codex from an empty external directory. It maps `aspect` to the `read-only` sandbox and `simplify` to `workspace-write`. It disables approval requests and built-in web search. It captures the final reply, JSONL events, stderr and child exit separately. A terminal service error fails the run. The editor receives only the private checkout as an additional writable root, with sandbox network access disabled.
1. After all workers stop, the helper rechecks the scope, verifies each runner receipt against the recorded prompt and scope hashes and the returned reply, and publishes through the checked writer. It validates the published aspect JSON. Keep the per-aspect capture for failure diagnostics.

A staged, unstaged or untracked input requires a caller-authorized committed checkpoint or a disclosed fallback. The standalone path reports a refusal for snapshots it cannot reproduce in the private checkout. An available and allowed native Codex path can review the same captured scope with instruction-only read access. Preserve the fixed base. If neither path can cover the scope, report the round incomplete.

Each aspect runner and its Codex child run in a separate process group created by a child-side Perl POSIX wrapper on macOS and Linux. Stopping `codex-aspects run` repeatedly sends TERM to its registered leaders and groups, escalates to KILL, and polls the groups for active members. The wrapper forks an idle anchor that holds a lock in the helper's private directory, keeping the group ID allocated across leader exit. The anchor publishes its PID and acknowledges readiness before exec; setup failures or the five-second readiness timeout leave the anchor for helper cleanup without executing Codex. Only that lock authorizes group signals; parent ownership checks still cover cancellation before anchor setup. Only helper cleanup ends the anchor. It survives TERM through bounded escalation and is ended by group KILL when it is the only active member, including on normal completion. Cleanup permanently retires group-signalling authority before sending KILL; remaining members without continuity evidence make cancellation incomplete. This covers orphaned descendants and processes created during shutdown that remain in the group. Descendants that deliberately create another process group or session escape this boundary. An uncatchable stop of the helper also prevents cleanup. If inspection is unavailable or a process remains active, cleanup exits with status `4` and retains its temporary directory. Do not measure final state or simplify until launched workers are known to have stopped. Failed or cancelled runs are incomplete even with valid output.

Apply the [Codex override rule](./codex-overrides.md) to each standalone run. Use the Codex diagnostics in `<out-dir>/<aspect>.log` or the retained capture to identify effective settings when available.

`codex-aspects` refuses to run from inside the repository under review, because the change could then rewrite the aspect instructions its own review runs with. Run the installed copy of the plugin. Untracked file names and symlink targets go into the prompt as JSON strings, so a crafted name cannot start a line of its own.

The prompt goes in as one argument, with a 120,000-byte limit. If it exceeds that limit, report the refusal and use the same scope on an available native path.

### Signals

The helper requires a zero runner exit and the expected verified receipt path before publishing a reply. It then requires a nonempty file with exactly one JSON value, a schema match, the requested aspect and the captured snapshot. Failed runs can retain output and diagnostics inside their capture.

Authentication failures are failed aspects. Report the diagnostic and leave authentication to the caller.

## The subagent path

Use subagents only in a Codex session, such as Codex CLI with `spawn_agent`; other harnesses' subagents use their own models. Schedule within available slots and preserve completed results. When slots cannot be released, run queued aspects sequentially or standalone. Apply the [Codex override rule](./codex-overrides.md) to subagent launches and both queued fallback paths. Fresh context does not guarantee isolation from project instructions or permissions; disclose those limits and prefer standalone runs when changed instructions require isolation. Native read-only access relies on instructions, not a sandbox. Step 5 checks for lasting edits, with the limits in [Checking the tree](#checking-the-tree).

There is no process here, so there is no exit status and no output file of the subagent's own. The signals that remain are the reply itself and the schema:

1. Save the subagent's final reply verbatim. A subagent that ended without a reply has failed.
1. `codex-aspects validate` checks the saved reply for JSON, schema, aspect and snapshot.

Never transcribe a reply into the schema by hand. A subagent that did not return the JSON object it was asked for did not do what it was told, and its content is unknown.

On cancellation, stop and observe launched workers before measuring scope. If completion cannot be confirmed, report incomplete cancellation and skip simplification. Tasks are self-contained and need no `[agents.<role>]` entries in the user's `~/.codex/config.toml`.

## Checking the tree

`review-scope` records a full review-input `snapshot`, a normalized Git `tree` and a `raw_tree` that bypasses clean filters and EOL conversion. Initialized submodules carry recursive scope records with their own trees and indexes. Scope collection and rendered commands source one bundled `review-git.bash` policy that unconditionally overrides submodule ignore settings for each call. The rendered review prompt includes their staged and unstaged diff commands and uses expanded submodule diffs for gitlink changes. `codex-aspects changes` unions each repository's normalized and raw tree comparisons and prefixes internal paths back to the root scope. It lists raw edits, additions and deletions, including edits normalized away by Git, and marks paths outside the first read's membership. If either side lacks `raw_tree`, that repository comparison uses both normalized trees; older captures cannot recover uncaptured bytes. Untracked files excluded by ignore rules are outside the digest. A tracked file stays covered even when its path matches an ignore rule.

The comparison detects lasting changes to that stored content between two scans, and nothing more. It cannot see:

- a write to an ignored, untracked file, because those are outside the digest;
- an edit reverted before the second scan, because only the two end states are compared.

Raw trees detect edits removed by normalization. Intentionally absent skip-worktree ordinary files and symlinks contribute no raw entry; materialization changes raw availability. Present sparse files and symlinks contribute current bytes or link text. Their normalized tree and file inventory retain existing Git-index semantics.

[Review scope validity](./scope-validity.md) defines how captured changes affect findings and edit eligibility. An empty disk-change result means no lasting content changes were found. On the `codex exec` path the read-only sandbox prevents writes, with comparison as a second check. On the subagent path comparison is the only check, with the blind spots above.

## Historical instruction discovery

The helper supplies one non-empty guide per relevant directory from the merge base, or HEAD when no base exists. Precedence is `AGENTS.override.md`, `AGENTS.md`, explicit `--guide-name` fallbacks, then `CLAUDE.md` for compatibility. Pass configured fallback basenames in their configured order; the helper does not inspect user configuration or credentials. It resolves historical relative symlinks, rejects cycles and links outside that tree, and never follows checkout symlinks. Treat changed instructions as review material.

External startup isolates initial checkout instruction discovery, not global policy, user configuration, plugins or tools that discover guidance independently. Native subagents inherit the host environment and cannot claim standalone isolation. Report these limits and verify stronger claims against the installed CLI and its rendered prompt.

The shared library computes canonical membership once. Standalone prompts embed the captured membership. Native prompts point to the captured membership file, which must remain available until review completes. Validation and gate statuses expose the membership paths they used; the gate rejects a status or later scope with different membership even if a caller reuses a snapshot string. Changes exposes its exact accepted paths and checks outside-scope edits against that list. Link descriptions use the same membership reader and rooted filesystem operands.

## Cleanup stage

The internal cleanup aspects use the ordinary read-only execution and validation
path. They never count as correctness review coverage. The editor accepts
`--cleanup-dir` only for `simplify`: the directory contains four exact reviewer
replies and their `statuses.json` array. All must succeed for the same snapshot
and membership. No cleanup findings or statuses replace the existing review
gate or its immediate scope recapture. Without that directory, the rendered
editor task includes every angle's checklist and requires an inline read-only
pass before edits plus fallback disclosure. Tests of these prompt requirements
measure instruction delivery, not model adherence to those instructions.
