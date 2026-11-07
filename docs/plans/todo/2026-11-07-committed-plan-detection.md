# Detect already-committed plans

Fix plan detection in `pr` and `commit` for
[the committed-plan bug](https://github.com/cboone/agent-harness-plugins/issues/359).

- Resolve a base in both skills using `pr`'s existing default/stacked-branch
  procedure. On the default branch or without a resolved base, report the
  working-tree fallback.
- Extend the existing shared-reference generator with one plan-handling
  reference, owned by `commit` and copied into `pr`. Both skills apply the
  branch-diff and uncommitted union before their clean-tree exits.
- Keep partial plans in `todo/`; permanent plans stay in place. Permanence
  means `lifecycle: permanent` frontmatter, a `-build-plan.md` suffix, or a
  location directly under `docs/plans/`. Name cleanup preserves permanent
  locations and the build-plan suffix. TOOLING confirmed this scope addition
  through mailbox answer 000001, citing the issue's day-zero decision.
- Keep completed-plan moves separate from code, with the existing move
  message. Acceptably named plans already in `done/` need no commit.
- Test documented enumeration commands in disposable Git branches and assert
  both skills' shared lifecycle contract. Cover committed generated names,
  existing `done/` plans, uncommitted candidates, fallback, and permanence.
  Plant working-tree-only detection and removal of each permanence signal.
- Bump both patch versions and regenerate mirrors. Run the full local review
  order on committed frozen inputs, plant preflight and checked receipts,
  lint, version checks and the heavy-locked full suite before a ready PR.

Prior art: `bin/build-shared-references` already owns shared rule copies;
`tests/fixtures/github-skill-examples` executes documented commands. Extend
those patterns rather than adding a plugin or lifecycle helper. No live plugin
cache changes, releases or edits in other repositories.
