# Queue 5 Codex defaults local review

Stopped before step 1 on `feat/codex-model-default`. The review input was `1ce2d4d9540d5d853f5967e37eab759467481642` at fixed merge base `0bedc5abfd7f069921a848c8645e776433c6973f` (`origin/main`). Both input commits had valid signatures. The outer fixing process used `gpt-6.2-sol` at `medium`. The brief establishes zero prior rounds.

The installed `review-pr-with-codex` 2.4.0 helper `scripts/codex-aspects` starts every reviewer with `&` at lines 1404–1406 and waits at line 1416. The installed `review-anti-patterns` 1.3.1 helper `scripts/run-codex-review` also starts Codex with `&` at lines 435–453 and waits at line 455. The brief requires each reviewer to run in the foreground and expressly prohibits backgrounding. Resume when the conductor provides a foreground route or confirms that the installed helpers' supervised child launches are authorized under this brief.

- Step 1, anti-patterns and cleanup: zero rounds. Stopped at the foreground gate before launch.
- Step 2, focused review: zero rounds. Pending step 1.
- Step 3, trims: zero rounds. Pending steps 1 and 2.
- Step 4, lint and validation: pending. The final lint pass, `make test-all`, version check and 59 plants plus one control have no result from this run. The brief reports earlier build checks and interrupted heavy-lock admission.
- Step 5, tidy: pending. The review input tree is preserved by the original signed commits.

No reviewer findings were taken or recorded. Both review loops are unstarted and have no review end state. No branch design calls were made. The [branch audit](2026-12-02-q5-codex-defaults-audit.md) and [plant manifest](../../docs/reviews/2026-12-02-q5-codex-defaults-plants/2026-12-02-q5-codex-defaults-plants.json) carry the existing coverage inventory. Step 6 belongs to the conductor.

## Step 1 retry and stop

Reviewed `feat/codex-model-default` at `63b8494e8147492acc83b71959dd69d3970b1b7a` against `0bedc5abfd7f069921a848c8645e776433c6973f` (`origin/main`). Both attempts used the same snapshot, `dd1836f721075bce903aba9a962c07b59099e9a8`. The installed `review-anti-patterns` 1.3.1 and `review-pr-with-codex` 2.4.0 helpers used their read-only Codex settings, `gpt-6.1-sol`, `high` and `872000`, with stdin closed. The helpers checked the prompt hashes at launch.

The first attempt returned five child exit records of 0 with receipts, and all five reviewers showed model progress within seven seconds. The coordinating shell exited 2 before recording the helper waits. That attempt is unavailable as round evidence. The retry used a supervisor written to a file and recorded the anti-patterns helper, cleanup helper and progress observer all exiting 0. All five nested Codex processes recorded exit 0 and showed model progress in 6–10 seconds. The nonempty replies matched their receipts and the expected output schemas. The final scope comparison found no lasting changes to the captured inputs.

The retry's anti-patterns reply returned `failure` and `complete: false`. It reported 97 non-generated files, 9,047 full-file lines and 628,147 bytes beyond its full-reading capacity, and stopped before walking the checklist. It proposed three batches at the same pinned range: plugin sources and build tooling with the development guide, `tests/`, and review records and the plant manifest. The prescribed fresh, read-only Claude Agent fallback was unavailable in this session. Full coverage remains open.

### Findings held at the gate

- `important`, anti-patterns first attempt, “Tests that cannot fail: --bundled skips every per-profile check.” The incomplete first attempt does not supply accepted round evidence. Direct source inspection confirms that the inner condition at `tests/fixtures/check-anti-patterns-runner:389` compares each profile with `$1` while `$1` is `--bundled`. It skips the six profiles and reaches direct receipt verification without creating its fixture. Our severity is Important because the branch breaks an existing Scrut case. Record and hold at the coverage gate. Fixing this fixture alone would not advance the review loop.
- `suggestion`, cleanup reuse, “Uncited: The settings checks duplicate existing profile routing.” Our severity is Nit. The new settings loop repeats the profile list and profile-to-plugin mapping at `tests/fixtures/check-anti-patterns-runner:155`. Record and hold at the coverage gate. A fixture-only consolidation would not advance the loop.
- `suggestion`, cleanup efficiency, “Uncited: The instruction check launches a separate grep for every inventory row.” Our severity is Nit. The check at `tests/scrut/codex-override-instructions.md:12` launches 53 searches across nine files. Record because the report identifies extra subprocesses but did not measure a runtime effect that justifies replacing the checker. No re-review from this disposition.

