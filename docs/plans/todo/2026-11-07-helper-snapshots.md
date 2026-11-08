# Verified helper snapshots

Fix [plugin helper cache removal](https://github.com/cboone/agent-harness-plugins/issues/729) before the live release tag moves. Gate: CONDUCTOR `b14a1580`; worker profile: Codex `normal-max-default`. No tags, activation or hooks. Completion is a ready PR and receipt-backed handoff to TOOLING.

## Design

Extend `bin/build-shared-references` to distribute one canonical snapshot implementation into every consuming plugin. Existing generated policy libraries establish this pattern; a new installed service or watcher is unnecessary. The task-owned bundle contains the entire plugin, including prompts, references and metadata. A separate manifest records source version, exact membership, SHA-256 and modes. Reject symlinks, changed files and mode changes. Verify before every invocation, including render and verify, and preserve the original snapshot for the task.

Use a shared launcher to create and invoke snapshots. Each skill resolves its installed bundle once, snapshots outside the checkout, records its manifest identity, then uses only the snapshot launcher. Result evidence records the producing version and bundle digest; consumers refuse another bundle explicitly. Existing results remain with their producing bundle. Copying cannot silently replace a task's existing snapshot.

## Implementation and evidence

1. Add the shared mechanism, generated distribution, helper identity records and skill instructions. Include both copies of `review-scope` and the indirect trim consumers.
1. Add CLI coverage and committed restart plants: delete or replace a disposable cache during a helper run, remove snapshot isolation as a mutant, and tamper with snapshot bytes and modes. Run copied-load and fixture-validity preflight and unchanged baselines before gated plants. Every mutant reaches a named assertion.
1. Run plants through owned `checked-plant` inside owned `checked-gate`. The task's baseline runner is a complete copy of installed plant-defects **1.3.0**, with external SHA-256/mode manifests under the worker mailbox's `helpers/` directory. Verify that copy before each invocation and retain it for its receipts.
1. Run full local review order against the merge-base SHA: structural anti-patterns plus simplify, focused aspects, trims, disposable-clone Semgrep baseline, lint without push, and signed tidy with exact-tree comparison. Preserve round counts and stop on recurring defect classes.
1. Bump affected plugin versions, build mirrors, check versions and run the full suite under the heavy lock with `SCRUT_JOBS=2`. Record process groups and inspect their survivors. Include current `origin/main` before the final gate; merge it with a signed merge commit if needed.
1. Push and open a ready PR closing the issue. Report the mechanism's consumer inventory, review précis, receipts and planted restart check to TOOLING. Merging stays with TOOLING and its CONDUCTOR version-bump hold check.
