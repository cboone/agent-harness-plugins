# Reviewer confirmation review

Frozen SHA: `10571af757a34c613c118cfd09f5250f627f31ab`. Small-change path; one Codex Nit round with code, tests and comments, gpt-6.1-sol, high, 872000; standalone read-only runs with stdin closed. Prompt hashes and preflight are in evidence/review/. Errors and types were inapplicable; simplify, structural review, trims and semgrep were replaced by the brief's small-change path. Initial scope preparation detected a concurrent manifest correction before any reviewer launched and was rerun. External startup excludes checkout instruction discovery; global configuration remains active.

Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/review-gate/receipt.json`.

| Finding                             | Reviewer label | Our severity                                    | Take or record | Review again             |
| ----------------------------------- | -------------- | ----------------------------------------------- | -------------- | ------------------------ |
| Clarify uncertain reviewer activity | suggestion     | Nit: prose clarity or missing contract coverage | Take           | No: prose and tests only |
| Cover conditional Copilot reporting | suggestion     | Nit: prose clarity or missing contract coverage | Take           | No: prose and tests only |

End state: ended: fixes changed no behavior. No design calls or recurrence.

Plant fixtures cover old Codex wording, old Copilot wording and an unrelated wording control. The Codex variant retains its conditional sentence to exercise the prohibition independently. Evidence and the generated plant ledger are external; earlier plants-gate failed its expected-exit contract and refused publication. Final tree-bound evidence belongs to `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/final-gate/receipt.json`.

Helpers are owned unchanged snapshots outside the checkout:

- `plant-defects` 1.3.0: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/plant-defects`; manifest SHA-256 `4835a585c07d9770d608a95f190e81e2127d34ae7ecd809a8ce8a4385f3bbad2`.
- `review-pr-with-codex` 2.3.5: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/review-pr-with-codex`; manifest SHA-256 `86965afb1c15cbe7cf3b42aaf7bd5bad92c409a86b15030bbdaefac9a3e5454a`.

## Full-order escalation and recurrence stop

The total diff including retained process artifacts exceeded the brief's small-change limit, so the full order applies. The focused Nit round above keeps its count. Structural Nit reviewed frozen SHA `4520073c0c6f5857e87379a074869f21e40fd48f` using review-anti-patterns and report-only simplify, gpt-6.1-sol, high, 872000. Simplify completed reuse, simplification, efficiency and altitude inline without editing. Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/structural-gate/receipt.json`. The previous lint/validation/version gate is `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/lint-gate/receipt.json`; it does not replace the final full-suite gate.

| Finding                                                                                 | Reviewer label | Our severity                                                                                       | Take or record                        | Review again                                         |
| --------------------------------------------------------------------------------------- | -------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------- | ---------------------------------------------------- |
| Unconditional Copilot review promise remains in the plugin README and bootstrap summary | nit            | Nit: sibling documentation retained a pre-existing promise that conflicts with corrected reporting | Pending conductor's scope/design call | Stopped: recurring unqualified reviewer-status claim |

End state: stopped: recurring defect. This repeats the unqualified reviewer-status class addressed by the focused comments finding. No new structural fix has been applied. The proposed closure audits the whole diff and every touched file, lists every checked site whether changed or unchanged, expands to the README and bootstrap consumer if approved, and plants at every changed site. Tests and negative plant fixtures deliberately contain the old claims and must remain distinguishable from user-facing promises.

Current-tree plants, trims, baseline Semgrep, final lint, tidy, the heavy-locked full suite, final version check, push, PR and CI remain unrun. Earlier plant evidence belongs to an earlier tree. No push, tag, release, live cache edit or issue closure occurred.

## Approved class closure

TOOLING approved the exhaustive audit and bootstrap scope extension in mailbox sequence 000001, native message 1eca3128-f0b5-4ec6-85b7-009c05180812. The class is any promise of review or reviewer activity that repository inspection cannot confirm, Copilot included. The structural Nit and focused Nit counts persist. The sibling finding is taken; no design or installation behavior changes. These prose/test corrections require no further round under the advancement rule. Structural end state after closure: ended: fixes changed no behavior.

The whole diff and complete contents of every touched file were checked, together with both repeated-report consumers. The external `evidence/class-audit.json` inventories every matched line; the table records every checked file, including unchanged sites within it.

