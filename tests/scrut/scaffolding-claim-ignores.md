# Scaffolding claim ignores

Run the real claim helper in a disposable repository. Capture the lock owner and
temporary file before publication, then check every scaffold template and the
refresh template with Git's ignore evaluator. Shared settings remain trackable.

```scrut {fail_fast: true}
$ source "${REPO_ROOT}/bin/lib/git-environment.bash" && source "${REPO_ROOT}/bin/lib/capture-child.bash"
```

```scrut
$ capture_child - "${SCAFFOLDING_CLAIM_IGNORES_BIN}" && echo 'claim artifacts covered'
claim artifacts covered
```
