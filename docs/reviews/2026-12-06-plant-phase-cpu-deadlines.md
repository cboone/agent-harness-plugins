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

## Full wall allocation audit

The scope is `git diff origin/main...0eba62bd8e --name-only` and each
complete file it names. Canonical sources and generated mirrors count once.
Line numbers refer to `0eba62bd8e`. Each numbered entry counts as one audit
entry. Entries group repeated uses of the same allocation when they have the
same purpose. There are eight changed and 27 kept entries.

### Changed entries

The delay stub ran one selected unittest per arm. The old and revised
tests used the same delay. The first seven use a four-second startup delay.
The detached-stdio test uses 16 seconds before runner startup. Logs are in
`818-fix2-run` alongside the handoff.

1. `tests/checked_plant_test.py:164` Git refusal fixture. Changed the 10-second
   allocation to the shared 30-second hang backstop. Exit 1 → 0.
2. `tests/checked_plant_test.py:169` Git positive control. Changed the
   10-second allocation to the same backstop. Exit 1 → 0.
3. `tests/checked_plant_test.py:445-446` bytecode isolation. Changed the
   five-second allocation to the backstop for all three calls. Exit 1 → 0.
4. `tests/checked_plant_test.py:455-456` normal group exit. Changed the
   three-second allocation to the backstop. Exit 1 → 0.
5. `tests/checked_plant_test.py:471-474` TERM-ignoring group exit. Startup
   has the backstop. The three-second bound begins when the child
   publishes its ready timestamp after installing TERM handling. The
   test retains the original two-second TERM deadline and 2.5-second
   group deadline relative to readiness. Exit 1 → 0.
6. `tests/checked_plant_test.py:560` inspection fixture. Changed the
   10-second allocation to the backstop. The 0.4-second inspection
   delay remains part of the test. Exit 1 → 0.
7. `tests/checked_timeout_budget_test.py:296` successful parent-state probe.
   Changed the six-second allocation to a 30-second hang backstop.
   The deliberately expired call below it still requests three seconds.
   Exit 1 → 0.
8. `tests/checked_plant_test.py:1253,1266-1278` detached stdio. Readiness
   gets the full 30-second window. Completion gets its own 30-second
   reporting bound starting after readiness. Cleanup retains 15 seconds.
   Exit 1 → 0. An intermediate arm that shared the full window reached
   readiness but exhausted the reporting window and exited 1.

### Kept entries

1. `tests/checked_plant_test.py:38,60-61,331,394,417,458,475,838,840,936,1420`
   keeps the previous continuation's shared 30-second subprocess and
   process-inspection backstop. The FIFO detector must still be bounded.
2. `tests/checked_plant_test.py:64-65,568,577,584,588,595,614,619,624,629,639,649,682,698,813`
   keeps the three-second mock allocation. These probes control inspection,
   signaling or identity, including a modeled two-second observation.
3. `tests/checked_plant_test.py:563-564,590-591,724-750` keeps synthetic timeout
   exceptions and mock-clock deadline arithmetic. They consume no wall budget.
4. `tests/checked_plant_test.py:85,176,922,984,1007,1068,1093,1102,1252,1390,1631`
   keeps phase CPU budgets and their three-times wall backstops. The short
   timeout, low-CPU work and cutoff cases assert those production semantics.
5. `tests/checked_plant_test.py:144-151,176,1007,1068,1102,1631` keeps the
   13-second plan assertion, invalid samples, three-second Git detector,
   and 10-second production Git fixture limits. Queue 109 owns these
   production allocations.
6. `tests/checked_plant_test.py:517` keeps the one-second request for
   unsupported-runtime refusal. It asserts no spawn occurs.
7. `tests/checked_plant_test.py:925,930` keeps the eight-second detector for
   bounded failure reporting with closed stdio. Its cleanup uses the shared
   backstop in entry 1.
8. `tests/checked_plant_test.py:1252,1282-1285,1302-1315` keeps the detached
   detector's three CPU seconds, nine-second phase backstop and 15-second
   cleanup wait. Polling every 0.01 seconds provides observation cadence.
9. `tests/checked_plant_test.py:1528-1538` keeps the intentional CPU removal,
   backstop shrink, wall-only and bounded capture mutations. Embedded sleeps
   throughout this file supply workload or hold children open.
