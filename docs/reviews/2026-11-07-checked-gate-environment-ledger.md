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

### Fallback finding decisions

| Finding                                                                                                                                                              | Reviewer label              | Own severity and impact                                                                                         | Take or record                                                                                                                | Review again                                     |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------- | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Absent or partial data: a pipeline stage's EOF can be flushed as clean before the worker marks the run interrupted, publishing a secret prefix                       | `important`                 | Important: an external signal can expose a buffered secret prefix.                                              | Take: outcome-owned finalization, with the race reproduced first.                                                             | Yes, capture behavior.                           |
| Validator gaps: unknown spec and check keys are ignored, so a misspelled env or env_passthrough key silently keeps the legacy path, with inherited, unmasked secrets | `important`                 | Important: a misspelled environment declaration can silently inherit the caller.                                | Take: strict keys for opt-in specs and name-only legacy warnings; retain inherited execution and old receipt interpretation.  | Yes, validation behavior.                        |
| Crashes instead of reports: verify collects secrets from an unvalidated receipt manifest, so every refused receipt reports a bare TypeError                          | `nit`                       | Nit: a refused receipt produces a misleading TypeError.                                                         | Take: robust discovery and outcome-first refusal, with CLI coverage.                                                          | Yes, refusal behavior.                           |
| Unenforced trust boundary: the verify secret context is reset before the refusal message is built, so it masks nothing                                               | `nit`                       | Nit: the exception handler loses its masking context.                                                           | Take: format refusals inside the context and inject a contract-valid exception.                                               | Yes, error behavior.                             |
| Parallel paths: SecretEvidenceConflict covers the checkout root but not the manifest path, output directory or worker paths that the receipt also publishes          | `nit`                       | Important: metadata paths expose marked values. Upgraded from nit because this is a concrete secret disclosure. | Take: early path refusal, failed receipts without published paths, and a shared dynamic metadata guard.                       | Yes, publication behavior.                       |
| Absent or partial data: Git fingerprint refusals no longer carry git's diagnostic, legacy specs included                                                             | `nit`                       | Nit: legacy Git refusal diagnostics are lost.                                                                   | Take: retain a bounded, separately masked stderr diagnostic.                                                                  | Yes, diagnostics.                                |
| Docs drift: plant-defects is bumped to 1.4.0 with no CHANGELOG entry                                                                                                 | `nit`                       | Nit: the release changes lack a changelog entry.                                                                | Take: document the minor capability and both compatibility directions.                                                        | No, documentation.                               |
| Crashes instead of reports: verify checks the environment before the outcome, so failed receipts are refused for the wrong reason                                    | `nit`                       | Nit: environment errors obscure a receipt that already failed.                                                  | Take: outcome-first verification and both failed receipt CLI forms.                                                           | Yes, refusal behavior.                           |
| Tests that cannot fail: the fingerprint-collision leak check searches receipt JSON, where a leaked HEAD would appear only base64-encoded                             | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Tests that cannot fail: no test reaches the manifest or verify-time SecretEvidenceConflict refusals                                                                  | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Validator gaps: the declaration-validation test exercises 5 of validate_environment's refusal branches                                                               | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Parallel paths: no test drives checked-gate run or verify through the CLI for an environment spec                                                                    | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Tests that cannot fail: the interrupted-capture cases race cold Python starts against 0.5 to 0.67 s execution windows                                                | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Parallel paths: check.sh and preflight.py pin CHECKED_GATE_BIN to the disposable copy but leave CHECKED_GATE_PUMP_ERROR_BIN inherited                                | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Sibling input forms: preflight's read and test-double guards match only three method spellings and mock.* calls                                                      | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Tests that cannot fail: the two EOF plants share a red signature that does not name the subtest each one targets                                                     | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Parallel paths: the environment document's budget row sets behavior, a flag that only checked-plant's tests read                                                     | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Sibling input forms: the capture-error centralization guard matches only positional literal kinds in checked_core.py                                                 | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Tests that cannot fail: the overlapping-prefix scrubber test never drives the KMP fallback it is named for                                                           | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Parallel paths: legacy inheritance is tested only for argv checks, not for pipeline stages or the action                                                             | `nit`                       | Nit: missing coverage for this change or incomplete plant safeguards.                                           | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: undeclared variables are said to make dependent checks fail, which the runner cannot guarantee                                                           | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: opted-in runs refused during environment resolution emit schema-1 receipts, not schema 2                                                                 | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: verify examples omit --root, which environment-aware receipts with path values need                                                                      | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: "Both accept only the known schema" is stale now that schemas 1 and 2 are accepted                                                                       | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: the committed-test summary omits the new environment Scrut suite                                                                                         | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: the secret limits omit paths recorded verbatim in the receipt and the length that masks keep                                                             | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Docs drift: the plan presents verify --root as relocation support, which the code and the reference refuse for path values                                           | `nit`                       | Nit: documentation misstates the new contract or omits its coverage.                                            | Take: cover or correct this branch's own boundary.                                                                            | No production behavior; plant each new boundary. |
| Overlapping-secret disclosure (tests reviewer outside-group observation)                                                                                             | `outside-group observation` | Important: masking one match can expose bytes of another overlapping value.                                     | Take: reproduce first, then mask the union of matched intervals in streams and error text.                                    | Yes, masking behavior.                           |
| Verify exception context (tests reviewer outside-group observation)                                                                                                  | `outside-group observation` | Nit: same exception-boundary finding as production.                                                             | Take with the production finding.                                                                                             | Yes, error behavior.                             |
| Machine-local paths in the released receipt fixture (tests reviewer outside-group observation)                                                                       | `outside-group observation` | Nit: the committed historical fixture exposes unnecessary local paths.                                          | Take: replace them with sample paths, then regenerate the projection with the released fold and verify the sanitized fixture. | No production behavior.                          |
| Uncited: Avoid decoding masked output that control output immediately replaces.                                                                                      | `suggestion`                | Nit: unused decoding on each Git fingerprint command.                                                           | Take the explicit if/else without changing spool observations.                                                                | No intended behavior change.                     |