### Handoff

- Step 1, anti-patterns and cleanup. One Nit round attempted with one retry, zero complete rounds. All four cleanup angles returned on the retry. End state `stopped: incomplete anti-patterns coverage`. Three findings recorded, zero taken. The conductor can supply the prescribed Claude fallback or authorize the pinned-range batches.
- Step 2, focused review. Zero rounds, unstarted. No loop end state.
- Step 3, trims. Zero rounds, unstarted.
- Step 4, lint and validation. Unrun in this session. No fresh lint, version, `make test-all`, or 59-plant and one-control results. No new boundary tests or plants were added.
- Step 5, tidy. Unstarted. This stop record is the only change from the reviewed HEAD.

No branch design decision was made. Step 6 remains with the conductor.

## Step 1 completed on the authorized batches

Reviewed the committed range `0bedc5abfd7f069921a848c8645e776433c6973f..db2299950717ddcd82a77541d12fe99c305100c8`. The three anti-patterns scopes were disjoint and covered all 97 non-generated paths: 22 source and tooling files, 11 test files and 64 review and plant records. Each nested Codex process used the installed read-only settings (`gpt-6.1-sol`, `high`, `872000`) with stdin closed. Source and tests showed progress after 8 seconds and records after 9 seconds. All three helper and child exits were 0. Each nonempty reply matched its receipt and schema and reported complete coverage. The four cleanup outputs from the prior retry stand under the resume brief.

- `important`, anti-patterns tests batch, “Parallel paths: the bundled profile loop filters against its mode flag.” Important because the filter skips all six bundled runner profiles and fails the existing direct-receipt scenario. Taken by removing the filter from the bundled loop. This corrects the fixture only, so it does not advance the loop. The earlier report of the same defect is consolidated here.
- `suggestion`, cleanup reuse, “Uncited: The settings checks duplicate existing profile routing.” Nit because two copies of the profile list and routing can diverge. Taken by sharing the fixture's profile list and bundled runner lookup. This changes test setup only, so it does not advance the loop.
- `suggestion`, cleanup efficiency, “Uncited: The instruction check launches a separate grep for every inventory row.” Nit because the extra subprocesses have no measured runtime impact. Recorded without edits or a further review.

One Nit round completed. Two findings taken and one recorded. End state `ended: fixes changed no behavior`. The production tree and shared override design were outside the fixture fixes. The existing Scrut document already covers both fixture entry points.

## Step 2 focused review

One Nit round on `8d6f4a326adbfbe651ad3a7465ed091ae2157c44`, snapshot `a5eb123ac220b324eec819a5e4c6746e903d8583`, at the fixed base. Code, comments, errors and tests ran through the installed read-only `codex-aspects` helper with `gpt-6.1-sol`, `high` and `872000`. Types did not apply because the branch defines no new types or schemas. Each child and the helper exited 0. All four replies matched their schemas and receipts, model progress appeared in 6 to 8 seconds, and the post-run comparison found no lasting changes. Zero findings taken or recorded. End state `clean at Nit`.

## Step 3 trims

One parallel read-only trim round covered eight source files and 21 Markdown files at the step 2 HEAD. Both installed helpers used `gpt-6.1-sol`, `low` and `872000`. The comment and prose processes showed model progress after 6 and 7 seconds. Both helper and child exits were 0. Replies matched their receipts, expected shape and full file lists. Comments proposed zero edits. The single prose proposal shortened the introduction to the instruction inventory Scrut document. It preserved the distinction between instruction delivery and model adherence. One edit taken, zero declined. No boundary tests were added and no design calls were made.

## Step 4 validation stop

The validation input was `4ce4137bd8c7d6a97d2923bf33e2e4e90ad8fd85`. The targeted anti-patterns runner Scrut document exited 0 with all three cases passing. The full run acquired the heavy lock at 4:14:43 PM EST on 2026-12-02 and released it after exit 2. Captured check statuses:

- `make lint: exit 0; worktree clean`
- `check-versions: exit 0`
- `make build: exit 0; generated drift: none`

`make test-all` reached all 153 Scrut documents. `test-scrut` exited 1. Three checked-gate restart-plant documents failed with Scrut exit 50:

- `checked-gate-plants-10.md`, `stage-evidence-order`
- `checked-gate-plants-26.md`, `completion-envelope`
- `checked-gate-plants-30.md`, `stage-render-cause`

