# Review of checked-plant assertion evidence

Issue cboone/agent-harness-plugins#823. Fixed base `1463d12dc1d4ca32a46f7c2e921936cd79b7787b`.
Plant-defects moves from `1.4.0` to `1.5.0`.

## Regression evidence

| Case                                                | 1.4.0 runner                         | Candidate                                                    |
| --------------------------------------------------- | ------------------------------------ | ------------------------------------------------------------ |
| Neighbouring variants supply every marker           | Acceptance regression detected       | Manifest refused before baseline                             |
| Selected unittest node errors before assertion      | Acceptance regression detected       | Red verdict refused and restoration confirmed                |
| A neighbouring pytest parameter supplies the marker | Acceptance regression detected       | Red verdict refused and restoration confirmed                |
| One variant's markers are a subset of another's     | Acceptance regression detected       | Manifest refused before baseline                             |
| Correct pytest and unittest nodes                   | Intended unittest assertion credited | Both credited and rendered. Altered unittest receipt refused |

The named-node checks keep the existing exit-code and output predicates. The exact
test must report an assertion failure and its own block must contain a literal
unique within the manifest. The fixture also checks that a shared marker inside
the block cannot substitute for a unique marker outside it.

## Manifest migration

The migration notes and line references describe the reviewed revisions.
The [load-timeout plant record](2026-11-05-733-load-timeouts-plants.json),
[verdict compatibility plant record](2026-11-24-779-verdicts-plants.json) and
[shared runner plant record](2026-11-30-shared-review-runner-plants.json) are now historical.

- `2026-11-05-733-load-timeouts-plants.json`. Assertion details from retained
  final-9 receipts and detector diagnostics distinguish individual failures.
- `2026-11-07-reviewer-confirmation-plants.json`. Existing Scrut assertions use
  distinct case headings for the reporting claims they check.
- `2026-11-24-779-inventory-plants.json`. The inventory test identifies absent
  files, invalid JSON and manifests missing required keys.
- `2026-11-24-779-verdicts-plants.json`. The compatibility assertion identifies
  missing and forbidden literals.
- `2026-11-30-738-codex-aspects-plants.json`. The fixture distinguishes an
  unexpected success exit from an unreverted worktree edit.
- `2026-11-30-shared-review-runner-plants.json`. Runner and Codex-stub
  diagnostics distinguish four causes behind one fixture failure heading.
- `2026-12-02-q5-codex-defaults-plants.json`. The Codex stub identifies the
  unexpected option passed by the launcher.
- `review-validity-policy-plants.json`. The validator identifies the shell
  comparison form that violated the policy.

All 17 discovered manifests passed validation in the candidate. Historical
patches were checked separately for applicability. Five touched load-timeout
patches and four shared-runner patches already failed to apply at the fixed
base. Their historical receipts or original source contexts constrain the
updated markers. The local focused suite runs the current Scrut fixtures.

## Structural review

### Nit round

Read-only Codex anti-patterns and all four cleanup aspects completed on
`5328717d`. The anti-patterns runner's reply and receipt hashes passed direct
verification. Its standalone verification mode refused that profile.

- **Important, taken.** The reviewer-confirmation baseline count followed the
  original Scrut grouping. Updated it from 10 to 13 cases.
- **Important, taken.** Pytest captured output could supply a marker. The
  matcher confines the assertion check to the traceback before captured
  sections.
- **Important, taken.** Tests in different files can share a traceback heading.
  The matcher associates traceback blocks with the full node IDs in the
  corresponding failure summary.
- **Important, taken.** Pytest can omit a long node's exception text from the
  short summary. Read the assertion diagnostic from the failure block and
  accept narrow reporter separators.
- **Important, taken.** Concatenating stdout and stderr could construct a
  unique literal. Require one unique literal to appear inside a single stream.
- **Suggestion, recorded.** The reviewer rated unknown red keys Important
  because a misspelling can omit node matching. Unknown keys preserve their
  prior behavior, and the requested field remains optional. Strict key
  checking would introduce a separate manifest compatibility change.
- **Release decision, recorded.** The reviewer rated the minor bump Important.
  The change follows the requested `1.5.0` release and documents mandatory
  migration for shared-only evidence.

The cleanup review found opportunities to avoid duplicate reads and repeated
conditions. The updates read the two-variant test input once, compute the
compatibility diagnostic only on a mismatch, iterate unittest matches before
extracting blocks, and share the pytest node comparison. Passing the validated
marker set into both red paths keeps its provenance explicit. The inventory
diagnostic rereads only already-missing entries, preserving the discovery
helper's interface. README and skill examples are part of the requested
contract. The overlap fixture deliberately emits shared evidence to show that
the old runner could credit the first variant.

