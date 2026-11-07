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

## Correctness review: Nit round

Frozen head `3b8a0c27a6e4c0d2584f063a3b01ee093890d679`. Code, errors, tests, comments and types ran through the owned codex-aspects helper with gpt-6.1-sol, high effort, an 872000-token window and read-only sandboxes. Output validation, pre/post input hashes and the unchanged before/after scope were checked in the same strict call as this record. No clean end state is claimed.

### code: Uncited: The Python helper lacks the exclusion required by repository validation.

- Reviewer label: `critical`.
- Our severity: Important (conductor approved). docs/plugin-development.md requires: "Non-Bash files in script directories need a named language-specific exclusion in the same policy." The new Python helper has no entry in bin/lib/error-output-policy.json. bin/check-fixture-environments includes this path, rejects its Python shebang without that exclusion, and exits 1, blocking make validate and make test-all.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### code: Uncited: Byte-budget clipping leaves the result-truncation flag false.

- Reviewer label: `important`.
- Our severity: Important. When the byte budget removes hits, bounded_output pops results without setting results_truncated. If all matches initially fit within --limit, more is false, so a response can lose every hit while reporting results_truncated:false. The general truncated flag signals some omission but does not accurately identify the omitted results.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### errors: Uncited: Error responses discard actionable failure details.

- Reviewer label: `important`.
- Our severity: Important. The boundary handler discards every non-SourceError message. Invalid dialects produce only "ValueError", while missing FTS5 support, database corruption and publication failures become generic SQLite exception names. No other diagnostic preserves the cause, operation or remedy, leaving users unable to distinguish configuration problems from storage failures.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### errors: Uncited: Invalid Unicode escapes abort publication for every source.

- Reviewer label: `important`.
- Our severity: Important. A JSON message containing an escaped lone surrogate such as U+D800 passes json.loads and this string check without diagnostics. Binding that text to SQLite later raises UnicodeEncodeError, aborting the entire publication. Subsequent searches suppress healthy sources too because the latest attempt failed, instead of reporting only the affected source as partial with a physical-line diagnostic.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### tests: Uncited: Concurrent database access lacks regression coverage.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 8/10. Every helper invocation runs sequentially in one process, so removing the database flock would leave the suite green. Concurrent status or rebuild commands could then mark an active generation interrupted or interleave rebuild outcomes, undermining publication and coverage guarantees.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### tests: Uncited: Single-token queries do not test all-terms matching.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 7/10. All search assertions use single-token queries. Changing the query builder from AND to OR, or retaining only the first token, would pass every existing test while returning records that fail the documented all-terms contract.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### tests: Uncited: Mixed-health searches do not verify result eligibility and global coverage together.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 7/10. Failure-state tests query only the affected source's token and an absent token, while filter tests use entirely healthy sources. Suppressing every source whenever one becomes stale or partial would pass, as would computing coverage only over filtered sources and incorrectly reporting complete coverage when an excluded source fails.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### comments: Put the query before options in the argument hint.

- Reviewer label: `suggestion`.
- Our severity: Nit. Uncited: The argument hint places [query] after the options. With the helper's parse_args() and optional positional query, `search --manifest /approved/sources.json --db /private/search.sqlite release` rejects `release` as an unrecognized argument. The workflow examples correctly put the query immediately after `search`.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### comments: Qualify the JSON-output guarantee for argument errors.

- Reviewer label: `suggestion`.
- Our severity: Nit. Uncited: 'JSON is always emitted' excludes no error cases, but parse_args() and parser.error() execute outside the JSON error handler. Missing required arguments, an invalid command, or --limit 101 produce argparse text on stderr and empty stdout, even with --json. A consumer relying on the documented guarantee cannot decode those responses.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### types: Uncited: Message validation admits text that SQLite cannot store.

- Reviewer label: `important`.
- Our severity: Important. Parsed message record (dict): invariants include an allowed role, SQLite-encodable text, and valid physical citation coordinates. Ratings: encapsulation 6/10, invariant expression 5/10, invariant usefulness 9/10, invariant enforcement 5/10. Checking isinstance(text, str) admits isolated Unicode surrogates decoded from JSON escapes such as "\ud800". Parsing reports no diagnostic and records the source as ok, but inserting its text into SQLite raises UnicodeEncodeError. Publication then rolls back for every source instead of marking only the affected source partial.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