10. `tests/checked_timeout_budget_test.py:265,277` keeps the 90- and 60-second
    outer fixture containment, with separate lock and launch limits under test.
11. `tests/checked_timeout_budget_test.py:299-314,445-474` keeps the three-second
    allocations and invalid four-second samples for expired launch, inherited
    limits and admission without elapsed-time debiting.
12. `tests/checked_timeout_budget_test.py:398-414` keeps the short command
    cutoff that triggers cleanup of a TERM-ignoring worker, its 60-second owner
    backstop and 30-second reconciliation backstop. The latter two contain
    supervision and reconciliation.
13. `tests/checked_timeout_budget_test.py:427-438` keeps the 14.4-second pipeline
    allocation and 0.4-second TERM response used to verify bounded, cooperative
    pipeline shutdown.
14. `tests/checked_timeout_budget_test.py:486-509` keeps the nested 30/60-second
    allocations and 30-second reconciliation backstop. A ready marker triggers
    the cooperative or abrupt supervisor exit.
15. `tests/checked_timeout_budget_test.py:596` keeps the 30-second scheduler
    hang backstop for the four stub documents.
16. `tests/checked_timeout_budget_test.py:698-702` keeps the three-second
    document probe and 18-second outer containment. The probe asserts the
    document limit, with a four-second workload.
17. `tests/checked_timeout_budget_test.py:148-190,527-543` keeps static
    document allocation math and sample literals. They launch no timed probes.
18. `tests/checked_fixture_limits.py:16-18,32-126,228-237` keeps the static
    audit of detector waits, including the 120-second notification fixture
    declaration and the twice-wait comparison. It sets no execution clock.
19. `tests/data/checked-timeout-budgets.json:2-38,42,105,308,311-362` keeps
    the default and explicit 300-second document limits, detector policy
    values 3 and 45, all 32 plant budgets, the 10-second Git budget, and
    all 50 gate fixture budgets. Other document entries select the partition
    and inherit the document limit. The tests derive the readiness and
    completion windows from the existing detector policy.
20. `tests/scrut/checked-plant.md` and
    `tests/scrut/checked-timeout-budgets.md` keep their document-driver calls.
    The driver's inclusive 300-second limit has 270 seconds for execution
    and 30 for cleanup. Scrut's outer default is 900. Queue 109 owns these
    allocations.
21. `plugins/plant-defects/scripts/checked-plant:114-124` keeps default and
    validated Git wall and setup/check CPU allocations. Git stays with
    Queue 109.
22. `plugins/plant-defects/scripts/checked_core.py:25-26,34-49,126-219,440-473,951-972`
    keeps IO, lock, registration, identity, launch and reconciliation deadlines.
    The fallback IO limit is 15 seconds. Queue 109 owns production wall timing.
23. `plugins/plant-defects/scripts/checked_core.py:272-340,853-908,1054`
    keeps CPU sampling at 0.25-second cadence, the three-times wall
    backstop, and the inclusive wall allocation and validation math. Cleanup
    reserves are capped at 15 seconds per stage and derive from one third
    of command or one fourth of pipeline timeout. No change to orphaned CPU
    attribution tracked in issue 814.
24. `plugins/plant-defects/scripts/checked_core.py:343-425,474-610,1318-1572`
    keeps production capture, reap, TERM/KILL, pipeline worker and forwarding
    deadlines. Queue 109 owns these production wall allocations.
25. `plugins/plant-defects/skills/plant-defects/references/checked-gate.md:17-35,72-73`
    keeps the check/action default and sample of 60 seconds, with a maximum of
    3600 seconds. Its fingerprint reference also points to the 60-second
    production limit added to the Queue 109 handoff.
26. `plugins/plant-defects/CHANGELOG.md`, the skill, and
    `references/checked-runner.md:29,56-74` retain timing prose and examples
    for the same production clocks. The version manifest carries no limits.
27. The seven `dist/codex` files mirror those canonical surfaces. This
    ledger records the allocations and evidence. Neither defines an
    independent clock.

### Critical-only continuation review

One anti-patterns review and all four read-only cleanup reviews completed
on `1428fd3f`. The anti-patterns review checked all 21 files against
`4cf5e55b` and reported eight Important findings and two Nits. No reviewer
reported a Critical finding. The loop ended **stopped: recurring defect**.
The counts above describe the audit before this review, which found
omissions. Review locations below refer to `1428fd3f`.

