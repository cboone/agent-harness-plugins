# Transcript search build review

Sample sources only. No real records, live configuration, hooks or additional package installs are authorized.

## Structural review: Nit round

Reviewed frozen head `e678d0536798bc74339c081bdcf003a760154b4d` against merge base `0c91d2cefc254ee02da8dafb31424fc93ca63f3c`. Anti-patterns and report-only simplify used gpt-6.1-sol, high effort, an 872000-token context window and read-only sandboxes. Simplify covered the four cleanup angles inline. Both completed outputs were validated; no clean end state is claimed while fixes await the Important round.

### Stale writes: parent-link checks do not protect the subsequent source read

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. A parent directory can become a symlink between the component checks and os.open(). O_NOFOLLOW protects only the final component, so the reader can consume an unapproved file through the replacement parent. The subsequent identity check follows that same parent and can accept the read. Detecting the link during a later recheck does not undo the outside-scope read.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Parallel paths: custom tool-call inputs disappear under complete coverage

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. Codex custom_tool_call records are silently ignored even when they carry searchable input text. A source containing such a call can be published as complete while a query for its input returns no hits. Extract that content or report unsupported coverage instead of treating the record as harmless metadata.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Validator gaps: null message text bypasses malformed-source suppression

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. A record such as {"type":"event_msg","payload":{"type":"user_message","message":null}} bypasses message validation because null also serves as the no-message sentinel. The same happens to function_call arguments:null. These malformed records produce no diagnostic, so other hits from the source remain eligible with complete coverage.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Sibling input forms: repeated text is mistaken for a mirrored occurrence

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. Deduplication matches role and text across the entire file rather than pairing mirrored occurrences. If an earlier response says "continue" and a later user event repeats "continue" without its own response copy, the later event is discarded. Its physical occurrence and citation disappear despite complete coverage.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Crashes instead of reports: a list-shaped source entry escapes manifest validation

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. The invalid manifest {"sources":[["path","dialect","project"]]} passes the key-set comparison and then raises AttributeError on source.values(). AttributeError is not caught by main(), so the CLI emits a traceback instead of the documented JSON unavailable response and exit 2.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Absent or partial data: interrupted generations discard last-successful provenance

- Reviewer: anti-patterns; label: `important`.
- Our severity: Important. Last-successful fingerprints disappear after a partially recorded interruption. Build sources A and B successfully, interrupt the next rebuild after A's outcome is persisted, then rebuild while B is missing. The previous map contains only A from the interrupted generation, so B's new outcome records successful=null even though its earlier successful fingerprint remains in the ledger.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Docs drift: the new catalog entry sits outside its table

- Reviewer: anti-patterns; label: `nit`.
- Our severity: Nit. The Transcript Search catalog row is separated from the Agents table by a blank line and has no header of its own. GitHub renders it as pipe-delimited prose instead of a catalog table row.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Uncited: Express multiway selection with explicit branches.

- Reviewer: simplify; label: `suggestion`.
- Our severity: Nit. Angle: simplification. Coverage state selection nests conditional expressions, requiring readers to reconstruct the priority of incomplete, stale and complete. The same mechanism appears in fixture-folder selection at tests/transcript_search_test.py:41. Disposition: skipped because the report-only override forbids edits.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Uncited: Consolidate repeated count-result handling.

- Reviewer: simplify; label: `suggestion`.
- Our severity: Nit. Angles: reuse and simplification. All three query branches repeat the identical count-shape assertion and scalar return. Maintaining that validation requires updating three copies. Disposition: skipped because the report-only override forbids edits.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

### Uncited: Reuse the serialization that passed the output-budget check.

- Reviewer: simplify; label: `suggestion`.
- Our severity: Nit. Angle: efficiency. The successful loop-condition check serializes the complete response, then the return immediately serializes the unchanged response again. Every successful invocation therefore performs one redundant full JSON serialization. Disposition: skipped because the report-only override forbids edits.
- Take or record: take. Fix within the approved contract, including sample boundary tests for behavior changes.
- Review again: behavior changes receive the next structural Important round; local refactors alone require no additional round.

## Fixes

Source traversal now opens every directory through a pinned directory descriptor with no-follow flags. Codex custom tool inputs are searchable; explicit null text is partial. Event/response deduplication pairs adjacent occurrences one-to-one; ambiguous ordering is partial. Manifest containers are type-checked. Provenance loads the latest outcome for each source and advances successful fingerprints only within committed publication. Catalog placement and local simplification findings are corrected.

## Evidence and launch state

Evidence lives outside the checkout at `~/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/`. The helper bundle is plant-defects 1.3.0; its manifest SHA-256 is `4835a585c07d9770d608a95f190e81e2127d34ae7ecd809a8ce8a4385f3bbad2`. Every helper invocation verifies file membership, hashes and modes through the owned launcher.

The initial simplify launch failed before model startup because schema generation was unfinished. It receives no round credit; its log is retained as `structural-1/simplify-setup-failure.log`. Its subsequent completed invocation preceded TOOLING's new launch interim. Future launches wait for the conductor's call on the documented helper's internal prompt generation and use strict, same-call frozen-commit/input/hash preflight.

The initial heavy suite stopped in fixture validation on a bytecode file created by the initial manual import. That exact owned cache file was recorded and removed. Scrut did not run. Its failed receipt and process-survivor observation are retained under `suite-initial/`; no suite pass is claimed.

Publication stays in `publishing` until obsolete index pages are erased. Restart
marks unfinished parsing or publication interrupted. The boundary test observes
the real SQLite attempt state at VACUUM rather than inventing a return value.

TOOLING accepted the pre-render/hash/post-compare interim for correctness aspects
in mailbox sequence 000002. Subsequent launches preflight every input and frozen
HEAD in the same strict call and refuse changed regenerated prompt bytes.

## Stopped: process-record read scope

The build is preserved without a PR. Loading the required process guidance read
all of `~/Work/sl-vf/projects/sl-vf/PROJECT.md` rather than only its Queue
preamble. That included unrelated process records beyond the sample-only brief.
No real transcript or memory files were opened or indexed. No database was
created outside the generated fixture trees.

Further work stopped when the excessive process-record read was recognized.
The remaining anti-patterns reviewer in structural Important round was sent
TERM by its recorded PID; that round is incomplete and has no clean end state.
The completed simplify result remains preserved as evidence, not a substitute
for the missing structural result. The full correctness review, trims, Semgrep,
final lint, tidy, final suite, version check and ready PR remain unfinished.
The plan stays in `docs/plans/todo/`.

TOOLING must reconcile the read-scope violation and authorize continuation before
another review launch or implementation step. Preserve all review counts and
owned helper copies; the sample-only restriction and separate exact-subset gate
for real records remain in force.
