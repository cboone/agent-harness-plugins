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