- Important. The deferred-TERM and document probes
  (`tests/checked_timeout_budget_test.py:410,698-702`) give fixture
  startup about one second before requiring its ready or output marker.
  The pipeline probe (`:427-442`) gives worker and stage startup
  3.6 seconds before cleanup and up to about 1.2 seconds for TERM
  observation. All can miss their assertions while the cutoff works.
- Important. `tests/checked_plant_test.py:489-491` charges the time
  from the child marker through shell exit to the cleanup observation
  budget. Delay there can leave the initial process listing with no time.
  The real monotonic deadline at `:65` can also expire before mocked
  subprocess inspection. Both group tests start fallback cleanup after
  the verification listing, so a listing exception bypasses it.
- Important. `tests/checked_plant_test.py:942-951` spends startup time
  in the eight-second reporting window and does not check the setup PID
  marker. The detached detector at `:1268-1335` still has an inner
  nine-second startup bound and shares its cleanup clock across separate
  operations. A final `communicate()` timeout can leave the context
  waiting before child cleanup. The teardown also signals a recorded
  launcher PID after reaping without checking its identity.
- Important. `tests/checked_plant_test.py:176-179,1005-1128,1408-1417`
  requires Git readiness, workload progress, markers or capture evidence
  within production cutoffs. The production timers and issue 814
  attribution decision stay in their assigned scope.
- Important. `tests/checked_timeout_budget_test.py:482-492` gives the
  interrupter two seconds after readiness before natural exit. The
  scheduler at `:596` invokes a stub with an independent 10-second
  rendezvous. Review also traced 15-second waits in both invoked
  lock fixtures. The outer allocations in entries 10 and 15 do not
  capture those inner waits.
- Important. `tests/checked_fixture_limits.py:106-124,228-237` misses
  positional command allocations and compares consecutive waits
  individually. Detached readiness, reporting and cleanup total up to
  75 seconds on the main path. The present 225-second enclosing phase
  has room. The static check could accept a shorter phase that does not.
  The document audit also sums nominal requests after checking computed
  wall allocations individually, so it can understate combined use.
- Nits recorded below threshold. The PR body still describes resolved
  conflicts. The changelog carries forward the reverted full-index
  behavior. Cleanup reviewers also noted repeated process-state parsing,
  the separate 30-second constant, the detached completion deadline
  variable and missing effective allocation sizes in the ledger.
  The inclusive 30-second command allocation provides ten seconds for
  execution and reserves twenty for cleanup.

The full read-only results are `review-*.result.md` in `818-fix2-run`.
The correctness and trimming loops, declared receipts and merge check,
push, and PR body update did not start. The merge checker would also need
the final head published before it can verify the matching receipt tree.

## Split