### Exhaustive recurrence audit

This manual audit covers the whole branch diff and every touched canonical file.
Generated mirrors are represented by their canonical sources and the build;
all changed sites below have named mutants. Their new results remain unverified.
The stopped structural loop retains its counts; its next completed behavioral
review is at Important, without a fresh Nit budget.

| Inspected site                                                  | Disposition and named plant                                                                                                                                                                                                                                                            |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Environment activation and reserved runtime names               | Existing opt-in discriminator and shared reserved list retained; undeclared inheritance and legacy controls.                                                                                                                                                                           |
| Spec/check/entry validation and secret discovery                | Strict opt-in keys, name-only legacy warnings and robust pre-validation discovery; `strict-spec-keys`, existing prerequisite plants and CLI failed-receipt coverage.                                                                                                                   |
| Environment resolution and proof construction                   | Existing aggregate missing references/paths, overrides and presence-only proof retained; missing-reference, missing-path, fingerprint and alias collision plants.                                                                                                                      |
| `OutputScrubber.__init__`, `feed`, `finish`                     | Shared prefix tables, union of overlapping intervals and persistent mask flags; `secret-overlap-union`, `interrupted-prefix-fallback`, `secret-capture`.                                                                                                                               |
| `CaptureWriter.store`, `feed`, `finish`                         | Existing bounded masked persistence and raw memory retained; controller selects interruption at finalization; spool-privacy, raw-control, command and stage tail plants.                                                                                                               |
| `_command` argv and stdout/stderr EOF/finalization              | Refuse marked argv before launch; retain EOF tails until process status and cleanup; `command-metadata-before-launch`, `command-interrupted-eof`, EOF and tail plants.                                                                                                                 |
| `_command` spool reload, raw-control decoding and Git errors    | Keep masked observations and loaded hashes; raw data remains bounded memory; explicit decoding branch and separately masked Git stderr. Raw-control and fingerprint collision plants.                                                                                                  |
| Pipeline worker request, stage environment and raw forwarding   | Request holds names only; stage inheritance contract retained; raw forwarding remains pipes/memory; legacy-pipeline, scrubbing and secret-output plants. No identity or workspace changes.                                                                                             |
| Pipeline pumps, EOF, controller cleanup/join and finalization   | Pump records EOF without releasing buffered tails; controller finalizes only after joins and outcome; external-signal race first, pipeline-interrupted-eof, EOF and tail plants. Deadlines and signal policy retained.                                                                 |
| Shared observer and capture-error callers                       | Preserve primary error facts; inspect all positional, keyword and dynamic journal appends in both entry and core; capture-primary-cause and keyword observer-bypass plants.                                                                                                            |
| Journal append, deferred failure flush and response publication | Reject dynamic secret metadata before append. Deferred failures already originate in masked `failure_cause`; response fields contain guarded argv and masked causes. `journal-metadata-publication`.                                                                                   |
| Run preflight, begin, failed receipt, audit and printed path    | Refuse known execution paths before supervision; preflight refusals omit path/manifest facts and run no checks; printed path masked. Execution-path, manifest-publication and receipt-path-print plants.                                                                               |
| Fingerprint state and checkout/public proof guards              | Existing name-only refusals retained. Explicit manifest and verify-state cases added, with decoded byte/file privacy assertions. Secret-evidence and verify-fingerprint plants.                                                                                                        |
| Action execution and exceptions                                 | Spec environment retained, check overrides excluded; shared command capture/error path applies. Action-environment and legacy-action inheritance plants.                                                                                                                               |
| `failure_cause`, textual masking and exception payloads         | Use shared overlap-aware masker before error publication; only interrupted subprocess payloads mask uncertain suffixes. Error-secret-masking plant and exception controls.                                                                                                             |
| Load, fold, constructors and legacy receipts                    | Schema-1 fold and constructors retained; robust null-manifest discovery and outcome-first refusal. Released fixture uses sample paths and a projection rebuilt with the owned released 1.3.0 fold; original evidence outside the repository remains unchanged.                         |
| Verify CLI root, context, outcome and manifest guard            | Check outcome first, keep refusal formatting inside secret context, use selected root and reject current marked-value collisions; verify-root, exception-context, outcome-first, manifest and fingerprint plants.                                                                      |
| Rendering                                                       | Uses active masking and refuses current marked-value metadata collisions before rendering. Recorded output remains evidence; no commands run. Shared metadata and overlap controls cover the boundary.                                                                                 |
| Tests, artifact access and doubles                              | Guard artifact existence/shape, decode byte facts, exercise CLI, argv/stages/action inheritance and an independent suffix oracle. Pin both disposable helper paths; bind delegating fixture bodies to reviewed AST hashes; reject import aliases and uncontracted module replacements. |
| Plant manifest, patches, check/judge and preflight              | Rebuild all patches against current source; require each exact named selector, including EOF subtests. Preflight imports every loaded module, sources the Bash library, checks fixture contracts and runs every unchanged baseline in its copy.                                        |
| Makefile and test budget                                        | Pump fixture path is registered; remove unrelated behavior-only flag. Existing document budget retained.                                                                                                                                                                               |
| Plan, reference, changelog and generated mirrors                | Correct default-variable claims, root semantics, refusal schemas, metadata limits and test coverage; add 1.4.0 compatibility notes; regenerate mirrors.                                                                                                                                |

