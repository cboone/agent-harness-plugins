# Shared Codex review runner local review

TOOLING reopened both recurrence stops. The structural loop ended
**clean at Important**. The focused loop ended **ended: fixes changed
no behavior** after the launch-settings audit and test fixes.

## Review scope

- [Historical plant record](2026-11-30-shared-review-runner-plants.json).
- Branch `fix/738-anti-patterns-runner`, reviewed HEAD
  `2fad406efd9284ffc96401f9f94f9e6b9e3c1da4`, fixed merge base
  `f720e2f83ee8526d2b4a3b9fe7494a8133821d35` from `origin/main`.
- Full path for rollout step 1. No matching open PR existed at lookup. The
  narrow runner's earlier round is historical and does not consume a full-scope
  round. [Approved plan](../plans/todo/2026-11-30-shared-review-runner.md)
- The outer fixer ran with `gpt-6.2-sol` at medium effort. Installed
  `review-anti-patterns` 1.2.1 and `review-pr-with-codex` 2.3.5 launched the
  five standalone reviewers in the built-in read-only sandbox, with stdin
  closed and `gpt-6.1-sol` at high effort with an 872000-token window. All
  five showed model activity within the first minute.
- Anti-patterns exited 0 and returned one nonempty, schema-valid and complete
  result for the fixed range, with no unread scope. The cleanup helper and
  all four reviewers exited 0. Each nonempty cleanup reply passed schema
  and snapshot validation. The snapshot comparison exited 0 and found no
  scope change, lasting file change or out-of-scope edit.

## Step 1 structural review

One Nit round completed. End state **stopped: recurring defect**. No findings
were taken for fixes. Four distinct findings were recorded.

1. **Check the temporary root before preparation writes.** Anti-patterns label
   `important`. Our severity is Important because a report-only workflow can
   write an untracked directory and review inputs into its source. The shared
   reference passes `TMPDIR` to `mktemp` before validating the physical
   destination, including a symlink into the checkout. The runner's guard
   executes after the caller has written the prompt and scope. Round-one
   review fix `de8f801be4925fbe0d06fc6f6473ed3c4f49e889` put the physical
   `TMPDIR` check before allocation. The rollout removes that check while
   retaining the allocation and spreading the reference to both trims. The
   current runner guard and `capture-inside-allowed` plant cover the later
   runner allocation. The edit-mode reference already directs callers to this
   shared check. Record for the recurrence stop. Review again only after
   TOOLING approves the physical output-location audit and the next round.
   [Shared reference](../../plugins/review-anti-patterns/skills/review-anti-patterns/references/codex-exec.md)
2. **Describe the shared launcher and ownership of its model settings.**
   Anti-patterns label `nit`. Our severity is Nit because the skill invocation
   specifies the actual settings. The development guide and shared-reference
   review guidance still attribute settings to the runner, and the guide
   describes a separate trim invocation. Record pending the stop. This prose
   correction alone warrants no further round.
   [Plugin development](../plugin-development.md)
3. **Stop probing endpoints after finding a committed blob.** Cleanup
   simplification and efficiency both labeled it `suggestion`. Our severity
   is Nit because the extra Git and grep calls have no effect on which paths
   are accepted. Record pending the stop. No separate round is authorized.
   [Endpoint search](../../plugins/review-anti-patterns/scripts/run-codex-review)
4. **Pass fixture expectations as case data.** Cleanup altitude label
   `suggestion`. Our severity is Nit because the current cases use the
   expected names and the concern is maintenance coupling. The fixture derives
   launch and child-exit assertions from labels. Record the suggestion.
   No further round on this item. Cleanup reuse reported no findings.
   [Runner fixture](../../tests/fixtures/check-anti-patterns-runner)

## Step 1 Nit fixes after the recurrence stop

