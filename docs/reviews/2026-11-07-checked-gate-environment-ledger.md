# Checked gate environment ledger

## Authorization and scope

Worker `741-gate-env`, profile `normal-max-high`, branch `feat/741-gate-env`, start gate `d4813d2e`. TOOLING approved the narrowed acceptance case in native reply sequence `000001`: refuse unset declared caller references upfront; exclude undeclared caller variables and let dependent checks fail. No command inspection or additional dependency schema.

The initial structural attempt reviewed implementation and committed fixtures at `e9ee4c895f775bf8bcf420767ff3d95b0df70dd7`, with review base `0c91d2cefc254ee02da8dafb31424fc93ca63f3c`. The implementation is not ready for a PR; capture corrections are authorized and required review coverage remains incomplete.

## Initial evidence on the frozen tree

Evidence root: `~/.local/state/codex-mailboxes/tooling/741-gate-env/evidence/`.

- `plants-gate-1/receipt.json` covers the named environment plants and compatibility control. Generated details follow below. The copied-load and each unchanged-baseline preflight ran first, in `plant-preflight-2`; the first preflight stopped before a gate because its uv argv omitted the interpreter name.
- `capture-concerns-gate-3/receipt.json` corroborates the secret-path/internal-Git collision and dropped command-timeout diagnostic, and confirms that the pipeline-timeout control retains its diagnostic. The pipeline capture-error extension remains unverified.
- `capture-concerns-gate-1/receipt.json` and `capture-concerns-gate-2/receipt.json` are failed diagnostic attempts. They asserted pipeline timeout data loss that the control did not corroborate. Neither posted a question or completion claim.
- Development-only `candidate-1/gate/receipt.json` records a failed canonical-path fixture expectation. `candidate-2/gate/receipt.json` and `candidate-3/gate/receipt.json` are historical focused-test/validation evidence for their recorded trees, not final validation for the current branch.

Initial evidence uses the owned plant-defects `1.4.0` candidate at `candidate-3/plant-defects`. Its complete file hash/mode manifest is `candidate-3/manifest.json`, with SHA-256 `c9e1e68e2f8d480642e095a3c5cee589646f7afcb743e95dbe4cd98db2b91495`. Bootstrap/development receipts used the separately recorded owned `1.3.0` bundle. Each spec has a sibling environment record. The producing verifier must be used; opted-in schema-2 receipts are intentionally refused by released verifiers.

### Generated plant record

<!-- checked-plants:start -->

## Verified plants and controls

plant missing-reference: named assertion reached; red exit 1; restored; green exit 0.

plant missing-path: named assertion reached; red exit 1; restored; green exit 0.

plant undeclared-inheritance: named assertion reached; red exit 1; restored; green exit 0.

plant environment-fingerprint: named assertion reached; red exit 1; restored; green exit 0.

plant secret-capture: named assertion reached; red exit 1; restored; green exit 0.

plant legacy-inheritance: named assertion reached; red exit 1; restored; green exit 0.

control legacy-and-released-receipt-control: green control verified; control exit 0; restored; green exit 0.

Evidence: `/Users/ctm/.local/state/codex-mailboxes/tooling/741-gate-env/evidence/plant-run-1/results.json`.

<!-- checked-plants:end -->

## Structural review

Nit threshold remains active. This is an incomplete attempt, with no clean loop end state and no advancement of the round. Both reviewers launched only after all inputs existed, with same-call hash preflight, from the worktree, stdin closed, read-only, `gpt-6.1-sol`, effort `high`, window `872000`. Both logs show repository reads and both processes exited zero. Simplify returned the expected scope-bound object. Anti-patterns returned `unavailable` with `complete: false`: an optional frozen `.gitattributes` read failed, then absence was confirmed. Its JSON shape is valid, but completion is unavailable. The skill requires fallback rather than silently retrying. Project instructions specify read-only Opus fallback reviewers, unavailable in this Codex interface; TOOLING has the fallback request.

### Launch input hashes

- `scope.json`: `8c4b4bd627fa0ff58509adede0de8c25bb4e70a8aea6665274896970b2956ce8`
- `anti.prompt.md`: `2571a23df3609ed37088db58b909b74f5cd7a252b8f987496fb646f3e505f51a`
- `simplify.prompt.md`: `a045037ef36516f7c8c3d230774058fa947639620805092b227f55673c6f840c`
- `schema.json`: `13afaeac31fc48703965ba4b9ae96a7d8c02aa1285fb770d95f41e29ac366057`
- `anti-schema.json`: `93b0d97b9b60a7e8a10b06857c6dcd0783021a5b88376e69aedde4c05be2b593`
- `pr-lookup.json`: `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`

### Finding decisions

| Finding                                                                                     | Reviewer label | Own severity and impact                                                                              | Take or record                                                                                                                 | Review again                 |
| ------------------------------------------------------------------------------------------- | -------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------- |
| Parallel paths: masking also changes Git output used for control decisions                  | `important`    | Important: supported secret paths can prevent any checks from running by masking Git control output. | Taken under TOOLING reply `000002`: bounded raw control data and name-only collision refusals; verification pending.           | Yes, behavior changes.       |
| Absent or partial data: interrupted capture loses the scrubber's buffered diagnostics       | `important`    | Important: observed diagnostics disappear from interrupted command evidence.                         | Taken: shared masked writer and interruption finalization, with EOF and primary-error retention; focused verification pending. | Yes, behavior changes.       |
| Docs drift: checkout-free verification no longer applies to every receipt                   | `nit`          | Nit: documentation describes checkout-free verification without the new environment prerequisites.   | Taken: verification documentation now distinguishes legacy and environment-aware prerequisites.                                | No, documentation only.      |
| Uncited: Share the runtime environment-name list between validation and pipeline transport. | `suggestion`   | Nit: duplicated runtime-name declarations add maintenance work.                                      | Taken: shared runtime names and the secret-free capture fast path are implemented.                                             | No intended behavior change. |
| Uncited: Bypass matching and copying when the scrubber has no secrets.                      | `suggestion`   | Nit: secret-free capture does avoidable copying and matching work.                                   | Taken: shared runtime names and the secret-free capture fast path are implemented.                                             | No intended behavior change. |

