# Changelog

## 1.4.0

- Add spec and per-check environment declarations, an explicit passthrough
  allowlist, worktree-relative paths and aggregated prerequisite refusals.
- Fingerprint resolved nonsecret values; record marked secrets by name and
  presence only. Mask split and overlapping output, retain masked interrupted
  diagnostics and refuse secret collisions with public metadata.
- Reject unknown environment-aware keys; warn by name about ambiguous legacy
  environment-like keys while keeping inherited execution and inert metadata.
- Keep inherited environments and schema-1 semantics for legacy specs.
  Environment-aware runs that record their manifest use schema 2, which released
  1.3.0 and earlier verifiers cannot read. Preflight refusals retain failed
  schema-1 receipts without a manifest. New verifiers still read old receipts.

## 1.3.0

- Route command, pipeline-stage and process-inspection launches through one
  active-deadline check immediately before launch, guarded by script AST checks.
- Include allocation publication and parent-state audit-lock waits in call
  limits, and refuse expired calls immediately before process creation.
- Use independent inclusive wall-clock limits for supervised calls, with
  cooperative TERM unwinding and recorded containment ownership.
- Preserve EPERM and phase deadline causes separately, failing closed when group
  cleanup cannot be confirmed.
- Add optional `git_timeout` for Git initialization, patch validation and patch
  application. The default remains the manifest's `timeout`.
- Keep restart-fixture assertion diagnostics free of captured runner output.