TOOLING approved auditing writes that can occur before a destination has been
validated. The four findings above were taken against the original Nit round.
The bundled runner now prepares the caller's directory with `--prepare` on
the same Git environment as the launch. This gives the three skills and
anti-patterns edit mode one executable preflight. The launcher guide describes
where settings come from. The endpoint loop stops after its first blob, and
fixture launch and child-exit expectations are passed with their cases.
The allocation fix changes behavior and advances the structural loop to its
first Important round after validation. The three Nit fixes require no round
on their own.

| Write site                                           | Disposition and verification                                                                                                                                                                                                   |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Caller temporary directory                           | Resolve the physical `TMPDIR` before `mktemp`. Refuse the source worktree and any other Git repository. The external alias is a positive control. The direct and alias worktree cases require that the destination stay empty. |
| Caller prompt, scope and PR body                     | The three rollout callers use the shared prepare contract. The contract writes only fresh names in the private returned directory after preflight succeeds. The two worktree refusal cases exercise their shared prerequisite. |
| Edit-mode snapshots, reports and fix notes           | Use the same prepare command and fresh names. The prepare tests cover the location guard shared with the three launch profiles.                                                                                                |
| Capture directory                                    | Existing physical-parent validation precedes atomic `mkdir` without `-p`. Existing inside, path resolution, link and reuse cases cover this site.                                                                              |
| Capture prompt, scope, path list, schema and PR body | Existing writes use fixed names in the fresh private capture before checkout or launch. The existing reused-directory and reply-alias tests cover the common directory prerequisite.                                           |
| Detached checkout and its Git lock files             | Git clones into a fresh child of the private capture. Initial source Git reads disable optional locks. The existing checkout and preparation-drift cases cover the owned checkout.                                             |
| Reply, JSONL stdout and stderr                       | Check each name for absence and validate the physical capture before passing it to Codex or opening a redirect. Test all three names with dangling links. The existing reply-link test checks the result after launch.         |
| Raw child status, normal and interrupted             | Reuse one checked writer. Test both paths with a dangling link, including preservation of the runner's termination status.                                                                                                     |
| Pending and final receipts                           | Check each name and the physical capture immediately before its write or publication. Test both names with dangling links.                                                                                                     |
| Other lock or scratch files                          | The runner declares none. The trim-text GitHub edit stage prepares its own body file after proposal acceptance, outside the report-only runner and this rollout.                                                               |

## Allocation plant plan

The shared manifest carries the new variants. The direct and alias plants
reintroduce a write before refusal. The physical-path plant checks the
external alias control. Separate variants remove each launch or receipt
filename check and the normal or interrupted status protection.

The targeted shellcheck, shfmt, patch applicability check and Scrut document
each exited 0. Scrut passed both cases. The checked allocation run used
byte-matched copies of the committed inputs and selected the ten new plants'
named cases plus the trim-text completion case. The run and render each
exited 0. The broader historical replay was stopped with exit 143 and does
not supply a full-manifest result.

## Step 1 first Important round

End state **clean at Important**. The anti-patterns reviewer and all four
cleanup reviewers ran at `9ffe2004be91e9aeac4a512c28a2023e193623e3` against
the fixed base with the same installed skills and settings as the Nit round.
All five showed model activity within one minute and exited 0. The helper's
unchanged-snapshot comparison and the reply validators exited 0. Anti-patterns
reported a complete review, no unread scope and no findings. Cleanup reuse
also found nothing.

The launch wrapper initially exited 1 because it required the read-only
anti-patterns reply to claim every mechanical check ran. Validation against
the skill's actual completion contract exited 0 without relaunching. The
reply explicitly left runner and shared-reference Scrut, full test-all,
plant replay and a live sample of this branch's runner unverified in that
review. These are validation records, separate from the completed reading.

1. **Endpoint probes start a comparison process per path.** Cleanup efficiency
   label `suggestion`. Our severity is Nit because the extra process changes
   runtime, with the same committed blob decision. Took the local fix.
   Compare the Git object type in Bash after a successful Git query. The
   decision is unchanged and needs no further round.
2. **Make the executable-mode comparison explicit.** Cleanup simplification
   label `suggestion`. Our severity is Nit because the same source and copy
   permission combinations pass. Took the local simplification. It needs
   no further round.