Three added regressions failed against `5328717d`. The candidate run passed
nine selected cases, including those three and both framework controls.

### Important round 1

The anti-patterns review and all four cleanup aspects completed on `4a801d24`.
The anti-patterns receipt hashes and schema passed verification. Its three
findings are Important by impact.

- An earlier chained exception can supply a unique literal for a later
  assertion failure. Both framework parsers classify the final exception
  and search a larger block. The runner and renderer can both credit it.
- Captured pytest output can contain a banner that resembles a failure heading.
  The parser counts headings before cutting off captured sections, so a genuine
  assertion with the right marker can be refused.
- The default unittest runner can print a test description between the node
  heading and the separator. The parser requires the separator immediately
  after the heading and rejects a genuine assertion in this form.

**End state: stopped: recurring defect.** The first two findings recur in the
same mechanism addressed in the Nit round. Text outside the named assertion
affects the assertion verdict. This round retains all three findings for the
class decision. The decision covers failure report boundaries and exact final
assertion evidence for both frameworks, during execution and receipt rendering.

The cleanup aspects returned suggestions about parser structure and allocations,
test setup duplication and existing diagnostic helpers. The recurring-defect
stop leaves these suggestions for the class decision. Structural rounds used
one Nit and one Important slot. The focused code review and trim rounds did
not start.

## Check state at stop

The eight migrations passed the 17-manifest load check on the implementation
tree before the structural fixes. The targeted tests and historical receipts
above record preliminary evidence. The shared lock was still occupied when the
recurrence was confirmed, and this run's queued archive replay and build were
withdrawn, exit 143. Canonical plant-defects is `1.5.0`; the generated mirror
remains at `1.4.0`. The build, final version check, lint, validation and
final-head focused Scrut and Python checks remain pending. The declared
`checks` step has not started. The full suite remains reserved for TOOLING.

## Run b class decision

TOOLING removed reporter-text attribution from both execution and receipt
verification. These paths share the same literal-output predicate. Manifest
validation still requires at least one exclusive literal per variant, which
also rejects identical and subset evidence. The eight manifest migrations
above remain in scope.

The current manifest names one shared Bash check script. The runner lacks a
per-variant command interface that can enforce single-node selection.
Version `1.5.0` omits `red.node`. TOOLING can file the follow-up for
per-variant argv with pytest and unittest node selection. A crash before an
assertion in the same test can still receive credit if the output contains
the expected evidence. Checks can select a single node in their scripts.

The class audit covers the runner constants, node validation, both reporter
parsers, the shared red predicate, and its callers during execution and receipt
verification. The old parser fixtures are removed. The neighbouring-marker,
subset and shared unittest subtest fixtures check refusal before baseline.
The two-variant control checks red credit, restoration, green and rendering.
The split-stream fixture guards the single-stream unique literal requirement.
The README, skill and runner reference describe the manifest contract checked
by these fixtures. The crash limitation is documented above and in all three
user-facing descriptions.

### Run b regression results

Each detector ran alone with the fixed-base `1.4.0` runner, then with the
candidate. Exit 1 on legacy means the detector caught a contract violation.
Candidate exit 0 shows the expected behavior.

- Neighbouring evidence, exit 1 then exit 0. The legacy runner reached baseline
  with overlapping evidence. The candidate refused at manifest validation.
- Subset evidence, exit 1 then exit 0. The legacy runner reached baseline with
  the subset. The candidate refused at manifest validation.
- Shared parameterized message, exit 1 then exit 0. The legacy runner gave
  credit when the first unittest subtest raised before its assertion and the
  second supplied the shared message. The candidate refused the identical
  literals at manifest validation.
- Split-stream literal, exit 1 then exit 0. The legacy runner gave credit using
  the join between stdout and stderr. The candidate refused the red verdict.
- Correct evidence control, exit 0 on both. Both variants were credited,
  restored and rendered.

The preparatory `make build` exited 0. Both canonical and generated
plant-defects manifests report `1.5.0`.

### Important round 2

Read-only anti-patterns and all four cleanup aspects completed on `a9d3cf0c`.
The anti-patterns reply passed its schema and all receipt hash checks. All four
cleanup receipts passed the aspect runner's verification.

- **Reviewer Important, classified Important, parked.** Exact equality
  identifies a literal as unique at manifest validation. Runtime and receipt
  verification match substrings. In `2026-12-02-q5-codex-defaults-plants.json`,
  each of `anti-exec-handoff` and `anti-native-handoff` contains the
  corresponding shorter variant's marker and satisfies its remaining
  predicates. Direct calls to the runner's red predicate accepted both sample
  handoff outputs as the corresponding shorter variants after the actual
  manifest passed validation. This is another way for a neighbouring variant's
  evidence to receive credit. It recurs after the overlap and receipt binding
  fixes. TOOLING owns the next class decision.
