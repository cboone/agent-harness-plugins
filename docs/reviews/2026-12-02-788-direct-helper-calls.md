# Review of direct helper calls

- Issue: [Call review helpers directly in skill docs](https://github.com/cboone/agent-harness-plugins/issues/788).
- Branch: `docs/788-direct-helper-calls`.
- Fixed merge base from `origin/main`: `0bedc5abfd7f069921a848c8645e776433c6973f`.
- Reviewed HEAD: `c99d1f907f05745b67f91dd384cc2e8a9a8c68af`, signed.
- Path: full. Prior review rounds: zero.

## Step 1 initial Nit round

One Nit round completed. The installed anti-patterns runner and the four cleanup aspects ran read-only with `gpt-6.1-sol`, high effort and an 872,000-token context window. All five made model progress within 60 seconds and exited 0 with nonempty, schema-validated replies. The anti-patterns receipt matched the checked inputs and reply. Its report covered all non-generated changes and excluded generated copies. The four cleanup aspects returned zero findings. The branch had no open PR and no PR body to review.

**End state:** stopped for a design decision before fixing. One finding was taken as required work and remains open. No findings were recorded as deferred or declined. No Important follow-up round started.

### F1. Preparation creates a file before the temporary-root refusal

- Reviewer's label: `important`, “Unenforced trust boundary: validate the preparation capture root before writing”.
- Our severity: Important. With `TMPDIR` inside the source checkout or another Git repository, the documented Bash opens `prepare.out` inside that repository before the helper can refuse the root. The previous command reached the helper's refusal before allocating files. Removing the capture afterward does not preserve this boundary.
- Take or record: take. The affected preparation blocks are in `review-anti-patterns`'s shared `codex-exec.md`, `review-pr-with-codex`'s `SKILL.md`, and `review-until-clean`'s `reviewers.md`, with the generated trim references and Codex mirrors. The Scrut fixture supplies a valid external `TMPDIR` and successful stubs.
- Review again: the fix will change the refusal path. Add coverage of the refused root, plant the defect to confirm the test fails, restore the fix, then continue step 1 at Important.

The round stopped for the conductor to decide how to preserve the helper's repository and directory-identity checks before allocation.

The building run reported lint, validation, build with no drift, version checks, `make test-all` (153 documents), and one receipt-capture plant that went red then green. That evidence predates the review continuation.

## Step 1 continuation

TOOLING approved printing the preparation directory directly and using the printed path as the literal `tmp` value. The fix covers five shipped preparation sites and five generated Codex mirrors. The four receipt examples retain their exact path comparison or receipt checks, with any capture under the helper's prepared directory. See `a8a66ba8`.

One Important round reviewed `a8a66ba87fb852e2f030f8bb75ff486fb554fd52` at the same fixed base. All five installed read-only reviewers used `gpt-6.1-sol`, high effort and a context window of 872,000 tokens. Model progress was observed in 5.36 to 8.26 seconds. Each runner and child exited 0 with a nonempty schema-validated reply. The anti-patterns manual receipt check matched the head and all digests. The installed runner's generic `--verify` returned 2 for that profile, whose skill specifies direct receipt verification. The four aspect receipts verified. The post-round scope check exited 0, with no lasting changes found. The anti-patterns reviewer could not reach GitHub from read-only mode. The source session separately verified the active, non-fork repository and the absence of a branch PR.

F1 was taken in the Nit round and fixed under the approved design. The Important follow-up found no recurrence.

- F2. Cleanup efficiency labeled unused fixture setup in refusal cases `suggestion`. Our severity is Nit because the observed cost is directory creation and subprocess launches in one test. Taken as a local edit by moving success-only setup below the refusal branch. No further review round for this test-only edit.
- F3. The fixing run observed exit 2 on macOS Bash 3.2 before the refusal fixture examined the directory; there was no reviewer label. Our severity is Important because the new test cannot reach its assertion under Bash 3.2. Taken by collecting the expected failure in a subshell with errexit disabled, then checking the status and directory. No further review round for this test-only edit.

F2 and F3 are in `ad7ddbba`. No findings were recorded as deferred or declined. **End state:** `ended: fixes changed no behavior`. Counts are one Nit and one Important round.

## Step 2 aspect review

One Nit round reviewed `ad7ddbba9aabc28d8a1e1b1a8d2b1f665040608f` at the fixed base. The code, tests, comments and errors aspects used the same installed read-only settings as Step 1. Each made model progress in 5.53 to 6.41 seconds, exited 0 and supplied a nonempty, schema-validated reply with a verified receipt. The post-round scope check exited 0, with no lasting changes found. The types aspect was inapplicable because the branch changes no types or schemas. The editing `simplify` aspect is outside this procedure.

- F4. The tests aspect labeled missing failed-launch coverage `important`. Our severity is Important because the four documented examples could lose their failure gate with no regression signal. Taken by printing a receipt-shaped path from the stub and returning 3. The direct example must return 3 without verification. The shared examples must preserve status 3 without assigning the receipt. The test-only change leaves shipped behavior unchanged, so the loop does not advance.

The code, comments and errors aspects reported no findings. F4 is in `e1f120fe`. No findings were recorded as deferred or declined. **End state:** `ended: fixes changed no behavior`. Count is one Nit round.

## Step 3 trims

One round reviewed `e1f120fe1b5cd7ba0eef258827c07d028ee96dcd` at the fixed base. Both installed report-only runners used `gpt-6.1-sol`, low effort and a context window of 872,000 tokens. Model progress was observed at 5.37 and 5.19 seconds. Both runners and children exited 0. Both replies were nonempty, passed the file coverage and proposal shape checks, and matched the input and reply digests in their receipts.

`trim-comments` proposed no edits. `trim-text` proposed two edits, both taken in `f8c8486e`. The shared preparation introduction and the Scrut fixture description were shortened. The commands and exit gates stayed the same. No proposals were declined. **End state:** one trim round completed.

## Validation and handoff

- In Step 4, `make lint` exited 0. The first `make validate` exited 2 on the direct stderr capture in the fixture. The fixture environment validator also required the fixture and its Scrut document to source the shared Git environment. The fixture now uses `capture_child` for the expected refusal and resets Git state at both entry points. The fixture validator and the eight-case Scrut document exited 0, and all five refusals passed under Bash 3.2. See `4a439f4d`.
- Step 4 evidence is recorded outside the worktree in `/tmp/r788.QM8VuQ/final-checks-summary.log`. It contains the stage exits and full-suite document count. The validated tree goes in `/tmp/r788.QM8VuQ/validated-tree`.
- Step 5 evidence is recorded in `/tmp/r788.QM8VuQ/tidy.txt`. The pre-tidy reference retains the commits cited above.
- The live guard check waits for the SL-VF guard rollout. Step 6 belongs to the conductor.

<!-- checked-plants:start -->

## Verified plants and controls

plant aspect-prepare: named assertion reached; red exit 50; restored; green exit 0.

plant direct-prepare: named assertion reached; red exit 50; restored; green exit 0.

plant shared-prepare: named assertion reached; red exit 50; restored; green exit 0.

plant trim-comments-prepare: named assertion reached; red exit 50; restored; green exit 0.

plant trim-text-prepare: named assertion reached; red exit 50; restored; green exit 0.

plant direct-launch: named assertion reached; red exit 50; restored; green exit 0.

plant shared-launch: named assertion reached; red exit 50; restored; green exit 0.

plant trim-comments-launch: named assertion reached; red exit 50; restored; green exit 0.

plant trim-text-launch: named assertion reached; red exit 50; restored; green exit 0.

Fixtures: [plant manifest](../../docs/reviews/2026-12-02-788-direct-helper-calls-plants/2026-12-02-788-direct-helper-calls-plants.json) and [patches and checker](2026-12-02-788-direct-helper-calls-plants/).

<!-- checked-plants:end -->