3. **Wrapped fixture cases reconstruct the runner arguments.** Cleanup altitude
   label `suggestion`. Our severity is Nit because the current wrappers pass
   the same protocol. Recorded. The change would rework the fixtures for
   invocation overrides. It needs no further review.

After the two cleanups, Bash syntax, shfmt, ShellCheck, all patch
applicability checks, mirror regeneration and both affected Scrut documents
exited 0. Runner Scrut passed both cases and shared-reference Scrut passed
all 12. The cleanups introduced no boundary test and no change to the
allocation checks.

## Step 2 Nit round

End state **stopped: recurring defect**. The code, errors, tests, comments
and types aspects covered the fixed base through
`8a681fcacf0b6ea3a5ac289136d0d214da308cfa`. The installed
`review-pr-with-codex` helper launched all five with closed stdin and the
built-in read-only sandbox, using `gpt-6.1-sol` at high effort and an
872000-token window. All five showed model activity within one minute.
The helper, each reviewer, reply validators and snapshot comparison
exited 0. The comparison found no scope change or written paths. The
errors and types reviewers reported no findings. Four findings were
recorded and none were taken before the stop.

1. **Shared-reference guidance attributes launch settings to the runner.**
   Comments label `suggestion`. Our severity is Nit because the skills
   still pass the correct values. The development guide now assigns
   those settings to the calling skills, but the review guidance still
   assigns them to the runner. The first Nit round identified this
   sibling and the fix missed it. Record for the recurrence stop.
   A prose-only correction would not on its own advance the loop.
   [Shared-reference guidance](../../.github/instructions/shared-references.instructions.md#L13)
2. **Cancellation tests leave signal forwarding unverified.** Tests label
   `important`. Our severity is Important because a dropped signal
   could leave an interrupted runner waiting for an active child. The
   current signal fixtures exit themselves and therefore would not catch
   that change. Record at the stop. Take when TOOLING reopens this round,
   with a bounded running-child fixture and a signal-forwarding plant.
   Test-only work would not on its own advance the loop.
   [Codex stub](../../tests/fixtures/anti-patterns-codex-stub#L56)
3. **The literal-path boundary lacks a discriminating test.** Tests label
   `suggestion`. Our severity is Nit because the runner already passes
   literal pathspecs. The fixture uses simple names and would miss a
   regression to Git's pattern interpretation. Record at the stop.
   Take the boundary test and its plant when the round resumes.
   Test-only work would not on its own advance the loop.
   [Runner fixture](../../tests/fixtures/check-anti-patterns-runner#L58)
4. **Fixture diagnostics bypass the shared capture helper.** Code label
   `suggestion`. Our severity is Nit because the fixtures currently check
   the exit and keep diagnostics, but duplicate the mechanism that the
   test instructions require. Record at the stop. A fixture-only change
   would not on its own advance the loop.
   [Runner fixture](../../tests/fixtures/check-anti-patterns-runner#L84)

## Step 2 Nit fixes after the recurrence stop

TOOLING approved auditing prose that assigns ownership of the runner's
model, effort, context window or sandbox. The calling workflows specify
the settings for their review. The shared runner forwards the three model
arguments and enforces the report-only sandbox required by its callers.
No runner behavior changed.

All four findings were taken in the original Nit round.

1. **Launch-settings ownership** (`suggestion`, Nit). Corrected the shared
   review guidance. The three bundled success cases in
   `tests/scrut/anti-patterns-runner.md` check the exact model, effort,
   context-window and read-only argv through the Codex stub. The profile
   argument definitions in the two caller skills and the comment-trim
   handoff establish where those values are selected. The shared-reference
   Scrut document checks distribution of the reference and executable.
   This prose correction requires no new round.
2. **Cancellation forwarding** (`important`, Important). A running Codex
   stub asks its parent to stop and exits 42 only after receiving TERM.
   `forward-term` expects the parent's 143, the child's recorded 42 and
   no published receipt. The fixture deadline bounds a missing signal.
   The plant removes the TERM forwarding line. Test-only work requires
   no new round.
3. **Literal path scope** (`suggestion`, Nit). `literal-path` scopes the
   tracked `sample[1]` with an untracked `sample1` alongside it. The run
   must publish a receipt. The plant removes Git's literal pathspec
   modifier. Test-only work requires no new round.
4. **Fixture diagnostics** (`suggestion`, Nit). Both launch and preparation
   cases use `capture_child` to retain stderr and preserve their exit
   checks. The manifest declares the helper as an input. This test fixture
   refactor requires no new round.

The focused loop used one Nit round. End state **ended: fixes changed no
behavior**. The two new plant patches passed applicability checks. Runner
Scrut passed both testcases, and targeted ShellCheck and shfmt exited 0.

### Launch-settings audit sites

Searched the branch diff and full touched files, then tracked files for
the executable name, shared-reference path, runner names and settings
terms. Checked the following sites.

- `.github/instructions/shared-references.instructions.md` changed. The
  settings and distribution claims are covered by the stub and build cases
  named in finding 1.
- `docs/plugin-development.md` already assigns the settings to the callers.
  `docs/plans/todo/2026-11-30-shared-review-runner.md` describes caller
  arguments and the sandbox requirement, plus a gated writable path for
  rollout step 2. The two October plans
  `2026-10-13-default-codex-review-settings.md` and
  `2026-10-24-pin-codex-approval-policy.md` describe their earlier
  rollouts. All four checked without an ownership correction.
- `plugins/review-anti-patterns/skills/review-anti-patterns/SKILL.md`
  names the model settings and sandbox. Its `references/codex-exec.md`
  receives those settings and describes enforcement. Its
  `references/edit-mode.md` preserves the report-only policy. Checked
  all three. The later trim in the shared reference changes cleanup
  wording only.
- `plugins/trim-comments/skills/trim-comments/SKILL.md` hands off to
  `trim-text` with its own profile. `plugins/trim-text/skills/trim-text/SKILL.md`
  supplies the model settings and requires a read-only proposal. Both
  copies of `references/codex-exec.md` carry the shared wording.
  Checked each source, copy and corresponding `dist/codex/plugins/`
  mirror, including the anti-patterns edit-mode mirror.
- `AGENTS.md`, `REVIEW.md`, `plugins/AGENTS.md`,
  `bin/build-shared-references` and `Makefile` describe or implement
  build, distribution, versioning or review exclusions. No claim about
  ownership of these settings. Checked all three source and generated
  plugin manifests and the three source and generated runner executables.
  The executable comments describe the read-only result.
- `tests/fixtures/check-anti-patterns-runner`,
  `tests/fixtures/anti-patterns-codex-stub`,
  `tests/fixtures/anti-patterns-git-stub`,
  `tests/checked_plant_inventory_test.py`, `tests/review_runner_deadline.py`,
  `tests/scrut/anti-patterns-runner.md` and
  `tests/scrut/build-shared-references.md` describe or exercise fixture,
  collection, deadline and copy behavior. The two runner plant manifests,
  their patches and `tests/data/checked-verdict-compatibility.json`
  are test data. No ownership claims in these sites.
- `docs/reviews/2026-11-25-anti-patterns-runner.md`, its `gate.json`,
  this ledger, the October settings and approval-policy reviews,
  the submodule and review-completion ledgers, the November 2 process-group
  review, the November 7 helper-snapshot review and replies, the November 8
  helper audits and the review-scope-727 bundle records describe historical
  runs, settings or paths. Checked without rewriting historical evidence.

### Historical replay interruption

The previous fixing run's tool log records `kill -TERM 10317` exiting 0
after checking the private replay command and output path against that PID.
The replay wrapper then returned 143. The previous fixer announced the
switch to the allocation-only check.

The first replay in this run used a 30-minute deadline. Its measured
progress projected beyond that deadline. After the checked run for the
two new plants succeeded, the fixer sent TERM to the verified private
replay process, PID 67442. The wrapper exited 143 and the incomplete replay
reported `SupervisorTerminated: 143` after ten red results.

The completed replay used the fixture's declared case-list input to cover
all variants in nine groups, with two groups running at a time and a
12-minute deadline per group. Each group retained its named red assertions,
green control and the original 120-second check and 10-second Git
limits. Runner and fixture inputs and each group's own patches matched
the current branch bytes and executable bits. The groups' manifests
changed only the selection of variants and the addition of the case list.

The initial group 6 exited 1 because `incomplete-turn-accepted` reached
`FAIL: terminal-error` first. The patch had removed the completion
predicate for errors as well as incomplete turns. The repaired plant sets
completion true before reading events, so terminal errors still clear it.
The group 6 retry reached `FAIL: incomplete` and the restored check passed.
The patch applicability check exited 0. Runner code stayed unchanged.

All nine accepted checked runs and renders exited 0. The coverage check
exited 0 and matched all 59 manifest variants exactly once to a named red
exit 1 and a restored green exit 0. The new variants
`literal-pathspec-removed` and `term-forwarding-removed` were in group 1.
The evidence root is
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/codex-review.kEyIud`.
Each accepted group has `receipt/results.json` and checked-rendered
`evidence.md` at that root, using `group-6-retry` for group 6.

## Step 3 comment and prose trims

One parallel round at `23748046fbf1037d767d7d92a326c140e243917f`. Installed
`trim-comments` 3.0.1 delegated its profile to `trim-text` 1.3.1.
Both Codex runs used the built-in read-only sandbox, closed stdin,
`gpt-6.1-sol` at low effort and an 872000-token context window.
Both showed model activity within a minute and both exited 0. The
nonempty replies contained the complete classified lists and proposal
tables. The event and unchanged-HEAD and worktree checks exited 0.

- Took the shorter artifact cleanup wording in the shared reference,
  preserving the exact-directory restriction.
- Declined the fixture comment rewrite because the old comment identifies
  the case list as a declared input. Declined the scope-failure sentence
  rewrite because it changes wording without improving the instruction.
  Declined the Scrut introduction rewrite because it repeats “runner”.

Process records and generated files were outside the proposal scope. The
trims retained the plan's installed-help claim. The fixer confirmed it
with Codex 0.172.0 and `codex exec --help`, which describes `--json` as
printing events to stdout as JSONL.

## Step 4 lint and validation

One lint-and-fix pass with the no-push option. The first `make lint`
exited 0. The first `make validate` exited 2 because the reference
validator interpreted the backticked default /tmp path as a skill name
in all three copies. The fix presents the same path as ordinary prose
and regenerates the copies. No behavior or version changes were needed.

After the plant patch correction, `make lint`, `make validate`,
`make build`, the build drift check and the check-versions verification
each exited 0. The version check confirmed three minor bumps
(`review-anti-patterns` 1.2.1 to 1.3.0, `trim-comments` 3.0.1 to 3.1.0
and `trim-text` 1.3.1 to 1.4.0), mirror agreement and registration of all
61 plugins. The hook path and manifest entry checks exited 0 and found no changes.

The final `make test-all` entered the heavy-suite queue at 2:16 PM ET.
Its run log is
`/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/codex-review.XflEL3/test-all.log`.
The suite was still queued when the branch was prepared for tidy.

<!-- checked-plants:start -->

## Verified plants and controls

plant worktree-temp-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant worktree-temp-resolved-logically: named assertion reached; red exit 1; restored; green exit 0.

plant launch-reply-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant launch-events-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant launch-stderr-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant child-exit-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant signal-child-exit-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant pending-receipt-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant receipt-destination-unchecked: named assertion reached; red exit 1; restored; green exit 0.

plant worktree-temp-alias-unchecked: named assertion reached; red exit 1; restored; green exit 0.

Evidence: `/private/var/folders/52/k6wl64d16fb3hf60p98djgxc0000gp/T/codex-review.3Dorb5/checked-plants/results.json`.

<!-- checked-plants:end -->