- **Reviewer Important, classified Important, parked.** The red result and
  generated ledger and status claim `named assertion reached`. The matcher
  establishes a failing exit with matching text. An earlier crash can provide
  that text, so the status overstates what the check verified. Record the
  mismatch with the known limitation in the release scope.
- **Reviewer suggestions, classified Nit, recorded.** Cleanup proposed shared
  second-patch setup and refusal assertions, a direct shell fixture for the
  two-variant control, combined comparison classification and labeling, fewer
  literal scans, deferred timeout-diagnostic allocation, and a single value
  carrying the red expectation and its unique literals. These did not warrant
  changes at the active threshold and the recurrence stopped edits.

**End state: stopped: recurring defect.** Structural counts are one Nit and
two Important rounds. The focused code review and trims remain pending.

### Run b focused check receipts

The first declared check attempt ran on `5b63fb32`. Build, mirror comparison,
lint, validation, version checks, all 17 manifest loads and the final tree check
each exited 0. Of 74 individual Scrut documents, 73 exited 0. The
`checked-plant.md` document exited 2 because the snapshot expected 78 tests.
Its Python behavior suite passed all 77 tests. The separate guards exercise
the case that the behavior runner excludes. Signed commit `a9d3cf0c` corrects
the snapshot.

The review ran after the first focused pass while the corrected-head rerun
waited for the lock. The recurrence stopped the rerun while queued, exit 143.
No focused checks ran on the corrected head. The first-attempt exits and the
stopped rerun receipt are retained in the run directory. The full
`make test-all` remains with TOOLING pending the class decision.

## Run c substring containment audit

CONDUCTOR approved one relation for manifest validation, verdicts and reports.
Each variant still needs at least one literal of its own. A literal is shared when it
contains another variant's literal or appears within one. The red verdict
checks the declared failing exit, required output, excluded output and the
presence of at least one own literal within a single stream. Per-variant test
node selection is deferred to cboone/agent-harness-plugins#826.

### Sites

The search covered the fixed-base diff and full text of every touched file,
including the generated mirror. The sites below describe changes from
`c5fc483e` unless labeled as carried from earlier runs.

- `plugins/plant-defects/scripts/checked-plant:27`, `:201`, `:202` and
  `:325` changed. The successful red reason describes output evidence. The
  refusal describes the red output verdict. Rendering uses the reason for
  the verified outcome instead of publishing arbitrary receipt prose.
- `plugins/plant-defects/scripts/checked-plant:73` remains the manifest
  validation entry to `unique_evidence`. Lines 76 and 91 changed to use one
  directional substring predicate and test both directions between variants.
  Lines 96 and 97 still require one own literal and name all conflicting
  neighbours on refusal.
- `plugins/plant-defects/scripts/checked-plant:101` and `:106` retain exit and
  string shape checks. These validate input types, independent of evidence
  attribution.
- `plugins/plant-defects/scripts/checked-plant:161`, `:164`, `:165` and
  `:168` changed. Combined-output required and excluded predicates and
  single-stream own evidence all use `contains_literal`. Joining the streams
  for general predicates continues to support existing manifests.
- `plugins/plant-defects/scripts/checked-plant:190`, `:205`, `:219` and
  `:305` retain the baseline, control, restored and receipt verdict callers.
  The green control's success reason at line 206 moves to the shared text
  table with the same label. The ledger and status at lines 328 and 338 share
  one set of sentences from the rechecked rows.
- `2026-12-02-q5-codex-defaults-plants.json:142`, `:151`, `:160` and
  `:169` changed to include each full diagnostic line ending. The producer at
  `tests/scrut/codex-override-instructions.md:13` already emits that newline.
- `tests/checked_plant_test.py:132`, `:252`, `:273`, `:330`, `:365`,
  `:410` and `:1371` changed. They cover independent literals, both containment
  directions, red receipt and publication wording, preserved substring
  matching and refusal wording. The exact source comparison in
  `tests/data/checked-main-verdict.json:3` now pins only expectation validation.
  The behavior check at `tests/checked_plant_test.py:1379` still compares
  normal verdicts with the fixed-base samples and independently prints missing
  or forbidden strings on a mismatch.
- `tests/checked_plant_test.py:222`, `:239`, `:288` and `:321` retain
  the equality, subset, parameter-message and split-stream checks.
  `tests/scrut/checked-plant.md:11` updates the behavior suite count.
