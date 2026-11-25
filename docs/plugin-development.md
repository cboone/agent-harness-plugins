# Plugin development

Read this before changing plugin sources, catalog metadata or plugin documentation. Unless the surrounding text says otherwise, paths in code spans are relative to the repository root. See [the root instructions](../AGENTS.md) for validation and writing conventions.

## Shell error-output validation

`make validate`, included in `make test-all` and CI, runs
`bin/check-fixture-environments`. The checker preserves the fixture-environment
rules and uses the pinned shfmt JSON AST to inspect shell scripts and Scrut shell
blocks. Keep stderr live, or retain diagnostics through `capture_child`. An
intentional discard or separate replay protocol needs an actual shell comment
`# error-output-allow: reason` on the parsed command line. Quoted marker text does
not grant an exception.

The checker inspects descriptor 2 redirects, duplication, moves and closure in command order. Scrut's default live output forwarding can be asserted directly; local
captures and configured alternative streams require an explicit reason. A Scrut
block that changes the shell stdout descriptor with `exec` also needs explicit
reasons for stderr merges; its forwarding destination cannot be assumed live. The
checker fails on unparseable input. An unavoidable parser limitation requires an
exact file or `FILE#block-N` entry with a reason in
`bin/lib/error-output-policy.json`; stale exceptions fail too. Non-Bash files in
script directories need a named language-specific exclusion in the same policy.

`bin/check-fixture-environments --ast-scope` lists checked units, live forwarding,
named exclusions and embedded operand spans with reasons. Embedded text is not
reparsed as shell code, including commands assembled for another interpreter;
parsed command substitutions inside operands remain checked. Static samples under
`tests/data/error-output/` are copied into isolated trees by the guard tests and
are never executed.

Rare stream-changing forms require reasons at their construct: persistent exec
redirections, unresolved literal-only exec-like names, and coprocesses. Their
diagnostic names the unresolved context. Ordinary variable-named commands,
including `"$@" > file`, retain their existing behavior. Statically resolved
non-exec quoted names remain ordinary calls.

