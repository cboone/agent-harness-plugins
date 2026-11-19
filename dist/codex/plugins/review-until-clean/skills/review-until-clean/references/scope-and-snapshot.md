# Scope and snapshot

What the loop reviews, and what binds a clean result to it.

## The four buckets

The scope is everything local that a reviewer could have an opinion about:

| Bucket    | Source                                     |
| --------- | ------------------------------------------ |
| Committed | `<merge-base>..HEAD`                       |
| Staged    | `git diff --cached`                        |
| Unstaged  | `git diff`                                 |
| Untracked | `git ls-files --others --exclude-standard` |

Ignored files are out of scope, because `--exclude-standard` honors `.gitignore` and a reviewer has nothing useful to say about build output.

All four, every round. The failure this prevents is specific and common: the agent fixes a finding, the next round reviews only the fix, the reviewer reports nothing, and the loop declares the branch clean while most of it was read exactly once. Reviewing the whole scope every round costs more and is the only version of the loop whose clean result means anything.

## What the snapshot is

`review-git.bash` builds one canonical `membership` list of path records and their bucket labels, including exact initialized-child gitlink transitions and child-local changes. The four top-level bucket arrays are compatibility views of that list, checked for equality by the common validator. The digest, output, prompt, validation, changes, gate and link discovery all read the same list.

[Review scope validity](./scope-validity.md) defines snapshot identity and comparison. The exact hashed record is stored as an unreferenced Git blob at `snapshot`. Git garbage collection may remove that record and its trees. The inventory does not grant editing permission for unchanged files.

`tree` preserves Git's normalized view, including clean filters and EOL conversion, for consumers that need Git object semantics. `raw_tree` uses the indexed inventory but measures every present path's current kind with BSD or GNU `stat` in lstat mode. Regular-file modes use the disk owner-execute bit, regardless of `core.filemode`; other permission bits are not represented. Regular files are hashed using `git hash-object --no-filters`, including paths outside the sparse cone. Symlink blobs contain exact current link text, never target bytes. With `core.symlinks=false`, the raw tree records a pseudo-link as a regular disk file. The normalized tree retains Git's link semantics. Intentionally absent skip-worktree ordinary files and symlinks have no raw entry. Materializing one changes raw availability even when its bytes equal the indexed blob. Initialized checkout directories use their actual HEAD as raw gitlink metadata; directories without an available initialized checkout have no raw files or raw gitlink. Normalized `tree`, semantic index and `files` keep their existing sparse and uninitialized-gitlink meanings; unavailable content remains indexed metadata without a raw-byte claim. Each initialized submodule has a recursive scope record in `submodules`, with its own HEAD, normalized and raw trees, index, snapshot and buckets. Gitlinks from the real, normalized temporary and raw temporary indexes are collected, so retained checkouts staged for deletion and untracked embedded repositories also receive recursive records. Internal staged, unstaged and untracked paths enter parent buckets with their submodule prefix. Git submodule ignore settings do not suppress these inputs. The shared `review-git.bash` module owns canonical membership calculation and supplies explicit call-local config and diff options to scope collection and prompt rendering, including when no submodule remains.

## Authorized coverage preparation

A reviewer that reads only the diff needs intent-to-add entries to see untracked files. Prepare them before snapshot capture and retain them through validity checks and consecutive confirming rounds. Restore only this run's entries afterward or on failure/cancellation. Preserve pre-existing entries and concurrently staged content. Report the reviewed snapshot separately from subsequent index restoration.

## One run reports one state

The file lists and the digest come from different git invocations, and a tree that changes between them would make a single `review-scope` run self-inconsistent. That is worse than it sounds. A file created after the lists were read but before the digest was written would be covered by the snapshot and named in no list, so the reviewer would never be shown it, and step 8 would find the snapshot exactly where it left it. The round would report clean over code nobody read, which is the one result the whole design exists to prevent.

The helper brackets the lists with normalized-tree, raw-tree and semantic-index reads and rechecks HEAD and the merge base against the resolved base ref. It also brackets the recursive submodule records; a changed child scope fails collection. Matching inputs show no lasting change between reads. Changed inputs fail the run rather than emit an inconsistent scope. Rerun once the tree has settled; a formatter on save or another session may be changing it.

