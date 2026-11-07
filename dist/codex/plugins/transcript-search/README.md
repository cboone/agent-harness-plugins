# Transcript Search

Search explicit Claude and Codex JSONL sources offline with SQLite FTS5, physical citations and persistent coverage.

**Type:** Skill with a Python CLI
**Trigger:** `/transcript-search`
**Requires:** `uv`, POSIX Python standard-library SQLite with FTS5

## Installation

See the [installation guide](../../../../README.md#install). Both harnesses use the same helper and commands; see [Codex limitations](../../../../README.md#codex-cli-known-limitations).

## Usage

Approve each source before indexing. No source discovery, directory ingestion, history following, watcher, daemon, embedding or network access is provided. Keep databases outside Git. A manifest is required on every invocation. Its strings must be nonempty UTF-8 strings. Supplied session identities are validated without coercion, and normalized message text must be UTF-8 encodable:

```json
{
  "sources": [
    {
      "path": "/approved/sample/session.jsonl",
      "dialect": "codex",
      "project": "sample-tooling"
    }
  ]
}
```

Run the installed helper with `uv run --no-project python`, followed by `rebuild`, `search QUERY`, or `status`, and `--manifest /absolute/sources.json --db /private/search.sqlite`. Python must provide FTS5; the helper reports unavailable coverage if it does not. No additional Python packages are required.

Queries match all lexical terms, without stemming or semantic search. Add `--project LABEL` or `--harness claude|codex` to narrow results. `--limit` defaults to 20, with a maximum of 100. Command results and handled runtime failures use JSON on stdout; `--json` is accepted explicitly. Argument-validation errors use text on stderr and exit `2` without JSON. `--max-bytes` defaults to 32768, with bounds of 2048 through 1048576 bytes including the newline. Results or source details that exceed the budget are removed, with truncation flags retained.

Metadata-only hits include session, role, source hash, `path:line` and zero-based half-open byte spans covering the original physical JSONL record, including its line ending. `--excerpts` explicitly requests untrusted text, capped at 512 characters per result. Recheck the source hash before retrieving cited bytes. Escaped and multibyte content is decoded for search without changing byte citations. Adjacent Codex event/response pairs are indexed once per occurrence. Ambiguous duplicate ordering makes coverage partial.

Every search and status rehashes every listed source, including sources outside the result filter. Exit `0` means complete coverage, `3` stale coverage, `4` incomplete coverage, and `2` an invalid request or unavailable coverage. Complete zero-hit searches succeed. Handled failures identify the operation, a controlled reason and a remedy, with errno or SQLite error codes where available. Diagnostic paths are truncated when needed to meet the serialized-byte budget. Missing or unreadable files, partial parsing, failed publication and interrupted attempts stay visible across commands. Unsupported records, malformed JSON and invalid Unicode fields suppress all hits from that source. Source diagnostics identify the physical line and controlled field code without echoing source contents. Metadata and blank physical lines still count toward citations. Physical JSONL records are delimited by LF; a CRLF ending remains part of the cited bytes.

Rebuild replaces content and FTS rows transactionally, reconciles deletions and manifest removals, and vacuums obsolete index pages. Attempts and per-source outcomes persist separately from publication; a restarted running attempt becomes interrupted. The ledger retains manifest hashes, attempted and committed generations, diagnostics, observed hashes and last-successful hashes. Coverage details are bounded to 100 sources; aggregate counts cover all sources. Labels and paths are retained as ledger metadata, so do not put secrets in them.

This is a local private index, not a secure storage service. Source files must be exact regular-file paths without links or globs. The manifest grants the read scope; result filters never broaden it. The database needs a private writable directory. Its database, journal, WAL, shared-memory and lock paths cannot alias inputs; existing artifacts must be regular files without links or hard-link aliases. SQLite transactions protect publication, but source mutation after the last hash check can invalidate a citation, so consumers must verify its hash.

## Related plugins

[Review Branch](../review-branch/README.md) reviews repository changes. Transcript Search retrieves evidence from approved records only.

JSON input uses UTF-8 and permits at most 64 nested objects or arrays. Brackets inside strings do not count. Source-operation diagnostics include the source path and stage; publication failures retain that attribution in the coverage ledger after rollback.
