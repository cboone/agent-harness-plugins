# Shared plan handling

The fixture runs each skill's documented enumeration example in a disposable Git
branch. Lifecycle checks assert the instruction contract, including all three
permanence signals for both candidate sets. These do not measure a model's
judgment about completion or meaningful filenames.

## Committed and uncommitted union, including generated names

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr union
pr: union contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit union
commit: union contract checked
```

## Already-completed plan contract

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr done
pr: done contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit done
commit: done contract checked
```

## Working-tree fallback

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr fallback
pr: fallback contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit fallback
commit: fallback contract checked
```

## Frontmatter permanence

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr frontmatter
pr: frontmatter contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit frontmatter
commit: frontmatter contract checked
```

## Build-plan suffix permanence

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr suffix
pr: suffix contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit suffix
commit: suffix contract checked
```

## Root-level permanence

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr root
pr: root contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit root
commit: root contract checked
```

## Both entry points retain plan handling before clean-tree exits

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr wiring
pr: wiring contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit wiring
commit: wiring contract checked
```

## Scope resolves before plan mutations

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit scope
commit: scope contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr scope
pr: scope contract checked
```

## Plan-only commits continue through requested pushes

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit post-commit
commit: post-commit contract checked
```

## Every option and named continuation has a scope mapping

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr scope-mapping
pr: scope-mapping contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit scope-mapping
commit: scope-mapping contract checked
```

## All-changes scope includes unstaged edits in partially staged plans

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr all-plan-edits
pr: all-plan-edits contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit all-plan-edits
commit: all-plan-edits contract checked
```

## Staged-only scope excludes unstaged plan edits

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" pr staged-plan-edits
pr: staged-plan-edits contract checked
```

```scrut
$ uv run --no-project python "${REPO_ROOT}/tests/plan_handling_test.py" commit staged-plan-edits
commit: staged-plan-edits contract checked
```
