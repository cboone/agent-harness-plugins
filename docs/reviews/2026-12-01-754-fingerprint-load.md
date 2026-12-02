# Checked-gate fingerprint load local review

- Branch `fix/754-fingerprint-load`, full path. Fixed merge base
  `53b58594e2c4c005fe0f4d05048a10e9d24c5fed` from `origin/main`.
- The approved brief carried zero prior review rounds. There was no existing
  ledger or matching open PR. The separate check-exit attribution work for
  exits 143 and 137 is outside scope.
- The standalone reviewers used the skills' `gpt-6.1-sol`, high effort and
  872000-token context window, in the built-in read-only sandbox with stdin
  closed.

## Step 1 structural review

### Nit round

Reviewed `afd31c4630fa984a4147a49c2aa1e98049be5e70`. All five reviewers
showed model activity within the first minute, exited 0 and returned nonempty,
validated replies. The anti-patterns receipt matched the recorded scope and
input digests. Scope comparison exited 0 and found no lasting changes. All
four cleanup angles returned zero findings.

1. **Cache directory creation failure escaped the gate.** Reviewer label
   `important`. Our severity is Important because a filesystem setup failure
   escaped as `RuntimeError` and the receipt lost the cause. Took the finding
   in `f37fac4a`. The temporary-directory helper now creates the directory
   before entering its cleanup error handler. An end-to-end regression checks
   that the gate refuses with exit 1, retains the original cause and skips the
   action. The fix changes behavior, so the structural loop advances to
   Important.
   [Runner](../../plugins/plant-defects/scripts/checked_core.py),
   [Regression test](../../tests/fingerprint_load_test.py)

The fingerprint-load Scrut document passed (exit 0, one document, six
unittest cases). The first execution exposed an assertion that omitted the
`OSError` type prefix from the expected diagnostic. The passing rerun checks
the complete diagnostic segment.

Verification from JSON: plant cache-create-treated-as-cleanup: named assertion reached; red exit 1; restored; green exit 0.

The checked plant's input snapshot is signed as `0e0a885` in its isolated
input repository. The run and render each exited 0.

Plant evidence is retained at
`/tmp/p54.3v8LHp/run/results.json`.

### First Important round

Reviewed `f37fac4a27e947468ec4e5883f324e16b3a9e257`. All five reviewers
showed model activity within the first minute, exited 0 and returned nonempty,
validated replies. The anti-patterns receipt matched the recorded scope and
input digests. Scope comparison exited 0 and found no lasting changes.

End state **stopped: recurring defect**. Two findings were recorded. No edits
were taken in this round.

