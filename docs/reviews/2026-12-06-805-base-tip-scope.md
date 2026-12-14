# Codex review scope validity

The four `scope_matches` callers in `codex-aspects` share the same
projection at launch, after preflight, after execution and before applying a
simplification patch. The projection compares the merge base, HEAD,
normalized and raw trees, semantic index digest, file inventory, membership,
recursive submodule records and snapshot. The standalone checkpoint checks
for a merge base directly.
The base ref selects the input to recapture, and the base tip is informational.

## Comparison sites

- `codex-aspects gate` and `changes` compare snapshot and membership.
  `finish` uses the same gate. Aspect and cleanup result checks bind replies
  to the snapshot and check status membership where present.
- `codex-aspects compare_scope_trees` compares normalized and raw disk trees
  and recurses into initialized submodules. Its record comparison detects
  submodule appearance, disappearance or initialization changes.
- `review-scope` brackets collection with tree, submodule, index, HEAD and
  merge-base checks. Child scopes use `HEAD` as their base selector.
- `run-codex-review` checks HEAD and scoped cleanliness before and after the
  reviewer. Its scope-file comparison and receipt hash bind the saved
  artifact.

## Defect checks

The aspect boundary tests exercise a ref advance with the same merge base
and a merge-base move across an empty commit with the same trees and
membership. The first plant adds `base_tip` to the projection. The second
omits both the merge base and its dependent snapshot digest. Each plant
requires its named assertion to fail and both cases to pass after restoration.

## Review rounds

- Anti-patterns and cleanup, one Nit round at `121b48a3`. Anti-patterns and all
  four cleanup angles returned no findings. The earlier anti-patterns attempt
  omitted the proposed PR body and returned incomplete. The installed
  cleanup runner completed after the checkout copy refused self-review.
  Ended clean at Nit.
- Codex review, one Nit round at `121b48a3`. Code and tests returned no
  findings. Error handling, explanatory prose and types stayed unchanged.
  Ended clean at Nit.
- Trim comments and trim text, one read-only pass each. No changes proposed.