## What it costs

The digest is built by copying the repository index to a temporary path and adding the whole working tree to the copy, so it hashes every file git tracks or would track. The caller's real index is never touched, which is what makes the loop safe to run on a partly staged tree. The scrut suite asserts that, because a helper that quietly restaged someone's work would be worse than no helper.

Two details of that are load-bearing, and each has a scrut case standing over it.

- **The copy starts from the index, not from `HEAD`.** Which paths are tracked is a property of the index, not of the commit. A path matched by `.gitignore` and force-added with `git add -f` is tracked and in the scope, and `git add --all` will not re-add it, so seeding from `HEAD` drops it: rewriting that file would not move the snapshot, and a stale clean result would stand over it.
- **The copy's stat cache is not trusted.** `git add` skips hashing a file its cache calls unchanged, and that cache can be wrong: a file staged and then edited back to the same size keeps its recorded stat, so the staged blob goes into the tree in place of the bytes on disk. The snapshot then describes content no reviewer was given. So the add runs twice, `--all` to settle which paths the tree covers and `--all --renormalize` to re-hash every tracked entry whatever its stat says. Neither pass replaces the other: `--renormalize` acts on tracked entries alone, so by itself it leaves every untracked file out of the tree.

Each half of the stability check uses those two normalized hashing passes and an additional unfiltered pass over regular files, against private temporary indexes. The raw pass measures file metadata once per path in each half, then writes unreferenced blobs and a tree without touching the caller's index. It requires system `stat` with either GNU `-c %f` or BSD `-f %p` support. Recursive inventories and exact gitlink transitions add work for initialized submodules. Large repositories pay for every captured regular file twice, including when normalized content is unchanged.

## Checking it by hand

Capture both trees and `snapshot`, stage an existing disk change, then recapture. Repeat with an index-only blob change and raw bytes normalized away by Git. Compare each result under [Review scope validity](./scope-validity.md). Scrut covers these cases, recursive raw changes and the authorized intent-to-add lifecycle.

## When there is no base

Without an explicit `--base`, an absent `origin/HEAD` or symbolic target produces a null base. Existing refs with unreadable or non-commit objects, and other Git failures, stop collection with a nonzero status and diagnostic. It never guesses conventional names or substitutes local branches. Ask for `--base` before claiming full coverage. A missing base is reported, along with `committed_covered: false`. That is not an error, and it is not an empty committed bucket either: nothing was measured, so whether the branch has committed work is unknown. The working-tree buckets remain exact and worth reviewing. The round's coverage is partial. Do not read the empty `committed` list as "nothing is committed", and do not report plain `clean` from such a round. When `empty` is also true the working tree is clean, which makes any commits the only unreviewed work and a reason to ask for a `--base` rather than to report nothing to review.

An explicit `--base` always wins, and a ref that does not resolve is an error rather than a silent fallback, because quietly reviewing the wrong range is how a scope gap gets past the first invariant.

A third case sits between those two: a base ref exists but shares no history with HEAD, so there is no merge base and the committed bucket cannot be computed. That is reported, never hidden.

- **An explicit `--base` fails.** The caller named the ref, so the answer is wrong rather than unavailable.
- **An inferred candidate sets `base_unrelated` to true** and leaves `base_ref` in place with a null `base`. The caller is told which ref was tried.

That distinction matters because the two look identical in the output otherwise, and clearing the ref silently would drop a branch's whole commit history from the scope while the run still looked complete, which is the first invariant failing quietly.

**`committed_covered` is the field to read, not the length of the `committed` list.** It is false for both unmeasurable cases, no candidate ref and an unrelated one, and `base_unrelated` says which. The list is empty either way, so the list alone cannot tell "nothing is committed" from "the commits were never reached".

## Fixed accounting base

Resolve the merge base for the first pass before initializing branch accounting. For later captures, export the branch record and use the stored SHA with `review-scope --base`. Verify the captured base still agrees with the ledger. If history changes so the base is no longer an ancestor, stop and report the difference. Keep the previous finding and pass snapshots as evidence for their original decisions.