- `tests/checked_plant_test.py:1716` and `:1737` update the active
  skip-evidence and forbidden-output plant anchors for the common predicate.
  The legacy-exit plant at
  `docs/reviews/2026-11-24-compat-split/changed-legacy-verdict.patch:8`
  uses the current surrounding matcher line. The 733 archive still selects
  `test_verdict_code_matches_main` by its existing name.
- `plugins/plant-defects/README.md:24`, `:33`,
  `plugins/plant-defects/skills/plant-defects/SKILL.md:66`,
  `plugins/plant-defects/skills/plant-defects/references/checked-runner.md:55`,
  `:63` and `plugins/plant-defects/CHANGELOG.md:5` changed to describe the
  checked exit and output. The generated files under
  `dist/codex/plugins/plant-defects/` mirror those canonical lines and the
  runner and have no independent comparison.

Carried evidence inputs and producers were checked against the new relation.
The manifest migration sites below are unchanged from run b except for the
four handoff markers above. Markers are data and are checked by the shared
matcher when these manifests load or run.

- `2026-11-05-733-load-timeouts-plants.json:16`, `:25`, `:34`, `:52`,
  `:61`, `:79`, `:88`, `:97`, `:106`, `:115`, `:124`, `:133`,
  `:151`, `:160`, `:169`, `:178`, `:196`, `:214`, `:223`,
  `:232`, `:241`, `:250`, `:259`, `:313`, `:331`, `:340`,
  `:376`, `:385` and `:394` use detector-specific diagnostics alongside
  shared test names and progress markers.
- `2026-11-07-reviewer-confirmation-plants.json:7`, `:16`, `:70` and
  `:79` use the current case count and individual case names from
  `tests/scrut/review-config-reporting.md:65`, `:69`, `:90`, `:96` and
  `:105`.
- `2026-11-24-779-inventory-plants.json:35`, `:44` and `:53` use the
  diagnostic alternatives produced by `tests/checked_plant_inventory_test.py:29`.
- `2026-11-24-779-verdicts-plants.json:98` and `:107` use the independent
  missing and forbidden diagnostic branches in the compatibility test.
- `2026-11-30-738-codex-aspects-plants.json:170` and `:179` use the
  individual failure strings produced by
  `tests/fixtures/check-aspect-boundaries:20`, `:219` and `:220`.
- `2026-11-30-shared-review-runner-plants.json:35`, `:188`, `:323` and
  `:386` distinguish four failures that share one fixture heading.
- `2026-12-02-q5-codex-defaults-plants.json:493`, `:511` and `:529`
  distinguish Codex arguments printed by the stub at
  `tests/fixtures/anti-patterns-codex-stub:67`.
- `review-validity-policy-plants.json:34` and `:52` distinguish validation
  messages emitted by `bin/check-review-validity.py:135`.
- `tests/checked_timeout_budget_test.py:525` and `:691` still emit the
  source and assertion string diagnostics the manifests above consume. Its
  assertion text scan is an independent authoring guard for excluded tokens.
  `tests/fingerprint_load_test.py:440` is a cleanup failure stub that
  accepts the real call signature and supplies a failure reason.

### Claim coverage

- **Manifest strings and both containment directions.** The handoff test
  models the exec and native labels and reverses their order. The exact
  overlap, subset and parameter fixtures cover equal or reused literals.
  The two-variant control shows shared progress text can supplement an own
  literal. The example in the README and skill is a candidate own literal
  under these same rules.
- **Expected failing exit, required strings and exclusions.** The literal
  verdict test exercises success, absent required text, forbidden text, a
  mismatched exit and absent own evidence. The split-stream test shows an
  own literal assembled only by joining the streams cannot earn credit.
  The render refusal test verifies the same boundary and exact exit on
  saved output.
- **Red status and crash limitation.** The receipt wording test supplies
  matching output, then exits via a pre-assertion `RuntimeError`. It
  checks the recorded reason and both rendered destinations, including
  replacement of unverified receipt prose. The two-variant control
  verifies the displayed red exit, restored inputs and green exit.
- **Green, controls and publication.** The two-variant control exercises
  baseline, restoration and green using the restored inputs.
  `test_green_controls_are_separate_and_checked` covers the green-only
  outcome. `test_broken_variant_blocks_records_and_marks_unrun`,
  `test_render_rejects_incomplete_or_failed_rows` and
  `test_stale_inputs_refused` check failure and publication boundaries.
  Selection in the shared check script and independent confirmation of
  assertion execution are operator instructions.

### Parent comparison

- The handoff detector exited 1 on `c5fc483e` and 0 with the candidate. The
  parent reached the baseline despite the overlap.
