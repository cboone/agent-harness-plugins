# Plant phase CPU deadline review

The branch changes checked-plant setup and check phases to sample process-tree
CPU time. Each phase has a wall-clock backstop at three times the CPU budget to
bound blocked work. Separate cleanup reserves begin at the observed cutoff.
Either cutoff invalidates the step and records the limit and both measurements.
The outer Scrut document still enforces its combined wall deadline.

## Review rounds

The anti-patterns and four read-only cleanup reviewers used
`230806652350f07a8358558806a8d165750c8ad6` as the comparison base.

- Nit round at `5d358652`. Anti-patterns reported three Important findings, all
  taken at Important. Cleanup starts at the CPU cutoff, the final sample
  requires readable native counters for a pass, and the budget guard verifies
  the wall allocation for each phase against the enclosing document window.
  Simplification suggested making the cutoff precedence explicit. Taken at Nit
  without changing precedence. The other cleanup reviewers reported no findings.
- Important round at `6f5729b7`. Anti-patterns confirmed the three corrections
  and reported another way completed child CPU escapes the phase total. Taken at
  Important and left open for a design decision. A child can stay in the phase
  group after its parent exits, then be reaped by a process outside the group.
  The monitor sees that child's CPU while it runs, then loses it when the child
  disappears. A high-water mark of sampled totals misses CPU accumulated by
  successive orphaned workers. This repeats the completed-child CPU attribution
  failure that previously appeared in the inaccessible-counter path. All four
  cleanup reviewers completed without findings in this round.
- Anti-patterns and cleanup ended **stopped: recurring defect**. The
  correctness review and both trimming reviews were unrun.

The decision is how to retain CPU attribution through orphan reaping or how to
refuse a passing result whenever attribution cannot be established. The
orphaned-worker case was established by source trace in review. It was not run.

## Validation and publication

Iteration runs at the first checkpoint exercised the three requested
mutations. The CPU spin, blocked wait and delayed low-CPU phase each reached
red exit 1 and restored green exit 0. One direct delay test ran for 36.36 wall
seconds with 0.12 CPU seconds and exited 0. The old clock stopped it at 30.16
wall seconds with exit -15.

At the second checkpoint the focused behavior and budget documents passed
during iteration. The declared `checks` and `test-all` steps were unrun.
Publication is held at the recurring-defect decision.
