# Worktree claim gitignore review

Frozen head: `3bb080cdf5c5ad315ae7501e7b7ea558bca2202e`. Small-change Nit round through
`review-pr-with-codex`: standalone read-only `code` and `comments` aspects,
`gpt-6.1-sol`, high effort, context window 872000. Inputs existed before launch;
the same strict call checked their hashes and frozen head before running the
skill's documented invocation with stdin closed. No additional flags were added.

Execution and scope receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/review-gate/receipt.json`.
Record receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/review-record-gate/receipt.json`.
Code findings: 1. Comments findings: 0.
The execution gate validates aspect completion and unchanged scope; it does not
claim the findings are clean.

## Approved design decision

- Reviewer's label: `important`.
- Reviewer's finding: Uncited: Exact-match ignore rules leave claim artifacts committable.
- Our severity: Important. The exact filename and `.claude/*.local.json`
  leave the lock owner and temporary claim siblings committable. This can put
  machine-local claim state into later commits. The existing workmux skills
  explicitly require prefix coverage for this reason.
- Take or record: take. TOOLING approved prefix coverage in native message
  `b7dd59a5-771f-48b7-ab6e-d63476469b12`, opening the restart gate. The brief
  contained the error: its exact filename was too narrow. Keep a separate claim
  rule ending in `*`; accept an existing glob only with sibling coverage.
  Add a test over actual helper artifacts and plant the original narrow rule.
- Review again: the approved coverage change will alter skill behavior; run
  the full local review order. The completed small-change round counts as the
  focused loop's Nit round. No later round has run.

Evidence: `plugins/workmux/skills/create-worktree/SKILL.md` and
`plugins/workmux/skills/start-issue/SKILL.md` require the trailing `*`.
`plugins/workmux/scripts/manage-resource-claims` creates the `.lock/owner` and
`.XXXXXX` siblings. Recommendation: retain separate settings and claim rules,
but use `.claude/worktree-resources.local.json*` for claims and require sibling
coverage when assessing an existing `.claude/*.local.json` rule.

## Scope and remaining gates

Errors and types were omitted because neither error handling nor types changed.
Tests were omitted because this is a documentation-only skill change.
Simplify was omitted on the brief's small-change path. The baseline semgrep and
trim steps were replaced by this small-change round; the Important finding now
requires the full order after the design decision. The initial round added no tests or plants. The approved fix now adds a
regression over actual helper artifacts, with a filename-only plant and a
comment-only green control. Their execution is unverified pending the gate.
Final lint, full suite, version validation, tidy, push, ready PR and CI remain
unverified. The Markdown audit work must merge before signed-main integration
and the next patch version selection. No tags or live configuration changes.

## Owned helpers

- `plant-defects` 1.3.0: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/helpers/plant-defects`; manifest SHA-256 `2a3101fb26cfcf79b4481799918f2233bf9fe419b0993ca0f9c44054f228054a`.
- `review-pr-with-codex` 2.3.5: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/helpers/review-pr-with-codex`; manifest SHA-256 `25c1572e9c6650fe9b43d0c56fd9c3f171396130f0c873592c94d5196a05a9e1`.

## Focused Important round one

Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/focused-gate/receipt.json`. Structural review was clean at Nit
through `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/structural-gate/receipt.json`.

- Reviewer: `important`. Uncited: Register the Python fixture in the validation policy.
  Our severity: Important. Take: yes, within the approved regression scope.
  The new Python fixture is collected by bin/check-fixture-environments, but has no non_bash entry in bin/lib/error-output-policy.json. The validator therefore returns 1 with “non-Bash source needs a named exclusion with a reason”, failing make validate and CI. docs/plugin-development.md explicitly requires: “Non-Bash files in script directories need a named language-specific exclusion in the same policy.”
  Review again: the policy integration changes validator behavior; continue to
  focused Important round two. The missing test is a separate test-coverage
  gap, not another instance of incorrect ignore matching.
- Reviewer: `important`. Uncited: The fetched-template path lacks claim-ignore regression coverage.
  Our severity: Important. Take: yes, within the approved regression scope.
  Rating: 7/10. The test evaluates the curated templates and refresh checklist, but never reads the changed common-entry list in scaffold-new-repo/SKILL.md. Removing or narrowing the claim-prefix rule only in the successful GitHub-fetch path would leave this test and the existing plant green. Scaffolding an unlisted type such as C++ could then leave claim files, lock owners and temporary siblings committable.
  Review again: the policy integration changes validator behavior; continue to
  focused Important round two. The missing test is a separate test-coverage
  gap, not another instance of incorrect ignore matching.

## Fixture integration and plants

The regression now runs in Bash and sources the shared Git environment reset
before consuming Git, as the fixture validator requires. The Python fixture and
its policy entry were removed. Scrut uses `capture_child` for retained diagnostics.
The fetched-template common entries are evaluated alongside every curated
template and the refresh template. This resolves the focused round findings
without changing validator policy.

Runtime gate: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/plants-gate-5/receipt.json`.
Earlier refused gates remain in `plants-gate`, `plants-gate-3` and
`plants-gate-4`; they are not passing evidence.

<!-- checked-plants:start -->

## Verified plants and controls

plant claim-prefix-narrowed-to-filename: named assertion reached; red exit 1; restored; green exit 0.

plant fetched-common-rule-narrowed: named assertion reached; red exit 1; restored; green exit 0.

control template-comment-only: green control verified; control exit 0; restored; green exit 0.

