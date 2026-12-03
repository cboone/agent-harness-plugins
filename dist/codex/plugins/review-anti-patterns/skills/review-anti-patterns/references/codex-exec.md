# Running a committed review through Codex

Use this path in a Git worktree when the skill allows Codex, `--no-codex` is absent, and the bundled runner and its dependencies, including Perl, are available. The calling skill specifies the profile and any explicit model, reasoning effort and context window overrides. Follow the [Codex override rule](./codex-overrides.md) for the standalone attempt and for any fallback. The runner forwards only supplied settings and maps every report profile to `read-only` and `simplify` to `workspace-write`.

## Artifact and source boundaries

The runner creates a private staging directory with `mktemp -d` outside the source worktree and checks its ownership and mode 0700. Codex receives a staged checkout and writes its reply there. The runner opens the staged reply without following links, requires a regular file, copies the original bytes through the checked writer and matches both digests before issuing a receipt. It keeps the JSONL, stderr and child exit separately and removes staging when the run ends.

The aspect helper allocates each private batch relative to the checked external output directory. The checked writer opens fresh filenames relative to the verified directory. The owning user's processes are trusted inside the private directories and the user's source worktree. The source stays unlocked during `simplify`. Before applying, the helper checks the source HEAD, scope, Git status and receipt-bound patch. After applying, it checks the changed paths, file modes and raw file hashes against the patch. It reverses a mismatch only after verifying the patched files still match the editor's result and Git accepts the reverse check. On an unsafe reversal, it reports the patch path and differing files for inspection.

## Prepare the round

1. Record the full source HEAD before resolving scope. Convert any comparison base to a full commit SHA. Keep the resolved file paths literal and repository-relative, including file deletions at the base. For an explicit range whose right endpoint differs from HEAD, report that the runner cannot reproduce the requested round and take the skill's fallback.
1. If an in-scope input has uncommitted changes, use a committed checkpoint only with caller authorization. After committing, resolve and record the round again. Otherwise report the dirty scope and take the skill's fallback with the original scope and base.
1. From the source worktree, run the installed runner selected by the skill.

   ```bash
   "${runner}" --prepare
   ```

   Continue only on exit 0 with a single physical absolute directory in stdout. Use that directory as the literal value of `tmp` in later commands. The runner resolves `TMPDIR` (defaulting to /tmp) and rejects Git repository locations before allocating a fresh private directory. On refusal, report the reason and take the skill's fallback without writing inputs. Use only fresh names in this directory for review artifacts and reserve `capture` for the runner to create.

1. Write `scope.json` as one object with `base` (full SHA or null for trim path scope), `paths` (a nonempty array of distinct literal file paths) and `pr_body` (boolean). For an anti-patterns review, use the pinned base and set `pr_body` to true when a nonempty body is available. Write that body beside the prompt as `pr-body.md`. Both trim profiles set `pr_body` to false.
1. Use the harness's file-edit tool to write the external `prompt.md` using the skill's prompt and resolved scope. Give Codex the full HEAD and any base SHA and tell it to review from its current checkout. Give the installed skill file's absolute path and direct Codex to read its adjacent references. Pass `--no-codex` and tell it to do the work itself without another session. Include the user's context and any required preliminary lookups. For a PR body, point the prompt to the runner's copy at `<tmp>/capture/pr-body.md`.
1. Hash the finished prompt with `shasum -a 256 < "${tmp}/prompt.md"` and record the first field. Record the scope hash the same way. Keep those inputs and the prepared review scope fixed until receipt verification.

## Launch and check the receipt

Use the runner from the installed plugin root selected by the skill. Set `profile`, `head` and `prompt_sha` from the prepared round. Supply an empty argument for each omitted setting. For the supported options, use the caller's `--model`, `--effort` or `--window` value in the corresponding `model`, `effort` or `window` position. The runner translates nonempty values to `--model`, `--config model_reasoning_effort` and `--config model_context_window`. Codex resolves omissions from its configuration and defaults. Run from the source worktree.

```bash
if "${runner}" "${profile}" "${head}" "${tmp}/prompt.md" "${prompt_sha}" \
  "${tmp}/scope.json" "${model}" "${effort}" "${window}" "${tmp}/capture" > "${tmp}/receipt.out" &&
  receipt="$(cat "${tmp}/receipt.out")"; then
  codex_status=0
else
  codex_status=$?
fi
```

Accept a reply only if all these checks pass:

1. The runner exited 0 and printed the expected physical `<tmp>/capture/receipt.json` path.
1. Read exactly one receipt object. Match `profile`, `head`, `prompt_sha256` and `scope_sha256` to the recorded round. Hash the original schema and PR body when applicable and match `schema_sha256` and `pr_body_sha256`. Omitted inputs have empty digests.
1. Hash `<tmp>/capture/reply` and match it to `reply_sha256`. Apply the skill's schema or proposal completion check to that file. Recheck the source HEAD and the resolved inputs before using the reply, including before applying proposals.

Exit 2 means the runner refused preparation, exit 3 means the process, diagnostics or reply failed, and exit 4 means the source drifted. Signal exits retain their signal status. A failure report names the stage and the retained files, with relevant diagnostics from `codex.stderr` or `events.jsonl`. Use the skill's fallback with the original scope. If that scope can no longer be read as planned, report what changed before starting a new round.

On every attempt, apply the [Codex override rule](./codex-overrides.md) using the retained `codex.stderr` and `events.jsonl` as evidence of the settings used when available. On success, use the verified reply verbatim as input to the skill's completion checks. After using the artifacts, remove only the exact owned directory printed by `--prepare`.
