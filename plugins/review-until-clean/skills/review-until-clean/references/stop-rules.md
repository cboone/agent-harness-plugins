# Stop rules

Use [Review scope validity](./scope-validity.md) for all captured-scope decisions. The rules below define completion, thresholds and the loop response.

## The clean rule

A round is clean when **all four** hold. Any one of them missing is not clean.

1. **The review finished.** A shell command exited zero with output, which `./reviewers.md` defines as stdout holding a non-whitespace character; a skill or command produced a report saying it completed. Structured output parsed, and, for a reviewer that echoes what it reviewed, the echoed value is this round's. `./reviewers.md` lists the signals for each kind.
1. **It was a report round.** Classify it under [Review scope validity](./scope-validity.md).
1. **Nothing is left undeclined at or above the threshold.** Findings below the active threshold and applicable carried declines do not block. An unresolved Critical finding in the branch export always blocks.
1. **The scope check passes.** Apply [Review scope validity](./scope-validity.md) at the decision.

Include coverage in the result: `clean at <threshold>, partial scope` for `partial`, or `clean at <threshold>, coverage unverified` for `unverified`.

Name the threshold in every human-readable clean result, such as `clean at critical` or `clean-with-declines at critical`. Keep the ledger status token and record the threshold separately. Under `critical`, print and record Important and Nit findings as open, including unlabelled findings mapped to Important; they do not block. Lower-severity carried declines do not produce `clean-with-declines`. Completion, mode, snapshot and coverage checks still apply.

## Empty is not clean

A reviewer that found nothing and a reviewer that never ran produce the same thing: silence. Nothing downstream can tell them apart, so the loop refuses to read silence as success.

These are all **failed** rounds:

| What happened                                               | Why it is not clean                                          |
| ----------------------------------------------------------- | ------------------------------------------------------------ |
| No output or no report at all                               | Indistinguishable from a crash                               |
| A non-zero exit, including timeouts and auth errors         | The review did not finish                                    |
| An empty reply, or one that is only an error                | Indistinguishable from a crash                               |
| A reply that ends partway, or says the review could not run | The review did not finish                                    |
| Structured output that does not parse                       | The reviewer did not do what it does; its content is unknown |
| An echoed scope or snapshot that is not this round's        | Whatever was reviewed, it was not this code                  |

The last row applies only to a reviewer that echoes what it reviewed. Most do not, and that is not a hole: the snapshot binding is enforced by the fourth clean rule recomputing it, not by the reviewer repeating it.

The rules are the same for every reviewer. A reviewer the loop has never seen before gets no benefit of the doubt: if its output does not positively show a finished review, the round failed.

On a failed round, report what the reviewer actually returned, including its exit status where it has one and the first lines of its output, and stop. Do not retry silently: a reviewer that failed once for a reason nobody looked at will fail the same way again, and an automatic retry turns one visible failure into a slower invisible one.

### Transcription is not evidence

A reviewer whose output is prose has to be transcribed into findings, and that is allowed. What is not allowed is letting the transcription decide whether the review happened.

Judge emptiness on **what the reviewer returned**, before any transcription. A crashed reviewer and a clean reviewer both transcribe to `"findings": []`, so a transcription can never distinguish them; only the raw reply and the exit status can. Transcribing a missing, empty, or error-only reply into an empty findings list is the one move that turns a failure into a clean result.

### Executable completion gate

Step 5 calls the bundled `check-completion` on the raw reply. It fails on a non-zero status, a missing or unreadable file, empty or whitespace-only content, and JSON that does not parse as exactly one value. Its passing status is only `Reviewer completion: passed`, never `clean`: schema, semantic completion, edit mode and snapshot checks still follow. `tests/scrut/review-completion.md` drives this gate with the committed stub backend and checks the terminal `failed` status without calling a real reviewer.

Both helpers keep verdicts on stdout and failure reasons on stderr. A tool failure prints the helper's one-line reason before the tool's original stderr. `check-completion` prints only its failed status on stdout; `save-ledger` returns non-zero and prints no destination on failure. Handle expected filename collisions by choosing another name. The regression guard rejects discarded stderr in every helper and stub added by this change.

### Proving the rule works

This is an absence claim, so it has a bad default answer: a loop that never checks will report clean forever. Check it the way `plant-defects` checks any instrument, by making the failure happen on purpose. Do it for every kind of reviewer, because each fails silently in its own way:

- **A shell command:** pass `--reviewer` a stub that exits zero and prints nothing, and one that prints only whitespace, and confirm each run reports `failed`. Repeat with a non-zero exit, with output that stops partway, and with structured output that does not parse.
- **A skill or command:** pass a skill whose only instruction is to end without a report, and one that reports an error, and confirm both report `failed`.
- **An editing reviewer:** pass a stub that edits a file in scope and reports no findings, and confirm the round is recorded as an edit round and not reported clean.

