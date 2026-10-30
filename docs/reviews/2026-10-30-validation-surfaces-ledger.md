# Validation surfaces review ledger

Base: `5205fada80635f7d9dd4a1967c94a256e60a99cb`.
Scope: [issue 518](https://github.com/cboone/agent-harness-plugins/issues/518), with retired OpenCode item 3 dropped by TOOLING's mailbox decision. No live configuration changes.

Current state: local preparation and validation are recorded. Publication is held at the explicit stop before push for the Semgrep Pro-rule Inbox decision (`tl5`). No branch was pushed and no PR exists.

## Structural loop

Round 1, Nit threshold, reviewed `b2155933` and its complete clean tree against the base. Anti-patterns and report-only simplify ran in parallel, each through fresh `codex exec`, model `gpt-6.1-sol`, effort `high`, window `872000`, read-only sandbox, approval never and web search disabled. Both completed with valid schemas. Anti-pattern coverage was complete; generated mirrors were excluded. No lasting changes or snapshot movement were found. Artifacts: `/tmp/518-review.Z35FQa/`.

| Reviewer label | Assessed severity | Finding and disposition                                                                                                                                                                                             | Review again                     |
| -------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| important      | Important         | Shorter nested fences exposed example requirement text as real declarations. Taken: track fence character and length, valid closing tails and valid backtick info; add nested and invalid-opening regression cases. | Yes, parser behavior changes.    |
| nit            | Nit               | Scaffold headers copied wording that promised repository creation. Taken: describe optional identity discovery and manual fallback in all five headers and the changed root tool bullets.                           | No, docs only.                   |
| nit            | Nit               | Zsh header presented available optional checks as prerequisites. Taken: distinguish zsh from checks using available tools.                                                                                          | No, docs only.                   |
| suggestion     | Nit               | Rule 24 duplicated the existing JSON conversion. Taken: reuse `JQ_RAW` and `map(raw)`.                                                                                                                              | No, same serialization behavior. |

No labels were downgraded. Round 2 advances to Important because round 1 took an Important behavior change. No earlier defect class has recurred in a later review round. This loop is not yet clean.

## Tests and plants

The first focused run found a missing requirement marker for Use Git: removing its name from the grouped bullet passed. Added its marker and patch bump. An audit mapped every existing root external-tools bullet to its plugin README and found no other missing markers.

| Planted defect                                                                                    | Instrument                | Measured result                                                                                                                                                   | Regression case                                                                         |
| ------------------------------------------------------------------------------------------------- | ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Unrelated manifest description after rebuild                                                      | Rule 24                   | Validator exits 1 with manifest parity finding                                                                                                                    | `manifest-description`                                                                  |
| Marketplace, plugin opening or root cell drift                                                    | Rule 24                   | Each exits 1 with its named parity finding                                                                                                                        | Matching description fixtures                                                           |
| Missing or duplicate root row                                                                     | Rule 24                   | Exits 1 with row cardinality finding                                                                                                                              | Root row fixtures                                                                       |
| Deleted, grouped-member or misplaced tool bullet                                                  | Rule 24                   | Deleted and misplaced bullets exit 1; missing marker found and fixed before acceptance                                                                            | Tool bullet fixtures                                                                    |
| Original reviewer count and generator numeric comment                                             | Rule 25                   | Each exits 1 with count-free prose finding                                                                                                                        | Count fixtures                                                                          |
| Each description assertion, row assertion, tools assertion or count assertion disabled separately | Committed Scrut assertion | All six targeted tests failed; five observed unexpected validator exit 0, while the row test rejected the missing diagnostic despite the tools error still firing | Cases extracted verbatim from the committed Scrut document in `/tmp/518-plants.WLEUaZ/` |

Positive cases cover the valid catalog, wrapped openings, escaped table pipes and requirement text inside fenced examples. Final acceptance and the nested-fence judge plant remain pending.

## Validation

Pinned dependency install: `corepack yarn install --immutable`, passed without lockfile or package changes. Initial Markdown tooling was unavailable before that install.

`make test-all` ran normally and stopped at the known baseline `bin/check-fixture-environments --review-paths` errors in `tests/fixtures/review-submodule-fixture` at lines 132, 133, 134 and 254. Markdown lint, Prettier, ShellCheck and shfmt passed before that failure. The fixture is outside scope and unchanged. Log: `/tmp/518-test-all.log`.

Correctness review, trims, final Semgrep baseline, final lint, full Scrut acceptance, version check, tidy and publication remain pending.

## First Important round and structural decision

Round 2 reviewed `c0c6dae1`, with the same settings and source coverage. Both replies passed their output schemas, but the simplify invocation was later found incomplete and its clean claim withdrawn. Snapshot comparison found no changes or scope movement. Anti-patterns returned two `important` labels, assessed Important without downgrade:

- HTML-comment fence recognition still hid real requirement text in rule 24. Taken as a recurrence stop, with no incremental parser patch. A disposable clone after mirror rebuild reproduced validator exit 0 and `All plugin validations passed` despite the missing Commit tools bullet. Evidence: `/tmp/518-comment-plant.log`.
- Pre-existing toggle-only sibling parsers in rules 21 and 23 retain the shorter-fence problem. Recorded outside scope by TOOLING's explicit decision, without changing those rules. Their risk remains Important; this is a scope exclusion, not a severity downgrade.

End state: **stopped: recurring defect**. TOOLING selected a CommonMark parser helper for rule 24. No parser was a direct dependency, so work stopped at that dependency gate. TOOLING then approved promoting the existing `markdown-it` resolution `15.0.3`, supplied transitively by `markdownlint-rule-relative-links`, without downloads or other lockfile changes. `YARN_ENABLE_NETWORK=0 corepack yarn install --immutable-cache` passed; the workspace direct-entry line is the entire lockfile diff, with every existing resolution and integrity checksum unchanged.

The new helper uses parsed block and inline tokens for openings, table rows, headings and requirement markers. HTML and code tokens are not prose declarations; tools must occur in an actual bullet list. The next structural review is the second Important round, not a new Nit round. Rules 21 and 23 remain unchanged and must be named as follow-up in the PR body.

## Parser verification in progress

The revised tools document passed all 21 cases before the standalone-paragraph fixture was strengthened with a separating blank line. Its syntax matrix covers HTML comments and blocks, nested and indented fences, indented code, tildes, unclosed fences, visible requirements before and after those blocks, hidden root rows and bullets, and comments before openings. Parser-only cases avoid rebuilding unrelated mirrors; the original integration cases still run the full validator.

The initial HTML cases used a print format that inserted a blank line between every supplied line. That changes CommonMark HTML-block termination. The fixture was corrected, and the passing run uses the intended contiguous lines. A prior focused Bash run was invalidated by editing the executing fixture between commands; its syntax/offset failures are not acceptance evidence.

The old full Scrut run was terminated before parser edits at the cwd-confirmed owned make PID `10995`, exit 143. It reported 53 finished documents, including one `environment-isolation` failure, but no complete suite summary. It is incomplete, not a pass. No owned descendants remained after stopping it. Final full validation will take TOOLING's shared atomic suite lock and use `SCRUT_JOBS=2`; iteration runs only touched documents.

Description/row regression passed all 10 cases and count regression passed all 3 cases with the AST helper. The original syntax document passed all 21 cases; the standalone paragraph case was then strengthened and measured as expected exit 1. The first AST judge run found that shortening the outer fence did not expose a declaration in the existing nested fixture, so that plant stayed green. The fixture now places declarations both before and after the inner bare closing fence, covering both the original toggle defect and outer-fence shortening. This is a fixture sensitivity correction, not a claim that the initial plant failed. The lower-level scaffold header observation from the first Important round was also taken: Go/Rust workflows need `gh` for final pinned-action refresh even when identity discovery falls back to manual entry.

## Shipping parser plants and second Important round

The shipping AST helper passed description/row regression (10 cases), count regression (3 cases), and the tools matrix (21 cases before the final fixture strengthening). All thirteen judge plants now fail their targeted Scrut assertion with valid JavaScript/Bash syntax: manifest/opening/root descriptions, row cardinality, tool requirement, actual bullet membership, HTML comment/block context, nested/indented/tilde/unclosed code and validator-helper integration. The first nested mutation stayed green; after strengthening the fixture, its valid control exits 0 and the mutant fails with unexpected helper exit 1. Artifacts: `/tmp/518-ast-plants.u64qvq/`, including the original results and the separate strengthened result.

Round 3, second Important threshold, reviewed `e144ade8` through full anti-patterns and report-only simplify. Both completed with full source coverage and valid schemas, and no lasting changes or snapshot movement. Anti-patterns found one `important` dependency-provisioning defect, assessed Important and taken: fresh Scrut CI jobs and the release job did not install the new workspace parser dependency. Both now reuse the existing pinned Node/Corepack/Yarn setup before consuming validation. The lint job already had it. This changes job behavior, so the next structural round is Critical-only. It is a new dependency-integration class, not a parsing recurrence. Simplify returned no findings.

The runtime setup guard extends the existing `repo-tooling.md` suite. It checks every current validator-consuming job and requires Corepack, the pinned Node setup, immutable dependency installation and validation in that order. The complete touched document passed 24 cases. Workflow Actionlint passed; cold GitHub jobs remain unrun locally.

### Invocation correction

A prompt-preparation race omitted the report-only override from the first-Important simplify prompt. Its output schema was valid, but that does not establish a complete invocation; the earlier clean claim is withdrawn. The first Nit simplify included the full override. The same preparation mistake affected the first round-3 simplify launch; the run was stopped by its recorded PID `39893`, exit 143, and no result was accepted. Source stayed unchanged under the read-only sandbox. The replacement began only after the full prompt was written; its logged prompt contains the override and snapshot, and its validated result is `round3-simplify-complete.json`. Both incomplete attempts remain recorded, with no count reset and no claim that failed review evidence was clean.

## Structural completion and correctness review

The Critical-only structural round reviewed `3a971d77` with complete source coverage, valid anti-pattern and simplify results, no new findings at any reported severity, and no lasting changes or snapshot movement. Structural end state: **clean at Critical**, for static review only. Runtime-install omission plants for the Scrut and release jobs each made the committed runtime guard fail with its missing-step diagnostic; artifacts: `/tmp/518-runtime-plants.Nt9Pkl/`.

The correctness Nit round ran code, errors, tests and comments through the installed helper on the same snapshot, model `gpt-6.1-sol`, effort `high`, window `872000`, read-only. Types were omitted because no typed API changed. All four child exit statuses were 0 with valid nonempty schema results and full reported coverage. The runner emitted `child setpgid (61640 to 61640): Operation not permitted`; this diagnostic is retained, while individual completion evidence shows all four aspects completed. That PID was absent after completion. Effective fallback guidance includes `CLAUDE.md`, matching the queried Codex setting; the helper already includes that name.

Code, errors and comments returned no findings. Tests returned reviewer label `suggestion`, assessed Nit: real Requirements and Prerequisites headings had no negative regression. Taken by adding one negative per heading form, without Requires markers. The fix changes tests only, so no further behavior-review round is required. End state after verification: **ended: fixes changed no behavior**. Artifacts: `/tmp/518-review.Z35FQa/correctness-nit/`. Heading-specific judge plants remain pending.

## Heading verification and trims

Both heading controls exited 1 with their expected missing-tools diagnostic. Disabling Requirements recognition and Prerequisites recognition separately left valid JavaScript syntax and made each committed test fail. Artifacts: `/tmp/518-heading-plants.UmuwHD/`. Correctness end state: **ended: fixes changed no behavior**.

One trim round ran through fresh read-only Codex contexts, `gpt-6.1-sol`, `low`, window `872000`. Text output passed the file-list/full-proposal checks. Took the two requirement-header rewrites and both ledger wording improvements, preserving the exact print-format mechanism. No canonical summary, runtime marker, mandatory policy or measured evidence changed.

The comment reply had a file list but a truncated table with no complete after/reason. It is malformed, not a clean trim result. The skill's inline fallback classified all six listed files against the changed-comment scope: workflows and Prettier ignore had no new comments to trim; helper comments and literal-Markdown/ShellCheck annotations were retained; rule 24's purpose comment was retained; rule 25's development-history wording was replaced with a current count-free policy comment. No second Codex trim run was used. These edits change comments and prose only. Logs and replies remain in `/tmp/518-review.Z35FQa/trim-*`.

Semgrep baseline, final lint/full-suite acceptance, final version audit, tidy and publication remain pending.

## Semgrep coverage stop

Semgrep `1.180.0` ran the required native baseline comparison in the disposable shared clone `/tmp/518-semgrep.sJjghx/repo`, verified at source head `8b95e47146e4d5bdf0b719f1a6e29b7a5f448b6d`. Command: `SEMGREP_REPO_NAME=cboone/agent-harness-plugins semgrep scan --config auto --baseline-commit 5205fada80635f7d9dd4a1967c94a256e60a99cb --json --output /tmp/518-semgrep.sJjghx/results.json`.

Exit 0, 409 rules, 36 scanned targets and zero findings do **not** establish a clean scan: the JSON contains four coverage diagnostics.

- Three `Internal matching error` entries affect the new JavaScript helper. The CryptoJS weak-algorithm, Express CORS and Koa CORS rules use `metavariable-name:module(s)`, which the installed engine reports as supported only in Pro.
- One `PartialParsing` entry affects Bash arithmetic in `bin/validate-plugins`, with reported spans at lines 749, 762-763 and 782. Those source lines are byte-identical to the fixed comparison base, verified independently. Their pre-existing status does not make this scan complete.

Concise diagnostics are committed in `2026-10-30-validation-surfaces-semgrep.json`; full JSON, log, source/clone heads and summary remain in the recorded scratch directory. TOOLING received a stop report for a supported scanner/configuration or explicit coverage-exception decision. No rule exclusions, upgrade or retry were attempted. This is **incomplete**, not clean.

At that coverage gate, final lint, the locked full suite, final version audit and tidy were still pending. TOOLING subsequently authorized completing local preparation while holding publication. The earlier full-suite attempt was terminated and cannot satisfy acceptance. The known baseline fixture lint failure remains outside scope.

## Final local validation

TOOLING relayed the standing shell exception for the pre-existing Bash partial parse. Current `/bin/bash -n bin/validate-plugins` and ShellCheck both pass; the reported arithmetic spans are unchanged from the comparison base. The three Pro-only JavaScript rule errors remain an open Inbox decision (`tl5`). No rule exclusion, engine upgrade or scanner retry occurred, and the Semgrep result is not called clean.

`lint-and-fix --no-push` ran scoped Markdown fixes, Prettier and shfmt without changing files. Scrut snapshots were check-only under repository policy. `make lint` passed Markdown, Prettier, ShellCheck and shfmt, then failed only the preannounced `review-submodule-fixture` operand guard. Actionlint passed separately. Lint status is qualified failure outside scope, not success; there were no fix commits to create.

The final suite acquired the atomic shared lock and held it through the checks, using `SCRUT_JOBS=2`. Individual results at frozen head `2be6057a8c342cf9db767d23a25c3af9874836e2`:

| Check                                       | Measured result                                                                    |
| ------------------------------------------- | ---------------------------------------------------------------------------------- |
| Normal `make test-all`                      | Exit 2 at the known fixture operand guard; no `make -s` used.                      |
| `make validate`                             | Exit 0, all JSON/plugin checks passed.                                             |
| Full `make test-scrut SCRUT_JOBS=2`         | 57 of 59 documents passed; two failed. All added surface/count/tools cases passed. |
| `environment-isolation`                     | Its sole failed case invokes the same known operand guard; 50 passed, 1 failed.    |
| Full-run `codex-aspects`                    | 31 passed, 1 timed out in the repeated-INT cleanup case, 51 skipped.               |
| Authorized foreground `codex-aspects` rerun | All 83 cases passed, no skipped cases, exit 0, measured runtime 48.77 seconds.     |

The full-run timeout was caused by the check driver backgrounding Make for PID tracking, which made child Bash inherit ignored `SIGINT`. Controlled foreground/background Bash and minimal-Make probes reproduced that signal-disposition difference. The focused rerun ran in the foreground with unchanged document/helper SHA-256 hashes. TOOLING accepted this cause and the foreground rerun as that document's result, with no full rerun. The failed full run remains recorded, not rewritten as a pass. Two identified leftover processes from the invalid interrupt case were stopped by recorded PIDs `25157` and `25165`, parent first; the helper's recorded process group was then empty.

Load averages at the focused rerun's start were 12.09/10.86/10.90 over 1/5/15 minutes on 18 logical CPUs; end values were 11.36/10.82/10.88. The separate full-run load observation was taken after its timeout and is not a start-time measurement. No load attribution is claimed. Logs and metrics: `/tmp/518-final-{test-all,validate,test-scrut}.log`, `/tmp/518-final-checks.status`, `/tmp/518-codex-aspects-rerun.{json,log}` and `/tmp/518-full-load-observation.json`. The shared lock was released when the full run ended.

The repository check-versions audit passed all twelve exact patch bumps, catalog coverage, SemVer and current/base dual-manifest ownership. The audited plugin file hashes remained unchanged through the full and focused runs. Report: `/tmp/518-final-version-audit.json`.

## Pre-push handoff

Implementation, reviews, trims, plants and local checks are recorded. The remaining qualifications are the known baseline fixture failure and the Pro-rule coverage decision; the Bash coverage exception and the interrupt-driver correction are explicitly recorded. Final signed tidy retains a pre-tidy backup and verifies exact tree equality, with its resulting refs/signatures reported through the worker checkpoint and mailbox. Stop before pushing for `tl5`, as TOOLING directed. No live configuration was installed or enabled. TOOLING owns merging.
