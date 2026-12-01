# Codex aspects runner local review

- Branch `fix/738-codex-aspects-runner`, inspected HEAD
  `fd5850632f8e13565701f74a00ac54811d07604b`, fixed merge base
  `53b58594e2c4c005fe0f4d05048a10e9d24c5fed` from `origin/main`.
- Full path for rollout step 2. The outer fixing run used `gpt-6.2-sol` at
  medium effort. Prior round counts for this branch were zero.
  [Approved plan](../plans/todo/2026-11-30-shared-review-runner.md)

## Recurrence stop before step 1 fan-out

End state **stopped: recurring defect**. Recorded one finding during setup
and took none. The five report-only reviewers had yet to launch, so zero
rounds ran and there is no reviewer output or completion evidence.

- **Reviewer label**. No delegated reviewer label. The outer fixing run found
  the recurrence while comparing the branch with the fixed base and PR 1's
  ledger.
- **Severity**. Nit. The invocation guide calls `read-only` and
  `workspace-write` profiles selected by the aspect helper, and describes the
  sandbox as requested. The helper passes the `aspect` or `simplify` profile.
  The bundled runner maps that profile to the sandbox it passes to Codex.
  The wording misstates that ownership boundary. The observed discrepancy is
  in the guide. [Invocation guide](../../plugins/review-pr-with-codex/skills/review-pr-with-codex/references/invocation.md#L15)
  [Aspect profile selection](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1244)
  [Runner sandbox selection](../../plugins/review-anti-patterns/scripts/run-codex-review#L296)
- **Disposition**. Record without fixing under the launch-settings prose
  recurrence gate. [PR 1 finding and audit](2026-11-30-738-shared-runner.md#step-2-nit-fixes-after-the-recurrence-stop)
- **Review again**. This finding is prose-only. The full structural Nit round
  is still pending, subject to TOOLING's decision on reopening the stop and
  approving the class audit.

## Remaining review and validation

- Steps 2 and 3 ran zero rounds. Step 4 and step 5 did not start.
- Final `make lint`, `make validate`, `make build`, build drift check,
  `make test-all` and check-versions did not run. No tests or plants ran.
- No implementation fixes or design changes were made. Step 6 remains with
  TOOLING under its separate gate.

## Second recurrence stop before step 1 fan-out

End state **stopped: recurring defect** at inspected HEAD
`ed93e515bfce16882e6a34d6d5a832bf8d87e5c5`, against the same fixed base.
TOOLING reopened the launch-settings prose audit. The audit confirmed the
invocation guide's profile wording and found that the development guide
also attributes the sandbox choice to the calling skill. Both sites remain
pending under that audit. [Invocation guide](../../plugins/review-pr-with-codex/skills/review-pr-with-codex/references/invocation.md#L15)
[Development guide](../plugin-development.md#L374)

- **Reviewer label**. Uncited. The outer fixing run found the second recurrence
  during inspection before the structural fan-out.
- **Severity**. Important. `codex-aspects` clears the flat reply and log
  names in the caller-supplied output directory before starting workers.
  After waiting for all workers, it copies replies and logs and appends
  stderr at those names without checking their destinations again. If a
  name is replaced with a symlink during the run, publication can write
  through that link. The last source scope check precedes these writes, so
  even a report-only run can change a source file without that check seeing
  it. The runner's private capture and receipt checks do not cover the
  helper's later publication. [Prelaunch cleanup](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1289)
  [Postlaunch publication](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1317)
- **Disposition**. Record without fixing. This repeats the write-before-validation
  mechanism in PR 1's ledger. [PR 1 allocation audit](2026-11-30-738-shared-runner.md#step-1-nit-fixes-after-the-recurrence-stop)
- **Review again**. TOOLING owns the decision on reopening this stop.
  No implementation change, boundary test or plant was made.

Zero findings taken and two recorded across both setup stops. Step 1 had
zero rounds and launched no reviewers. Steps 2 and 3 each had zero rounds.
Steps 4 and 5 did not start. The full launch-settings audit, final lint,
validation, build and drift check, `make test-all` and version check remain
pending. There were no design calls or reviewer completion results.

## Design stop during the combined audits

Stopped at inspected HEAD `8e454fed5653ae4741ee9cfb3db4edb219eb4b62`,
against fixed base `53b58594e2c4c005fe0f4d05048a10e9d24c5fed`. TOOLING
reopened both class audits. Neither audit is complete.

- **Reviewer label**. Uncited. Found during the write destination audit before
  the structural fan-out.
- **Severity**. Important. The shared runner checks that `reply` is fresh
  before launch, then passes its pathname to Codex to write at completion.
  A replacement after the launch check can redirect the write before the
  runner inspects the reply. The post-run check can reject that result after
  the write. The same launch path serves report-only and editing profiles.
  [Launch check and handoff](../../plugins/review-anti-patterns/scripts/run-codex-review#L315)
  [Post-run reply check](../../plugins/review-anti-patterns/scripts/run-codex-review#L352)
- **Disposition**. Record for TOOLING's design decision. The approved
  runner contract preserves the final reply verbatim, and the audit calls
  for refusal even when the destination is replaced after the last check.
  A launcher-side check cannot cover the later pathname open by Codex.
  Decide how the runner should own that write under the verbatim contract,
  or specify which private directory boundary the audit can rely on.
  [Approved runner contract](../plans/todo/2026-11-30-shared-review-runner.md#runner-contract)
- **Review again**. The audit stopped before review. Resume the audits after
  the design decision and verify the approved boundary with a plant before
  starting Step 1's Nit round.

The launch-settings audit confirmed the pending sites in the invocation
guide and development guide. The write audit also located the later flat
artifact publication in the aspect helper, the patch output checks grouped
before several commands in the runner, and the direct review skill's writes
to the prepared input directory. These sites remain pending, along with the
rest of both inventories.
[Invocation guide](../../plugins/review-pr-with-codex/skills/review-pr-with-codex/references/invocation.md#L15)
[Development guide](../plugin-development.md#L374)
[Aspect publication](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1317)
[Patch outputs](../../plugins/review-anti-patterns/scripts/run-codex-review#L90)
[Direct review inputs](../../plugins/review-until-clean/skills/review-until-clean/references/reviewers.md#direct-codex)

Zero findings taken and three recorded across setup and the audits. Steps 1
through 3 ran zero rounds, so no review loop reached an end state on this
resume. Steps 4 and 5 and the final lint, validation, build, drift check,
`make test-all` and version check did not run. No tests or plants ran.
The only change records this stop. Step 6 remains with TOOLING.

## Third recurrence stop during the combined audits

End state **stopped: recurring defect** at inspected HEAD
`b74489ddd4b99b0c78104ad09dc3500d2d0470dc` against fixed base
`53b58594e2c4c005fe0f4d05048a10e9d24c5fed`.

- **Reviewer label**. Uncited. Found by source inspection before step 1.
- **Severity**. Important. `codex-aspects` resolves and checks `--out-dir`,
  then recaptures scope and checks the committed tree before allocating
  `batch.XXXXXX` under the saved pathname. If a pathname component is
  replaced in that interval, `mktemp -d` resolves the replacement. The
  helper can create the batch and write scope, schema and prompt files in
  the worktree before runner preflight. Mode 0700 limits access to the batch
  contents after creation. The location of the parent directory is a
  separate prerequisite. [Output directory check](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1233)
  [Batch allocation and first writes](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1261)
  [Runner preflight](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1284)
- **Disposition**. Record for TOOLING under the third-stop boundary. This
  write-before-validation instance occurs during batch allocation, before
  the separately recorded flat reply and log publication after worker exit.
- **Review again**. Both audits are incomplete. Resume only on TOOLING's
  decision. This finding is based on source inspection. No reproduction,
  boundary test or plant ran. The approved private staging design remains
  pending implementation.

Four findings recorded across setup and the audits, zero taken. Steps 1
through 3 ran zero rounds. Steps 4 and 5 and the final lint, validation,
build and drift check, `make test-all` and version check did not run. This
entry records the stop. Step 6 remains with TOOLING.

## Implementation pass stopped at source patch application

Inspected `ccaab4b47add79e9d313e45c2fbccadeea937815` against fixed base
`53b58594e2c4c005fe0f4d05048a10e9d24c5fed`. The morning brief reopened
both approved classes. The outer fixing run used `gpt-6.2-sol` at medium
effort.

- **Reviewer label**. Uncited; found during the implementation audit.
- **Severity**. Important. The new `apply_simplify` function checks source
  scope, runs `git apply --check --index`, and then starts a separate
  `git apply` against the source worktree. The source and its path components
  can change between those operations. The skill explicitly describes that
  interval as unlocked. Private staging can bind the patch bytes and
  publication location. The final path resolution and source write happen
  in Git against the user's checkout.
  [Patch application](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1111)
  [Documented source boundary](../../plugins/review-pr-with-codex/skills/review-pr-with-codex/SKILL.md#L155)
- **Disposition**. Record at the design stop. TOOLING needs to decide
  whether to keep the existing source-worktree boundary and scope this
  pass to review artifacts, or approve a design for binding the final
  source write to the checked worktree state.
- **Review again**. Resume the implementation and its plants after that
  decision, before the first structural round. This finding rests on
  source inspection.

The reported launch-settings finding was taken as a prose correction.
Three prior write findings remain open. The audit below lists five
checked sites, four in Class A and one in Class B. Both inventories
remain incomplete.

| Class | Site                                                                                                             | Disposition                                       | Verification                                                           |
| ----- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ---------------------------------------------------------------------- |
| A     | [Aspect invocation](../../plugins/review-pr-with-codex/skills/review-pr-with-codex/references/invocation.md#L15) | Corrected profile names and sandbox ownership     | Existing stub compares the complete launch argv; mapping plant pending |
| A     | [Development guide](../plugin-development.md#L374)                                                               | Corrected profile and launch setting ownership    | Same stub contract; mapping plant pending                              |
| A     | [Aspect README](../../plugins/review-pr-with-codex/README.md#L81)                                                | Identified the skill as the source of settings    | Same stub contract; mapping plant pending                              |
| A     | [Direct reviewer](../../plugins/review-until-clean/skills/review-until-clean/references/reviewers.md#L69)        | Distinguished the direct profile from its sandbox | Same stub contract; mapping plant pending                              |
| B     | [Source patch application](../../plugins/review-pr-with-codex/scripts/codex-aspects#L1111)                       | Recorded for design decision                      | Source inspection; no plant ran                                        |

No rounds ran in steps 1 through 3. Steps 4 and 5 did not start. The
private staging implementation, final gate, tests, plants and review
completion evidence remain pending. Step 6 belongs to TOOLING.

## Approved implementation pass

The supplied fixed base and the current merge base both resolved to
`53b58594e2c4c005fe0f4d05048a10e9d24c5fed`. The worktree started clean
at `5d9f30ef`, two signed commits after `ccaab4b4`. Those commits
carry the initial launch-settings corrections and the source-apply stop.
The outer fixing run has explicit `gpt-6.2-sol` and `medium` settings.

TOOLING approved private staging, checked publication and use of the
unlocked source checkout within the same-user boundary. The source apply
rechecks HEAD, scope, status and the patch digest after Git's forward
check. It measures the full diff and raw patched-file bytes after apply.
On mismatch it requires the patched files to match the exact postimages
and Git to accept the reverse check before reversing. This preserves an
edit to a patched line even when Git could relocate a reverse hunk. It
reports the retained patch path and worktree status on mismatch.

### Historical findings taken

| Finding                   | Label and severity      | Disposition                                                                       | Review again                      |
| ------------------------- | ----------------------- | --------------------------------------------------------------------------------- | --------------------------------- |
| Launch-setting ownership  | No delegated label, Nit | Took the prose corrections and audited the caller descriptions                    | Prose only                        |
| Flat aspect publication   | Uncited, Important      | Took the identity-bound, exclusive reply and log writes                           | Structural Nit round after plants |
| Codex reply destination   | Uncited, Important      | Took per-run staging, regular-file opens, checked copying and digest verification | Structural Nit round after plants |
| Output parent replacement | Uncited, Important      | Took directory-identity binding and allocation from the checked working directory | Structural Nit round after plants |
| Source patch application  | Uncited, Important      | Took the approved recheck, exact post-apply comparison and conditional reversal   | Structural Nit round after plants |

### Class A audit

The audit covers the fixed-base diff, touched files and repository mentions
of the executable, helper and profile names. Mirrored references and
executables carry the canonical source's result. Historical ledgers, plans,
raw reviewer replies and prior plant patches retain their recorded settings.

| Location                                                                | Disposition                                                                      | Check                                   |
| ----------------------------------------------------------------------- | -------------------------------------------------------------------------------- | --------------------------------------- |
| Aspect invocation guide                                                 | Corrected the profile names and sandbox ownership in the carried commit          | Sandbox mapping plant                   |
| Development guide                                                       | Corrected the caller and runner roles in the carried commit                      | Sandbox mapping plant                   |
| Aspect README                                                           | Corrected the skill's ownership of default settings in the carried commit        | Exact argv cases                        |
| Direct reviewer reference                                               | Distinguished its direct profile from the selected sandbox in the carried commit | Direct exact argv                       |
| Shared runner guide                                                     | Named the skill inputs and the runner's profile mapping                          | Sandbox mapping plant                   |
| Anti-patterns README                                                    | Named the profile and the owner of each setting                                  | Anti-patterns exact argv                |
| Comment trim README                                                     | Named the profile and the owner of each setting                                  | Comment trim exact argv                 |
| Text trim README                                                        | Named the profile and the owner of each setting                                  | Text trim exact argv                    |
| Anti-patterns and both trim skills                                      | Existing caller flags, profile handoff and read-only choices agree               | Three exact argv cases                  |
| Aspect skill, aspect definitions and helper defaults                    | Existing defaults and caller overrides agree                                     | Default and explicit aspect argv        |
| Loop skill, direct README and runner copies                             | Existing profile, settings forwarding and distribution agree                     | Direct exact argv and mirror validation |
| Shared-reference review instructions, generators, Makefile and fixtures | Distribution or fixture roles agree                                              | Mirror validation and exact argv        |

### Class B audit

Fixed names under a validated owner-only directory use its trust boundary.
The external roots and final output names also have separate checks.

| Site or path family                                        | Disposition                                                                                                      | Check                                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| `--prepare` temp root and prepared directory               | Physical Git exclusion, parent identity and relative allocation                                                  | Worktree temp and alias refusals                                  |
| Aspect scratch directory                                   | Same allocator after the external-root check                                                                     | Aspect temp refusal                                               |
| Aspect batch directory                                     | Verify original output directory identity before relative allocation                                             | Parent replacement plant                                          |
| Runner capture directory                                   | Exclusive relative mkdir from the checked parent                                                                 | Existing capture, symlink and repo refusals                       |
| Runner staging directory                                   | Validate current owner, mode and physical path after allocation                                                  | Wrong mode plant                                                  |
| Checkout objects, index, lock and startup                  | Clone and checkout write only in staging, and startup is a fresh private child                                   | Checkout and preparation drift cases                              |
| Runner prompt, scope, member paths and schema              | Checked exclusive writer for each capture name                                                                   | Four writer-link plants                                           |
| Runner PR body                                             | Same checked writer as other capture inputs                                                                      | PR-body bytes and existing alias refusal                          |
| Staged Codex reply                                         | Fresh name in private staging, descriptor read without symlink following and with regular-file validation        | Staged symlink and FIFO plants                                    |
| Staged events and stderr                                   | Relative exclusive redirects from private staging                                                                | Launch freshness and signal cases                                 |
| Published reply                                            | Copy bytes through the checked writer and compare staged and published hashes                                    | Reply writer-link and digest mismatch plants                      |
| Published events and stderr                                | Checked writer on both names                                                                                     | Two writer-link plants                                            |
| Child status, normal and interrupted                       | Same checked exclusive writer on both exits                                                                      | Status-link and interrupt fixtures                                |
| Runner untracked list, edit list and patch                 | Checked exclusive writer in capture, after the scoped checkout edit checks                                       | Private editor scope cases                                        |
| Pending and final receipt                                  | Exclusive pending write, source recheck and exclusive final link                                                 | Pending writer-link and final receipt-link cases                  |
| Aspect batch scope, schema and prompts                     | Checked writer with the verified private batch identity                                                          | Batch parent and preflight fixtures                               |
| Worker receipt path and launch log                         | Relative exclusive redirects inside the checked private batch                                                    | Aspect launch and cancellation fixtures                           |
| Prior aspect flat names                                    | Unlink fixed names relative to the validated directory, preserving safe replacement of pre-existing links        | Pre-existing flat-link fixture                                    |
| Flat schema and prompt                                     | Exclusive checked publication relative to unchanged output parent                                                | Parent replacement and flat-link fixtures                         |
| Flat reply and combined log                                | Exclusive checked publication, including verification and stderr diagnostics in the log stream                   | Post-worker reply and log plants                                  |
| Aspect anchor creation and PID publication                 | Exclusive non-following open, write through the owned lock descriptor                                            | Group anchor and cancellation fixtures                            |
| Anchor inspection, retirement and process snapshots        | Inspection opens the regular lock without following links. Retirement and snapshots are inside validated scratch | Signal probes                                                     |
| Aspect membership, link and guide scratch                  | Allocations and fixed helper names under validated scratch                                                       | Prompt, guide and scope fixtures                                  |
| Aspect gate, validation and cleanup membership             | Fresh temp names under validated scratch                                                                         | Gate and cleanup fixtures                                         |
| Aspect tree, raw scope and recursive submodule comparisons | Fresh comparison files and scoped appends under validated scratch                                                | Changes and submodule fixtures                                    |
| Source `simplify` application and reversal                 | Git applies checked patch paths from the source root. Recheck immediately before apply and compare after it      | Apply source drift, mismatch, reversal and concurrent edit plants |
| Direct Codex round inputs and receipt                      | Prepared directory identity, checked input writers and receipt verification before reading                       | Direct round receipt and runner writer cases                      |

The first targeted aspect run exposed an anchor inspection regression.
Perl's lexical handle declaration was split from its open and regular-file
check. The fixture's recorded anchor PID and its scratch allocation were
then removed. A runner fixture initially failed because macOS `chmod`
interpreted the separator as a path. The final shared-runner Scrut run
passed both cases. The first full aspect document passed 88 of 90 cases.
The two failures identified pre-existing symlink cleanup and a self-review
helper guard that ran after the new bundled scratch allocation. Both were
corrected before the rerun.

No structural, focused or trim round has run yet. The implementation gate
still requires checked plant evidence and the outstanding compatibility
rerun.

### Implementation verification

Class A has 12 audit rows and Class B has 27. The shared runner and
the full aspect compatibility Scrut documents exited 0, with 2
and 90 passing cases respectively. The final full aspect rerun
used stable helper files after the prior interruption during
regeneration. `make validate` exited 0 after the receipt-log
diagnostic capture annotation. The earlier failure was the
`check-fixture-environments` diagnostic-capture rule.

The checked runner verified the 36 variants below in isolated
input copies, selecting each fixture's named case. Each copy
used the committed source and fixture files at setup. The
supplementary runs include the refreshed flat reply patch after
its diagnostic-comment context changed. Each accepted run and
render exited 0.

Verification from JSON: plant sandbox-swapped: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/01-sandbox-swapped/receipt/results.json.

Verification from JSON: plant staging-mode-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/02-staging-mode-unchecked/receipt/results.json.

Verification from JSON: plant staged-link-followed: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/03-staged-link-followed/receipt/results.json.

Verification from JSON: plant staged-fifo-accepted: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/04-staged-fifo-accepted/receipt/results.json.

Verification from JSON: plant published-digest-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/05-published-digest-unchecked/receipt/results.json.

Verification from JSON: plant unchecked-reply: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/06-unchecked-reply/receipt/results.json.

Verification from JSON: plant unchecked-prompt-md: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/07-unchecked-prompt-md/receipt/results.json.

Verification from JSON: plant unchecked-scope-json: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/08-unchecked-scope-json/receipt/results.json.

Verification from JSON: plant unchecked-paths: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/09-unchecked-paths/receipt/results.json.

Verification from JSON: plant unchecked-schema-json: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/10-unchecked-schema-json/receipt/results.json.

Verification from JSON: plant unchecked-events-jsonl: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/11-unchecked-events-jsonl/receipt/results.json.

Verification from JSON: plant unchecked-codex-stderr: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/12-unchecked-codex-stderr/receipt/results.json.

Verification from JSON: plant unchecked-receipt-pending: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/13-unchecked-receipt-pending/receipt/results.json.

Verification from JSON: plant batch-parent-retargeted: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/14-batch-parent-retargeted/receipt/results.json.

Verification from JSON: plant flat-reply-copied-directly: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/15-flat-reply-copied-directly/receipt/results.json.

Verification from JSON: plant flat-log-written-directly: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/16-flat-log-written-directly/receipt/results.json.

Verification from JSON: plant apply-source-recheck-removed: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/17-apply-source-recheck-removed/receipt/results.json.

Verification from JSON: plant apply-result-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/18-apply-result-unchecked/receipt/results.json.

Verification from JSON: plant apply-reverse-omitted: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/19-apply-reverse-omitted/receipt/results.json.

Verification from JSON: plant apply-reverse-check-ignored: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/20-apply-reverse-check-ignored/receipt/results.json.

Verification from JSON: plant apply-concurrent-edit-overwritten: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.1XqZpD/21-apply-concurrent-edit-overwritten/receipt/results.json.

Verification from JSON: plant unchecked-pr-body-md: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/22-unchecked-pr-body-md/receipt/results.json.

Verification from JSON: plant unchecked-untracked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/23-unchecked-untracked/receipt/results.json.

Verification from JSON: plant unchecked-edits: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/24-unchecked-edits/receipt/results.json.

Verification from JSON: plant unchecked-patch: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/25-unchecked-patch/receipt/results.json.

Verification from JSON: plant unchecked-child-exit: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/26-unchecked-child-exit/receipt/results.json.

Verification from JSON: plant unchecked-interrupted-child-exit: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/27-unchecked-interrupted-child-exit/receipt/results.json.

Verification from JSON: plant receipt-destination-replaced: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/28-receipt-destination-replaced/receipt/results.json.

Verification from JSON: plant unchecked-batch-scope-json: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/29-unchecked-batch-scope-json/receipt/results.json.

Verification from JSON: plant unchecked-batch-schema-json: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/30-unchecked-batch-schema-json/receipt/results.json.

Verification from JSON: plant unchecked-batch-code-prompt-md: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/31-unchecked-batch-code-prompt-md/receipt/results.json.

Verification from JSON: plant unchecked-flat-schema-json: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/32-unchecked-flat-schema-json/receipt/results.json.

Verification from JSON: plant unchecked-flat-code-prompt-md: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/33-unchecked-flat-code-prompt-md/receipt/results.json.

Verification from JSON: plant unchecked-worker-code-receipt-path: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/34-unchecked-worker-code-receipt-path/receipt/results.json.

Verification from JSON: plant unchecked-worker-code-log: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/35-unchecked-worker-code-log/receipt/results.json.

Verification from JSON: plant anchor-link-followed: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-boundary-evidence.sluHSY/36-anchor-link-followed/receipt/results.json.

## Step 1 structural review

One Nit round at `48a79b26f18a847c8ef4694049005a9f3fd033ee`.
End state **ended: fixes changed no behavior**. Installed anti-patterns
1.3.0 and review-pr-with-codex 2.3.5 ran five reviewers in parallel
with stdin closed and the built-in read-only sandbox. They used
`gpt-6.1-sol`, `high` and context window 872000. Activity was
observed after 7 seconds for anti-patterns and 20 to 21 seconds for cleanup.

The runners, the four cleanup reply validators, the anti-patterns schema
and receipt checks, and the source-scope comparison exited 0. The comparison
found no scope change or lasting file changes. The local supervisor's last
assertion initially expected a bare HEAD in `reviewed` and exited 1. The
installed skill defines it as the pinned range. The corrected check verified
that exact range and the independent receipt HEAD on the retained reply. No
reviewer was relaunched.

| Finding                                                    | Reviewer label                   | Severity and disposition                                                                                                                                               | Review again   |
| ---------------------------------------------------------- | -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Public helper inventory omitted the bundled executable     | `nit`, anti-patterns             | Nit. Took the documentation correction naming the public commands and internal runner                                                                                  | Prose only     |
| Two pairs of plant patches are byte-identical              | `suggestion`, cleanup reuse      | Nit. Took shared patch inputs for both pairs and kept each named verdict and assertion                                                                                 | Test data only |
| Preflight and launch each materialize a checkout           | `suggestion`, cleanup efficiency | Nit. Recorded the materialization count, ten checkouts for five aspects. Reusing checkouts would change the approved lifetime and revalidation contract                | Recorded       |
| New plant manifest absent from the compatibility inventory | Uncited, local inventory check   | Important. Took captured baseline, red and restored verdict rows. Inventory exited 1 before registration and both it and the compatibility verdict test exited 0 after | Test data only |

Cleanup simplification and altitude reported no findings. Both pairs of
deduplicated patch files had identical bytes. The final shared-runner, aspect
boundary and full aspect compatibility Scrut documents passed 2, 7 and 90
cases, respectively. Structural evidence is in
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-local-review.aXjdpS/structural-nit`.

## Step 2 focused review

One Nit round at `ef254d5603e9893018d7b297ae14d04655f590cd`.
The installed 2.3.5 aspect helper ran code, errors, tests, comments and
types through Codex with stdin closed, built-in read-only access,
`gpt-6.1-sol`, `high` and window 872000. All five showed model progress
after 25 to 26 seconds. The helper, subprocesses, schema checks and
source-scope comparison exited 0. No lasting file changes or scope drift
were found. Code, errors and types reported no findings.

| Finding                                                                   | Reviewer label                    | Severity and disposition                                                                                                                                                                                                                                 | Review again                                                        |
| ------------------------------------------------------------------------- | --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Normalization can hide concurrent raw-byte changes from the existing test | `important`, tests                | Important. Took raw CRLF preservation cases, including an unrelated edit that triggers rollback. Git's reverse check accepts the normalized input and reversal rewrites the file's CRLF bytes                                                            | The test change alone needs no further round                        |
| The run help suggests returning a patch for a later editor                | `suggestion`, comments            | Nit. Took the clarification that the helper applies its checked patch to the source                                                                                                                                                                      | Prose only                                                          |
| Source Git display settings can cause false patch drift                   | Uncited, local disposable fixture | Important. With different `core.quotePath` values, the same Unicode path renders differently. Simplify exited 1 after applying the intended patch. Took an effect comparison using exact changed paths, regular-file modes and raw hashes from the patch | Behavior changed. Advance to the first Important round after checks |

The focused fix leaves the approved unlocked-worktree boundary and
reverse-check rule in effect. The Class B apply audit now also covers
normalization and Git's path display configuration. The changed apply
checks and plants are in progress. Focused Nit evidence is in
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-local-review.aXjdpS/focused-nit`.

### Focused Nit validation

The updated aspect boundary document passed all eight cases. The checked
plant inventory passed one case. All plant patches passed applicability
checks. The eight apply variants used committed source and fixtures,
including the three new boundary controls and five revalidated apply
plants. Each checked run and render exited 0. There are 39 unique plants
across the implementation and this round.

Verification from JSON: plant apply-source-recheck-removed: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/17-apply-source-recheck-removed/receipt/results.json.

Verification from JSON: plant apply-result-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/18-apply-result-unchecked/receipt/results.json.

Verification from JSON: plant apply-reverse-omitted: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/19-apply-reverse-omitted/receipt/results.json.

Verification from JSON: plant apply-reverse-check-ignored: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/20-apply-reverse-check-ignored/receipt/results.json.

Verification from JSON: plant apply-concurrent-edit-overwritten: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/21-apply-concurrent-edit-overwritten/receipt/results.json.

Verification from JSON: plant apply-display-diff-compared: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/37-apply-display-diff-compared/receipt/results.json.

Verification from JSON: plant apply-raw-acceptance-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/38-apply-raw-acceptance-unchecked/receipt/results.json.

Verification from JSON: plant apply-raw-reversal-unchecked: named assertion reached; red exit 1; restored; green exit 0. Evidence: /private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-apply-evidence.r6Rbje/39-apply-raw-reversal-unchecked/receipt/results.json.

### First Important round

Reviewed `c1b18b3d437168c85372bb513a6dc188f3e16b0b` against the fixed base.
End state **clean at Important**. Code, errors, tests, comments and types
each reported zero findings. The same read-only settings and closed stdin
were used. Each reviewer showed activity in 33 to 34 seconds. The helper,
all subprocesses, reply validation and scope comparison exited 0. The
comparison found no scope drift, lasting file changes or out-of-scope
edits. The focused loop ran one Nit and one Important round.

Evidence is in
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-local-review.aXjdpS/focused-important-1`.

## Step 3 comment and prose trims

One parallel round at `28ddd0d7dbebba85a52ad6773d35f2496902f957`.
Installed trim-comments 3.1.0 delegated the comment profile to trim-text
1.4.0. Both standalone runs used the built-in read-only sandbox, closed
stdin, `gpt-6.1-sol`, `low` and window 872000. Both showed activity after
7 seconds. Both runners, receipt and shape checks, and before-and-after
scope comparison exited 0. The complete classified lists matched all 15
comment files and 17 prose files. The sandboxed GitHub metadata lookup
was unavailable. The outer session had independently verified ownership,
archive status and that the branch had no matching open PR.

Took both proposed trims after matching the units to changed hunks.
Shortened the aspect runner's comment about process globals and the
review loop's introductory sentence. Both edits preserve behavior.
Trim evidence is in
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/738-local-review.aXjdpS/trims`.

Step 3 end state: **one round, both trims taken**, committed at
`76471484`.

## Claude fallback for steps 4 and 5

OpenAI's cyber safeguard stopped the Codex run at 11:02 AM ET on
2026-12-01. Chris approved a Claude fallback in the Inbox. Claude
finished steps 4 and 5 without invoking Codex. Every check ran in this
worktree under `umask 022`.

### Step 4 final checks

| Check                              | Head       | Exit                   |
| ---------------------------------- | ---------- | ---------------------- |
| `make lint`                        | `76471484` | 0                      |
| `make validate`                    | `76471484` | 0                      |
| `make build`, then `git status`    | `76471484` | 0, no drift            |
| check-versions skill               | `76471484` | Clean                  |
| `make test-all`                    | `76471484` | 2, one document failed |
| `build-shared-references.md` alone | `d6efb588` | 0, 12 of 12 cases      |
| `make test-all`                    | `d6efb588` | 0, all 151 documents   |
| `make build`, then `git status`    | `d6efb588` | 0, no drift            |

The first `make test-all` failed in `tests/scrut/build-shared-references.md`.
Four count lines still expected 11 shared copies after this branch added
the two runner copies for `review-pr-with-codex` and `review-until-clean`.
The fix updates those expectations to 13. That failure is the red
evidence for the new count, so the fix needed no separate plant.

check-versions compared against `origin/main` `53b58594`. All five changed
plugins have forward bumps: review-anti-patterns 1.3.0 to 1.3.1,
review-pr-with-codex 2.3.5 to 2.4.0, review-until-clean 3.3.3 to 3.4.0,
trim-comments 3.1.0 to 3.1.1 and trim-text 1.4.0 to 1.4.1. None has a
Codex manifest. Every plugin directory has a marketplace entry, and the
marketplace carries no `version` field.

### Plant replay

A single checked run of the full manifest failed before any red step.
Its combined baseline exceeded the 180-second limit (exit -15), so it
proved nothing either way. Each variant was then replayed as before, in
its own input copy whose `cases.txt` selects only the case its red
assertion names, with the worktree's `checked-plant`. All 39 runs and
renders exited 0. Each reported: named assertion reached; red exit 1;
restored; green exit 0. Evidence is in
`/private/tmp/claude-502/-Users-ctm-Work-projects-tooling/100c9a25-f78e-4f94-9daa-2713f512c324/scratchpad/plants-split`.

## Step 5 tidy

The 24 commits through `0752d261` are backed up as
`fix/738-codex-aspects-runner-pre-tidy`. The branch was rebuilt from
`53b58594` as three signed commits: the feature with its plugin docs
and built copies (`f1059abe`), the tests (`9562d0a2`) and the review
records and plants (`12df509f`). `git diff --quiet` against the backup
exited 0, so the tree is unchanged and the step 4 results stand.
This record follows as its own commit. Step 6 stays with TOOLING.