The initial new correction gate `candidate-8/gate/receipt.json` is failed
development evidence: the moved controller flush no longer reached the
thread-only error double, and complete diagnostic text received interrupted
suffix masking. The double now targets the actual regular spool regardless of
thread; complete error text uses complete-value masking. The subsequent
`candidate-9/gate/receipt.json` belongs to its recorded tree, before the final
argv guard and privacy assertions, and is not current-tree validation.

### Correction focused receipt

Receipt `candidate-10/gate/receipt.json` was verified against the clean tree at `0e4c64ccae3986a53e26c70a89f5b611bbeda9c6` in the same strict call that writes this record. The producing bundle is the owned released 1.3.0 bootstrap; the subject is owned candidate-10 1.4.0.

- `tests/checked_gate_environment_test.py`: exit `0`.
- `tests/checked_gate_test.py`: exit `0`.

The expanded plants are partitioned into committed manifests to fit the per-check wall-clock limit. The combined root manifest remains the catalog. Each partition has identical copied inputs and predicates, a disjoint contiguous slice of variants, and the compatibility control belongs to the final partition. The running preflight covers the unchanged union of these exact input files and cases. New partition records do not change copied production or test inputs. This is focused evidence for its recorded tree, not the final PR-tree gate.

### Fixture guard controls

Receipt `fixture-guards-gate-1/receipt.json`, produced by the owned candidate-10 1.4.0 bundle, was verified against the clean tree at `3c44e164ac91736391d51b201276e7f925b65552` in the same strict call as this record. The check accepts the copied fixtures, then parses deliberately invalid fixture text without executing it. Its named verdicts follow directly from the receipt:

