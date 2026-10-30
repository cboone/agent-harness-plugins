# Set-Up Installers

Set up installer and distribution methods for Go, Swift, Rust and Zig projects, configure GoReleaser publishing, and write or update Homebrew formulae.

**Requires:** [`gh`](https://cli.github.com/) for repository and tap discovery or publishing; optional [`goreleaser`](https://goreleaser.com/) for configuration checks; [Homebrew](https://brew.sh/) for formula validation

**Type:** Skill
**Trigger:** `/set-up-installers`

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## Supported Languages

| Language | Homebrew | go install | cargo install | Release Workflow        |
| -------- | -------- | ---------- | ------------- | ----------------------- |
| Go       | Yes      | Yes        | -             | Yes (unless GoReleaser) |
| Swift    | Yes      | -          | -             | Yes                     |
| Rust     | Yes      | -          | Yes           | Yes                     |
| Zig      | Yes      | -          | -             | Yes                     |

## What It Does

Detects the project language and existing release infrastructure, then generates appropriate distribution files:

- **Homebrew**: standalone tap formula (cross-platform or macOS-only), with optional issue creation on the homebrew-tap repo. Defers to GoReleaser when already configured.
- **go install**: verifies Go module compatibility and adds README instructions
- **cargo install**: verifies Rust crate compatibility and adds README instructions
- **Release workflow**: generates `.github/workflows/release.yml` with language-specific build matrix, checksums, and GitHub Release creation

## Usage

```text
/set-up-installers
```

Pass an argument to skip the selection prompt:

```text
/set-up-installers homebrew
/set-up-installers go-install
/set-up-installers cargo-install
```

## Examples

- `/set-up-installers`: walks through all applicable installer types interactively
- `/set-up-installers homebrew`: sets up only Homebrew distribution

## See Also

- [Add GoReleaser Homebrew](#additional-workflows): add GoReleaser with Homebrew tap publishing (release pipeline)
- [Scaffold Go CLI](../scaffold-go-cli/README.md): scaffold a full Go CLI project (includes GoReleaser)
- [All plugins](../../../../README.md)

## Additional workflows

The GoReleaser mode uses authenticated `gh` and optionally `goreleaser` for local validation. Formula validation uses Homebrew; report unavailable checks. The modes are documented in `skills/set-up-installers/references/goreleaser/workflow.md` and `skills/set-up-installers/references/homebrew-formula/workflow.md`.
