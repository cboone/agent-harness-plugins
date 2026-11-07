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