A run that reports clean against any of these has the bug this section is about, whatever the instructions say.

## Snapshot invalidation

Apply [Review scope validity](./scope-validity.md) at step 7 before publishing findings. Record an invalidated attempt, with its raw evidence, usage and reason. It contributes neither active findings nor a clean verdict. A replacement pass requires its own authorization and the applicable budget. Under `--report-only`, report `decisions-needed` for invalidation of the first review. If confirmation was invalidated, retain the earlier accepted result over its own snapshot and report `Confirmation: unconfirmed`.

## Confirming a clean result

A single clean round is the default finish. It is also the weakest point in the clean rule, because a reviewer's output varies between runs over identical code: a round that found nothing is not proof that there is nothing to find. Under `--confirm-clean`, the loop requires two consecutive clean rounds instead.

1. Record the first clean pass and its snapshot.
1. Recheck the snapshot before reserving confirmation. If it moved, record the first result as unconfirmed. Report-only ends here. An ordinary loop may start a fresh pass only for an authorized follow-up with its own accounting.
1. Reserve a confirmation cycle and apply any explicit loop limit. At the shared cap, record `Confirmation: unconfirmed` and report `stopped: combined cap`. The same rule applies to report-only.
1. Confirm only after a second complete, clean report pass over the same snapshot. Edits, invalidation or blocking findings reset the pair. A failed attempt remains failed. Keep both attempts in the ledger with their actual statuses.

## Branch and loop limits

The branch limit is three cycles across all loops. An initial whole-branch pass uses zero cycles. Each behavioral fix batch and its review pass use one cycle together. An independent automatic or confirmation pass uses one. Individual attempts, parallel aspects and fallbacks use the pass's existing reservation.

Cycle three can finish and produce a clean result when all clean conditions hold. If work or a required review remains, report `stopped: combined cap`, the unresolved risk and the required extension reviewers. Charge before a fixer starts. Keep the charge when behavior changed or measurement failed. Release it only in a terminal record with measured no change. An explicit `--max-rounds` can stop its loop earlier. A bounded branch extension requires recorded approval.

## Convergence

Three rules keep a run from spending every round on the same disagreement:

- **Carried declines.** A finding declined in an earlier round is recorded as declined when it comes back, and does not block a clean result. `./ledger.md` covers the matching.
- **No progress stops the loop.** If a report round produced findings, the fix step ran, and the snapshot did not move, then nothing changed and the next round would read the same code and return the same findings. Stop with `decisions-needed` instead of burning the remaining rounds.
- **Review limits.** The shared cap applies to all branches of the workflow. Apply an explicit loop limit as well. Report any outstanding findings or unreviewed edits.

## Terminal statuses

| Status                             | Meaning                                                                                                                                                                                       |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `clean`                            | A clean report round, with the coverage stated                                                                                                                                                |
| `clean-with-declines`              | A clean round that relies on carried declines at or above the threshold                                                                                                                       |
| `decisions-needed`                 | A workflow action remains unresolved. For scope-driven outcomes, apply [Snapshot invalidation](#snapshot-invalidation)                                                                        |
| `stopped`                          | The round limit was reached before a clean result: with findings outstanding, with fixes or reviewer edits not yet reviewed, or, under `--confirm-clean`, with a clean round left unconfirmed |
| `stopped: combined cap`            | The shared branch budget is exhausted and required work remains                                                                                                                               |
| `stopped: recurring defect`        | A previously fixed mechanism recurs and needs a design decision                                                                                                                               |
| `ended: fixes changed no behavior` | The fix pass changed no behavior and the loop ended                                                                                                                                           |
| `failed`                           | A usable review could not start or finish. Apply [Review scope validity](./scope-validity.md) and the completion gate                                                                         |
| `no-op`                            | The scope was empty, so there was nothing to review and no round ran                                                                                                                          |

`failed` is not a softer `stopped`. `stopped` means the loop worked and ran out of rounds before it reached a clean result it could report, whether findings were left, the last fixes were never reviewed, or a clean round was never confirmed; `failed` means the loop learned nothing and its result carries no information about the code.

## What a clean result does not mean

It means one reviewer, run with the options given, over one snapshot, left no undeclined findings at or above the threshold. Under `--confirm-clean` it means that reviewer did so twice in a row, which narrows the variance between runs without changing what kind of claim it is. It is not evidence that the branch is free of defects, and the report says the former rather than implying the latter. The loop shortens the external review cycle; it does not replace it.