### types: Uncited: Session identifiers are coerced instead of validated.

- Reviewer label: `important`.
- Our severity: Important. Parsed message session identity (str): invariants require preserving a supplied session identifier without inventing or conflating identities. Ratings: encapsulation 6/10, invariant expression 4/10, invariant usefulness 9/10, invariant enforcement 3/10. Both sessionId and session_meta.payload.id are converted with str() without validating their original types. A session_meta record with id:null therefore assigns subsequent hits to the fabricated session "None", produces no diagnostic, and can receive complete coverage. Objects and arrays are likewise accepted as session identifiers; distinct JSON values such as null and "None" collapse to the same identity used by deduplication.
- Take or record: take, after the severity/recurrence gate is resolved.
- Review again: yes for product behavior; test/docs-only edits do not add a round.

The validation blocker is a build failure, which repository rules rate Important; the reviewer Critical label needs a conductor downgrade call before fixes. Unicode and session-identity validation may extend the earlier parser-boundary class. TOOLING has been asked to decide recurrence treatment and name a structural correction covering UTF-8 manifest fields, session identities and normalized text. No implementation or further review launch proceeds before that answer.

## Correctness correction authorized

TOOLING mailbox sequence 000004 approved rating the reviewer Critical build
finding Important: repository validation fails visibly; no reachable path causes
serious harm. The original reviewer label remains above. The same reply treated
Unicode and supplied session identities as recurrence of unvalidated parsed
fields reaching storage/output. The named structural correction uses one strict
UTF-8 string validator for manifest paths/labels, supplied session identities and
all normalized message text, without coercion. Source validation failures retain
physical-line diagnostics and suppress only that source. Decoder exception text
never enters diagnostics.

The other Nit-round takes cover byte-budget flags, controlled actionable errors,
real locking coverage, all-terms matching, mixed-health global coverage and the
documentation corrections. The trial additionally measures isolated external CLI
invocations with an explicit-file read guard and a denied synthetic sentinel;
this is application-level auditing, not a syscall trace. Code and guard hashes,
output shapes and each invocation's measurement context are recorded.

## Provenance recurrence and structural correction

A new assertion exposed loss of last-successful provenance in status immediately
after a partial interruption. The earlier rebuild correction had left coverage's
separate latest-generation lookup intact. The failing sample probe is retained
as `evidence/provenance-live-probe.txt`; no clean result is claimed for it.
TOOLING mailbox sequence 000006 authorized a single latest-per-source reader
shared by rebuild and coverage, with history used only for provenance and the
current attempt still deciding eligibility. The correction adds the supporting
path/generation index. Tests and plants require that owner and query-plan index
use, as well as immediate status and subsequent rebuild provenance.

Correctness round counts remain Nit round completed, first Important round next.
The structural loop's historical end state does not substitute for these pending
checks. Pending source and fixture changes are committed before the next private
preflight, gated plants and frozen review launch.

## Correctness review: first Important round

Frozen head `459520324bc19d6aaae2d97f526c634fce33eff9`. The selected aspects completed with the same explicit settings. Input hashes remained unchanged; comparison found no lasting scope changes. The validators and scope checks ran in the same strict call as this record. Loop end: stopped: recurring defect.

### code: Uncited: Query tokenization misses words containing combining marks.

- Reviewer label: `important`.
- Our severity: Important. Python's \w excludes combining marks, while SQLite's default FTS5 tokenizer retains them within words. A query containing decomposed “naïve” (i followed by U+0308) becomes `"nai" AND "ve"`, which cannot match an indexed “naïve”, even though SQLite matches the original query directly. The command therefore returns zero hits with complete coverage for valid Unicode text.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### errors: Uncited: Deeply nested JSON aborts the entire rebuild without a coverage response.

- Reviewer label: `important`.
- Our severity: Important. A JSONL record containing an array nested beyond Python's recursion limit raises RecursionError from json.loads(). Neither parse() nor main() handles that exception. One such record therefore aborts the entire rebuild with a traceback and no JSON coverage response, leaves the attempt running, and prevents otherwise healthy sources from remaining eligible on subsequent commands.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### errors: Uncited: Publication-time source failures identify the database as the failed file.

