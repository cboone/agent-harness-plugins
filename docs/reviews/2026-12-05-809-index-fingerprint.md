# Git index fingerprint review

The index fingerprint streams the NUL-delimited listing into SHA-256 under the
existing Git step deadline. The digest is accepted only after successful
execution and cleanup. Check output retains its 1 MiB limit.

## Capture sites

- `ls-files --stage -v -z` now hashes raw stdout. Git stderr keeps bounded capture.
- `rev-parse --show-toplevel`, `rev-parse --verify HEAD`, and
  `rev-parse HEAD^{tree}` keep bounded capture for a path or object ID.
- The private-index `read-tree HEAD` and `add --all -- .` keep bounded output
  for diagnostics. Both `write-tree` calls keep bounded capture for their
  object IDs.
- Named file inputs use regular-file reads. Check and action output uses bounded
  capture, including pipeline stages.

## Verified plants

- Verification from JSON: plant output-cap: named assertion reached; red exit 1; restored; green exit 0.
- Verification from JSON: plant ignored-index-entry: named assertion reached; red exit 1; restored; green exit 0.
- Verification from JSON: plant git-nonzero: named assertion reached; red exit 1; restored; green exit 0.

The first declared `checks` attempt exited 1 when the large-index regression's
failure message exceeded the plant runner's output limit. The test now limits
its diagnostic. The separate recovery receipt exited 0 after lint, validation,
build, the checked-gate, checked-plant and checked-python documents, and all three
plants. The version check passed for plant-defects 1.3.4.

## Review rounds

- Anti-patterns and cleanup, one Nit round at `1204d88e`. Ended clean at Nit.
  Anti-patterns, reuse, simplification and altitude returned no findings.
  Efficiency suggested skipping the empty stdout spool. Recorded as Nit and
  declined to keep the shared spool lifecycle and empty capture evidence.
- Codex review, one Nit round at `06ad6618`. Code, errors, tests and comments
  reported no findings. No types or schemas changed. Ended clean at Nit.
- Trim comments, one round at `06ad6618`. Declined the shorter stdout comment
  because the current wording identifies both the destination and the bypassed
  capture path. The test comment stayed as written.
- Trim text, one round at `06ad6618`. No changes proposed. The changelog entry
  and Scrut expectation are protected units.

The signed commits retain their original history.