- **Spool cleanup can discard earlier failure evidence.** Anti-patterns label
  `important`. Our severity is Important because implicit stdout or stderr
  spool closure can raise over the assembled result. If process inspection
  already failed, checked-plant can retain only the close error, losing the
  earlier failure, exit status and captures. This spool path predates the
  branch. It is a second instance of temporary-resource context-manager
  handling in `_command` replacing failure evidence before the caller can
  record it. The Nit round fixed cache setup. This instance occurs during
  spool teardown. Recorded at the recurrence stop. The conductor must approve
  the class audit and its boundaries before edits or another structural round.
  [Spool context](../../plugins/plant-defects/scripts/checked_core.py#L331),
  [Checked-plant result assignment](../../plugins/plant-defects/scripts/checked-plant#L140)
- **Consolidate the changed-boundary diagnostic test.** Cleanup reuse label
  `suggestion`. Our severity is Nit. Both integration tests exercise a
  mutation followed by restoration, and the fingerprint-load case adds
  diagnostic assertions. Recorded below the Important threshold. Moving the
  assertions would also move the existing classification plant's target
  out of the fingerprint-load document. No edits or further round for this
  item. [Fingerprint-load test](../../tests/fingerprint_load_test.py),
  [Boundary test](../../tests/checked_gate_test.py)

The spool case was inspected in source. It has no runtime reproduction or
plant from this round.

### Approved failure-preservation audit

TOOLING approved the class audit on December 1. The first Important round
still counts. The audit covers later cleanup, close and temporary-resource
errors that replace or discard the primary failure in either runner. Check
exit attribution remains outside this review.

| Site checked                                                                | Audit result                                                                                                                                                                           |
| --------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Fingerprint alternate index creation and removal                            | Setup failures still propagate directly. Cleanup attaches its diagnostic to the primary exception.                                                                                     |
| Command cache creation and removal                                          | Setup remains outside cleanup. Removal failures join command cleanup causes.                                                                                                           |
| Stdout and stderr spool open, close and read                                | Open failures unwind previously opened resources. Close failures preserve exit and loaded captures, and a later read error retains the earlier read error.                             |
| Selector setup and close                                                    | A close failure is recorded beside a capture failure or retained command result.                                                                                                       |
| Command pipe closes, process-group inspection, signal, reap and group audit | Existing handlers accumulate expected cleanup failures. The original scan and reap test already exercises two failing phases.                                                          |
| Regular-file descriptor and stream close                                    | Both close diagnostics can accompany an earlier validation, read or write exception. This covers the journal, fingerprints, spools and render destinations that use the shared reader. |
| Render reservation setup and discard                                        | Preserve the original validation or render error and continue removing recorded destinations if one unlink fails.                                                                      |
| Supervision setup and finalization                                          | Setup errors propagate directly. Final reconciliation adds to an exception already unwinding.                                                                                          |
| Pipeline request and response directory setup and removal                   | Setup propagates directly. Removal is reported with the folded command and stage evidence.                                                                                             |
| Pipeline forwarding destination close, transport close and spool flush      | Each attempt can add a diagnostic to the channel without replacing the capture failure or skipping the remaining attempts.                                                             |
| Pipeline cleanup reap, input close and response publication                 | A failed input close can accompany stage reap evidence. A failed final response write adds a worker error to the journal.                                                              |
| Pipeline response read and stage spool reload                               | The response error is a separate fact. Reload errors retain the channel's earlier capture error.                                                                                       |
| Fact journal close and finalization                                         | The regular-file fix covers close. Gate refusal causes remain available if finishing or publishing the receipt fails.                                                                  |
| Receipt initial and final writes                                            | The original manifest or run refusal is retained in the propagated error if publication fails.                                                                                         |
| Temporary JSON and private plant file writes and closes                     | A close error can accompany an earlier write failure. JSON publication still uses atomic replacement.                                                                                  |
| Variant directory setup, restoration and removal                            | Setup still propagates directly. Existing restoration records its own error beside the variant reason. Directory removal adds to that row's reason.                                    |
| Initial and final plant result writes                                       | The initial write precedes any variant work. A failed final write retains the recorded run and variant failures in the propagated error.                                               |
| Generated mirror, CI, version files, shell stubs and Scrut entry point      | The mirror is regenerated. CI, metadata and test entry points have no runner resource-cleanup sites.                                                                                   |

Existing fingerprint claims map to the named tests in `FingerprintTests`.
`test_slow_git` and `test_slow_ps` exercise the execution and process scan
allowances. `test_changed` and `test_unavailable` distinguish the two
boundary diagnoses and check refusal. `test_cleanup_preserves_scan_failure`
checks the original process inspection cause alongside the reap error.
The audit took the recorded spool finding and fixed the other sites in the
approved class. The runner still uses the same receipt schema, fact fold and
atomic publication boundary.

| Regression in `FingerprintTests`                                      | Planted failure                                                                                                              |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `test_spool_and_cache_cleanup_keep_exit_and_captures`                 | Suppress diagnostics for stdout close, stderr close, selector close and cache removal independently.                         |
| `test_later_spool_read_keeps_original_capture_error`                  | Overwrite the first read failure.                                                                                            |
| `test_cleanup_adds_to_original_exception`                             | Mask the body error during directory removal and during supervision finalization independently.                              |
| `test_regular_stream_and_descriptor_close_keep_read_error`            | Drop stream and descriptor close diagnostics independently.                                                                  |
| `test_json_close_keeps_write_error`                                   | Let the close error replace the temporary JSON write error.                                                                  |
| `test_output_discard_keeps_render_error`                              | Skip reservation discard after a render error.                                                                               |
| `test_receipt_publication_keeps_refusal`                              | Publish only the final write error.                                                                                          |
| `test_receipt_setup_keeps_manifest_failure`                           | Publish only the initial write error after manifest parsing failed.                                                          |
| `test_pipeline_directory_cleanup_keeps_stage_failure`                 | Drop the pipeline directory removal error.                                                                                   |
| `test_pipeline_reload_keeps_original_capture_failure`                 | Overwrite the original cause with a read error or mismatch independently.                                                    |
| `test_pipeline_cleanup_keeps_capture_failure_and_reports_final_write` | Drop transport close, destination close, spool flush, stdin close and final worker response write diagnostics independently. |
| `test_plant_materialization_keeps_write_failure`                      | Let close replace write errors in the private file copy and private patch independently.                                     |
| `test_plant_directory_and_result_errors_keep_variant_failure`         | Drop variant directory cleanup or replace the variant error on result publication failure independently.                     |

The 25 plants each reached the named assertion (red exit 1), restored the
inputs and passed the control (green exit 0). The checked plant run, render
and JSON validation exited 0 in all 13 groups. The first attempt in groups
1 and 9 hit a test error when an absent cleanup cause was null. Commit
`7da4ed8a` made those checks fail at the named assertions. The valid evidence
is under `/tmp/a54.VNQrrr/plant-output`, with groups 1 and 9 in
`/tmp/a54.VNQrrr/plant-retry`. Signed plant inputs are in
`/tmp/a54.VNQrrr/plant-inputs`, commits `462ba34` and `3ec3a9a`.

The fingerprint-load Scrut document passed with 19 unittest cases before the
two assertion adjustments. Both adjusted cases then passed (exit 0).

### Second Important round

Reviewed `668862a8f5060d94ce6d1f059ed77241ecf40fcd` against the fixed base.
The installed skills changed versions during preparation. The old preparation
exited 127 before launching a reviewer. The first new cleanup helper attempt
exited 1 outside the source checkout, before launching any cleanup reviewer.
The installed helper requires the source checkout as its invocation directory
and uses an external startup directory for each read-only child. Neither
preparation consumed a review round.

The anti-patterns reviewer and four cleanup reviewers exited 0 and returned
nonempty valid replies. Model activity was observed within 52 seconds for
anti-patterns and within six seconds for each cleanup reviewer. The runner
receipts and scope checks exited 0. The scope comparison found no lasting
changes. Review evidence is in `/tmp/a54.VNQrrr/structural-2-current`.

- **Successful worker exit hid supervision failure.** Reviewer label
  `important`. Our severity is Important because the cleanup error could
  disappear into the notes of `SystemExit(0)`. The parent could then allow
  the action. Took the finding. The worker now leaves the supervision context
  before converting its return code to a process exit. This restores the
  cleanup requirement at the existing exit boundary. A new regression
  exercises a successful worker body followed by failed supervision cleanup.
- **Reuse the close helper for ordinary command pipes.** Reviewer label
  `suggestion`. Our severity is Nit. Recorded below threshold. The existing
  loop accumulates its supported OS close errors. Changing it to the new
  helper would also expand the handler's exception set.
- **Use a smaller fixture for helper-only tests.** Reviewer label
  `suggestion`. Our severity is Nit. Recorded below threshold. The tests
  share the runner's Git fixture and the branch already checks runtime using
  the Scrut document.
- **Move reload diagnostic preservation into the fold.** Reviewer label
  `suggestion`. Our severity is Nit for the extra journal read on an existing
  capture failure. Recorded below threshold. The current approach keeps
  existing facts and receipt replay semantics. Folding old facts differently
  could invalidate stored receipts.

The checked-plant Scrut document independently exited 2 before these fixes.
Two cases still patched the old tempfile seam, and two source inspections
flagged the new spool and writer calls. The spool opens now remain in
`_command`, with explicit close handling. The reader guard recognizes the
one write-only call at its exact helper, and the test fixtures patch the
current seam. The failure-format guard continues to inspect formatted
diagnostics. These corrections keep the previous guard coverage.

The fingerprint-load Scrut document passed with 20 cases, and the
checked-plant document passed with 69 cases (both exit 0). Mirror build
and diff check exited 0.

The worker exit regression failed when the plant raised `SystemExit(0)`
inside supervision. The reader guard failed when the plant made the
temporary writer readable. Four spool, cache and selector plants passed
again after moving spool opens. All six plants reached their named
assertion (exit 1), then passed on restored inputs (exit 0). Run, render
and JSON verification exited 0 in each group under
`/tmp/a54.VNQrrr/i2-plants`. Signed plant inputs are at `cab4182`
under `/tmp/a54.VNQrrr/i2-inputs`.

The taken finding changes observable behavior. The structural loop advances
to Critical only.

### Critical round

Reviewed `3b6a99b72bcf09241de07895983e1647d3085bf2`. The anti-patterns
reviewer and four cleanup reviewers exited 0, returned nonempty valid
replies and showed model activity within five seconds. Receipt, schema and
scope checks exited 0. Scope comparison found no lasting changes. Evidence
is in `/tmp/a54.VNQrrr/structural-critical-1`.

The anti-patterns reviewer returned no findings. The cleanup reviewers
reported five `suggestion` items, all Nit by impact. Recorded all five:

- Consolidating the changed-boundary test is the suggestion recorded in the
  first Important round. The distinct diagnostic assertion and plant selector
  remain in the fingerprint-load document.
- Two reviewers identified the helper-only tests' unused Git fixture. The
  concern is test setup and readability. Both suggestions remain below the
  threshold.
- One reviewer identified repeated journal rereads when failed capture
  evidence must survive spool reload. This is bounded recovery work after a
  capture failure, and remains below the threshold.
- One reviewer identified a dependency on the fold's diagnostic replacement
  behavior. The branch keeps the fold's established replay semantics for
  stored receipts. The proposed extraction remains below the threshold.

No fixes taken. Structural loop end state **clean at Critical**. The loop
used one Nit round, two Important rounds and one Critical round.

## Step 2 focused review

### Nit round

Reviewed `d6677926`. Code, errors, tests and comments each showed model
activity within five seconds, exited 0 and returned a valid nonempty reply.
Receipt, schema and scope checks exited 0. Scope comparison found no
lasting changes. The types aspect was inapplicable because the branch
does not change type definitions or the receipt field contract. Evidence is
in `/tmp/a54.VNQrrr/focused-nit`.

- **Nested fingerprint cap lacked coverage.** Reviewer label `important`.
  Our severity is Important because removing that cap would refuse an
  otherwise valid nested gate before execution. Took the finding. The new
  integration test verifies that a gate under a 50-second limit passes,
  and that its action runs once.
- **Persistent changes can report the aggregate diagnostic.** Reviewer
  label `suggestion`. Our severity is Nit because the check still refuses
  the action, and the documentation described a different refusal
  message. Took the wording fix and regenerated the mirror.
  `test_tree_change_refuses_action` exercises the aggregate refusal.
  `test_changed` and `test_unavailable` exercise the per-check labels.

The nested integration test and the reference format and lint checks
exited 0. The first plant reached the test's named failure at the child
exit assertion, before printing the refused receipt's cause, and did not
meet the receipt diagnostic requirement. The corrected test checks the
receipt first. The cap-removal plant then reached the named assertion with
the enclosing-limit diagnostic (exit 1) and passed after restoration
(exit 0). Run, render and JSON verification exited 0. Evidence is at
`/tmp/a54.VNQrrr/f2-plants-retry/1/run/results.json`; the signed inputs are
at `cb6093c` in `/tmp/a54.VNQrrr/f2-inputs`.

Focused loop end state **ended: fixes changed no behavior** after one
Nit round.

## Step 3 trims

One round at `29c32f6f`. Both read-only runners used `gpt-6.1-sol` at low
effort and a context window of 872000. Both showed activity within four
seconds, exited 0 and supplied verified receipts and complete nonempty
replies. They classified every supplied path and proposed no changes.
Evidence is in `/tmp/a54.VNQrrr/trim-comments` and
`/tmp/a54.VNQrrr/trim-text`. The parent session verified repository
metadata independently.

## Final checks and tidy

Step 4 uses lint-and-fix with `--no-push`, version verification against
the fixed base, mirror build and drift checks, and the inventory and caller
preflight before the heavy-lock `make test-all` gate. Logs and the gate
receipt are under `/tmp/a54.VNQrrr/final`. Acceptance requires the suite
receipt to verify against the tree left by Step 5.

Step 5 uses `fix/754-fingerprint-load-pre-tidy` for the backup and checks
for an identical final tree after the signed logical commits.
Step 6 belongs to the conductor.
