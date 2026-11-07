# Verified plant tool cache

Issue: [agent-harness-plugins 743](https://github.com/cboone/agent-harness-plugins/issues/743).
Start: CONDUCTOR gate `de902e9b`, Codex profile `normal-max-high`.
Status: TOOLING's measurement-first restart on gate `de902e9b`. Measure trusted
bundles, subjects and other code separately before building. If subjects dominate,
stop for a phase/workspace decision; bundle caching remains conditional.

## Existing paths and scope decision

`checked-gate` does not copy its own executable. `checked_core._command`
creates temporary capture and Python-cache storage, with bytecode writes disabled.
`checked-plant.run_variant` copies declared inputs into a fresh mutable subject,
executes baseline, applies a patch, then deletes and reconstructs the subject
before restored green. Those inputs can include executable helpers.
`tests/checked_gate_test.py` also builds disposable runner copies for source plants.

Two interpretations need a scope decision before implementation:

- Cache trusted runner bundles; preserve mutable subject copies. This preserves
  existing setup, patch and restoration behavior. The zero-new-executable target
  applies to trusted runner bundles only; subjects still write executable files.
- Include code-under-test copies in that target. Fresh subjects cannot simply
  become shared immutable entries: setup and checks can write them, baseline
  effects currently carry into the patched check, and restoration removes
  generated files. This needs an explicit phase/workspace contract before code,
  including how concurrent runs retain private state. It must not silently
  weaken isolation or change which baseline a plant proves.

TOOLING accepted bundle-only scope conditionally: first measure a representative
source-plant set and an ordinary plant. Build only if trusted bundles contribute
meaningfully; stop if subject copies dominate. SL-VF's layout remains unchanged.

## Bundle design and prior art

Extend plant-defects with a content-addressed whole-bundle snapshot operation.
Hash sorted relative paths, content digests and modes. Use an owned per-user cache
outside worktrees; verify membership, ownership, hashes, modes and nonsymlink
directory paths before reuse. Publish atomically; concurrent first fills must
converge safely. Corruption or a mismatched key refuses execution.

Preserve the whole-bundle directory and manifest's `source`, `version` and `files`.
SL-VF's `--helper-bundle` and `--helper-manifest` remain unchanged; accept both
1.3.0 and new receipts. Record cache identity only in new evidence. Workers finish
active gates on their pinned bundle, then verify and adopt another between gates.
SL-VF's named preparers remain unchanged under the recommended scope; item 47
still checks their disposable inputs.

[Nix verification](https://nix.dev/manual/nix/2.18/command-ref/new-cli/nix3-store-verify)
informs content identity and verification; no Nix dependency is needed.
[uv caching](https://docs.astral.sh/uv/concepts/cache/) informs concurrent reuse
and immutable storage, without this bundle's mode and membership contract.
[pre-commit](https://pre-commit.com/#managing-ci-caches) informs persistent per-user
placement; environment reuse alone does not verify every helper.

## Validation and delivery

Commit a measurement script and run the identical plant set before and after,
capturing new executable launches, wall time and sampler CPU windows for XProtect,
syspolicyd and trustd. Save raw output and gate environments in mailbox evidence;
generate figures from output. Unavailable coverage stays unavailable.

Add named plants for content tampering, changed modes, symlink replacement,
simulated key collision and concurrent first fill, plus unchanged-cache reuse
without writes. Run the required load and fixture-validity preflight and unchanged
baseline before gated plants. Follow the full local review order, signed commits,
version checks, generated mirrors, baseline Semgrep, final lint and exact-tree tidy.
The final head must contain current origin/main; run the heavy locked full suite
and repository checks there. Open a ready PR with green CI and generated figures,
then report to TOOLING. No merge, release or live activation.
