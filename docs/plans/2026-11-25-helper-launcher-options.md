# Helper launcher options for issue 729, piece B

## Problem

On Nov 4, Codex pruned a running SL-HM worker’s versioned helper path twice
after plugin releases. Piece B added verified task-owned snapshots and helper
provenance. Three stops followed. [Issue 729][issue]

| Stop                  | What failed                                                                                                                                                        |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Launch boundary       | Three launcher entries tripped the single-boundary audit. Routing them through `checked_core.launch` left the recorded child running after launcher-only SIGINT.   |
| Supervisor escalation | Forwarding to a separate backend group restored delivery. The supervisor’s SIGKILL reached the launcher group while the SIGTERM-ignoring backend survived.         |
| Single-group parity   | macOS exposed identical signal metadata for PID and group sends. Forwarding produced counts of 1/2. Suppressing forwarding produced 0/1. Old `exec` delivered 1/1. |

[Piece B review ledger][ledger]

## Option 0 · Keep the operating rules

Document both rules permanently. Each worker copies its helper bundle into a
task-owned directory and verifies hashes before each invocation. For each
version-bump merge, TOOLING identifies the changed versions and hook impact
and requests clearance. CONDUCTOR checks exposure and, when needed, gets
snapshot confirmations from affected project leads. TOOLING merges after
clearance and the usual gates.

GitHub diffs show 11 bump PRs since Nov 4 ET (8 merged, 3 open), or 12 from
midnight UTC. TOOLING recorded **one snapshot hold**. The plant supervision
release (PR 742) was held at 11:57 PM EST Nov 6 and merged at 12:26:43 AM EST
Nov 7. That roughly 30-minute upper bound includes a 1,533 s final suite.
The clearance time is unrecorded. The MD060 and notify PRs cleared their
hold checks and waited on suite or sequencing constraints. [PR list][prs]
Source for holds and timings: TOOLING’s `PROJECT.md`.

A worker that skips the snapshot can still lose its helper path mid-task.

**Retires** the parked B implementation. Keeps both operating rules and piece A.

## Option 1 · Guarded exec and supervisor ownership

Give `checked_core` an exec primitive that validates then calls `os.exec*`.
Verified `run` and plain `exec` replace the launcher at the same PID.
`exec-recorded` keeps a separate child group for 1/1 signal forwarding and
status recording. Register the group with the supervisor before backend work
starts. Escalate to it within the existing kill reserve and clear ownership
after group cleanup.

Update launcher routes, registration and cleanup, generated bundles, and
caller fixtures. Test provenance, refusal and status recording, spawn/reap
races, nested commands and pipelines. Shared-core callers include
`checked-plant`, `checked-gate` and the review and trim launcher copies.
Regressions could leave descendants running, signal an unrelated group,
overrun deadlines or invalidate receipts.

| Plant                                                 | Assertion that must fail                                               |
| ----------------------------------------------------- | ---------------------------------------------------------------------- |
| Replace exec with spawn/wait                          | Exact PID, exit and signal parity                                      |
| Omit backend group registration                       | Deadline escalation removes a SIGTERM-ignoring backend and descendants |
| Put the child back in the forwarding launcher’s group | Exactly one SIGHUP, SIGINT or SIGTERM for either delivery target       |

The parked suite forecast is about **1,500 s before fingerprinting and lock
wait**. It covers lint, validation, four focused Scrut documents, traversal,
the full suite and the gate action. Preflight light checks, remeasure the
revised gate and run plant batches in separate lock turns, yielding between
turns. [Gate forecast][gate]

**Retires** manual snapshots and the snapshot hold at rollout. Keeps hook
checks, piece A and the guarded launch contract.

## Recommendation

Choose option 0. One bounded hold supports keeping the operating rules
without changing shared supervision. Replan the dependent shared review
runner around the worker-owned snapshot contract.

[issue]: https://github.com/cboone/agent-harness-plugins/issues/729
[ledger]: ../reviews/2026-11-07-helper-snapshots.md
[prs]: https://github.com/cboone/agent-harness-plugins/pulls?q=is%3Apr+updated%3A%3E%3D2026-11-04
[gate]: ../reviews/2026-11-07-helper-snapshots.md#proposed-suite-gate