The anti-patterns labels above are preserved from an unavailable reply, not treated as a completed review. The Important classifications also rest on the independent diagnostic receipt. The remaining suggestions are provisional until fallback coverage completes.

## Authorized correction and remaining work

TOOLING approved the capture design in native reply `000002` under gate `d4813d2e`, opening the restart gate. Raw internal control output stays in bounded memory apart from masked evidence. Checkout-root and fingerprint collisions refuse by variable name. Interrupted streams retain observed bytes while masking suffixes that could start a secret. Before-first-push edits cost no round.

The corrected source shares one `CaptureWriter` for commands and pipeline stages, including the observed-byte bound and finalization. EOF remains recorded when the final spool write fails. The shared `observe` function records every capture failure as an ordinary error fact as well as a channel fact so a subsequent spool-load mismatch cannot replace the primary error; the legacy journal fold is unchanged.

The first corrected focused gate, `candidate-4/gate/receipt.json`, is failed evidence: its pipeline spool-error fixture also injected into pipe forwarding, so its EOF assertion did not reach the intended boundary. The fixture now requires a regular spool descriptor. A focused direct check then reached EOF but exposed replacement of the primary capture cause by the later load mismatch. The shared error recorder now preserves that cause as an ordinary error fact. These are pre-push corrections during the incomplete Nit attempt, not a completed review round.

### Capture class audit

| Site                                                | Disposition                                                                                                                             |
| --------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `CaptureWriter.store`, `feed`, `finish`             | Shared masked persistence, raw-memory bound, byte counts and interrupted suffix completion. Named spool-privacy and interruption tests. |
| `_command` selector and EOF handling                | Shared writer; EOF observation survives a final write error.                                                                            |
| `_command` interruption finalizer                   | Finalizes every writer before stream closure; preserves primary errors as error facts.                                                  |
| `_command` spool reload                             | Reader unchanged; observed journal bytes remain authoritative when file content differs.                                                |
| `_pipeline_worker.pump_stream`                      | Shared writer for both channels; EOF and interrupted buffers retained, including EOF after controller-initiated interruption.           |
| `_pipeline_worker.capture_failure`                  | One metadata recorder covers pump, finalizer and spool-flush failures; the shared observer also covers join and reload errors.          |
| `_pipeline_worker` forwarding and cleanup           | Raw forwarding stays in memory/pipes; ownership and cleanup limits unchanged.                                                           |
| `pipeline_command` stage reloads                    | Bridge unchanged; new error facts retain primary causes despite a load mismatch.                                                        |
| `fold_command` loaded and capture-error projection  | Unchanged for legacy receipt compatibility; primary error facts accumulate separately.                                                  |
| `checked-gate.git`, `fingerprint`, `require_public` | Raw control data is parsed privately; publication rejects marked-secret collisions by name.                                             |
| `checked-plant` shared command callers              | Caller surface and workspace/copy layer unchanged; legacy behavior covered by the focused gate and final suite.                         |

TOOLING will supply the skill’s read-only anti-patterns fallback after the corrected commit and focused checks: Opus at `xhigh`, because this is new secret-handling code, one subagent per file group. A checked post must carry the frozen SHA and completed review inputs before those launches. Simplify must rerun through Codex because the capture edits touch its prior suggestions. Record the fallback results here; the structural Nit threshold remains active without resetting counts.

TOOLING relay `000003` adds CONDUCTOR’s recurrence interim: any second instance of a previously fixed defect class stops the loop; the structural response audits the whole diff and every touched file, lists every inspected site, and plants each changed site. No completed prior round has been advanced here.

Focused checks and new plants, the fallback, code/errors/tests/comments/types review, trims, baseline Semgrep, lint-and-fix, exact-tree tidy, final heavy suite, version checks, current-main check, CI and the ready PR remain. No push, PR, tag, release or live plugin-cache change occurred.

## Structural fallback and recurrence stop

TOOLING reply `000005` supplies the production, tests and documentation fallback
at `51a9920c2dc402d34d51a750a966297fee1fffe7`, in
`structural-nit-fallback-1/claude-fallback/`. The simplify rerun is beside it.
Completion claims remain unverified here until the result-check receipts are
bound to the record. The structural loop is **stopped: recurring defect**:
the external-signal EOF race is another interrupted-suffix failure. TOOLING
directed an exhaustive capture and publication audit and a plant at every
changed site before continuing the existing counts. Another instance goes to
Chris (he/him).

The first correction step adds reproductions for the EOF race and overlapping
secrets without changing production code. Their results remain unverified until
the diagnostic gate records each explicit assertion verdict. In the race,
the worker's real signal handler is delayed until the capture thread records
EOF after an external group signal. The fixture delegates normal operations
unchanged and changes only scheduling and the delivery of that owned signal.
