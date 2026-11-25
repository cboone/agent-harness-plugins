# Helper launcher options for issue 729, piece B

On Nov 4, cache pruning invalidated SL-HM results and prevented a later run.
B stopped when PID-only SIGINT left the backend running, supervisor SIGKILL
missed a separate group, and macOS delivered 1/2 signals with same-group
forwarding, 0/1 with forwarding suppressed, and 1/1 with old exec.
[Issue][issue] · [Review ledger][ledger]

## Option 0 · Interim operating rules

Direct cache paths remain reachable at helper entry points, including in
delegated runs. The Nov 4 failure can recur.

| When       | Work                                                                                                                                                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every bump | TOOLING inventories version and hook changes and requests clearance. CONDUCTOR checks exposure and returns a decision, collecting confirmations from each affected lead as needed. Plant supervision needed three (SL-HM, NOW, SL-VF). |
| Every task | Copy at start or restart, verify before each invocation, and use that copy for run, render and verify. Adoption at a gate boundary can require another copy.                                                                           |

The Nov 4 ET cutoff yields 8 merged and 3 open version-bump PRs. Plant
supervision had the sole recorded hold, from 11:57 PM Nov 6 to 12:26:43 AM
Nov 7 EST (about 29m 43s, including a 25m 33s final suite). Other bumps
cleared, including MD060 and notify, which waited on suites or sequencing.
Clearance time, attributable delay, future holds and counts of repeated
clearances, invocations and copy failures are unknown. SL-VF’s dry run wrote
bytecode into a shared copy. The concurrent gate rejected it, leaving 37
variants unrun.
[PR history][prs]

## Option 1 · Supervise recorded execution

`checked_core.launch` already checks the deadline and calls `os.execvpe` for
`run` and plain `exec`. For `exec-recorded`, reserve a supervisor scope before
spawning. Hold the backend at a startup barrier until the PGID and leader
identity are durably recorded. Handle cancellation during spawn and registration,
including cleanup if registration fails. Keep the leader unreaped through
TERM/KILL cleanup within the existing reserve. Plant omitted registration and
test cancellation before publication. Check PID, exit and one-signal parity.

## Option 2 · Retain immutable bundles

| Piece                                                                                                     | Tests and planted defects                                                                                                 |
| --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Atomically publish complete, verified bundles outside both harness caches.                                | Concurrent publication. Plant missing schemas and bytecode writes.                                                        |
| Pin one bundle per task at a mandatory common entry, including delegated launches and receipt operations. | Replace the cache mid-run and verify with the original bundle. Plant a cache-path bypass and a mismatched receipt bundle. |
| Retain pins through resume and receipt use.                                                               | Plant collection of a pinned bundle during an update.                                                                     |

A stable alias can change bytes between operations. Promoting `live` moves the
hold to promotion. Codex still pruned on replacement, local reinstall replaces
the cache, and authenticated startup and resume remain unverified.
[Live-tag plan][live]

Retention needs no `exec-recorded`. Provenance can be recorded before plain
exec. Today `recorded_exec` waits for normal backend exit, then writes nonce,
bundle and status for fallback. An existing supervisor could write that record
without a launcher child pair, given a verified exec handoff and normal exit.
Bare shell status cannot authorize fallback. Defer recorded fallback until
that evidence is available.

Risk is entry-point bypass, premature collection or retained disk growth.
The parked gate forecast is 1,499.83 s of lock work before fingerprinting and
queue wait, including 1,380 s for the full suite. Reuse applicable timings
and remeasure either revised gate. [Forecast][gate]

## Shared review runner

| Option | Effect on [issue 738][runner]                                                                           |
| ------ | ------------------------------------------------------------------------------------------------------- |
| 0      | Use main’s `build-shared-references`, a new canonical mapping and today’s launch path in manual copies. |
| 1      | Use B’s distribution and supervised launcher.                                                           |
| 2      | Use the builder and retained bundle entry. Supervision can proceed independently.                       |

All five callers need migration, complete inputs, frozen-SHA validation,
closed stdin and separate diagnostics.

## Decision

CONDUCTOR, 2026-11-25: option 2's direction, cut to its simplest form.

- **Entry point:** a mandatory entry copies the complete bundle into the task's own folder at task start, verifies its hash, and runs with bytecode writes off. Run, render, verify and receipts all use that copy, delegated launches included. Resume keeps the folder, and the copy goes when the task's folder goes.
- **Left out unless a measured need appears:** a shared store outside the caches, pins, promotion, cross-task collection and the `live` alias. Per-task copies remove the premature-collection risk and the shared-copy bytecode failure, and they bound disk use by the running tasks.
- **Planted defects:** a bypass of the entry to a cache path, a cache replaced mid-run, a mismatched receipt bundle, and a bytecode write.
- **Size:** one day. If it doesn't fit, split it: the entry point and `plant-defects` first, then the other callers migrate with #738's five-caller runner.
- **Retires:** manual copying and hash checks, then the snapshot-only merge hold and lead confirmations, each switched off as coverage lands. Option 0 stays until then, and hook checks stay.
- **Rank:** after Queue move piece 2, #738 (if Chris lets it go ahead on main's path) and Queue move piece 3, as its own workstream. This branch's process-group changes are dropped; its signal plants stay on the branch for the record.

## Recommendation

Choose 2. It enforces cache survival and receipt continuity without coupling
rollout to process-group changes. Keep 0 until rollout covers affected tasks.

**Retires** manual copying and manual hash checks. The entry verifies the bundle.

**Retires** snapshot-only merge holds and lead confirmations. Hook checks remain.

## Objection ledger

| No. | Disposition                                                           |
| --- | --------------------------------------------------------------------- |
| 1   | Accepted and changed. Entry bypass remains reachable.                 |
| 2   | Accepted as a figure fix. Hold interval and unknowns corrected.       |
| 3   | Accepted and changed. Coordination, copy duties and failure included. |
| 4   | Accepted and changed. Stops and forecast clarified.                   |
| 5   | Accepted and changed. Guarded exec exists. Registration race remains. |
| 6   | Accepted and changed. Retention added and recommended.                |
| 7   | Accepted and changed. Five-caller migration under every option.       |

[issue]: https://github.com/cboone/agent-harness-plugins/issues/729
[ledger]: ../../reviews/2026-11-07-helper-snapshots.md
[prs]: https://github.com/cboone/agent-harness-plugins/pulls?q=is%3Apr+updated%3A%3E%3D2026-11-04
[gate]: ../../reviews/2026-11-07-helper-snapshots.md#proposed-suite-gate
[live]: 2026-11-05-live-release-tag.md
[runner]: https://github.com/cboone/agent-harness-plugins/issues/738