- Reviewer label: `important`.
- Our severity: Important. If a source becomes unreadable or changes during the final publication recheck at lines 322–324, SourceError reaches this handler while context_path still contains args.db. The response consequently identifies the database as the missing, unreadable or unstable file. The rollback records only a failed attempt, leaving the source outcomes without the actual failure diagnostic; a transient failure can therefore become impossible to attribute from later status output.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### tests: Uncited: Database-artifact symlink rejection lacks regression coverage.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 8/10. Artifact tests cover direct input collisions and a hard link, but never a symlink at the database, sidecar, or database-parent path. Source-link tests exercise a separate reader. Removing the artifact symlink rejection could therefore escape coverage and allow SQLite to modify an unrelated database through a linked path.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### tests: Uncited: Post-commit storage-erasure failures are untested.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 8/10. The completion-order test observes a successful VACUUM, while interruption and rollback tests fail before publication commits. Nothing exercises VACUUM failure after COMMIT. A regression that reports completion despite failed obsolete-storage erasure could pass these tests and let subsequent commands claim complete coverage.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### tests: Uncited: Ambiguous Codex mirror ordering lacks negative tests.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 7/10. Fixtures exercise adjacent event/response pairs and a repeated event following an already paired response, but never ambiguous mirror ordering. Removing the ambiguous-mirror-order diagnostic would leave those assertions satisfied while reversed or separated duplicate records receive complete coverage and duplicate citations.
- Take or record: take.
- Review again: yes, behavior changes; continue to the existing second Important round after correction.

### comments: Uncited: Qualify which diagnostic fields are present.

- Reviewer label: `suggestion`.
- Our severity: Nit. The README promises physical-line and field identifiers for source diagnostics. However, malformed JSON produces only `line` and `outcome`, while file-read failures produce `outcome` and `errno` without either `line` or `field`. Consumers cannot treat the documented fields as universally present.
- Take or record: record.
- Review again: no; record this below-threshold wording finding.

TOOLING sequence 000007 approved the source-owned diagnostic correction and explicit JSON depth limit. Fault injection must cover every reader and publication stage, preserving attribution, durable outcomes and controlled text. Query tokenization and the other Important test gaps are taken; the README Nit is recorded. Another recurrence in either diagnostic or parsed-input class goes to Chris (he/him) as a design question. Counts are unchanged.

The sample trial and complete plant run/render at this correction tree have a verified receipt at `/Users/ctm/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/plants-gate-5/receipt.json`; it was verified against the current tree in the same call as this record. This becomes historical evidence after subsequent source edits.

## Approved structural correction implemented

SourceError owns its path, controlled outcome, errno and storage codes. Source operations share the attribution boundary; reader ownership is checked. Publication failures persist against their source after rollback, and status-read failures persist without advancing successful provenance. Top-level diagnostics identify the source and stage, while output bounding can shorten that path explicitly. A later successful read does not silently replace an initial failed outcome with stale coverage.

The fault matrix injects operating-system, decode, unstable-hash, recursion and generic exceptions at each reader, parsing and publication stage. Fixtures also cover durable attribution, prior successful fingerprints and exception-text suppression. JSON decoding enforces UTF-8 and a structural depth limit before parsing, with a RecursionError backstop at that boundary. SQLite vocabulary supplies query terms under the same tokenizer as indexing. Additional tests cover linked writable artifacts, failed post-commit erasure with recovery, and ambiguous mirror ordering. New plants target these boundaries; their gated evidence is pending.

## Correctness review: second Important round

Frozen head `de89deac3babe323e941dcc32dac856c4b927411`. All selected aspects completed and validated with unchanged prompt hashes and no lasting scope changes. Input, output, completion and scope checks ran in the same strict call as this record. Model, effort, window and pinned base are unchanged. Loop end: stopped: recurring defect.

### code: Uncited: Status-read failures disappear when an interrupted attempt lacks the source row.

