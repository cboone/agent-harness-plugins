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
- Anti-patterns and cleanup paused at **stopped: recurring defect** pending the
  design decision. Correctness and both trimming reviews had yet to run.
- Resumed that Important round on the signed review snapshot `8717e275`.
  Anti-patterns and all four cleanup reviewers completed with no additional
  findings. End state **clean at Important**, with the accepted finding below.
- Correctness on `8717e275` completed one Nit round across code, errors, tests,
  comments, and types. End state **ended: fixes changed no behavior**. The
  reviewers found no verdict or wall-bound defect. The tests reviewer rated
  two coverage gaps Important. Local native Darwin runs exercised a 125/3
  timebase, and a direct probe with two concurrent workers below the individual
  CPU budget reached the aggregate CPU cutoff at 1.89 CPU seconds and 0.99 wall
  seconds. Linux CI still has no Darwin fixture; a persistent concurrent-worker
  assertion is also outside the continuation's single new plant. The errors
  reviewer suggested retaining the permission-denial detail. The existing
  failure reports incomplete accounting and the affected process IDs.
- Trim-comments completed one round with no proposals. Trim-text completed one
  round and shortened the nested-gate CPU budget sentence. No remaining
  proposals.

## Decision on CPU attribution

The orphaned-worker finding remains Important and is deferred to the
[CPU attribution follow-up](https://github.com/cboone/agent-harness-plugins/issues/814).
CPU can go uncounted when workers leave the sampled tree, are reaped outside
it, or finish without their CPU reaching a sampled parent. The CPU deadline
is a runaway guard. Undercounting can delay its cutoff up to the wall backstop
at three times the CPU budget. A stopped phase is incomplete and cannot pass
or count as a defect detection. The backstop and cleanup budgets bound the
phase regardless of how much CPU the samples attribute to it.

## Validation and publication

Iteration runs at the first checkpoint exercised the three requested
mutations. The CPU spin, blocked wait and delayed low-CPU phase each reached
red exit 1 and restored green exit 0. One direct delay test ran for 36.36 wall
seconds with 0.12 CPU seconds and exited 0. The old clock stopped it at 30.16
wall seconds with exit -15.

At the second checkpoint the focused behavior and budget documents passed
during iteration. The continuation adds a wall-cutoff regression in
`checked-plant.md`. Successive orphaned workers burn more CPU than the phase
budget. The wall cutoff must invalidate the phase even after its expected
assertion marker appears.

In direct iteration, the orphaned-worker fixture failed with exit 1 when the
wall limit was placed beyond its natural exit, then passed with exit 0 with the
three-times backstop restored. The CPU-spin and blocked-wait fixtures also
returned 1 planted and 0 restored. The delayed low-CPU phase reached 48.39 wall
seconds at 0.16 CPU seconds and exited 0. The old wall cutoff stopped it at
30.25 seconds with phase exit -15. The focused behavior and timeout-budget
documents each exited 0 during iteration.
