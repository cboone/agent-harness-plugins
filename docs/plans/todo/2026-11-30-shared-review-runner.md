# Share the Codex review runner

Build on main's launch path for the [shared runner issue](https://github.com/cboone/agent-harness-plugins/issues/738). [PR 781](https://github.com/cboone/agent-harness-plugins/pull/781) shipped fixture Git resets. The [helper snapshot launcher](https://github.com/cboone/agent-harness-plugins/issues/729) can wrap the runner later. Reuse the narrow branch's stub, physical path case and three plants.

## Runner contract

- From the source worktree, pass the workflow profile, full commit SHA, completed prompt and its SHA-256 recorded after writing, model, effort, window and a fresh external capture location. Require the profile's schema, scope and side inputs. Pin any base SHA in the scope. Copy inputs and hash the exact prompt bytes passed to Codex.
- Clear inherited Git overrides for repository discovery, validation and launch. Resolve relative paths physically from the original directory with `CDPATH` unset. Refuse invalid arguments or settings, missing dependencies, invalid worktrees, non-commit or mismatched SHAs, uncommitted review inputs, missing, empty, unreadable or nonregular files, invalid schema or scope, prompt hash mismatch, and unsafe output locations. Reject FIFOs before reading. Reserve a new capture directory with fixed names so a reply cannot alias an input.
- Bind reads to a private detached checkout and give Codex its SHA. Recheck source HEAD and scope immediately before launch and before publication. Drift invalidates the result. Close stdin and use documented flags, with read-only by default and the gated `simplify` profile as the sole writable path.
- Keep the final reply verbatim. Publish a runner-written receipt with the SHA, prompt hash and reply digest, and require consumers to match it to the round before accepting results. Emit the receipt path on stdout on success and runner diagnostics on stderr. Retain Codex stderr and JSONL separately from the reply. Scan only typed diagnostic events for service errors. Installed `codex exec --help` (0.172.0) confirms JSONL on stdout. [Codex event definitions](https://github.com/openai/codex/blob/main/codex-rs/exec/src/exec_events.rs)
- Use `0` for a published, bound reply, `2` for preflight refusal, `3` for process, service or reply failure, and `4` for stale or mismatched results. Preserve signal status and retain the raw child exit in the capture. Callers still check their reply schema and completion rules.

## Rollout and verification

1. **Shared launcher and direct callers.** Own `plugins/review-anti-patterns/scripts/run-codex-review` and distribute executable copies through `build-shared-references` and `make build`. Migrate anti-patterns through its schema and both trims through their proposal checks. Resolve helpers by installed plugin root. Minor bumps for `review-anti-patterns`, `trim-comments` and `trim-text`.
2. **Aspect and loop integration.** Route every `codex-aspects` launch through the bundled copy, including cleanup and `simplify`. Preflight the batch before fan-out. Keep parallel supervision, external startup and the edit gate. For `review-until-clean`, delegated skills use their runner. Document direct Codex via the loop's bundled copy and verify the receipt before transcription, preserving other reviewers' contracts. Minor bumps for `review-pr-with-codex` and `review-until-clean`. Close the issue after both PRs.

Pair every refusal with a stubbed test and plant. Cover Git overrides, `CDPATH`, reply aliases and bounded FIFO refusal. In all five workflows, check success, empty prompt, changed hash and HEAD drift during preparation and execution. Assert stdin EOF, no launch on preflight refusal and no accepted result after drift. Plant identical service-error text in model output and a diagnostic event. Rebuild mirrors, check versions and run `make test-all` per PR.

No hooks files or manifest hooks entries change. TOOLING takes any such change to CONDUCTOR before merge.

## Open design questions

- **Dirty rounds.** Require a caller-authorized committed checkpoint or an explicitly reported fallback. Preserve literal base and scope, and refuse snapshots that cannot be reproduced.
- **Writable simplify.** Give it only the owned checkout. Return a scoped patch and apply it through the existing edit workflow after rechecking source SHA, scope and authorization.
- **Diagnostic compatibility.** Confirm event shapes against supported CLIs before rollout. Fail on terminal service errors and keep stderr for troubleshooting.

## Prior art

- **Codex built-in review** offers `--commit`. Keep full-SHA targeting and use plain `exec` for the current custom prompt and schema contract. [Codex CLI](https://github.com/openai/codex)
- **Crossreview** resolves review targets and uses an argv array. Adopt both, requiring full object IDs and a fixed scope. [Community plugin](https://github.com/nimaloo/cross-model/blob/main/skills/crossreview/SKILL.md)
- **Codex Code Review** pins a cumulative range for multi-commit work. Use fixed range endpoints and add checked capture receipts. [Open-source review runner](https://github.com/Oni-giri/codex-code-review-skill/blob/main/SKILL.md)
