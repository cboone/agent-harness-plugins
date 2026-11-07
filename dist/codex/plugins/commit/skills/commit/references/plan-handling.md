# Plan handling

Apply this reference before deciding that there is nothing to commit. Both
Plan Name Cleanup and Moving Completed Plans use the candidate union below,
including plans committed earlier on the branch. Discover candidates first;
resolve the caller's commit scope before renaming, staging or committing plans.

## Resolve the base

Resolve the repository identity and default branch explicitly with
`gh repo view <repository> --json defaultBranchRef`; use the same repository
selector for all GitHub queries. If GitHub is unavailable, use
`git symbolic-ref --quiet --short refs/remotes/origin/HEAD`, stripping `origin/`.
An empty result or `HEAD` does not resolve a default branch.

Use the base already resolved by `pr` step 1 when available. For `commit`,
resolve it the same way: inspect the current branch's creation entry with
`git reflog show <current-branch> --format='%gs'`, using its last entry only if
it is `branch: Created from <name>`. Strip `refs/heads/`,
`refs/remotes/origin/`, or `origin/` from that source name. Use the source only
when it differs from the current branch, exists on origin (non-empty
`git ls-remote --heads origin <source-branch>` output), and is not already an
ancestor of the default branch. Fetch both refs before testing ancestry with
`git merge-base --is-ancestor origin/<source-branch> origin/<default-branch>`.
Exit 0 means use the default branch, exit 1 means use the source branch, and
any other exit is an error. Otherwise use the default branch. Compare using
the fetched remote-tracking ref, not a potentially stale local branch.

On the default branch itself, or when no base resolves, use only the
working-tree set and report that fallback. A failed Git operation on a resolved
base is an error, not permission to silently omit the branch-diff set.

## Detect candidates

Plan files are Markdown files under `docs/plans/`, including the root,
`todo/`, and `done/`. Set `plan_base` to the resolved base ref, or to an empty
string for the reported fallback. Run this Bash example under strict mode:

```bash
set -euo pipefail
plan_paths=('docs/plans/*.md' 'docs/plans/**/*.md')
if [[ -n "${plan_base}" ]]; then
  git diff --name-only -z "${plan_base}...HEAD" -- "${plan_paths[@]}"
fi
git diff --name-only -z -- "${plan_paths[@]}"
git diff --cached --name-only -z -- "${plan_paths[@]}"
git ls-files --others --exclude-standard -z -- "${plan_paths[@]}"
```

Capture each command's status; stop on any failure. Read the NUL-delimited
paths without shell word splitting, deduplicate them, and skip paths that no
longer exist as files. The resulting union drives both cleanup and completion
checks. Do not scan unrelated, unchanged plans. Do not skip this work just
because there are no staged, unstaged, or untracked files.

## Permanent plans

A plan is permanent if **any** of these signals holds:

- Its frontmatter contains `lifecycle: permanent`.
- Its filename ends in `-build-plan.md`.
- It sits directly in `docs/plans/`, outside `todo/` and `done/`.

Never auto-move a permanent plan to `done/`. These signals apply to both
already-committed and uncommitted candidates. Read frontmatter as metadata,
not a matching sentence elsewhere in the document. The `docs/plans/` root is
the permanent shelf, not a location for unfinished ordinary plans.

## Plan Name Cleanup

Check every candidate's filename, including already-committed plans and plans
in `done/`. Accept `YYYY-MM-DD-meaningful-description.md`; leave acceptable
names unchanged. For a missing datestamp or a nonsensical generated name such
as `wandering-copper-lantern.md`, read the title and purpose and choose a
meaningful slug. Use the date stated in the plan, or the current date when no
date is stated.

Rename permanent plans in their existing directory and preserve the
`-build-plan.md` suffix. Determine permanence before renaming. For tracked
plans use `git mv`; for untracked plans move the file and stage the new path.
Stage only the intended plan paths, including tracked deletions.

## Moving Completed Plans

Check completion for every candidate. Finalizing the branch or an explicit
statement that the work is done can establish completion; verify the work
described in the plan. Do not move a plan to `done/` if the work is only
partially complete. Unfinished ordinary plans stay in `docs/plans/todo/`.

For a complete, non-permanent plan outside `done/`, choose its final cleaned
name and move it into `docs/plans/done/`, creating that directory if needed.
When both a rename and move apply to a tracked plan, use one `git mv` from the
original path directly to the final destination. An acceptably named plan
already in `done/` is a no-op: no move, no error, and no empty commit.

Commit plan changes separately from code, even when the plan was committed
earlier and the working tree was clean. A completed-plan move is its own
signed commit with `docs: move plan to done for <meaningful-description>`.
New plans use `docs: add plan for <meaningful-description>`; name-only cleanup
uses an appropriate `docs:` message. Leave unrelated staged files out of the
plan commit. Proceed with remaining in-scope changes afterwards.
