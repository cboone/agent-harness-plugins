# Scaffold Rust CLI

Scaffold a complete Rust CLI project with Cargo, cargo-deny, cargo-nextest, git-cliff, GitHub Actions CI/CD, and Makefile.

**Requires:** Cargo and [`gh`](https://cli.github.com/) for refreshing pinned GitHub Actions commit SHAs. Identity discovery also uses `gh`, with manual entry available.

**Type:** Command
**Trigger:** `/scaffold-rust-cli`

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## What It Does

Generates the full boilerplate for a new Rust CLI project: `Cargo.toml`, `src/main.rs`, `rust-toolchain.toml`, `rustfmt.toml`, `deny.toml`, `typos.toml`, `cliff.toml`, `Makefile`, `.gitignore`, CI and release workflows, `LICENSE`, `README`, `CHANGELOG`, and directory stubs. Supports optional clap argument parsing and macOS-only project configuration.

## Usage

```text
/scaffold-rust-cli
```

The command prompts for project name, description, and optional features during setup.

## Examples

- "scaffold rust cli": starts the interactive scaffolding process
- "new rust cli": same behavior
- "start a rust cli project": same behavior

## Recommended Permissions

This skill runs git, GitHub CLI, and Cargo commands that trigger permission prompts. To allow them automatically, add these rules to your `.claude/settings.json` (project-wide) or `~/.claude/settings.json` (global):

```json
{
  "permissions": {
    "allow": ["Bash(git init*)", "Bash(git add *)", "Bash(git commit *)", "Bash(git config *)", "Bash(gh api user*)", "Bash(cargo build*)"]
  }
}
```

## See Also

- [Scaffold New Repo](../scaffold-new-repo/README.md): language-agnostic repo boilerplate (included automatically)
- [Set-Up Installers](../set-up-installers/README.md): set up Homebrew formula and shell install script after scaffolding
- [All plugins](../../../../README.md)
