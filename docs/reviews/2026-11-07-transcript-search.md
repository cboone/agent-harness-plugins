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

## Read scope reconciled; structural Important round resumes

TOOLING reconciled the process-document read in mailbox sequence 000003 under
CONDUCTOR gate record e2ac9243. The file was read at the conductor's direction.
The sample-only restriction covers real session transcripts, memories, chat logs
and other user records the tool might read or index; process and instruction
documents are outside that restriction. None of the process document entered a
database or fixture. Future guidance reads stay within the needed section.

The interrupted structural Important round restarts whole, anti-patterns and
report-only simplify, on the new frozen commit with the approved launch
preflight. It remains the same round after the structural Nit round; there is
no fresh Nit allowance. The interrupted anti-patterns output has no completion
credit, and its completed simplify sibling is preserved without substituting
for the rerun. Counts and all evidence remain preserved.

Implementation stays sample-only. Correctness review, trims, Semgrep, final
lint, tidy, final suite, version check and ready PR still follow the structural
round. TOOLING owns the merge hold; the worker stops at the ready PR.

## Structural review: first Important round

Reviewed frozen commit `50ab887d01148d89ce2732580971840c745ae199` with the same model, effort and read-only settings. Input hashes remained unchanged and the before/after scope comparison found no lasting changes. The interrupted attempt did not consume another round.

### Unenforced trust boundary: SQLite journal paths can overwrite approved inputs

- Reviewer label: `important`.
- Our severity: Important. The alias guard protects only the database file. A valid manifest named /private/search.sqlite-journal passes validation with --db /private/search.sqlite. Opening the new database and creating its schema lets SQLite overwrite or remove that manifest as its rollback journal. An approved source at the journal path is likewise exposed. Reject collisions between database artifacts and manifest/source paths, including hard-link aliases, before opening SQLite.
- Take or record: take. Reserve database, journal, WAL, shared-memory and lock paths before SQLite opens; reject input aliases, links and nonregular artifacts. Sample tests cover manifest/source collisions and hard links, with guarded artifact reads.
- Review again: yes, behavior changes. Advance to the second Important round with report-only simplify included.

This mechanism concerns SQLite implicit writable artifacts, unlike the earlier source-directory traversal read. It is not a recurrence of that earlier mechanism. The simplification output reported no findings at this threshold.

## Structural review: second Important round

Loop end: clean at Important. Both complete static outputs have no findings at the active threshold; prompt/input hashes remained unchanged and the after-scope comparison found no lasting changes. The checked mailbox post is `/Users/ctm/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/structural-post/receipt.json`.

The sample trial and complete plant manifest have a verified receipt at the same frozen tree: `/Users/ctm/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/plants-gate-4/receipt.json`. This is historical evidence once subsequent bookkeeping changes the tree; final merge evidence must be produced again on the final head.

## Trial measurements

The trial records each command, exit, runtime, serialized bytes, index bytes and sidecar bytes. Measurement rows additionally name the testcase and whether the index path existed before invocation, allowing the successful recall-case rebuild and searches to be compared as cold and warm samples. Known-answer recall and message totals come from the trial output, not handwritten report figures.
