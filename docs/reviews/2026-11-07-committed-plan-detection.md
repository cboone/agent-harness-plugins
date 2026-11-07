# Committed-plan detection review ledger

## Scope and decisions

- Fix both plan-aware entry points for previously committed plans, using one
  reference copied by the existing generator.
- TOOLING answer 000001 confirms permanent-plan exemptions from the issue's
  day-zero decision: metadata, build-plan suffix and root shelf.
- TOOLING answer 000002 confirms OpenCode is retired and authorizes only the
  pinned, scripts-disabled Yarn dependency restore in this worktree.
- No release, tags, live cache edits or other-repository changes.

## Structural Nit round

Frozen input: `5897fc1d2122da874193d932caebb60b0ff0de1c`.
Reviewers: standalone Codex, `gpt-6.1-sol`, high effort, window `872000`,
read-only sandbox, stdin closed. Prompt hashes and original replies are in the
worker's external `evidence/structural-nit/` folder. Simplify ran report-only
with all four inline cleanup angles. Review claims are unverified until the
final checked post validates the recorded outputs; no test or lint result is
claimed here.

### Finding 1: Agent-prose control flow: plan commits precede the scope decision

- Reviewer's label: `important`.
- Our severity: Important. The reported workflow can change user-selected scope or skip a requested action.
- Take: discover plans without mutations, resolve scope, then create plan chunks through the normal commit path.
- Review again: behavior changes; structural Important round 1 follows.

### Finding 2: Agent-prose control flow: the plan-only exit bypasses --push

- Reviewer's label: `important`.
- Our severity: Important. The reported workflow can change user-selected scope or skip a requested action.
- Take: every created chunk continues to post-commit handling, including plan-only commits and requested pushes.
- Review again: behavior changes; structural Important round 1 follows.

### Finding 3: Docs drift: the PR README retains the old clean-tree behavior

- Reviewer's label: `nit`.
- Our severity: Nit. Local wording or readability; no product behavior defect.
- Take: correct the PR README clean-tree description.
- Review again: no, documentation alignment alone changes no behavior.

### Finding 4: Uncited: Decode candidate paths once in explicit control flow

- Reviewer's label: `suggestion`.
- Our severity: Nit. Local wording or readability; no product behavior defect.
- Take: decode each retained fixture path once in an explicit loop.
- Review again: no, fixture readability only.

## Structural Important round 1: stopped for recurrence

Frozen input: `71e2611229f60819eede2e5d29b3e6ef0bb4bb50`.
The same standalone reviewer settings were used. Original outputs and hashes
are under external `evidence/structural-important-1/`. Review completion claims
remain unverified pending a checked post.

### Agent-prose control flow: the partial-staging guard also overrides --all

- Reviewer's label: `important`.
- Our severity: Important. The unconditional partial-staging protection
  excludes requested plan edits under `--all` or an include-everything answer.
- Take: required, stopped before applying the fix. Scope-selection boundaries
  recur after the first round's scope-ordering fix.
- Review again: yes, behavior changes. The next round is structural Important
  round 2 after TOOLING's call; counts carry forward.

Proposed closure: one explicit scope decision before mutations. Condition the
partial-staging protection on staged-only selection, audit all options and
named plan-command paths, and add assertions and plants for all-changes
inclusion and staged-only exclusion. Stop sent through mailbox message 000005. TOOLING answer 000003 approves the
shared scope table, complete entry mapping and boundary plants. The next
implementation applies that call before structural Important round 2. Another
selection-boundary recurrence goes to Chris (he/him).

### Uncited: Preflight repeats identical baseline work for every declaration

- Reviewer's label: `suggestion`.
- Our severity: Nit. The repeated baseline work has a concrete runtime cost,
  but the brief requires an unchanged baseline in each plant's disposable copy.
- Take or record: record; retain the required validation repetition.
- Review again: no change made for this suggestion.

End state: **stopped: recurring defect**. Focused review prompts were prepared,
but no focused reviewer was launched. Trims, Semgrep, lint-and-fix, tidy,
version gate, the full suite, push and PR remain unrun.

## Scope-table baseline correction

The dynamic mapping assertion identified the existing `commit staged` routing
phrase as unmapped. The table now maps it to staged-only selection. The failed
baseline was inspected after draft commit `4f342c4c`; no pass was recorded and
no review launched. This sequencing mistake was reported through mailbox
message 000006. The next commit is the action of a checked gate that runs the
unchanged contract command first.

## Expanded plant manifest correction

External `evidence/focused-3/receipt.json` records the refused plant run and
render. The runner rejected an overlong variant label before executing any
mutation; no plant credit or checked report was published. The label is
shortened without changing its patch or assertion, and the preflight checks
the runner's label contract before attempting another gated run. Structural
Important round 2 has not launched on this draft.