Chris (he/him) chose **Split** in Conductor Inbox `q-a4eb9d6c`
at 10:50 AM ET on December 7. PR 818 carries the CPU-time plant deadline
and the eight test fixes above. The amendment adds one closed-stdio test
assertion for the setup PID marker and tracks the pre-existing
[reaped launcher PID signal](https://github.com/cboone/agent-harness-plugins/issues/820)
as a separate issue.

Queue 109 owns the remaining test timing findings. The shared test
helper will start measurement at readiness and use hang-only backstops
for fixture startup and supervision. Locations refer to `c913764c`.

| Test location                                                                                                                                   | Deferred finding                                                                                                                                                                                                                                                                       |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tests/checked_plant_test.py:453-497`                                                                                                           | The TERM-ignoring group spends its cleanup window during shell handoff. Both group tests can miss fallback cleanup when the verification listing times out.                                                                                                                            |
| `tests/checked_plant_test.py:65,591-836`                                                                                                        | Real-clock deadlines can expire before mocked subprocess inspection runs.                                                                                                                                                                                                              |
| `tests/checked_plant_test.py:164-179,445-456,560` and `tests/checked_timeout_budget_test.py:288-296`                                            | Inclusive command allocations leave less execution time than the stated outer waits. The short Git probe can time out before its stub publishes readiness.                                                                                                                             |
| `tests/checked_timeout_budget_test.py:393-442,692-702`                                                                                          | Command, pipeline and document cutoffs include fixture and handler startup. The pipeline also has a short TERM observation window.                                                                                                                                                     |
| `tests/checked_timeout_budget_test.py:475-492`                                                                                                  | The nested fixture can exit before the observer reacts to readiness.                                                                                                                                                                                                                   |
| `tests/checked_plant_test.py:942-961,1268-1335`                                                                                                 | Closed-stdio reporting includes startup and two setup attempts. Detached readiness still depends on the inner setup cutoff. Teardown can exhaust its shared wait before signaling, or wait in the process context before fallback cleanup starts.                                      |
| `tests/checked_plant_test.py:1005-1128,1408-1417`                                                                                               | Incidental wall cutoffs can preempt blocked-setup markers, CPU samples, orphan-worker progress, the inaccessible-counter result, delayed low-CPU work or capture overflow.                                                                                                             |
| `tests/checked_timeout_budget_test.py:581-596` and `tests/fixtures/scrut-stub:19`                                                               | The scheduler command and the stub rendezvous can expire despite correct concurrent dispatch.                                                                                                                                                                                          |
| `tests/fixtures/checked-audit-lock.py:29` and `tests/fixtures/checked-pipeline-launch-lock.py:32`                                               | Both invoked lock fixtures have independent 15-second readiness and holder waits.                                                                                                                                                                                                      |
| `tests/checked_fixture_limits.py:106-124,224-237`, `tests/checked_timeout_budget_test.py:148` and `tests/data/checked-timeout-budgets.json:2-3` | Outside the approved load-only split. The audit misses positional limits, compares serial detector waits individually and sums nominal document requests after conversion. The current containing phase has room. The guard can accept an insufficient allocation without runner load. |

The approved timing deferrals cover tests under `tests/` that can fail
under load. The budget guard can also accept an insufficient allocation.
The group and detached-stdio findings also cover fixture teardown failures.
These test-only budget-guard and teardown findings fall outside the
load-only split. The earlier changelog and cleanup style Nits remain below
the Critical-only threshold. The stale base conflict paragraph belongs to
the PR body rewrite.

The closed-stdio marker assertion is in signed commit `7de041fc`.
The focused test exited 0 before planting. The checked runner reported
the named assertion reached with red exit 1 when setup was cut off before
writing its PID, and green control exit 0 with the assertion removed.
Both restorations exited 0. Evidence is in
`818-finish2-run/marker-plant/results.json` alongside the handoff.

### Finish review stop

The marker at `tests/checked_plant_test.py:961` does not identify the
setup attempt that wrote it. The runner attempts restored setup even
when baseline setup times out. Both attempts can write to the same
absolute marker path. The test reads the baseline timeout but accepts
a marker written only by restoration.

A narrower control delayed only baseline setup before the marker.
The restoration attempt wrote the marker and the test exited 0.
The checked runner also observed restored exit 0. Evidence is in
`818-finish2-run/baseline-only-plant/results.json`. This is a false
pass, so the split's stop condition applies. Trim, publication,
load sampling and both receipt steps remain unrun.

### Shared-marker audit at `49b4c837`

The audit checked readiness and PID evidence in
`tests/checked_plant_test.py` and `tests/checked_timeout_budget_test.py`.
Two tests share marker paths across baseline and restored setup. Both
remain unchanged at this stop.

- `test_closed_stdio_parent_timeout_writes_failure` in
  `tests/checked_plant_test.py:942-970`. Both setup attempts append to
  `parents`. The assertion can accept a PID written only by restoration,
  as confirmed by the baseline-only control above.
- `test_detached_stdio_does_not_block_failure_json` in
  `tests/checked_plant_test.py:1269-1341`. Both setup attempts use the
  same `ready`, `parents`, and `children` paths. The two PID files track
  processes for teardown. At `:1290-1303`, either attempt can publish
  `ready` and start the reporting clock. The fixture prints both output
  markers before publishing readiness (`tests/fixtures/checked-plant-detached.py:26-28`).
  A baseline child that prints both markers but misses readiness can
  satisfy all baseline result assertions. If restoration then writes
  `ready` within the readiness window, it satisfies the readiness check
  and starts the reporting clock for a second time window. Source
  inspection established this path. The detached test was not run.

The other checked marker paths are scoped to one producer, are cleared
between producers, or use evidence tied to the specific phase:

- `test_git_budget_and_execution_plan` (`tests/checked_plant_test.py:143-182`)
  checks refusal, then clears the positive control's marker before the
  timeout probe. Git steps occur between baseline and restoration.
- `test_normally_exiting_step_stops_its_group` and
  `test_term_ignoring_group_is_stopped` (`tests/checked_plant_test.py:453-509`)
  each read the PID written by the child for a single command.
- `test_timeout_is_setup_error`, `test_cpu_limit_counts_live_and_waited_children`,
  `test_wall_limit_stops_successive_orphaned_workers`, and
  `test_continuous_output_keeps_spools_bounded` (`tests/checked_plant_test.py:1006-1113,1409-1435`)
  assert captured output or state from the specific runner phase.
- `test_pipeline_journal_lock_cannot_launch_expired_stage`,
  `test_audit_lock_obeys_inclusive_call_limit`, and
  `test_first_term_during_cleanup_is_deferred` (`tests/checked_timeout_budget_test.py:262-286,393-442`)
  use single-holder readiness files, a command-only readiness file, or
  separately captured pipeline output.
- `test_nested_supervisor_unwinds_and_lost_supervisor_is_red`,
  `test_checked_documents_serialize_and_other_documents_overlap`, and
  `test_document_driver_enforces_execution_deadline` (`tests/checked_timeout_budget_test.py:475-520,581-602,692-706`)
  use distinct markers per case or document, or one document's captured
  output.

**Stopped: recurring defect.** Detached stdio has the same shared-marker
false pass for readiness. This is test-only and can affect a passing
result, so it falls outside the approved load-only deferrals. The
closed-stdio phase split and its plants, trim, PR publication, and the
declared receipt steps did not proceed.

### Full shared-marker audit at `88091c99`

CONDUCTOR authorized both stdio fixes after the finish 3 stop. The
audit used every path from `git diff origin/main...HEAD --name-only`
against merge base `4cf5e55b`. It traced readiness and PID evidence
from each producer to its assertion across baseline, restoration,
setup and check. Two sites changed. The audit found no third site.

| Path                                                                                 | Audit result                                                                                        |
| ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| `plugins/plant-defects/.claude-plugin/plugin.json`                                   | Version metadata.                                                                                   |
| `plugins/plant-defects/CHANGELOG.md`                                                 | Release prose.                                                                                      |
| `plugins/plant-defects/scripts/checked-plant`                                        | Named steps capture phase-specific evidence. Baseline and restoration each materialize the subject. |
| `plugins/plant-defects/scripts/checked_core.py`                                      | The supervisor records allocation scope, process ID, capture and cleanup per command.               |
| `plugins/plant-defects/skills/plant-defects/SKILL.md`                                | Deadline guidance.                                                                                  |
| `plugins/plant-defects/skills/plant-defects/references/checked-gate.md`              | Nested gate limits.                                                                                 |
| `plugins/plant-defects/skills/plant-defects/references/checked-runner.md`            | Phase limits and evidence rules.                                                                    |
| `dist/codex/plugins/plant-defects/.claude-plugin/plugin.json`                        | Generated version metadata.                                                                         |
| `dist/codex/plugins/plant-defects/CHANGELOG.md`                                      | Generated release prose.                                                                            |
| `dist/codex/plugins/plant-defects/scripts/checked-plant`                             | Generated named-step implementation.                                                                |
| `dist/codex/plugins/plant-defects/scripts/checked_core.py`                           | Generated supervisor implementation.                                                                |
| `dist/codex/plugins/plant-defects/skills/plant-defects/SKILL.md`                     | Generated deadline guidance.                                                                        |
| `dist/codex/plugins/plant-defects/skills/plant-defects/references/checked-gate.md`   | Generated nested gate limits.                                                                       |
| `dist/codex/plugins/plant-defects/skills/plant-defects/references/checked-runner.md` | Generated phase and evidence rules.                                                                 |
| `docs/reviews/2026-12-06-plant-phase-cpu-deadlines.md`                               | Historical evidence and this inventory.                                                             |
| `tests/checked_fixture_limits.py`                                                    | Static wait and allocation checks.                                                                  |
| `tests/checked_plant_test.py`                                                        | Two stdio marker fixes. Test results below.                                                         |
| `tests/checked_timeout_budget_test.py`                                               | Setup and check evidence remains distinct. Test results below.                                      |
| `tests/data/checked-timeout-budgets.json`                                            | Limits and selectors only.                                                                          |
| `tests/scrut/checked-plant.md`                                                       | One suite invocation and its own exit and summary.                                                  |
| `tests/scrut/checked-timeout-budgets.md`                                             | One suite invocation and its own exit and summary.                                                  |

In `tests/checked_plant_test.py`:

- Changed `test_closed_stdio_parent_timeout_writes_failure` and
  `test_detached_stdio_does_not_block_failure_json`. Each attempt
  writes its own marker. Detached reporting starts at baseline
  readiness and checks restored readiness after the runner exits.
  The detached PID logs are read during teardown, which checks each
  child by its own stop marker.
- Kept `test_git_budget_and_execution_plan`. The positive-control
  readiness marker is cleared before the timeout probe.
- Kept `test_normally_exiting_step_stops_its_group` and
  `test_term_ignoring_group_is_stopped`. Each PID comes from its own
  command.
- Kept `test_bytecode_isolation_each_phase`,
  `test_real_plants_red_restore_green`, `test_strict_setup_and_cause`,
  `test_failed_restore_preserves_original_failure`,
  `test_restored_check_error_preserves_cause`,
  `test_green_controls_are_separate_and_checked`,
  `test_timeout_is_setup_error`,
  `test_cpu_limit_counts_live_and_waited_children`,
  `test_wall_limit_stops_successive_orphaned_workers`,
  `test_incomplete_cpu_accounting_refuses_a_pass`,
  `test_low_cpu_work_can_exceed_old_wall_limit`,
  `test_truncated_output_cannot_pass`,
  `test_continuous_output_keeps_spools_bounded` and
  `test_runner_guards_detect_their_own_plants`. They use command
  return data, phase-specific captured output, or scoped records.
  The spool test checks truncation in baseline's own capture.
- Kept `test_inspection_failure_retains_subprocess_diagnostics`,
  `test_live_group_parses_state_and_flags_in_their_own_positions`,
  `test_live_group_keeps_unknown_states`,
  `test_live_group_keeps_malformed_zombie_state`,
  `test_live_group_ignores_unrelated_unknown_state`,
  `test_stop_group_skips_signals_for_departed_members`,
  `test_stop_group_polls_until_only_departed_members`,
  `test_stop_group_requires_reliable_process_table`,
  `test_leader_identity_accepts_space_padded_day` and
  `test_symlink_inputs_are_refused`. They use mock responses,
  individual results or input paths.

In `tests/checked_timeout_budget_test.py`:

- Kept `test_plant_fixture_execution_covers_declared_detector_waits`
  and `test_document_bounds_use_executed_declarations`. They check
  declarations, allocations and their recorded results.
- Kept `test_parent_state_reads_use_call_deadline_and_expired_launch_refuses`,
  `test_pipeline_journal_lock_cannot_launch_expired_stage` and
  `test_audit_lock_obeys_inclusive_call_limit`. Their parent and
  lock-holder evidence is tied to each invocation.
- Kept `test_first_term_during_cleanup_is_deferred`,
  `test_nested_supervisor_unwinds_and_lost_supervisor_is_red`,
  `test_checked_documents_serialize_and_other_documents_overlap` and
  `test_document_driver_enforces_execution_deadline`. Producers use
  separate case or document paths, or output captured in their own
  command.

Both focused stdio tests exited 0 before and after the marker change.
The runner recorded these exits in the two checked plant results:

| Missing marker                     | Both present | Planted | Both present after restoration |
| ---------------------------------- | -----------: | ------: | -----------------------------: |
| Closed stdio, baseline PID         |            0 |       1 |                              0 |
| Closed stdio, restored PID         |            0 |       1 |                              0 |
| Detached stdio, baseline readiness |            0 |       1 |                              0 |
| Detached stdio, restored readiness |            0 |       1 |                              0 |

Each plant reached the assertion for its own attempt. Both checked
renders exited 0. Evidence is in `818-finish4-run/closed-plants/results.json`
and `818-finish4-run/detached-plants/results.json` beside the handoff.
The ten Queue 109 groups concern test code. The budget guard can accept
insufficient allocations, and fixture teardown can be skipped or delayed.
Both findings fall outside the load-only split. Issue 820 tracks the
separate pre-existing reaped-launcher PID defect.