| File                                                                                                | Sites checked and disposition                                                                                                                                                                                                                                                                       |
| --------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/2026-11-07-reviewer-confirmation-plants.json` | Explicit test inputs and expected assertion results, not reviewer availability. Every changed claim site has a variant.                                                                                                                                                                             |
| `dist/codex/plugins/bootstrap-project/.claude-plugin/plugin.json`                                   | Generated source mirror; capability and qualification sites inherit canonical audit; rebuilt, no direct edit.                                                                                                                                                                                       |
| `dist/codex/plugins/bootstrap-project/skills/bootstrap-project/SKILL.md`                            | Generated source mirror; capability and qualification sites inherit canonical audit; rebuilt, no direct edit.                                                                                                                                                                                       |
| `dist/codex/plugins/set-up-review-config/.claude-plugin/plugin.json`                                | Generated source mirror; capability and qualification sites inherit canonical audit; rebuilt, no direct edit.                                                                                                                                                                                       |
| `dist/codex/plugins/set-up-review-config/README.md`                                                 | Generated source mirror; capability and qualification sites inherit canonical audit; rebuilt, no direct edit.                                                                                                                                                                                       |
| `dist/codex/plugins/set-up-review-config/skills/set-up-review-config/SKILL.md`                      | Generated source mirror; capability and qualification sites inherit canonical audit; rebuilt, no direct edit.                                                                                                                                                                                       |
| `docs/plans/todo/2026-11-07-reviewer-confirmation.md`                                               | Plan or historical review evidence, qualified by phase and receipts; no product-level promise of reviewer activation.                                                                                                                                                                               |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/absent-workflow-disabled.patch`               | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/bootstrap-review-promise.patch`               | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/check.sh`                                     | Runs instruction-contract assertions, not reviewers. No activation claim.                                                                                                                                                                                                                           |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/codex-activation-overclaim.patch`             | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/copilot-activation-overclaim.patch`           | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/instruction-files-overclaim.patch`            | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/old-codex-wording.patch`                      | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/old-copilot-wording.patch`                    | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/readme-review-promise.patch`                  | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/report-partitions-omitted.patch`              | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/wording-control.patch`                        | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation-plants/workflow-inspection-omitted.patch`            | Intentional negative claim in an isolated plant, or unchanged wording control; never an operational reviewer status.                                                                                                                                                                                |
| `docs/reviews/2026-11-07-reviewer-confirmation.md`                                                  | Plan or historical review evidence, qualified by phase and receipts; no product-level promise of reviewer activation.                                                                                                                                                                               |
| `plugins/bootstrap-project/.claude-plugin/plugin.json`                                              | Metadata and descriptions name supported configuration capability; versions patched. No claim that review ran.                                                                                                                                                                                      |
| `plugins/bootstrap-project/skills/bootstrap-project/SKILL.md`                                       | Dependencies, infrastructure table, overlap rules and execution list checked unchanged: installed configuration only. Summary promise changed; bootstrap-review-promise plant. Remaining summary steps concern user actions, not autonomous reviewers.                                              |
| `plugins/set-up-review-config/.claude-plugin/plugin.json`                                           | Metadata and descriptions name supported configuration capability; versions patched. No claim that review ran.                                                                                                                                                                                      |
| `plugins/set-up-review-config/README.md`                                                            | Description and What It Does describe reader formats and configuration capability, not activation. Requirements, examples, permissions and links checked unchanged. Usage promise changed; readme-review-promise plant.                                                                             |
| `plugins/set-up-review-config/skills/set-up-review-config/SKILL.md`                                 | Overview/table describe supported readers. All managed-content rules, workflow steps 1 through 8 and errors checked. Step 1 and step 8 status boundaries qualified; plants map each changed claim. AGENTS opt-out, install steps and CI/pinning behavior remain installation/capability statements. |
| `tests/scrut/review-config-reporting.md`                                                            | All headings and assertions checked; qualified statuses required, old promises prohibited. Old text occurs only as a negative assertion.                                                                                                                                                            |

Changed status sites and their plants: workflow inspection (`workflow-inspection-omitted`), missing workflow (`absent-workflow-disabled`), report partitions (`report-partitions-omitted`), Codex external status (`codex-activation-overclaim`), Copilot installed status (`copilot-activation-overclaim`), uncertain activity (`instruction-files-overclaim`), conditional Codex findings (`old-codex-wording`), conditional Copilot reading (`old-copilot-wording`), README usage (`readme-review-promise`) and bootstrap summary (`bootstrap-review-promise`). Each is guarded by the corresponding instruction contract. Intentional old promises in negative assertions and patches are retained; the wording control changes an unrelated heading.

The canonical manifest descriptions and overview reader tables describe supported formats, not confirmed activation, and remain unchanged. Bootstrap's infrastructure detection says review configuration exists, not that a reviewer runs. All three installation surfaces and the AGENTS.md opt-out remain intact. No new reviewer-activation network or gh call was added.

## Closure checks and finalization

The per-site plant and control checks are recorded in `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/plants-gate-3/receipt.json`. Generated plant evidence follows.

<!-- checked-plants:start -->

## Verified plants and controls

plant old-codex-wording: named assertion reached; red exit 50; restored; green exit 0.

plant old-copilot-wording: named assertion reached; red exit 50; restored; green exit 0.

plant workflow-inspection-omitted: named assertion reached; red exit 50; restored; green exit 0.

plant absent-workflow-disabled: named assertion reached; red exit 50; restored; green exit 0.

plant codex-activation-overclaim: named assertion reached; red exit 50; restored; green exit 0.

plant copilot-activation-overclaim: named assertion reached; red exit 50; restored; green exit 0.

plant instruction-files-overclaim: named assertion reached; red exit 50; restored; green exit 0.

plant report-partitions-omitted: named assertion reached; red exit 50; restored; green exit 0.

plant readme-review-promise: named assertion reached; red exit 50; restored; green exit 0.

plant bootstrap-review-promise: named assertion reached; red exit 50; restored; green exit 0.

control wording-control: green control verified; control exit 0; restored; green exit 0.

Evidence: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/plant-run-3/results.json`.

