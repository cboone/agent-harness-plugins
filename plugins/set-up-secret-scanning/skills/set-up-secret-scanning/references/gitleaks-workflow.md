# Gitleaks GitHub Actions Workflow Template

Use this template on GitHub.com. The `cboone/gh-actions` reusable workflow runs the gitleaks CLI directly.

## Template

```yaml
name: gitleaks

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  # The caller job prefixes every reusable-workflow check row; keep it tool-specific.
  gitleaks:
    uses: cboone/gh-actions/.github/workflows/scan-for-secrets.yml@185c2dcbdbab13f26fa88412f7e972a958dbb135 # v6.0.0
    with:
      tool: gitleaks
```

## Notes

- The reusable workflow uses the gitleaks CLI directly, not `gitleaks/gitleaks-action`. The CLI works without a license for both personal and organization repositories.
- Runs on pushes to `main` (post-merge) and on every pull request, so all merged code is scanned and proposed changes are scanned before merge.
- `workflow_dispatch` allows manual triggering from the GitHub Actions UI, useful for re-scanning history after a gitleaks rule update.
- The reusable workflow handles checkout with `fetch-depth: 0` and tool installation internally.
- Pull requests use rules and ignores from the exact base revision. See [Pull Request Configuration Trust](./gitleaks-config.md#pull-request-configuration-trust) for file selection and defaults.
- The job logs each finding's fingerprint, file, line, and rule with the matched secret redacted. The PR scan requires `job.workflow_repository` and `job.workflow_sha`, which are unavailable on GitHub Enterprise Server.
- `permissions: contents: read` grants the minimum access needed for scanning. Reusable workflows cannot elevate permissions beyond what the caller grants.
