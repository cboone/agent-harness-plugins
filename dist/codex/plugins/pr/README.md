# PR

Lint, commit, push, and create a pull request in one step with no prompts.

**Type:** Skill
**Trigger:** `/pr`
**Requires:** [`gh`](https://cli.github.com/)

## Installation

See the [marketplace install instructions](../../../../README.md#install).

## What It Does

Stages everything, generates a conventional commit message from the diff, runs project linters to catch issues before pushing, pushes the branch, and opens a PR with an auto-generated title and summary. The title follows the project's own convention when one is enforced in CI (for example, commitlint run against the PR title) or documented in its agent config, and falls back to a house style otherwise. Detects connected GitHub issues from branch names and commit messages, and adds closing references automatically. Publishable issues filed earlier in the session as follow-ups to the branch's work, such as those from [Create Deferred Issues](../create-deferred-issues/README.md), go under a `## Follow-ups` section instead. Private and internal destinations are omitted from public PR bodies, and unknown visibility stops publication until verified. Every filed follow-up is kept out of the closing references, including omitted entries, so merging does not close it. Handles branches with no upstream, checks already-committed plans even when the working tree is clean, and detects when a PR already exists.

When [Trim Text](../trim-text/README.md) is installed, the drafted PR body goes through it before the PR is created, leaving closing references and follow-up sections as drafted. Without it, the draft is used as written.

## Usage

```text
/pr
```

No options. The skill makes opinionated decisions at every step with no prompts.

## Recommended Permissions

This skill runs git and GitHub CLI commands that trigger permission prompts. To allow them automatically, add these rules to your `.claude/settings.json` (project-wide) or `~/.claude/settings.json` (global):

```json
{
  "permissions": {
    "allow": ["Bash(bash \"*/branch-issues\" *)", "Bash(git status*)", "Bash(git diff*)", "Bash(git log *)", "Bash(git add *)", "Bash(git commit *)", "Bash(git push*)", "Bash(git branch *)", "Bash(git fetch *)", "Bash(git merge-base *)", "Bash(git reflog show *)", "Bash(git ls-remote --heads *)", "Bash(git rev-parse *)", "Bash(git remote *)", "Bash(ssh -G *)", "Bash(sed *)", "Bash(grep *)", "Bash(tail *)", "Bash(git mv *)", "Bash(gh repo view *)", "Bash(gh issue view *)", "Bash(gh issue list *)", "Bash(gh pr create *)", "Bash(gh pr view *)", "Bash(gh pr list *)", "Bash(gh pr checks *)", "Bash(gh pr edit *)", "Bash(mktemp -u \"${TMPDIR:-/tmp}/gh-pr-body-*\")", "Bash(rm -f *gh-pr-body-*)"]
  }
}
```

If you already have a `permissions.allow` array, merge these entries into it. Review and adjust the rules to match your security preferences.

## Examples

- "pr": commits, pushes, and creates a pull request
- "create a pr": same behavior
- "push and create pr": same behavior

## See Also

- [Commit](../commit/README.md): commit without creating a PR
- [Review Branch](../review-branch/README.md): summarize branch work before opening a PR
- [Trim Text](../trim-text/README.md): trims the drafted PR body
- [All plugins](../../../../README.md)

## Codex invocation

Invoke `$pr` in the conversation, or select the skill from `/skills`. Natural-language requests use the same workflow. Parent calls load the advertised skill location and pass their continuation block; they do not execute a dollar mention as a tool. Host restrictions still govern every step.