The [guard plan](plans/todo/2026-10-28-guard-error-output.md#accepted-tracking-limits) records the tracking model's two accepted limits.
The rare-form check now rejects both unannotated examples at exec rather than
claiming to derive persistent descriptor state; a reason can exempt the site.

## Plugin layout

A typical skill plugin looks like:

```text
plugins/commit/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── commit/
        └── SKILL.md
```

Skills with longer reference material add a `references/` subdirectory:

```text
plugins/handle-secrets/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    └── handle-secrets/
        ├── SKILL.md
        └── references/
            ├── anti-patterns.md
            ├── checklist.md
            └── ...
```

A skill can ship executable helpers too. `workmux`, `publish-report-board`, `push-notification`, `monitor-pr` and `dependabot` each bundle a `scripts/` directory that the skill body invokes:

```text
plugins/workmux/
├── .claude-plugin/
│   └── plugin.json
├── README.md
├── scripts/
│   ├── compose-issue-prompt
│   ├── launch-workmux
│   └── manage-resource-claims
└── skills/
    └── create-worktree/
        └── SKILL.md
```

`review-until-clean` and `review-pr-with-codex` ship byte-identical copies of `review-scope`, guarded by a scrut testcase. `review-pr-with-codex` takes its scope buckets for the reviewers' prompts and compares its content trees to detect lasting changes the read-only aspects made to tracked files and to untracked files outside the ignore rules, so a fix to either behavior belongs in both copies.

A skill refers to each script it ships by its plugin-root path, so `workmux:create-worktree` names `${CLAUDE_PLUGIN_ROOT}/scripts/compose-issue-prompt`, `${CLAUDE_PLUGIN_ROOT}/scripts/launch-workmux` and `${CLAUDE_PLUGIN_ROOT}/scripts/manage-resource-claims`, and `monitor-pr:resolve-copilot-feedback` and `monitor-pr:monitor` each name `${CLAUDE_PLUGIN_ROOT}/scripts/resolve-copilot-threads` against their shared helper. Claude Code substitutes that placeholder with the installed plugin root. Rule 18 of `bin/validate-plugins` scans only `SKILL.md` bodies, checking that every such reference resolves to a shipped, executable file and rejecting version-blind locator globs like `**/PLUGIN/scripts/NAME`. It does not scan reference material. Bundled scripts belong in `tests/scrut/`.

A script can carry files of its own. `publish-report-board` keeps its page templates in a plugin-root `templates/` directory, and its `report-board` script finds them relative to its own location rather than through `${CLAUDE_PLUGIN_ROOT}`, so the same lookup works in Codex CLI, where the placeholder is not substituted in skills. Prettier formats those templates like any other HTML, which is why the data placeholder in each is a JSON string that still parses before rendering.

A hook plugin that targets both harnesses (Claude Code and Codex CLI) carries split manifests, harness-specific entry points, and any helper scripts or assets:

```text
plugins/notify/
├── .claude-plugin/
│   └── plugin.json
├── .codex-plugin/
│   └── plugin.json
├── README.md
├── assets/
├── hooks/
│   ├── codex.hooks.json
│   └── hooks.json
└── scripts/
    └── notify
```

`hooks/codex.hooks.json` carries only the events Codex understands (a subset of the full Claude Code set in `hooks/hooks.json`). Anything under `assets/` and `scripts/` is bundled with the plugin and reachable from hook commands via `${CLAUDE_PLUGIN_ROOT}`.

## Skill frontmatter

Two harnesses read every canonical `SKILL.md`, and each reads a different part of its frontmatter. Claude Code accepts around twenty fields, and Codex CLI documents two. Both tolerate a field they do not recognize, and only `claude plugin validate --strict` reports one. Rule 21 of `bin/validate-plugins` holds this repository to the fields below, so a misspelling such as `disable-model-invokation` fails validation instead of doing nothing in both.

| Field                      | Claude Code                  | Codex CLI             |
| -------------------------- | ---------------------------- | --------------------- |
| `name`                     | Required                     | Read                  |
| `description`              | Required routing description | Read                  |
| `license`                  | Read                         | Ignored               |
| `compatibility`            | Read                         | Ignored               |
| `metadata`                 | Read                         | Read                  |
| `allowed-tools`            | Read                         | Ignored               |
| `disable-model-invocation` | Read                         | Translated, see below |
| `paths`                    | Read                         | Ignored               |
| `context`                  | Read                         | Ignored               |
| `agent`                    | Read                         | Ignored               |
| `argument-hint`            | Read                         | Ignored               |

In that table _Read_ means the harness acts on the field, and _Ignored_ means it accepts the field with no effect anyone has observed. For Codex, _Ignored_ combines the measurement below with the absence of any handling for those fields in the CLI. Codex's documentation names only `name` and `description` and says nothing about the rest, so treat its _Ignored_ cells as what was observed rather than as a guarantee.

Measured against Codex CLI 0.155.1: a skill carrying every field in that table loads, appears in the list of skills offered to the model, and produces no warning and no error. Codex neither rejects an unrecognized field nor reports one, which is the reason the allowlist exists rather than a linter's opinion.

Widening the allowlist means measuring the new field first. Install a skill that carries it under a throwaway `CODEX_HOME` and a throwaway project directory, list what Codex offers the model with `codex debug prompt-input`, then record the outcome in the table above. A field Claude Code honors can be dropped silently by Codex, which changes what the skill does there without failing anywhere.

### Argument hints

Claude Code shows a skill's `argument-hint` as ghost text after the user types its slash command, which is how `/monitor-pr:monitor` displays its options. Every skill that accepts arguments should declare one as a double-quoted string: positional arguments first, then flags in the order its `## Options` section lists them, with `<x>` for a required value, `[x]` for an optional argument and `a|b` for alternatives. Rule 21 of `bin/validate-plugins` rejects any other form of the value, and requires the field only on skills with an `## Options` heading outside fenced code, so a skill that describes its arguments in prose elsewhere, such as `review-plan`, needs the hint added by hand. Codex CLI ignores it, so it passes through the Codex mirror unchanged.

### Invocation policy

`disable-model-invocation: true` keeps a skill out of implicit selection in Claude Code. Codex ignores the field and offers the skill to the model anyway. Its counterpart is `policy.allow_implicit_invocation: false` in an `agents/openai.yaml` beside the skill, which withholds the skill from that list while explicit `$skill-name` invocation still works.

`bin/build-codex-marketplace` therefore translates the field rather than copying it. The generated `dist/codex` skill loses the frontmatter line and gains a manifest:

```yaml
policy:
  allow_implicit_invocation: false
```

Write the value as an unquoted `true` or `false`. A quoted value parses as a string, which neither the generator nor rule 16b reads, so the policy would be lost everywhere. `false` is Codex's own default, so it needs no manifest and passes through. A skill that already ships its own `agents/openai.yaml` fails the build rather than having it overwritten; merge the policy into that file by hand.

The whole path was confirmed end to end, not just the mechanism: a skill given the field was built, installed from a local marketplace under a throwaway `CODEX_HOME` with `codex plugin add`, and the resulting session listed a sibling skill while withholding the translated one, with no validation error on the generated manifest. Repeat that check rather than only the frontmatter edit whenever the manifest's contents change, since Codex reads the file the generator writes, comments and all.

This is the one sanctioned difference between a canonical skill and its Codex copy. Rule 16b of `bin/validate-plugins` reproduces exactly this edit independently of the generator and fails on any other difference, so a further harness-specific transformation has to change that rule on purpose.

## Routing descriptions and catalog summaries

A plugin carries two kinds of description, written for different readers, and each has one owner:

- **Routing description:** the `description` in a skill's `SKILL.md` frontmatter. Harnesses use it to decide whether a request should activate the skill implicitly, and selectors show it beside the skill's name. Write it for selection.
- **Catalog summary:** the `description` in `.claude-plugin/marketplace.json`, repeated verbatim in the plugin's manifests, the opening paragraph of its README, and its root README "What it does" cell. Write it for a person browsing the catalog. It needs no routing detail.

Every harness routes on the same description. Claude Code loads the canonical `SKILL.md`, and `bin/build-codex-marketplace` copies it into `dist/codex/` unchanged. Rule 16b of `bin/validate-plugins` permits one difference between a generated `SKILL.md` and its source, the [invocation policy translation](#invocation-policy), and the description is never it, so change a routing description in the canonical file, never through the generator.

A routing description:

1. Opens with the primary action, so a description shortened from the end still routes.
1. Names the trigger phrases a user would say, preferring the ones that distinguish the skill from its neighbors.
1. States a negative boundary when an adjacent skill would otherwise activate instead.
1. Mentions a hard prerequisite only when it affects selection. Other requirements belong in the README and the skill body.
1. Stays short, because every enabled skill's description shares one discovery budget in Codex. The [Codex consumption review](reviews/codex-consumption.md#validation-constants) records that budget.

Rule 17 of `bin/validate-plugins` checks the budget. It renders each generated `dist/codex` skill as the line Codex lists, `- plugin:skill: description (file: path)` with the aliased cache path Codex prints, and charges `ceil(bytes / 4)` tokens per line. The budget models the maintainer's installation rather than the whole catalog: it charges the most expensive 75 percent of the catalog's skills, the share the maintainer enables, against 2 percent of the reference model's context window, less a reserve for Codex's bundled system skills and skills from other marketplaces. The reference model is the one the maintainer runs Codex with. Every run with valid settings prints the cost against the budget. A skill that sets `disable-model-invocation: true` is skipped and reported as withheld, because its generated `agents/openai.yaml` keeps it out of the list Codex shows the model (see [Invocation policy](#invocation-policy)); an alias skill that only forwards to another skill costs nothing this way. A description over 1,024 characters fails, and one over 240 characters, its average share of the budget, draws a warning. When the catalog fails, tighten the largest descriptions rather than raising the budget.

```yaml
description: >-
  Merge the base branch into the current branch, resolve conflicts, and push.
  Use for "merge main" or "sync with main"; to rebase, use sync-with-main:rebase.
```

Add `agents/openai.yaml` to a canonical skill only for supported interface metadata or an MCP tool dependency; no skill needs one today, and an invocation-policy override belongs in `disable-model-invocation`, which the generator [translates into that manifest](#invocation-policy) for Codex alone. Never set its `interface.short_description`: Codex prints that in place of `description`, silently replacing the routing description. Do not add keys this repository invents to portable plugin manifests or to `agents/openai.yaml`.

## Cross-harness workflow adapters

Each canonical `SKILL.md` is one workflow shared by Claude Code and Codex CLI. Write each step against the capability it needs and the restrictions active in the session, not against a harness name: the tools a harness offers vary with its configuration, mode, and installed plugins. Put a harness-specific example beside the shared rule it illustrates instead of forking the workflow into per-harness copies.

New and substantially rewritten skills follow these conventions now. The Git and review chain adopts them in milestone 2 of the [Codex roadmap](plans/todo/2026-09-15-codex-consumption-improvements.md), and the rest of the catalog in milestone 3.

### Invocation

Name the skill, and render how to invoke it only where a person reads the result:

| Harness     | Explicit invocation                    |
| ----------- | -------------------------------------- |
| Claude Code | `/commit`                              |
| Codex CLI   | `$commit`, or choose it from `/skills` |

Every harness also activates a skill implicitly when a request matches its routing description.

A generated prompt, such as a worktree handoff, carries the skill name and its arguments as separate values until it is rendered for its destination: the harness that will read the prompt, not the one writing it. Quote a rendered `$name` so shells and prompt transport pass it through literally.

```text
Skill: address-issue
Arguments: 42
Claude Code: /address-issue 42
Codex CLI: $address-issue 42
```

A `$name` mention in generated prose is text for a person or model to read. It is not a tool call, and writing one does not load the skill.

### Bundled helper location

Use a substituted plugin-root placeholder when provided. Otherwise expand the loaded skill's advertised root alias, resolve its symlinks and derive the plugin root from that physical skill location. Never search other package versions or caches. Validate each selected helper before use; failure stops dependent operations. The two monitor skills demonstrate this installed-layout recipe.

### Skill composition

A parent workflow composes another skill by loading it through the host's skill mechanism, passing its arguments and a continuation block, and resuming from a named step when it returns. Claude Code loads a skill with its `Skill` tool, and Codex by reading the `SKILL.md` at the path its skill list advertises.

Write every composition reference with the canonical phrase, so validation can tell composition from other mentions:

```markdown
Invoke the `lint-and-fix` skill with `--no-push`, passing this continuation block:
```

Suggestions to the user, redirects to an adjacent skill, "Pairs with" text, and informational mentions are not composition, so do not phrase them as "Invoke the … skill".

### Skill dependencies

Declare every skill a workflow composes in a `## Skill dependencies` section of its `SKILL.md`, placed before `## Workflow`:

```markdown
## Skill dependencies

- **Required:** `lint-and-fix`
- **Optional:** `review-branch`, `monitor-pr:resolve-copilot-feedback`
```

Write `None` for an empty category. A skill that composes nothing omits the section.

- **Required:** the workflow cannot honestly complete the dependent step without that skill.
- **Optional:** the skill improves the workflow, and its absence has a documented fallback or omission.
- **Selection-driven:** when a workflow invokes skills the user selects from a listed set, declare every candidate as optional.

A composition reference in a skill's `references/` files counts against the skill's own `SKILL.md`. Keep `agents/openai.yaml` `dependencies.tools` for MCP tools; document external executables as requirements rather than dependencies.

Before the first consequential step that needs a required skill, confirm the skill appears in the host's advertised skill list. Match the advertised bare or plugin-qualified identity unambiguously; a filesystem copy that is not advertised is not availability. If it is missing, report the skill and how to install it, preserve completed work, and stop before the dependent side effect. Never silently replace a missing required workflow:

```markdown
Before pushing, confirm that the `lint-and-fix` skill is available. If it is not, stop and report: "Required skill `lint-and-fix` is not installed. Install it with `/plugin install lint-and-fix@agent-harness-plugins` in Claude Code or `codex plugin add lint-and-fix@agent-harness-plugins` in Codex, then rerun." Leave the local commit in place.
```

A missing optional skill follows its documented fallback, and the result reports that step as skipped, never as completed. A selected candidate that is not installed is skipped and reported with its installation command, and the remaining selections continue:

```markdown
If a selected skill is not installed, record it as "skipped: not installed" with its installation command, and continue with the next selection. Report skipped selections separately from completed ones.
```

### Capabilities

Request the capability a step needs, check whether the session offers it, and use a documented fallback only when it does not. Availability, not the harness name, decides: one harness can offer a capability in one mode and not in another.

| Capability           | Where available                                                                    | Fallback                                                   |
| -------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Structured question  | Claude Code `AskUserQuestion`; Codex `request_user_input` where its mode offers it | Numbered options in plain text, then wait for the reply    |
| Interruptible wait   | A background monitor or scheduled wake-up                                          | Bounded polling that stays within the host command timeout |
| Browser              | A browser automation tool                                                          | Report the URL and what to check there                     |
| Artifact writer      | An artifact or canvas tool                                                         | Write a local file and report its path                     |
| Local file operation | Dedicated read, edit, and write tools                                              | Shell commands the sandbox permits                         |

```markdown
Ask the user which base branch to use. Use a structured question tool when the session offers one; otherwise list the branches as numbered options in plain text and wait for the reply.
```

### Authority and permissions

Prior user authorization decides what the workflow intends to do: a request to "commit and push" authorizes the push, so the skill does not ask again. The host still decides what it permits. Plan or read-only mode, sandbox writable roots, network policy, hook trust, and tool approval apply regardless of what a skill says, so a skill preserves the user's authorization without promising to bypass those controls. "No prompts" in a skill means the workflow adds no confirmation steps of its own; it cannot suppress a host approval.

```markdown
The user's request authorizes the push, so do not ask for confirmation. If the host blocks it (Plan or read-only mode, no network access in the sandbox, or a declined approval), stop before any step that depends on the push, report the blocked command and the restriction, and leave the local commit in place.
```

### Continuation

A child skill invoked by a parent ends with a structured result instead of a handoff, so the parent resumes without asking the user. The `lint-and-fix` Parent Continuation Contract is the reference form. The parent passes:

```text
Parent continuation:
- Caller: pr
- Resume target: step 6
- On success: continue with step 6
- On failure or skipped required work: stop and report the unresolved items
```

When a child reaches a decision without a supplied answer, it returns `needs-decision` with the question and preserved state instead of asking independently. The parent asks through the session's available question mechanism, or stops and reports when it cannot ask, then invokes the child with the answer. A continuation block may add `On needs-decision:` to name that handling. Preserve domain-specific status lines existing callers consume.

The child returns:

```text
Status: <success|no-op|failure|unavailable|needs-decision>
Outputs: <commit SHA, paths, or none>
Unresolved or skipped: <none|summary>
Caller resume target: step 6
```

A failure, or a capability the child needs but the session lacks, returns control to the parent with an accurate status. The child does not switch to another workflow, and the parent does not present the step as complete.

## Skill cross-references

Skills with a `## Capabilities and authority` section opt into the chain adapter checks. A composition followed by a parent continuation block requires the target's `## Parent Continuation Contract`. Required dependencies without the canonical sentence "Confirm that the `NAME` skill is available" warn. Workflows not yet adopted keep their current checks until their migration; these presence checks do not establish runtime correctness.

Skills name each other and point at files by path, and a stale one fails only in the downstream project that loads the skill, long after the rename that broke it. `bin/check-cross-references` resolves them; rule 19 of `bin/validate-plugins` runs it over every `SKILL.md` and every file under a skill's `references/`.

What gets resolved, and against what:

| Spelling                                                    | Resolved against                       |
| ----------------------------------------------------------- | -------------------------------------- |
| `plugins/…`, `dist/codex/…`                                 | the repository root                    |
| `${CLAUDE_PLUGIN_ROOT}/…`                                   | the plugin shipping the skill          |
| `./references/…`                                            | the skill directory                    |
| `` `/name` `` and a backticked name beside the word "skill" | a directory under `plugins/`           |
| `` `/plugin:skill` `` and a qualified name beside "skill"   | `plugins/plugin/skills/skill/SKILL.md` |

`${CLAUDE_PLUGIN_ROOT}/scripts/…` is left to rule 18, which also checks the executable bit. A bare backticked name is not checked: nothing distinguishes `set-up-ci` from `lean-toolchain` without reading the sentence around it.

A string with a stand-in segment is skipped, so `plugins/PLUGIN-NAME/README.md`, `plugins/<name>/README.md`, and `./references/ci-<language>.md` need nothing. Two HTML comments cover the rest:

```markdown
<!-- validate-plugins: repository-paths -->
<!-- validate-plugins: ignore /config ./references/BASH.md -->
```

`repository-paths` declares that the `bin/` and `docs/` paths in this file name files in this repository. Without it they are skipped, because most of them name a file the skill _creates_ in the project it is run against (`bin/version-audit`, `docs/plans/todo/`), and because this repository's own layout matches, checking them everywhere would pass by coincidence rather than by correctness. Few files qualify: `create-plugin` is one, since its whole subject is this repository. Run `grep -rl 'validate-plugins: repository-paths' plugins/` for the current set.

The same script checks skill dependencies, which the [Skill dependencies](#skill-dependencies) convention defines:

- Every composition reference, "Invoke the `NAME` skill" with or without a slash before the name, in a `SKILL.md` or any file under its `references/`, is declared in that skill's `## Skill dependencies` section.
- The section has exactly one `- **Required:**` line and one `- **Optional:**` line, each holding `None` or backticked skill names separated by commas, and nothing else.
- Every declared bare name resolves to a `plugins/*/skills/NAME/SKILL.md`; a qualified `plugin:skill` name resolves to `plugins/plugin/skills/skill/SKILL.md`. Each name appears in only one category and only once. Use qualified names for skills in multi-skill plugins so resolution identifies both the plugin and skill. Composition references, dependency declarations and their uses accept the same qualified syntax; invocation references may include a leading slash.
- Every declared name is used: the skill names it, backticked with or without a leading slash, somewhere outside the section, as a selection list does for each candidate.

Other wording, such as "use the `review-branch` skill instead" or "run `/lint-and-fix` next", is not composition and needs no declaration. The exception is "invoke `NAME`" without the canonical phrase: it reads as composition but escapes the checks above, so it draws a warning when `NAME` is a skill that the owning skill neither declares nor is itself. Rewrite a real composition with the canonical phrase and declare it, and reword a mention that is not one. A warning does not fail validation. An ignore comment does not exempt a dependency finding.

`ignore` exempts an individual reference that resolves nowhere because it is an illustration rather than a reference at all: Claude Code's own `/config`, Cargo's `/target` gitignore pattern, a reference filename naming a layout convention a plugin being authored should follow. Write the entry exactly as the checker reports it. Several such comments may appear in one file, and an entry that matches nothing is itself reported, so an exemption cannot outlive the reference it was written for. Exemptions are file-scoped rather than line-scoped because most of the references that need one sit inside an ordered list or a table row, where an HTML comment would break the Markdown.

## Review checklists

A style guide can carry a pull request review checklist at `plugins/<guide>/skills/<guide>/references/review-checklist.md`, beside the rules it condenses. `set-up-review-config` installs these checklists into other repositories, where Copilot code review, Codex and Claude Code Review read them. A skill can read only files its own plugin ships, so `bin/build-review-checklists`, run by `make build`, copies each checklist byte for byte to `plugins/set-up-review-config/skills/set-up-review-config/references/checklists/<guide>.md`. Rule 20 of `bin/validate-plugins` fails when a copy is missing, stale or orphaned, or when `set-up-review-config`'s `references/guides.md` has no detection rules for it. Edit the source, never the copy. Rule 20 also checks installed files under `.github/skills/code-review/`, excluding the entry `SKILL.md`. Filenames map to guides. Bodies after the managed first line and blank line must match the source bytes. Pins are not content. Missing installations pass; stale or orphaned files name `/set-up-review-config` as the repair.

A checklist is not the guide's essential checklist. It keeps only the rules a reviewer can check in a diff, leaves out what formatters enforce, and ranks each rule. The generator checks this format, except where noted:

- A level-1 heading ending in "Review Checklist", then a line naming the files it covers and the citation form, `<guide>: Rule name`. The generator does not check that line.
- Exactly three level-2 sections, in order: `## Important` (defects that change behavior, lose data or break tooling; Claude Important and Codex P1), `## Nits` (style rules no formatter enforces), and `## Do not flag` (accepted exceptions, and tool findings when the tool runs in CI).
- Every item is `- **Rule name**: explanation`. Reviewers cite the bold name, so renaming a rule changes what review comments say. Mark items that apply only to executable scripts, so sourced files are exempt.
- It must stand alone in another repository: no relative links, no `./references/` paths, no plugin-root placeholder, and no `validate-plugins` directives. Avoid a backticked slash before a word: rule 19, not the generator, reads it as a skill name and fails.
- No tables or code fences, so a target repository's Markdown formatter never rewrites an installed copy.
- At most 5,000 bytes. The cap keeps a checklist condensed; raise it in the generator deliberately, not to fit one file.

Derive every rule from the guide. When a guide's rule changes, update its checklist in the same change. A new checklist also needs an entry in `references/guides.md` with its detection and routing rules.

## Shared references

A reference that skills in two plugins read lives in one plugin and is copied into the other, because a skill can read only files its own plugin ships. `bin/build-shared-references`, run by `make build`, keeps the copies byte for byte identical to their sources; its `SHARED_REFERENCES` list names each source and copy. Rule 22 of `bin/validate-plugins` fails when a copy is missing or differs from its source. Edit the source, never the copy, and bump the source's plugin and every copy's plugin forward when the source changes.

The shared references and policy libraries are:

- Verified helper snapshots: `plugins/plant-defects/scripts/helper-snapshot`, its `references/helper-snapshots.md` instructions and the guarded launch boundary in `plugins/plant-defects/scripts/checked_core.py` are copied into review-pr-with-codex, review-until-clean, review-anti-patterns and both trims. The launcher verifies the bundle and loads the boundary from verified bytes before dispatch. Edit the plant-defects sources and regenerate every consumer.

- Review scope validity: `plugins/review-pr-with-codex/skills/review-pr-with-codex/references/scope-validity.md`, copied to the reference directories of `review-until-clean` and `review-anti-patterns`. This canonical rule owns validity; consumers link to their bundled copy.

- Review Git policy: `plugins/review-until-clean/scripts/review-git.bash`, copied into `review-pr-with-codex/scripts/`. Scope collectors and consumers source this library for call-local Git policy, exact recursive membership construction, validated membership reads and rooted link discovery. Generated policy copies cannot be edited independently.

- The owner-file mutex helper: `plugins/workmux/scripts/owner-lock.bash`, copied into `plugins/attention-log/scripts/` and `plugins/publish-report-board/scripts/`. Acquire captures open-file identity before PID recording; every converted cleanup calls the same checked release helper. Edit only the workmux source and regenerate the other copies.

- The progress model: `plugins/publish-report-board/skills/publish-report-board/references/progress-model.md`, copied to `plugins/suggest-next-issue/skills/suggest-next-issue/references/progress-model.md`.
- The `codex exec` path: `plugins/review-anti-patterns/skills/review-anti-patterns/references/codex-exec.md`, copied to the `references/` directories of `trim-comments` and `trim-text`. Each consumer's `SKILL.md` names its own model, effort, window, prompt additions and fallback.
- Claude transcript classification: `plugins/notify/scripts/claude-transcript.jq`, copied to `plugins/attention-log/scripts/claude-transcript.jq`. Both scripts use its prompt and refusal predicates. Edit only the notify source and rebuild; the contract test checks matching copies and both consumers' behavior.

Write a shared reference for every consumer, and leave rules only one consumer follows in that consumer's own references.

Snapshot-enabled entry guards explicitly end with `|| exit 1`; the shared loaded Git policy guard uses `|| return`, and its script callers use `|| exit 1` on the load. Validation rule 18 checks these failure boundaries and refuses direct Git-policy loading in instructions outside a verified child shell. Launcher refusal uses status 78 and is terminal. External-run fallback requires pinned-bundle verification and nonce-bound start and backend records; a successful backend also needs a caller-classified reply-failure record. The `allow-fallback` and `reply-failure` guards require explicit `|| exit 1`, checked by rule 18. A wrapped Codex invocation keeps `codex exec` at the start of its continuation line so rule 23 still recognizes its settings.

## Scripted Codex runs

A skill or helper that runs `codex exec` passes `--config 'approval_policy="never"'` and `--config 'web_search="disabled"'` alongside its `--sandbox` mode, which together keep the run's commands and web search offline. A `workspace-write` run also passes `--config 'sandbox_workspace_write.network_access=false'`, since the user's configuration can allow network access in that sandbox; rule 23 does not check it. MCP servers in the user's Codex configuration are covered by none of these settings and can still reach the network. Without `approval_policy="never"`, the user's Codex configuration supplies the approval policy. Under `on-request`, a run can request a command outside its sandbox, and an automatic approval reviewer may approve it. Without `web_search="disabled"`, Codex's built-in web search follows the user's configuration. Neither the sandbox nor the approval policy governs this model tool. Rule 23 of `bin/validate-plugins` fails a run that lacks either setting. A run is a line starting with `codex exec`, optionally after any of `if` and `!`, in a shipped file other than Markdown or in a fenced Markdown block, read through its last backslash-continued line; prose and comments that name the command are not runs. A setting counts only as the value of a `--config` or `-c` argument, `approval_policy="never"` or `web_search="disabled"` with its quotes optionally backslash-escaped, so the same text in a prompt does not. The rule reads lines, not shell words, so flag-shaped text inside a quoted prompt, such as `"Review --config 'approval_policy=\"never\"'"`, or in a trailing comment can still satisfy it; it guards against a setting left out, not against text written to imitate one. Write the command name literally: runs built another way, such as through a variable holding the command name, escape the rule.

## Adding a plugin

1. Create the plugin directory under `plugins/`.
1. Add a `.claude-plugin/plugin.json` with metadata.
1. For every plugin with `hooks/hooks.json` in this repository, validator rule 14 requires a `.codex-plugin/plugin.json` sibling with a non-empty `hooks` field (usually `"hooks": "./hooks/hooks.json"`), regardless of its intended harness targets. Validate its events against the target Codex CLI hook schema. If the Claude Code hook file includes unsupported events, point the Codex manifest at a separate compatible hook file. See `plugins/notify/` at the repository root for the split-manifest pattern.
1. Register the plugin in `.claude-plugin/marketplace.json`.
1. Create a per-plugin `README.md` in the plugin directory.
1. Add a row to the appropriate category table in the root `README.md`. If the plugin requires external tools, add a bullet to the category's `**External tools:**` list.
1. If the plugin bundles a script, add scrut coverage under `tests/scrut/`. Register needed binary paths in the `Makefile`’s `SCRUT_ENV` block, shared by local runs and CI.
1. Regenerate the bundled review checklists and the Codex mirror with `make build`, and commit the results.
1. If the plugin ships a skill, read the `Codex skill inventory` line that `make validate` prints. Every counted skill's line, name and versioned install path included, shares one Codex discovery budget, so a new skill can push the catalog over it even when its own description is short. Skills withheld from implicit invocation are not charged. If rule 17 fails, tighten the largest routing descriptions its error lists rather than raising the budget; see [Routing descriptions and catalog summaries](#routing-descriptions-and-catalog-summaries).
1. Run `make test-all` and fix anything it reports before opening a PR.

## README catalog format

The root `README.md` lists plugins in a compact 3-column table (Plugin, Trigger, What it does) per category, plus a 2-column table for hooks (Plugin, What it does). External-tool requirements appear below each table as a `**External tools:**` bullet list, one bullet per plugin (or per group of plugins sharing the same requirement).

A `## Contents` section sits between the intro paragraph and `## Install`. It is section-level navigation over the file's H2s: the `Install` and `Skills` bullets name their H3s inline, and the `Using with Codex CLI` guide has a bullet of its own. It never lists individual plugins, so adding a plugin does not touch it. Update it only when an H2 or a skills category is added, renamed, or removed, and keep every anchor resolvable, because markdownlint's MD051 checks them.

Do not rename `## Install` or `### Codex CLI known limitations`, and do not add a second heading that slugifies to one of those. Every plugin README links to `../../README.md#install` and may also link `#codex-cli-known-limitations`. The `markdownlint-rule-relative-links` custom rule fails the build if a target fragment disappears.

Use the canonical `description` field from `marketplace.json` for the "What it does" column, verbatim, so the README stays a thin mirror of the catalog of record.

The opening paragraph of each `plugins/<name>/README.md` must also match that same `description` verbatim. The plugin README may elaborate freely after that first paragraph, but the first paragraph is the catalog entry. This keeps three surfaces (catalog, root README, plugin README) from drifting into three different accounts of what a plugin does.

The `Trigger` column shows the slash command (for example `/commit`), plus a required argument when the skill takes one (for example `/address-review <path>`). Auto-activation behavior for style-guide skills is not annotated in the table; cover it in the per-plugin README instead.

Categories used in the README, in order: Git, Issues and Worktrees, Code Review, Code Quality, Writing, Scaffolding, CI and Release, Agents. Their `marketplace.json` `category` slugs are the same names lowercased and hyphenated (`git`, `issues-and-worktrees`, `code-review`, `code-quality`, `writing`, `scaffolding`, `ci-and-release`, `agents`).

Hook plugins are the ninth category. They carry `"category": "workflow"` and are listed under their own H2 rather than in one of the tables above.

If a plugin needs a `## Recommended Permissions` section, use a copy-pasteable JSON block (`{"permissions": {"allow": [...]}}`), not prose bullets, and make sure every command the skill actually runs appears in it.

Every plugin with a hard external dependency must say so. Two forms are in use, both fine: a `**Requires:**` line in the header block next to `**Type:**` and `**Trigger:**` for one or two tools, or a `## Requirements` section before `## Usage` when the entry needs install instructions or caveats. Do not use both in one README.

## Claude Code schema validation

`make validate` requires `uv` on PATH to run the review-validity policy check with Python 3.13 or newer.

`make validate` runs the repository's JSON and convention checks, then `bin/validate-claude-plugins` runs `claude plugin validate` against the marketplace and each canonical plugin. Claude Code must already be on PATH at the version in `.claude-code-version` or newer; the target reports a missing or older CLI without installing it. Validation needs no authentication.

CI installs the exact npm version in `.claude-code-version` before running the same target. Update that pin deliberately. Check the marketplace and every plugin with the new version before committing it. CLI advice and warnings retain Claude Code's exit status.

## Versioning

Each plugin's `.claude-plugin/plugin.json` is the sole version source. If a plugin also has `.codex-plugin/plugin.json`, mirror that version there because validation requires the two manifests to agree. Marketplace entries are registration metadata and contain no version fields.

**Individual plugin `version`**:

- **Patch**: bug fixes, wording tweaks, prompt adjustments
- **Minor**: new capabilities or meaningful behavior changes
- **Major**: breaking changes (for example, removing or restructuring a skill)
- New plugins start at `1.0.0`

**Review checklists change two plugins**: A change to a style guide's `references/review-checklist.md` also changes its copy in `set-up-review-config`, so both plugins need a forward bump: a patch for rewording, and a minor bump for `set-up-review-config` when it gains a new guide. A generator change that alters the copies bumps `set-up-review-config`.

**Version checks on branch operations**: After merging, rebasing, or before creating a PR, use the `check-versions` skill to verify version correctness. Another branch may have already incremented a version, so always check.
