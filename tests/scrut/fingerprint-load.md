# Checked gate fingerprint load and failure reporting

```scrut {output_stream: stderr}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash" &&
> uv run --no-project "${REPO_ROOT}/tests/fingerprint_load_test.py" FingerprintTests -q
----------------------------------------------------------------------
Ran 21 tests in *s (glob)

OK
```
