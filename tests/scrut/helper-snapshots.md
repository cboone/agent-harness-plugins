# Verified helper snapshots

Complete bundles survive cache pruning; tampered copies and other producing bundles are refused.

```scrut {output_stream: stderr}
$ uv run --no-project python "${REPO_ROOT}/tests/helper_snapshot_test.py"
----------------------------------------------------------------------
Ran 70 tests in *s (glob)

OK
```
