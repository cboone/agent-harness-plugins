# Scaffold New Repo

Scaffold language-agnostic repository files: LICENSE, README, CHANGELOG, .gitignore, agent config and plans, with optional community files.

**Requires:** optional [`gh`](https://cli.github.com/) for GitHub identity discovery, with manual entry available.

**Type:** Skill
**Trigger:** `/scaffold-new-repo`

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## What It Does

Generates LICENSE (MIT), README.md, a project-type-specific `.gitignore`, agent config files (`AGENTS.md`, `CLAUDE.md` symlink, `.claude/settings.json`, `.github/copilot-instructions.md`), and a `docs/plans/` directory. Infers the project type from an existing `.gitignore` when possible. Supports Go CLI, Go library, Shell, JavaScript, Ruby, Zig CLI, and generic project types.

## Usage

```text
/scaffold-new-repo
```

The skill prompts for project name, description, and type during setup.

## Examples

- "scaffold a new repo": starts the interactive scaffolding process
- "new repo": same behavior
- "start a new project": same behavior

## Recommended Permissions

This skill runs git and GitHub CLI commands that trigger permission prompts. To allow them automatically, add these rules to your `.claude/settings.json` (project-wide) or `~/.claude/settings.json` (global):

```json
{
  "permissions": {
    "allow": ["Bash(git init*)", "Bash(git add *)", "Bash(git commit *)", "Bash(git config *)", "Bash(gh api user*)"]
  }
}
```

## See Also

- [Scaffold Go CLI](../scaffold-go-cli/README.md): Go CLI-specific scaffolding (includes this boilerplate)
- [Set-Up Secret Scanning](../set-up-secret-scanning/README.md): add secret scanning after scaffolding
- [All plugins](../../../../README.md)

## Additional workflows

For "add community files" or a community-files mode selection, follow `skills/scaffold-new-repo/references/community-files/workflow.md` without regenerating foundation files. Full scaffolding offers this step optionally; it detects actual project tooling and preserves overwrite approval.