- Reviewer label: `important`.
- Our severity: Important. After successfully indexing sources A and B, interrupt another rebuild before B's outcome is inserted. If B becomes unreadable during a subsequent status call, this UPDATE affects zero rows because the latest generation has no entry for B. Once B is readable again, later commands report it as stale with empty diagnostics, losing the failure's path, stage and cause despite the promised persistent coverage evidence.
- Take or record: take pending design gate.
- Review again: blocked by the design gate; preserve the existing round sequence.

### errors: Uncited: Database-wide publication failures lose their durable diagnostics.

- Reviewer label: `important`.
- Our severity: Important. If VACUUM raises SQLITE_FULL or SQLITE_IOERR after COMMIT, this handler persists only state='failed' because the exception is not SourceError. With unchanged readable sources, later status/search commands report failed coverage with empty diagnostics, losing the storage error and failing phase. The index remains unavailable for searches, but its ledger cannot explain the failure or guide recovery.
- Take or record: take pending design gate.
- Review again: blocked by the design gate; preserve the existing round sequence.

### tests: Uncited: Hash fault injection bypasses the change-detection behavior.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 7/10. The hash fault case directly raises SourceError('unstable'), as does the rollback-provenance test. Neither exercises read_source detecting different bytes at its rechecks. Removing the expected-hash comparison would escape these assertions, allowing a source changed during rebuild to advance publication and successful provenance instead of being rejected as unstable.
- Take or record: take pending design gate.
- Review again: blocked by the design gate; preserve the existing round sequence.

### tests: Uncited: Coverage beyond the 100-source reporting boundary is untested.

- Reviewer label: `important`.
- Our severity: Important. Criticality: 7/10. Every test uses at most 12 sources, so none exercises the documented 100-source detail cap. Accidentally limiting coverage evaluation or result eligibility to the first 100 sources would leave this suite satisfied while hiding failures or valid matches in later sources.
- Take or record: take pending design gate.
- Review again: blocked by the design gate; preserve the existing round sequence.

### comments: Diagnostic documentation promises fields that are not always present.

- Reviewer label: `suggestion`.
- Our severity: Nit. Uncited: The README promises physical-line and field codes for source diagnostics, but malformed JSON produces only line and outcome, while file-read failures have neither line nor field. The operation/reason/remedy guarantee also does not describe diagnostics returned with incomplete coverage. Consumers cannot assume these fields are present.
- Take or record: record.
- Review again: the recorded wording Nit needs no new round.

TOOLING sequence 000008 accepted this stop. Another persistence correction is prohibited before Chris (he/him) answers the design question. The proposed structural direction is one insert-or-update writer keyed by attempt and source for every outcome write, plus an attempt-level diagnostic owner for failures outside a source. No fixes or further review starts. The next reviewer threshold is Critical only if an authorized behavior change requires another round; no fresh Nit or Important allowance opens.

## Plant gate stopped without acceptance evidence

Receipt: `/Users/ctm/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/plants-gate-6/receipt.json`. The receipt was checked against this frozen tree in the same strict call as this record. The failed result was posted through `/Users/ctm/.local/state/codex-mailboxes/tooling/transcript-search-build/worker/evidence/failed-plants-post/receipt.json`. No overall trial/plant or merge-readiness result is claimed. Measured verdict states:

| State       | Recorded entries |
| ----------- | ---------------- |
| red         | 58               |
| setup-error | 1                |
| unrun       | 21               |

`recursion-backstop-manifest`: ValueError: plant did not satisfy its named assertion verdict. The mutant produced an uncaught RecursionError in the test rather than its required named assertion; the fixture needs an explicit verdict after the design gate opens. Subsequent plants and the control are unrun. No repair under the stop.

The earlier attempted completion post was refused before checks or delivery because its manifest named an absolute external input path. The refusal is preserved in `evidence/full-3-post/receipt.json`; it is not review completion evidence. This record instead follows strict same-call validation.

## Stopped handoff

Await the design answer through TOOLING. The sample-only build remains committed and the worktree stays in place. Final trims, Semgrep baseline, lint, complete suite, version check, tidy, current-main integration, plan completion and ready PR are pending. The initial failed heavy suite remains the only heavy-suite attempt; no final suite result or merge evidence exists. No real-record phase, additional installs, live configuration, hooks or watchers ran.
