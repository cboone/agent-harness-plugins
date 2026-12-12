# Plant Defects

Prove tests catch defects with checked plants, and gate dependent actions on complete checks at an unchanged tree.

**Type:** Skill
**Trigger:** `/plant-defects` (also activates automatically)

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## What It Does

A test asserts a property of the code. Planting a defect asserts a property of the test, and the second does not follow from the first. Where a check is an external instrument, or where its claim is an absence, the second property has a bad default answer and reading the source cannot improve it.

This skill teaches the manual, targeted, documented form of that verification: the plant table as a committed artifact with a column naming the test that covers each row, the assertion order that separates an absence from an instrument that was not running, the ways a check comes to run on nothing, code that no test binary compiles, the matrix that records what each instrument cannot see, and source canaries for orderings a single-threaded suite cannot reach.

It is adjacent to mutation testing and differs in four ways: it is targeted rather than exhaustive, it covers external instruments that no mutation operator can address, its output is a committed document rather than a run, and it records the negatives, including the rows nothing covers and the instruments deliberately not built.

Every measurement quoted in the references is real, drawn from an eleven-issue verification program in one project and the verification plan of another. Among them: a blank readback that passed the decay checks outright because a not-a-number value compares false against every bound, and a watcher whose real polling function was not merely untested but not compiled, so 297 of 297 tests reported green and the smoke harness reported `ok` with the defect in place.

## Checked runner

Run plants with the bundled `scripts/checked-plant` helper through `uv run --script`.
A manifest declares every input and variant. The runner checks baseline green,
the red exit and output, restoration and green in private copies, then writes one
JSON result. Its renderer generates ledger and status text only from complete,
successful evidence with current fingerprints. Separate green negative controls
use the same gate and are never counted as red plants. Setup failures and unrun variants
fail the run. See the [runner reference](skills/plant-defects/references/checked-runner.md)
for the manifest and commands.

Give each variant its own output evidence in `red.contains`, such as
`"contains": ["restored input should match its original digest"]`. Each variant
needs at least one string with no substring overlap in either direction with any
other variant's strings. Red credit requires the expected failing exit, all
required strings, no excluded strings, and at least one of the variant's own
strings wholly within stdout or stderr. Select the intended test in the check
script where possible. A crash before the assertion can still receive credit
when it produces the expected exit and output.

Two neighbouring markers can jointly supply a third variant's evidence. When a
receipt stores output as a list, rendering uses list membership where execution
uses substring matching. Both cases are tracked in
[issue #826](https://github.com/cboone/agent-harness-plugins/issues/826).

## Usage

```text
/plant-defects
```

The skill also activates on its own when the subject is whether a check can fail: an assertion whose claim is an absence, reliance on an external instrument, an acceptance criterion that names an instrument it expects to fail, or the question of what a green suite actually establishes.

## Examples

- "this test passes, but would it catch the bug it is for": the nine-step workflow and the plant table
- "CI is green, is it actually checking anything": the vacuous-pass catalogue and the positive-control remedy
- "coverage says this file is fine": the four failure classes, including code absent from the analyzed program
- "should we add a memory instrument": the blindness matrix, and the argument for refusing one
- "/plant-defects": loads the full practice explicitly

One companion skill is now available: [Write Real-Time Audio Code](../write-realtime-audio-code/README.md) applies this method to callback reachability, ownership, and memory ordering. A companion for auditing CI workflows remains filed and not yet built; it applies the vacuous-pass half to GitHub Actions specifically.

## See Also

- [Write Lean Tests](../write-lean-code/README.md#additional-workflows): the compile-time case, where piecewise tests all pass while the API fails to compose
- [Write Scrut Tests](../write-scrut-tests/README.md): snapshot assertions that widen until they can no longer discriminate
- [Set-Up CI](../set-up-ci/README.md): the CI gates these controls attach to
- [Review Branch](../review-branch/README.md): where a reviewer should be looking for a plant table
- [Write Real-Time Audio Code](../write-realtime-audio-code/README.md): positive controls for callback-reachable concurrency and timing claims
- [All plugins](../../../../README.md)
