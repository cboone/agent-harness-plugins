# Anti-patterns Codex runner validation

The work order covers the single-output-path runner for `review-anti-patterns`.
Issue comments describe a wider shared runner with frozen review inputs.
The trim workflow retains its existing launcher. The shared reference routes
each workflow to its launcher.

The runner reads `prompt.md` beside the output file. It uses the same direct
`codex exec` invocation style and sandbox settings as `codex-aspects`.
The scope and Git policy helpers serve snapshot and diff operations, so this
runner uses Git's work-tree query directly.

## Guard tests

The test-first Scrut invocation exited 2 because the runner did not yet exist.
The direct fixture exited 0 with the runner in place. The fixture requires the
committed Codex stub. It checks the refusal and launch sentinel outside Git,
with and without Git environment variables pointing at a checkout. It then runs
from a nested work-tree directory with input on stdin and a relative output path
outside the work tree. The path crosses a symlink and its parent, with a
separate logical parent in the fixture. That case exited 2 under Make before
the physical path fix and 0 afterward. The stub checks every argument and reads the bundled schema.

Each patch ran in a separate disposable copy of the declared inputs. The shared
baseline and three replays took 2.031 s. Patch repository initialization exited
0 for each plant.

| Plant                      | Baseline | Patch check | Apply | Planted | Restored |
| -------------------------- | -------- | ----------- | ----- | ------- | -------- |
| Repository refusal removed | 0        | 0           | 0     | 1       | 0        |
| Stdin redirect removed     | 0        | 0           | 0     | 1       | 0        |
| Schema path missing        | 0        | 0           | 0     | 1       | 0        |

The plants exposed a start attempt outside Git, caller stdin read by the
Codex stub, and the runner's missing-schema diagnostic, respectively.

## Caller runs

The caller search covered the changed paths, helper and fixture names, Makefile
bindings, generated mirror and shared reference rules, verdict data, and CI entry
points. Commands ran from the repository root except for the manifest replays in
disposable input copies.

- `make build`, `bin/build-shared-references --check`, and the canonical and
  generated runner byte comparison each exited 0. The mirror also passed
  the direct fixture from an isolated distribution copy under macOS Bash 3.2.
- The exact local CI generated-mirror step and both release validation steps
  exited 0. The release steps validated manifests and mirrors and checked
  catalog changes against the local release tag.
- The inventory unit test and
  `RunnerTests.test_present_manifests_preserve_normal_verdicts` exited 0.
  The first direct verdict test attempt exited 1 with the fixture environment
  missing. Both tests passed with the declared environment.
- The existing 779 inventory and verdict manifests' direct Bash checks and
  all 19 variants were replayed. Each baseline and restored check exited 0.
  Each mutation exited 1 with the declared diagnostic. Patch initialization,
  validation, and application each exited 0. The first inventory restoration
  attempted to reuse the mutated directory and exited 1 because a new file
  remained. The reported restorations used fresh copies.
- All 45 patch applicability checks for the 733 load-timeout manifest exited 0. Its full Bash check exercises both restricted runners. The checked-plant
  Scrut suite also invokes the restricted runner. The inventory Scrut document
  and focused verdict unit test cover the changed data directly.
- The opt-in edit-mode acceptance eval names the changed skill and passes
  `--no-codex`, bypassing the new launcher. Its live model invocation was
  outside the stubbed test scope.

Each named document used `make test-scrut SCRUT_TEST_DIR=<document>`. Across
15 documents, all 361 testcases passed.

| Document                                          | Exit | Passed |
| ------------------------------------------------- | ---- | ------ |
| `tests/scrut/anti-pattern-edit-worktree.md`       | 0    | 33     |
| `tests/scrut/anti-patterns-runner.md`             | 0    | 2      |
| `tests/scrut/build-codex-marketplace.md`          | 0    | 7      |
| `tests/scrut/build-shared-references.md`          | 0    | 11     |
| `tests/scrut/check-cross-references.md`           | 0    | 42     |
| `tests/scrut/checked-inventory.md`                | 0    | 1      |
| `tests/scrut/codex-aspects.md`                    | 0    | 90     |
| `tests/scrut/codex-cleanup.md`                    | 0    | 21     |
| `tests/scrut/environment-isolation.md`            | 0    | 51     |
| `tests/scrut/repo-tooling.md`                     | 0    | 26     |
| `tests/scrut/result-check.md`                     | 0    | 17     |
| `tests/scrut/review-scope-submodule-consumers.md` | 0    | 18     |
| `tests/scrut/validate-plugins-catalog.md`         | 0    | 14     |
| `tests/scrut/validate-plugins-codex-exec.md`      | 0    | 5      |
| `tests/scrut/validate-plugins-skills.md`          | 0    | 23     |

## Version and distribution

The version check exited 0 against the merge base `f720e2f8` with
`origin/main`. All 61 marketplace registrations matched their plugin directories.
Manifest and mirror versions agreed. The hook diff exited 0 with no changes.

| Plugin                 | Before  | After   |
| ---------------------- | ------- | ------- |
| `review-anti-patterns` | `1.2.1` | `1.3.0` |
| `trim-comments`        | `3.0.1` | `3.0.2` |
| `trim-text`            | `1.3.1` | `1.3.2` |

## Proposed gate

[Gate manifest](2026-11-25-anti-patterns-runner/gate.json)

Static validation loaded both manifest schemas, constructed the execution
plan, checked every declared input path and parsed the plant wrapper with
`bash -n`. Each exited 0. For the dry run, the gate's exact argv arrays and
action ran from the repository root. The plant dispatch used an inert `uv`
stub that checked every argument, checked the output location, and reported the
three variant names. The manual replay above ran the plant checks directly.

| Gate command                    | Dry-run exit | Seconds           | Deadline seconds |
| ------------------------------- | ------------ | ----------------- | ---------------- |
| `make lint`                     | 0            | 20.839            | 75               |
| `make validate`                 | 0            | 47.895            | 150              |
| Plant dispatch, with inert stub | 0            | 0.255             | 120              |
| `make test-all`                 | Held         | 1,380 (prior run) | 2,100            |
| `/usr/bin/true`                 | 0            | 0.003             | 3                |

The predicted gate runtime is **1,455.0 s** before lock wait. It uses the
2.031 s direct plant replay, the measured dispatch and light checks, and
3.956 s of fingerprint overhead measured for the prior four-check gate.
The plan's deadlines total **2,728 s**, including 56 fingerprint steps at
5 s each. The plant dispatch deadline also leaves 30 s beyond the 90 s sum
of its declared check and patch steps. The gate and full suite remain unrun.

During iteration, lint exited 2 for an unused stub variable, and validation
exited 2 twice when the fixture and then its Scrut document needed their Git
environment reset as the first command. The successful dry runs above used the
corrected files.
