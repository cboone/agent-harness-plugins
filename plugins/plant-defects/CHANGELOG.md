# Changelog

## 1.5.0

- Require each checked-plant variant to declare unique assertion evidence.
- Support an optional pytest or unittest failure node that ties the evidence to
  the named assertion.

## 1.4.0

- Measure checked-plant setup and check deadlines in process-tree CPU seconds.
  Use a wall-clock backstop at three times the CPU budget and record which limit
  fired along with both measurements.

## 1.3.4

- Fingerprint the full Git index listing even when it exceeds the 1 MiB check
  output limit.

## 1.3.3

- Allow more time for gate fingerprint Git commands and their process scans.
- Distinguish unavailable fingerprints from changed inputs, and retain the
  first failure alongside any cleanup error.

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
