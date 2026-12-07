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

## Fixed wall-clock limit class audit

Line numbers refer to the diagnosis snapshot, `7fe44953`. The shared
`RunnerTests.deadline` at `tests/checked_plant_test.py:59` now gives real
children and process inspection a 30-second hang backstop. The previous
3-second wait could stop a correct runner during finalization under load.
The 30-second wait exceeds the observed delay and fits within half of the
90-second wall backstop of the affected 30-CPU-second guard phases.

### Changed sites and plants

- `tests/checked_plant_test.py:325,388,411` use the backstop for the
  missing-manifest CLI, unsupported-manifest CLI, and stale-render CLI.
  Each has a four-second delayed child in the site plant.
- `:452,469` use it for the post-run process listings in the normal-exit
  and TERM-ignoring tests. Each site plant delays the corresponding
  `ps` child by four seconds.
- `:930` uses it to reap the closed-stdio child after termination. The
  site plant enters the cleanup path and delays its second communicate
  call by four seconds.
- `:1414` uses it for the bounded FIFO fingerprinting detector. The
  site plant delays its child by four seconds. The subprocess remains
  bounded because opening a FIFO can wait for a writer.
- `:832,834` use it for the two real leader identity lookups. The site
  plant delays both lookups through the same `ps` stub.
- `:1440` routes the symlink test through the existing in-process
  execution helper under the phase supervisor. The red verdict requires
  the assertion that the runner fingerprinted the symlinked input. The
  partition 10 plant delays nested Git apply finalization by four seconds.

All eight delayed site tests exited 1 on the original tree and 0 on the
revised tree. The diagnosis's delayed partition 10 run exited 50 before
the fix, with both nested calls timing out. The revised partition exited
0 with the same four-second Git finalization delay. The symlink variant
reached the fingerprint assertion for both path forms with red exit 1
and restored exit 0. Both the symlink and FIFO variants passed restored
green. The per-test logs and guard reports are in the run's evidence
directory.

### Retained limits

- The 3-second mock deadline still supplies synthetic inspection and
  cleanup at `tests/checked_plant_test.py:562,571,578,582,589,608,613,618,623,633,643,676,692`.
  Each site uses mocked group inspection or signaling. The denial
  helper at `:692` also feeds the two-second mock observation in the
  signal-deadline assertion. The leader identity case at `:807`
  parses a mocked process listing. `:744` keeps the absolute 1/3
  deadlines driven by a mock clock.
- The direct wall allocations at `:158,163,438,449-450,467,511,554`
  remain 10, 10, 5, 3, 3, 1, and 10 seconds. These are test inputs
  to the command supervisor for phase or process behavior. The synthetic
  timeout exceptions at `:557-558,584-585` remain unchanged.
- `:919-924` retains the closed-stdio detector's eight-second
  failure-reporting window. `:1246-1308` retains the detached-stdio
  detector's 45-second budget, split into 30 seconds for execution
  including readiness and 15 seconds for cleanup. The inner phase
  still has 3 CPU and 9 wall seconds. These windows bound the detectors
  for failure reporting when inherited descriptors stay open.
- Setup and checks still use CPU budgets with three-times wall backstops
  at `checked-plant:114-124` and `checked_core.py:272-340,853-889`.
  The 0.25-second sampling cadence adds no separate cutoff. Fixture
  policy remains at `checked_plant_test.py:79,170,916,978,1001,1062,1087,1096,1246,1384,1628-1632`.
  Sleeps and work durations are stimuli. The CPU-limit removal,
  three-times to one-times wall backstop, and wall-only clock mutations
  at `:1530-1532` remain intentional.
- Queue 109 owns helper-level wall timing. The wall-only Git allocations
  stay at `checked-plant:115-121`, with fixtures at
  `checked_plant_test.py:138-145,170,1001,1062,1096` and the budget policy's
  10-second Git limit. IO, locks, reconciliation, launch, inspection,
  capture, reaping, and pipeline limits stay at
  `checked_core.py:25-26,34-49,126-219,343-425,440-610,853-855,877-908,951-972,1318-1572`.
  Gate checks and actions retain the wall budgets at
  `checked-gate.md:33-35`. Document and gate-fixture limits stay at
  `tests/data/checked-timeout-budgets.json:2,42,105,308,312` onward
  and `tests/run_checked_budget.py:24-30`. Scrut still has its
  900-second outer default. The Queue 109 handoff lists the full paths.
- `tests/checked_timeout_budget_test.py:265,277,296,314,410-414,427-438,447-473,491-509,596,698-702`
  retain their wall budgets, including reconciliation bounds at
  `:414,509`, because those limits are the subject of the tests.
  `:180-189,542-543` are static samples. `:148-171` computes document
  use. `tests/checked_fixture_limits.py:16-18,97-126,228-237` measures
  detector waits against their containing phase budget.

### Continuation review

Anti-patterns and the four read-only cleanup reviewers completed one
continuation pass over `7fe44953..730536a4`, following the rounds above.
The anti-patterns loop ended **stopped: recurring defect** with two
Important findings. Locations below are at `730536a4`.

- `tests/checked_plant_test.py:1266` gives detached-stdio readiness at
  most 15 seconds of the 30-second execution window. A readiness marker
  and valid report could both arrive within 30 seconds, but the earlier
  cutoff fails the test and terminates the runner.
- `tests/checked_plant_test.py:446,455-457,471-474` uses wall allocations
  of 5, 3, and 3 seconds for bytecode isolation, normal group exit, and
  TERM-ignoring group exit. Their reserved cleanup leaves at most about
  1.67, 1, and 1 seconds for successful child startup. Startup can miss
  those windows under load even when the tested behavior is correct.

Both findings predate the continuation. The review identified them as
incidental limits on correct results. They remain open for a design
decision. The PR body still describes the resolved base-branch conflicts.
Cleanup suggested putting the symlink verdict in its variant declaration
and making the two-second mock clock's dependency on the three-second
budget explicit at the call site. Those suggestions remain unapplied
because the loop stopped on the recurring defect. The correctness and
trimming loops, final checks, and push did not start.
