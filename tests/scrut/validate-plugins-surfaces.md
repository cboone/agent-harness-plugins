# Plugin validator: required catalog surfaces

Each fixture plants one fault in a disposable repository copy, rebuilds the
Codex mirror, and runs the real validator. Generated freshness therefore cannot
mask a missing description, row, bullet or count-free prose check.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash"
```

## Valid catalog

The real catalog includes skill and hook rows, grouped tool bullets, optional
tools, plugins without external tools and multi-skill requirement declarations.

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" valid
Codex skill inventory: * (glob)
All plugin validations passed.
```

## Wrapped README opening

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" wrapped-readme
Codex skill inventory: * (glob)
All plugin validations passed.
```

## Escaped table separator in a description

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" escaped-description
Codex skill inventory: * (glob)
All plugin validations passed.
```

## Manifest description drift

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" manifest-description
Codex skill inventory: * (glob)
::error::Plugin release: manifest description differs from marketplace
1 plugin validation error(s) found.
[1]
```

## Marketplace description drift

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" marketplace-description
Codex skill inventory: * (glob)
::error::Plugin release: manifest description differs from marketplace
::error::Plugin release: root README description differs from marketplace
::error::Plugin release: README opening differs from marketplace
3 plugin validation error(s) found.
[1]
```

## Plugin README opening drift

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" readme-description
Codex skill inventory: * (glob)
::error::Plugin release: README opening differs from marketplace
1 plugin validation error(s) found.
[1]
```

## Root README cell drift

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" root-description
Codex skill inventory: * (glob)
::error::Plugin release: root README description differs from marketplace
1 plugin validation error(s) found.
[1]
```

## Missing root row

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" missing-root-row
Codex skill inventory: * (glob)
::error::Plugin release: root README must contain exactly one catalog row
::error::Plugin release: root README is missing its external-tools bullet in the catalog category
2 plugin validation error(s) found.
[1]
```

## Duplicate root row

```scrut
$ "${VALIDATE_PLUGIN_FIXTURE_BIN}" duplicate-root-row
Codex skill inventory: * (glob)
::error::Plugin release: root README must contain exactly one catalog row
1 plugin validation error(s) found.
[1]
```