Each Python case exited 1 after about 60.8 seconds. The diagnostics recorded `null` for the step exit and timeout fields. The cases have a 60-second check budget. The underlying cause remains unverified. The documents, checked-gate tests, budget and plant runner match the fixed base. No independent base run was made. Full output is in `/tmp/q5-review.lWRZmy/test-all.log`.

The failed suite closed the validation gate before the branch's 59 plants and one control started. Step 5 tidy remains pending. The existing model reference in the inventory validator serves its inventory budget. Frozen benchmark values and configuration examples remain outside the configured-default change. Step 6 remains with the conductor.

## Main sync and targeted diagnostics

Signed merge `ea7c380c80a0adcfa5c0f5bd8dc24ac233c6c929` incorporates `origin/main` at `e92941996cbdffa7bb768fc9c940ce018395007d`. Conflicts affected three source manifests and their generated copies, the direct reviewer reference and its generated copy, and the verdict compatibility fixture. The direct reviewer example keeps the direct helper calls from PR #789 and passes empty settings arguments. Both sides' compatibility rows are present.

The three documents named above ran once each on the clean merge head under one heavy lock. All three `make test-scrut` invocations exited 0, with one passing Scrut case each. The 1-, 5- and 15-minute load averages were 7.18, 7.02 and 7.23 at 11:00:00 PM EST and 8.41, 7.48 and 7.35 at 11:03:45 PM EST on 2026-12-02. The original brief cited load near 13 shortly after the earlier run. The rerun logs are in `/tmp/q5-sync.F1ElSL/`.

The policy sets 60 seconds per baseline, red or restored-green check phase, including cleanup reserves. The outer document driver has a 300-second budget. The original assertion read step fields from the top-level plant report, where those fields are absent. Its elapsed time and load do not establish which phase failed or why. On failure, `retain=True` writes the full report, but the default location is inside Scrut's temporary tree and Scrut removes it. The rerun set `CHECKED_PLANT_DIAGNOSTICS_DIR` outside that tree. The passing cases produced no failure reports.

## Final validation and tidy

Validation ran on `976c818b6362c71a29c4184bf9e31e93b604f94b`, tree `9da3502ec298519f8506de436d0456925ff6aae6`. The compatibility fixture preserves main's encoding and adds the branch's row.

- `make lint`, exit 0.
- `make validate`, exit 0.
- `make build`, exit 0. Generated drift check, exit 0.
- `check-versions`, exit 0. Five versions advanced and the catalog covered all 61 plugin directories.
- `make test-all`, exit 0 under the heavy lock. All 154 Scrut documents passed, including partitions 10, 26 and 30.
- `checked-plant run`, exit 0 under the same lock. The evidence check exited 0. All 59 plants reached their named assertions, the one control passed, all 60 restored checks passed, and the inputs were unchanged.

The stage exits come from `/tmp/q5-sync.F1ElSL/validation-summary.log`. The verified plant receipt is `/tmp/q5-sync.F1ElSL/plants/results.json`. The outer logging wrapper exited 2 after the verified checks and lock release. An edit to its script while it was queued caused Bash to read a stray `return` after the locked command. The individual stage exits and receipt were verified separately.

The local backup `feat/codex-model-default-pre-tidy` retains the validated head and signed merge. The branch was rebuilt from the pinned main commit as signed feature, test and documentation commits. The exact-tree comparison against the backup exited 0 at `c239fe7e4e7d0eee6ef01db53b43cfa8cb9f89d1`. This ledger update is the only subsequent tree change. Step 6 remains with the conductor.

## Merge receipt plant budget

The first receipt attempt at `4999459f7155641a63bd633c8b4c9a6b0fb803c0` exited 1. The `pr-request` baseline and restored checks timed out, and the remaining variants and control did not run. The saved gate render and phase diagnostics are in the workstream's `coverage/790-receipts/` folder.

Plant-defects 1.3.3 computes each phase's execution deadline by subtracting two reserves of `min(15, timeout / 3)` seconds. The 15-second timeout allowed 5 seconds for execution. A 60-second timeout allows 30 seconds for execution, including command setup, before cleanup. The prior passing plant run in `/tmp/q5-sync.F1ElSL/plants/` provides the timing baseline. The new receipt run records timings from its own supervision journal in `coverage/790-receipts-2/plant-times.md`.

The receipt helper snapshot is `coverage/790-receipts-2/plant-defects`, copied from installed plant-defects 1.3.3. Its hash manifest has SHA-256 `1e427ed6e27584cfee0f664d9c440380fbe371faf144185bb187444b90c334e5`. The full path is recorded alongside it in `helper-ledger.txt`.
