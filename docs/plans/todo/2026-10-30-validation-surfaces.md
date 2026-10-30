# Validate required catalog surfaces

Issue: [validation gaps](https://github.com/cboone/agent-harness-plugins/issues/518).
Base: `5205fada80635f7d9dd4a1967c94a256e60a99cb`, confirmed against fetched `origin/main`.
State: local preparation complete. Stop before push for TOOLING's Semgrep Pro-rule Inbox decision; final checks and qualifications are in the review ledger.

## Prior art

- Existing `bin/validate-plugins` rules 16, 20 and 22 regenerate into owned temporary directories and compare committed output. Extend this validator and its existing fixture rather than introduce another validation tool.
- The repository's `check-versions` skill audits catalog coverage and manifest version ownership against the actual merge base. Use the same catalog-owned comparison direction for description parity.
- [GitHub's marketplace guidance](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/create-and-share-plugin-marketplaces) groups catalog, manifest and test validation in a local verify command. Retain `make validate` as the local entry point here.
- [Turborepo generators](https://turborepo.dev/docs/guides/generating-code) centralize repeated workspace scaffolding. No generator framework is needed for checks of existing catalog text; the repository already owns generators and freshness checks.

## Proposed work after scope resolution

1. Extend validation for catalog description parity across canonical manifests, plugin README openings and root README cells, plus required root rows and external-tools coverage. Audit current drift and stop on anything nonmechanical.
2. Drop issue item 3, the OpenCode mirror requirement, as superseded. TOOLING confirmed this scope decision through the worker mailbox on 2026-10-30. Current README explicitly retires support, `dist/` contains only `codex`, and the generator is absent. Documentation removal is recorded in `2d6d2306`. Record this resolution in the PR body.
3. Remove hand-maintained skill counts from reviewer prose or derive them mechanically, with a local check guarding the chosen invariant. The stale reviewer count remains; the generator's former numeric comment already uses count-free wording.
4. Add Scrut cases through `tests/fixtures/validate-plugin-fixture`, including valid cases and each original planted defect. Verify plants fail and restored fixtures pass. Document rules in `docs/plugin-development.md`.
5. Complete full local review order, baseline Semgrep, lint, documented `make test-all`, version checks and exact-tree tidy; push a ready PR and report to TOOLING. TOOLING merges. No live configuration changes.

## Scope decisions

Retain description parity across the four issue locations, preserving rule 13's explicit allowance for harness-specific Codex manifest descriptions. Reuse plugin README requirement markers as the external-tool declaration and normalize missing markers and stale root bullet labels mechanically. After fence recognition recurred in the first Important round, TOOLING approved a structural `markdown-it` helper for rule 24 and promotion of the existing locked `15.0.3` resolution to a direct dependency, with no downloads. The offline install changed only the workspace dependency entry; existing resolutions and checksums are unchanged. Existing rule 21/23 fence toggles stay a recorded follow-up. Remove skill-set counts from prose rather than generate a changing number. The existing lockfile dependency install passed after the initial missing Yarn state; no packages were added.
