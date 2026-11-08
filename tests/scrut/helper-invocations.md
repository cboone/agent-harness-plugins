# Snapshot helper command examples

## Direct paths and executable aliases are refused; verified commands are accepted

```scrut {output_stream: stderr}
$ uv run --no-project python "${REPO_ROOT}/tests/helper_invocation_test.py"
----------------------------------------------------------------------
Ran 10 tests in *s (glob)

OK
```
