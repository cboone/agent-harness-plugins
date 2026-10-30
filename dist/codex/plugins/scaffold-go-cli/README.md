# Scaffold Go CLI

Scaffold a complete Go CLI project with Cobra, GoReleaser, GitHub Actions and Homebrew tap support, or add version metadata to an existing Cobra CLI.

**Requires:** Go and [`gh`](https://cli.github.com/) for refreshing pinned GitHub Actions commit SHAs. Identity discovery also uses `gh`, with manual entry available.

**Type:** Skill
**Trigger:** `/scaffold-go-cli`

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## What It Does

Generates the full boilerplate for a new Go CLI project: `main.go`, `cmd/root.go`, `go.mod`, `Makefile`, `.gitignore`, `.goreleaser.yml`, CI and release workflows, `LICENSE`, `README`, and directory stubs. Supports optional Viper config management and Charmbracelet TUI dependencies.

## Usage

```text
/scaffold-go-cli
```

The skill prompts for project name, module path, description, and optional features during setup.

## Examples

- "scaffold go cli": starts the interactive scaffolding process
- "new go cli": same behavior
- "start a go cli project": same behavior

## Recommended Permissions

This skill runs git, GitHub CLI, and Go commands that trigger permission prompts. To allow them automatically, add these rules to your `.claude/settings.json` (project-wide) or `~/.claude/settings.json` (global):

```json
{
  "permissions": {
    "allow": ["Bash(git init*)", "Bash(git add *)", "Bash(git commit *)", "Bash(git config *)", "Bash(git remote *)", "Bash(gh api user*)", "Bash(gh repo view*)", "Bash(gh issue create *)", "Bash(go build*)", "Bash(go get *)", "Bash(go mod *)", "Bash(mktemp -u \"${TMPDIR:-/tmp}/gh-issue-body-*\")", "Bash(rm -f *gh-issue-body-*)"]
  }
}
```

## See Also

- [Scaffold New Repo](../scaffold-new-repo/README.md): language-agnostic repo boilerplate (included automatically)
- [Write Go Code](../write-go-code/README.md): Go style guide for writing code in the new project
- [All plugins](../../../../README.md)

## Additional workflows

For an existing CLI, request "add a version command" or "add build metadata". Only the version workflow runs; it preserves the existing project. See `skills/scaffold-go-cli/references/existing-cli-version/workflow.md`.