<!-- checked-plants:end -->

Trims ran once through read-only Codex, gpt-6.1-sol, low, 872000, at the class-closure SHA. Both replies proposed no changes and reported no declined proposals, flags or cut material. Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/trims-gate/receipt.json`.

Baseline Semgrep ran in a disposable shared clone with `SEMGREP_REPO_NAME=cboone/agent-harness-plugins`, config auto, two jobs and the actual merge base. Its parsed JSON reported no findings or errors, including no PartialParsing. Exact scanned paths are retained externally. Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/semgrep-gate/receipt.json`.

Full-order counts: structural Nit (recurrence resolved through the approved exhaustive class audit; ended: fixes changed no behavior); focused Nit (ended: fixes changed no behavior); trims once. No Important or Critical finding was downgraded. No hooks or hook-invoked scripts changed. Final tree-bound suite, lint, build, versions, baseline scan and plant evidence will be recorded at `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/final-gate/receipt.json`; that receipt, not these earlier-tree checks, gates publication.

## Final suite inventory integration

The first final gate refused publication. Its complete receipt is `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/final-gate/receipt.json`; the suite command recorded exit 2. The captured output names `test_existing_manifest_normal_verdicts_are_preserved`: the compatibility fixture did not yet cover this branch's new root plant manifest. The suite inventory guard and runner behavior remain unchanged.

Added captured baseline, named red and restored-green Scrut results from `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/plant-final-run/results.json` to `tests/data/checked-verdict-compatibility.json`, with each verdict computed by the owned unchanged runner. The whole fixture was checked for the recurrence class: manifest paths, expected matchers and captured source text are replay data, not product reviewer-status promises. Every earlier row remains intact. This is test-data integration, so review counts stay unchanged. A fresh complete final gate is required; the failed aggregate receipt cannot authorize publication.

The corrected compatibility integration check is recorded at `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/compatibility-gate-2/receipt.json`. Its earlier focused launch at `compatibility-gate/receipt.json` was refused before test execution because the caller limit was below the existing document limit; only the caller allocation changed. The next complete publication gate is `/Users/ctm/.local/state/codex-mailboxes/tooling/501-review-config-enabled-check/evidence/final-gate-2/receipt.json`.
