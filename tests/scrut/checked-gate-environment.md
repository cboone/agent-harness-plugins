# Checked gate environments

## Declared inputs, inheritance, secrets and released receipts

```scrut {output_stream: stderr}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash" &&
> uv run --no-project "${REPO_ROOT}/tests/run_checked_budget.py" checked-gate-environment.md \
>   uv run --no-project "${REPO_ROOT}/tests/checked_gate_environment_test.py" EnvironmentTests -q
----------------------------------------------------------------------
Ran 28 tests in *s (glob)

OK
```