- The wording detector exited 1 on `c5fc483e` and 0 with the candidate. The
  parent reason claimed assertion execution after the synthetic crash.
- The independent two-variant control and literal verdict compatibility test
  both exited 0 on the parent and the candidate.

### Checked defect results

Each plant ran its detector on an isolated candidate copy, then on that copy
with one change applied. The runner captured baseline 0, detector 1 under the
patch, and restored detector 0 for each case. The generated ledgers and status
lines are alongside the receipts in the run directory.

- `literal-equality`, `missing-required-output`, `ignored-excluded-output`
  and `uncredited-evidence` exercise the literal verdict test.
- `containment-forward-only` and `containment-reverse-only` exercise the
  handoff detector on opposite orderings of the exec and native pairs.
- `joined-owned-evidence` exercises the single-stream boundary.
- `assertion-credit-claim`, `assertion-refusal-claim` and
  `render-receipt-claim` exercise red evidence wording in the run result,
  refusal and generated records.

### Focused check repair

The first declared attempt on `eed935aa` exited 1. The two guard documents
for skip and forbidden output and the timeout budget document exited 2.
Their fixture and syntax checks found mutation anchors for the previous
matcher shape. The timeout budget inventory also follows the legacy
verdict test name in the 733 archive. The anchor changes and restored
selector preserve those checks. The first attempt's other 71 documents,
handoff replay, build, mirror, lint, validation, version checks, manifest
loads and tree check exited 0.

### Completed focused rerun

The declared `checks` step on `6e688af6` exited 0. Build, mirror comparison,
lint, validation, version checks, all 17 manifest loads, both archive
replays and the final tree check exited 0. All 74 Scrut documents ran
individually and exited 0. The `checked-plant.md` snapshot matched the
80-test Python suite. Both repaired guards and the timeout budget document
passed. The full `make test-all` remains with TOOLING.

### Critical round 1

All four cleanup aspects completed with exit 0 on `6e688af6`. The first
anti-patterns launch exited 2 at preflight because its prompt lacked the
full head SHA. The retry exited 0 and its complete reply passed schema and
receipt hash verification on the same head. The first launch ran no reviewer
and did not consume a round.

- **Reviewer Important, classified Important, parked.** The manifest
  check at `plugins/plant-defects/scripts/checked-plant:91` compares
  individual literals. Two literals in another variant's output can
  overlap and together supply the first variant's literal. For example
  `B: left` and `right B` can jointly supply `left right` on a single
  line. The red execution check at line 201 and receipt check at line 305
  would both credit the first variant. This recurs in the neighbouring
  evidence mechanism.
- **Reviewer Important, classified Important, parked.** The receipt path
  at `plugins/plant-defects/scripts/checked-plant:305` accepts output
  arrays because the step validation at
  `plugins/plant-defects/scripts/checked_core.py:620` checks completion
  flags only. At lines 77 and 162 of the runner, this changes the
  evidence relation to list membership. Required literals can be present
  as elements while excluded substrings inside other elements go
  undetected. Execution decodes its output as text. This difference
  affects red, baseline, restored green and green control receipt checks.

Source tracing confirmed both findings. The review identified incorrect
local plant credit as the impact. The cleanup aspects suggested consolidating
outcome mapping, expectation data and shell comparison labels, reducing
pair scans and diagnostic allocations, inlining the shared predicate, and
simplifying fixture setup and assertions. These suggestions are Nit and
remain recorded. The shared predicate implements the approved contract.

**End state: stopped: recurring defect.** Counts are one Nit round, two
Important rounds and one Critical round. The third recurrence halts the
workstream. The focused review and trim passes did not start.

## Run d release scope

The December 12 decision keeps the shared substring matcher, the refusal of
duplicate, contained or overlapping evidence when a variant lacks an own
marker, and status wording limited to the checked exit and output.

- Neighbouring markers can jointly supply a third variant's evidence.
- Receipt rendering uses list membership when receipt output is a list.
  Execution uses substring matching on text.

Both cases are deferred to
[issue #826](https://github.com/cboone/agent-harness-plugins/issues/826),
which also tracks per-variant node selection. The README records both limits.

### Critical round 2

One read-only Codex source review completed at `e8982580` against
`origin/main` at `1463d12d`. It reconfirmed the two deferred paths and found
incorrect local plant credit or records, below the Critical threshold. The
completion event and the reviewed base and head were verified. The generated
mirror was excluded from source review and is checked by the build and validation.

**End state: clean at Critical.** Cumulative counts are one Nit, two Important
and two Critical rounds. No behavioral changes followed this round.