```text
FIXTURE GUARD CONTROL: valid copied contracts accepted
FIXTURE GUARD ASSERTION: debug-trap
FIXTURE GUARD ASSERTION: bash-command
FIXTURE GUARD ASSERTION: artifact-open
FIXTURE GUARD ASSERTION: artifact-index
FIXTURE GUARD ASSERTION: aliased-mock
FIXTURE GUARD ASSERTION: return-value
FIXTURE GUARD ASSERTION: wrapper-return
FIXTURE GUARD ASSERTION: module-replacement
FIXTURE GUARD VERDICT: named invalid cases refused
```

The new autospec guard requires a real delegating side effect or the documented verification exception; autospec alone constrains arguments, not return values. The running preflight copy has unchanged production/test inputs and already loaded their modules. Before any formal plant, the gate reruns these exact current guard predicates against that copy and verifies every original baseline and input identity. No source or test fixture in the copy was changed.

### Scoped plant baseline correction

Preflight `plant-preflight-4` is incomplete and was cancelled before formal
plants. Its recorded owned driver is in `preflight-4-cancelled-driver.json`.
Both queued orchestration cells were cancelled before a plant attempt; the
first contained an unmeasured commit guard, and the second was withdrawn when
the static mutation audit found test-error paths. No plant result or clean
review state is claimed from that work.

The released extension-key refusal and an early execution-path refusal could
raise `ValueError` outside the tests' named assertions. The tests now convert
those specific unexpected API refusals into explicit failures, without
converting arbitrary exceptions into assertions. Each partition uses a
committed wrapper with a fixed set of test methods and both compatibility
controls. The same wrapper runs unchanged for its baseline, red and restored
phases. Preflight checks the partition union, loads the copied modules and
Bash libraries, then records each exact baseline argv and observed exit.
Its fresh copy is `plant-preflight-5`; results remain unverified until its
completion record and formal gate exist.

### Legacy opaque-metadata compatibility correction

Diagnostic `legacy-metadata-repro-1/gate/receipt.json` was verified against the clean tree at `72fa4834f4f0069cb31a16b12624f723f33a04a8` in the same strict call as this record. It runs the same copied legacy case against the owned released 1.3.0 bundle and candidate-10 1.4.0. The released control accepts unrelated secret-shaped metadata; the candidate reaches its named assertion because generic secret discovery activates that metadata.

| Reviewer label                                        | Own severity and impact                                                                                                                    | Take or record                                                                                                                                  | Review again                 |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| Independent audit, corroborated by diagnostic receipt | Important: a spec without environment fields can stop working because unrelated legacy extension metadata is interpreted as a declaration. | Take: activate secret handling only for opted-in specs; retain masked pre-validation refusals, inert metadata and legacy CLI receipt semantics. | Yes, compatibility behavior. |

This restores the approved compatibility contract. It introduces no receipt-format change; the released control still verifies its receipt. The declaration-key typo refusal remains for new runs. Copied preflight5 will be withdrawn because production and legacy controls need updating; no formal plant attempt has started. Counts and the interrupted-suffix recurrence stop remain unchanged.

Focused Scrut receipt `focused-scrut-gate-1/receipt.json`, produced by owned candidate-10, was also verified against that tree: check exit `0`. It is historical evidence after the compatibility correction, not a final-tree claim.

Native TOOLING reply `000005` explicitly offered the legacy warning choice.
That choice is required by the approved no-env compatibility contract: an
unknown environment-like key can be old metadata or a misspelled new field.
New runs warn by name and preserve inherited execution; opted-in specs reject
unknown keys. Secret-reference discovery masks invalid-spec refusals, but only
opt-in specs activate secret handling during execution. Legacy receipt CLI
verification/rendering keep their inert metadata interpretation. The legacy
controls exercise both opaque metadata and env-like old receipt extensions.

The observer guard retains literal capture-error detection for every receiver, including aliases, while also checking keyword and dynamic kinds on known journals. Its unused-emitter mutant uses an alias and a keyword kind, so broader coverage does not replace the original positional/literal protection. This is a test-only audit refinement; the producing candidate-11 plugin bytes are unchanged. The copied input must be refreshed before formal plants.
