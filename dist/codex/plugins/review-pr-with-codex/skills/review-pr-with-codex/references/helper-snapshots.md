# Verified helper snapshots

Resolve this skill's installed plugin directory once. Claude substitutes `${CLAUDE_PLUGIN_ROOT}`; when that placeholder remains literal, use the directory containing the loaded `SKILL.md`, resolve `../..`, and confirm its plugin manifest and `scripts/helper-snapshot`. Never select another version with a glob. The installed path is used only to create the snapshot.

Create a task-owned directory outside the checkout, resolving any symlinked temporary-directory prefix first. Set `installed` to that resolved plugin root and `task` to the task's existing directory. Reserve a new `snapshot` path inside it; the destination must not already exist:

```bash
set -euo pipefail
plugin_name="$(jq -er ' .name | select(test("^[a-z][a-z0-9-]*$"))' "${installed}/.claude-plugin/plugin.json")"
snapshot="${task}/${plugin_name}-helper-snapshot"
uv run --script "${installed}/scripts/helper-snapshot" create \
  "${installed}" "${snapshot}" > "${task}/${plugin_name}-helper-snapshot.json"
snapshot_hash="$(jq -er '.manifest_sha256' "${task}/${plugin_name}-helper-snapshot.json")"
launcher="${snapshot}/bundle/scripts/helper-snapshot"
```

Keep the printed source version, bundle SHA-256, manifest hash and snapshot path in the task's ledger. The manifest lives outside the copied bundle. Every regular file and directory is inventoried; verification rejects changed membership, contents, modes, symlinks and another file owner. The manifest hash is a pinned task input, not recomputed from a changed manifest. These are trusted local records, not signed attestations.

Invoke every bundled helper through this launcher, including help, prompt rendering, result rendering and receipt verification. In this example `entry` is a literal relative path such as `scripts/checked-gate` or `scripts/codex-aspects`:

```bash
uv run --script "${launcher}" run "${snapshot}" "${snapshot_hash}" "${entry}" --help
```

The launcher verifies the complete bundle before executing the entry, uses its own Python interpreter for Python helpers, and carries `HELPER_BUNDLE_IDENTITY` through subprocesses. Entry helpers verify again before loading their sibling libraries. Checked receipts and plant results record that identity and refuse another producing bundle; review scopes keep it separately from their repository-input content address. Aspect replies and per-aspect status records carry `helper_bundle`, checked independently of `reviewed` and membership. Scope consumers, review eligibility and cleanup rendering refuse another producer. Snapshot mode refuses replies or statuses missing producer provenance; direct invocations outside snapshot mode retain legacy replies and statuses whose producer is absent or null. All prompts, schemas and reference files come from `${snapshot}/bundle`, including those passed to external `codex exec` runs. Run such commands through the same verifier:

```bash
uv run --script "${launcher}" exec "${snapshot}" "${snapshot_hash}" codex exec --help
```

For reviews and trims, retain the named snapshot record beside their captured results and include its `helper_bundle` in the report. Read and render those results only with the recorded bundle's reference files. A delegated skill, such as trim-comments calling trim-text, snapshots its own complete bundle too and records both identities.

Keep the snapshot until every result has been rendered and verified and its handoff is complete. If the installed cache disappears, continue with this snapshot. If the snapshot or manifest changes or disappears, stop and report the failed verification. The launcher returns status 78 on refusal; that status is terminal, never a backend fallback trigger. Never re-copy or substitute a newer version mid-round, and never render existing results with another bundle. Recover the original task-owned copy or start a separately recorded round with a new snapshot.

## External invocation evidence

When an external invocation may enter a fallback, reserve a fresh caller-owned directory with mode 0700 and a random 64-digit lowercase hexadecimal nonce. Keep the expected nonce in a caller-written record outside that directory. Use `exec-recorded <snapshot> <manifest_hash> <invocation_dir> <nonce> <command>...` instead of plain `exec`. The launcher exclusively writes a private `started.json` record first, verifies the bundle, and records the verified backend's normal exit status and bundle identity in `backend.json`. A reused directory is refused. Signal termination produces no completed backend record.

Before fallback, verify the pinned bundle and run `allow-fallback <snapshot> <manifest_hash> <invocation_dir> <nonce> <status>`. It requires this invocation's marker and backend record, exact status and producer identity. Missing, stale, foreign, non-private or invalid evidence is terminal. Status 78 remains terminal even if returned by a backend. A successful backend needs an explicit reply-failure record too: after the caller's completion check rejects an empty or invalid reply, run `reply-failure <snapshot> <manifest_hash> <invocation_dir> <nonce> empty|invalid`, then check `allow-fallback` with status 0. This records the caller's classification; it does not replace that check. Keep these records with the result through handoff. Plain `exec` has no fallback evidence.

## Guarded Git policy loading

For bundles that ship `review-git.bash`, run Git policy operations inside a verified child shell. The bundled library checks its caller and returns on refusal; the child must stop explicitly before using its functions:

```bash
uv run --script "${launcher}" exec "${snapshot}" "${snapshot_hash}" \
  bash -c 'source "$1/bundle/scripts/review-git.bash" || exit 1; shift; review_diff "$@"' \
  _ "${snapshot}" <before_tree> <after_tree>
```

Use `review_git` or recursive comparisons in the same child as needed. Never load this library into the parent shell. A failed verification is terminal, including when a loaded file or script is called inside a condition; do not rely on shell stop-on-error mode.
