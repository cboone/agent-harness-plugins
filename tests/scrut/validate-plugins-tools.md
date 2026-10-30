# Plugin validator: external tools and Markdown blocks

Full-validator cases prove integration. Parser-only cases use `--docs-only` to
exercise Markdown syntax without paying for unrelated mirror and budget checks.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Missing external-tools bullet

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" missing-external-tools
Codex skill inventory: * (glob)
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
1 plugin validation error(s) found.
[1]
```

## Missing member of a grouped bullet

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" missing-grouped-tools
Codex skill inventory: * (glob)
::error::Plugin use-git: root README is missing its external-tools bullet in the catalog category
1 plugin validation error(s) found.
[1]
```

## Bullet in a different category

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" misplaced-external-tools
Codex skill inventory: * (glob)
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
1 plugin validation error(s) found.
[1]
```

## Requirement markers inside examples

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" fenced-requirements --docs-only
```

## Nested fenced examples

A four-backtick example can contain triple backticks and tildes. Neither
shorter fences nor different fence characters end the outer example.

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" nested-fenced-requirements --docs-only
```

## Invalid backtick info is not a fence

Backtick fence info cannot contain a backtick. Such a line must not hide the
real requirement declaration below it.

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" invalid-opening-fence --docs-only
::error::Plugin commit: root README is missing its external-tools bullet in the catalog category
[1]
```

## Fence in an HTML comment before a real requirement

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" comment-fence-real-requirement --docs-only
::error::Plugin commit: root README is missing its external-tools bullet in the catalog category
[1]
```

## Fence in an HTML block before a real requirement

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" html-fence-real-requirement --docs-only
::error::Plugin commit: root README is missing its external-tools bullet in the catalog category
[1]
```

## Requirement text inside an HTML comment

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" comment-only-requirement --docs-only
```

## Requirement text inside an HTML block

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" html-only-requirement --docs-only
```

## Indented fences

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" indented-fenced-requirements --docs-only
```

## Indented code

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" indented-code-requirements --docs-only
```

## Tilde fences

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" tilde-fenced-requirements --docs-only
```

## Unclosed fence

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" unclosed-fenced-requirements --docs-only
```

## Real requirement before an unclosed fence

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" real-before-unclosed-fence --docs-only
::error::Plugin commit: root README is missing its external-tools bullet in the catalog category
[1]
```

## Tool bullet hidden in an HTML comment

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" comment-tools-bullet --docs-only
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
[1]
```

## Tool bullet hidden in an HTML block

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" html-tools-bullet --docs-only
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
[1]
```

## Catalog row hidden in an HTML comment

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" comment-root-row --docs-only
::error::Plugin release: root README must contain exactly one catalog row
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
[1]
```

## Comment before the opening paragraph

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" comment-opening --docs-only
```

## A paragraph is not a tools bullet

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" paragraph-tools-entry --docs-only
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
[1]
```

## Requirements heading without a marker

The Review Anti-Patterns README uses a real Requirements heading and no
Requires marker. Deleting its bullet must still fail.

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" heading-requirement-tools --docs-only
::error::Plugin review-anti-patterns: root README is missing its external-tools bullet in the catalog category
[1]
```

## Prerequisites heading without a marker

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" prerequisite-tools --docs-only
::error::Plugin commit: root README is missing its external-tools bullet in the catalog category
[1]
```