Evidence: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/claim-plants-5/results.json`.

<!-- checked-plants:end -->

## Focused loop and trims completed

Frozen focused head: `a7e2070dec4e2941ae502a99aa22253a3f326dc4`. Second Important round on code, errors,
tests and comments; model `gpt-6.1-sol`, high effort, window 872000.
Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/focused-2-gate/receipt.json`.

- `code` findings: 0.
- `errors` findings: 0.
- `tests` findings: 0.
- `comments` findings: 0.

Focused loop: clean at Important. Types were omitted because no types changed.
The structural loop ended clean at Nit on its recorded frozen head.
Report-only simplify checked reuse, simplification, efficiency and altitude inline;
no editing stage or independent cleanup fan-out ran.

Trim receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/trims-gate/receipt.json`.
Both trims used read-only `gpt-6.1-sol`, low effort, window 872000.
Comment trimming proposed no changes. Text trimming shortened the refresh
coverage paragraph without changing its requirements. No proposal was declined.
Test patch data and generated mirrors were excluded; mirrors are rebuilt from
canonical text. No further review round is required for this wording-only edit.

- `review-anti-patterns` 1.2.1: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/helpers/review-anti-patterns`; manifest SHA-256 `a5d519ab8f431349ce015e492e17d5006677c56ee746ac56ca51def3ad8d4220`.
- `trim-comments` 3.0.1: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/helpers/trim-comments`; manifest SHA-256 `ec59f57242c4baba7f8a8986fb683cb5f12b65d1215c7cd53069d09f823fe76b`.
- `trim-text` 1.3.1: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/helpers/trim-text`; manifest SHA-256 `302abf0ca71432f6ed5183820adb3b7fa2bfd8295ceeeaa935eade4e87001ba4`.

## Baseline Semgrep coverage

Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/semgrep-fixtures-2-gate/receipt.json`.
The scan used `--baseline-commit` in a disposable shared clone, with
`SEMGREP_REPO_NAME=cboone/agent-harness-plugins`. Both changed fixtures were
covered by a clone-only ignore override, authorized by TOOLING in native
message `d3b7b5c6-a216-4f19-bc9d-67d5c7e83e50`. Generated and dependency
exclusions were preserved from the installed core. The broad `tests/` rule
was omitted; no real-checkout ignore policy changed.

Temporary policy contents and provenance: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/semgrep-ignore-provenance-2.json`.
Policy SHA-256: `52c83032e6d068a4f0dd843e68c4525020984764a4952a87f428ff1f1d0a27fc`.
No new findings or scan errors. The initial default scan and first negation-based
override did not cover the fixtures and their gates refused the handoff; neither
is complete fixture-scan evidence. These reruns were checks, not review rounds.

## Lint and validation

Lint-and-fix ran the project formatter and generator without pushing.
Required lint and validation evidence: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/lint-gate/receipt.json`.
Enforced fixers: Markdownlint, Prettier and shfmt. Check commands: `make lint`
and `make validate`, including ShellCheck, shfmt, Actionlint and repository
validators. No required tools were skipped. Full suite and final version checks
remain pending until the prerequisite main integration.

## Cleanup coverage corrected under interim rule (n)

TOOLING message `3b2f9d18-73ac-4f70-92e0-dfb8a4668793` relayed the
CONDUCTOR rule: never select simplify itself for report-only structural review.
The earlier direct simplify prompt used a read-only sandbox and its receipt
recorded no lasting scope changes. Its inline cleanup account is historical and
does not substitute for the documented four reviewers. No simplify editor ran.

The documented `codex-aspects run` command ran all four cleanup reviewers,
read-only, on frozen head `a2e217a76bcb0508e237d9ba5195ffa60a3ccbaa`, with `gpt-6.1-sol`,
high effort and window 872000. All prompts and schema existed before launch;
SHA-256 and frozen-head preflight ran in the same strict call.
Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/cleanup-readonly-gate/receipt.json`.

| Cleanup aspect         | Findings |
| ---------------------- | -------- |
| cleanup-reuse          | 0        |
| cleanup-simplification | 0        |
| cleanup-efficiency     | 0        |
| cleanup-altitude       | 0        |

The four cleanup reviewers are clean at Nit. No cleanup edit was required.
This corrects the earlier cleanup protocol; the review/fix loop counts do not
restart. The earlier anti-patterns and focused review records remain historical
evidence for their frozen heads. Current repository metadata was refreshed by
the parent; API reads unavailable to the sandboxed reviewers do not prevent the
parent from checking repository ownership and archive status.

## Plant inventory and detector-wait contract

TOOLING message `df4921ca-bb94-4b86-8355-da94f9cf93c1` identified the
repository contracts for newly added plants. The normal-verdict inventory now
registers `scaffolding-claim-ignores-plants.json`, following its existing
representative baseline/red/green row convention. The green row is the restored
run. Rows were taken from fresh checked-plant output, with temporary filenames
normalized, and evaluated against the committed frozen main verdict function.
No result was invented from an expected outcome.

Capture and registration receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/verdict-capture-gate/receipt.json`.
Focused contract receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/409-claim-file-gitignore/evidence/plant-contract-gate/receipt.json`.
The focused checks run the existing manifest verdict-compatibility test, the
declared detector-wait budget test and JSON validation. No heavy lock is used.

The artifact fixture runs synchronously. Its `capture_child` calls use command
mode; it has no detector readiness loop or `--wait-log` call requiring a Python
wait declaration. The existing detector-wait budget check completed on the
updated branch. These are test-data registration changes, so they do not restart
the completed review/fix loops. Final main integration and full-suite evidence
remain pending.
