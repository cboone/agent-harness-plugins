"""Produce source mutations; checked-plant owns execution and verdicts."""
import difflib
import hashlib
import json
from pathlib import Path

folder = Path('docs/reviews/2026-11-07-transcript-search-plants')
subject = 'plugins/transcript-search/scripts/transcript-search'
original = Path(subject).read_text()
plants = [
    ('recall', "return '\\n'.join(texts)", "return ''", 'recall'),
    ('physical-line', "'line': line, 'start': start", "'line': line + 1, 'start': start", 'physical-line'),
    ('physical-bytes', "'line': line, 'start': start", "'line': line, 'start': start + 1", 'physical-bytes'),
    ('retained-rows', "        db.execute('DELETE FROM messages')\n        db.execute('DELETE FROM search_index')", "        pass  # retain obsolete rows", 'deletion'),
    ('stale-visible', "if ((old.get('outcome') in ('ok', 'partial') and current != old.get('observed')) or not same_manifest", "if (False or not same_manifest", 'stale-visible'),
    ('hidden-ledger', "    if incomplete:\n        state = 'incomplete'", "    if incomplete:\n        state = 'complete'", 'partial-visible'),
    ('scope', "if args.project and row['project'] != args.project:", "if False:", 'scope'),
    ('token-erasure', "db.execute('PRAGMA secure_delete=ON')", "db.execute('PRAGMA secure_delete=OFF')", 'fake-token-erasure'),
    ('bounded-json', "if len((serialized + '\\n').encode()) <= maximum:", "if True:", 'bounded-json'),
    ('mirror-deduplication', "deduplicated[-1] = message\n                continue", "deduplicated[-1] = message\n                deduplicated.append(previous)\n                continue", 'recall'),
    ('interruption-visible', "db.execute(\"UPDATE attempts SET state='interrupted' WHERE state IN ('running','publishing')\")", "db.execute(\"UPDATE attempts SET state='completed' WHERE state IN ('running','publishing')\")", 'interruption-visible'),
    ('explicit-excerpts', "if args.excerpts:", "if True:", 'explicit-excerpts'),
    ('unreadable-visible', "    if incomplete:\n        state = 'incomplete'", "    if incomplete:\n        state = 'complete'", 'unreadable-visible'),
    ('no-discovery', "sources, manifest_hash = manifest(args.manifest)", "sources, manifest_hash = manifest(args.manifest)\n        read_regular(str(Path(args.manifest).with_name('excluded.md')))", 'no-discovery'),
    ('manifest-shape', "if not isinstance(source, dict) or set(source)", "if set(source)", 'manifest-shape'),
    ('null-text', "if text is not absent:", "if text is not absent and text is not None:", 'null-text'),
    ('custom-tool-input', "role, text = 'assistant', payload['input']", "pass  # discard custom tool input", 'custom-tool-input'),
    ('repeated-event', "and message['line'] == previous['line'] + 1:", "and message['line'] == previous['line'] + 1:", 'repeated-event'),
    ('artifact-collision', "for suffix in ('', '-journal', '-wal', '-shm', '.lock')", "for suffix in ('',)", 'artifact-collision'),
    ('completion-after-erasure', "UPDATE attempts SET state='publishing' WHERE generation=?", "UPDATE attempts SET state='completed' WHERE generation=?", 'completion-after-erasure'),
    ('rollback-provenance', "successful = previous.get(path, {}).get('successful')", "successful = observed if outcome == 'ok' else previous.get(path, {}).get('successful')", 'rollback-provenance'),
    ('last-successful', "previous = latest_source_outcomes(db)", "previous = {path: row for path, row in latest_source_outcomes(db).items() if row['generation']==generation-1}", 'last-successful'),
    ('parent-link', "directory = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,", "directory = os.open(component, os.O_RDONLY | os.O_DIRECTORY,", 'parent-link'),
]
plants.extend([
    ('byte-clipping-flag', "            value['results_truncated'] = True", "            pass  # omit the result-specific flag", 'byte-clipping-flag'),
    ('all-terms', "query = ' AND '.join", "query = ' OR '.join", 'all-terms'),
    ('mixed-health', "    return {'state': state, 'committed_generation':", "    if counts['stale'] or counts['partial']:\n        eligible.clear()\n    return {'state': state, 'committed_generation':", 'mixed-health'),
    ('global-coverage', "report, eligible = coverage(db, sources, manifest_hash)", "report, eligible = coverage(db, [s for s in sources if not args.project or s['project']==args.project], manifest_hash)", 'global-coverage'),
    ('concurrency-lock', 'fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)', 'pass  # allow concurrent attempts', 'concurrency-lock'),
    ('actionable-diagnostic', "reason=exc.message", "reason='Unavailable'", 'actionable-diagnostic'),
    ('storage-diagnostic', "sqlite_errorname=getattr(exc, 'sqlite_errorname', None)", "sqlite_errorname=None", 'storage-diagnostic'),
    ('fts-diagnostic', '    require_fts5()', '    pass  # omit capability classification', 'fts-diagnostic'),
    ('strict-json', 'return json.loads(text, parse_constant=reject_constant)', "return json.loads(text) if field=='record' else json.loads(text, parse_constant=reject_constant)", 'strict-json'),
    ('strict-manifest-json', 'return json.loads(text, parse_constant=reject_constant)', "return json.loads(text) if field=='manifest' else json.loads(text, parse_constant=reject_constant)", 'strict-manifest-json'),
    ('lf-framing', 'enumerate(io.BytesIO(data), 1)', 'enumerate(data.splitlines(keepends=True), 1)', 'lf-framing'),
    ('error-budget', "while diagnostic['path'] and len((encode(failure) + '\\n').encode()) > args.max_bytes:", 'while False:', 'error-budget'),
])
plants.extend([
    ('last-successful-live', "'last_successful': history.get(path, {}).get('successful')", "'last_successful': old.get('successful')", 'last-successful-live'),
    ('history-owner', '    history = latest_source_outcomes(db)', '    db.execute(LATEST_SOURCE_SQL)\n    history = latest_source_outcomes(db)', 'history-owner'),
    ('history-index', 'CREATE INDEX IF NOT EXISTS outcomes_source_generation ON outcomes(path,generation);', '-- omit the path/generation index', 'history-index'),
])

plants.extend([
    ('unicode-lexical', "tokens = lexical_terms(strict_utf8(args.query or '', 'query'))", "tokens = __import__('re').findall(r'\\w+', args.query or '')", 'unicode-lexical'),
    ('record-depth', 'if depth > MAX_JSON_DEPTH:', "if depth > MAX_JSON_DEPTH and field != 'record':", 'record-depth'),
    ('manifest-depth', 'if depth > MAX_JSON_DEPTH:', "if depth > MAX_JSON_DEPTH and field != 'manifest':", 'manifest-depth'),
    ('record-encoding', "text = raw.decode('utf-8-sig') if isinstance(raw, bytes) else raw", "text = raw.decode(json.detect_encoding(raw) if field=='record' else 'utf-8-sig') if isinstance(raw, bytes) else raw", 'record-encoding'),
    ('manifest-encoding', "text = raw.decode('utf-8-sig') if isinstance(raw, bytes) else raw", "text = raw.decode(json.detect_encoding(raw) if field=='manifest' else 'utf-8-sig') if isinstance(raw, bytes) else raw", 'manifest-encoding'),
    ('source-reader-owner', "    history = latest_source_outcomes(db)", "    read_regular(sources[0]['path'])\n    history = latest_source_outcomes(db)", 'source-reader-owner'),
    ('source-read-boundary', "data, observed = read_source(path, 'read')", "data, observed = (lambda data: (data, digest(data)))(read_regular(path))", 'source-failure-read'),
    ('source-parse-boundary', "with source_operation(path, 'parse'):", "with contextlib.nullcontext():", 'source-failure-parse'),
    ('source-recheck-boundary', "            read_source(path, 'recheck', observed)", "            pass  # omit post-parse recheck", 'source-failure-recheck'),
    ('source-message-boundary', "with source_operation(row[0], 'publish-message'):", "with contextlib.nullcontext():", 'source-failure-publish-message'),
    ('source-fts-boundary', "with source_operation(row[0], 'publish-fts'):", "with contextlib.nullcontext():", 'source-failure-publish-fts'),
    ('source-publication-boundary', "            read_source(path, 'publish-read', expected)", "            pass  # omit final source recheck", 'source-failure-publish-read'),
    ('source-status-boundary', "_, current = read_source(path, 'status-read')", "current = digest(read_regular(path))", 'source-failure-status-read'),
    ('source-publication-attribution', "diagnostic.update(exc.diagnostic())", "diagnostic.update({k:v for k,v in exc.diagnostic().items() if k!='path'})", 'source-failure-publish-message'),
    ('source-publication-persistence', "if isinstance(exc, SourceError):\n            db.execute('UPDATE outcomes SET outcome=?, diagnostics=? WHERE generation=? AND path=?',\n                       (exc.outcome, json.dumps([exc.diagnostic()]), generation, exc.path))", "if isinstance(exc, SourceError):\n            pass  # discard durable source failure", 'source-persistence-publish-message'),
    ('source-status-persistence', "            if attempt:\n                db.execute('UPDATE outcomes SET outcome=?, diagnostics=? WHERE generation=? AND path=?',\n                           (state, old['diagnostics'], attempt['generation'], path))", "            if attempt:\n                pass  # discard status-read failure", 'source-persistence-status-read'),
    ('source-controlled-text', "outcome = 'source-failed'", 'outcome = str(exc)', 'source-failure-read'),
    ('artifact-links', 'if any(component.is_symlink() for component in (artifact, *artifact.parents)):', 'if False:', 'artifact-links'),
    ('erasure-failure', "        db.execute('VACUUM')", "        try:\n            db.execute('VACUUM')\n        except sqlite3.Error:\n            pass  # ignore failed erasure", 'erasure-failure'),
    ('ambiguous-mirrors', "diagnostics.append({'line': message['line'], 'outcome': 'ambiguous-mirror-order'})", 'pass  # publish ambiguous mirrors', 'ambiguous-mirrors'),
])
for field in ('manifest', 'record'):
    plants.append(('recursion-backstop-'+field, 'except RecursionError:',
                   "except (RecursionError if field != "+repr(field)+" else OverflowError):", 'recursion-backstop-'+field))

for field in ('path', 'dialect', 'project'):
    expression = "strict_utf8(source[field], 'manifest.' + field, nonempty=True)"
    plants.append(('utf8-manifest-'+field, expression,
                   "(source[field] if field == "+repr(field)+" else "+expression+")", 'utf8-manifest-'+field))
for name, expression, raw in (
    ('claude-session', "strict_utf8(record['sessionId'], 'claude.sessionId', nonempty=True)", "record['sessionId']"),
    ('codex-session', "strict_utf8(payload['id'], 'codex.session_meta.id', nonempty=True)", "payload['id']"),
):
    plants.append(('utf8-'+name, expression, raw, 'utf8-'+name))
message_conditions = {
    'claude-text': "dialect=='claude' and kind=='assistant' and isinstance(record['message']['content'],str)",
    'claude-block': "dialect=='claude' and kind=='assistant' and isinstance(record['message']['content'],list) and any(b.get('type')=='text' for b in record['message']['content'])",
    'claude-user-text': "dialect=='claude' and kind=='user' and isinstance(record['message']['content'],str)",
    'claude-tool': "dialect=='claude' and kind=='user' and isinstance(record['message']['content'],list)",
    'claude-input': "dialect=='claude' and kind=='assistant' and isinstance(record['message']['content'],list) and any(b.get('type')=='tool_use' for b in record['message']['content'])",
    'codex-message': "dialect=='codex' and kind=='response_item' and payload.get('type')=='message' and role=='user'",
    'codex-output': "dialect=='codex' and kind=='response_item' and payload.get('type')=='message' and role=='assistant'",
    'function-call': "dialect=='codex' and kind=='response_item' and payload.get('type')=='function_call'",
    'custom-call': "dialect=='codex' and kind=='response_item' and payload.get('type')=='custom_tool_call'",
    'function-output': "dialect=='codex' and kind=='response_item' and payload.get('type')=='function_call_output'",
    'custom-output': "dialect=='codex' and kind=='response_item' and payload.get('type')=='custom_tool_call_output'",
    'user-event': "dialect=='codex' and kind=='event_msg' and payload.get('type')=='user_message'",
    'agent-event': "dialect=='codex' and kind=='event_msg' and payload.get('type')=='agent_message'",
}
for name, condition in message_conditions.items():
    plants.append(('utf8-'+name, "text = strict_utf8(text, 'message.text')",
                   "text = text if ("+condition+") else strict_utf8(text, 'message.text')", 'utf8-'+name))

variants = []
for name, old, new, assertion in plants:
    assert original.count(old) == 1, name
    mutant = original.replace(old, new)
    if name == 'manifest-shape':
        mutant = original.replace("raise ValidationError('source-shape', 'manifest.sources', 'each source needs path, dialect and project only')", 'continue  # silently omit malformed entries')
    if name == 'error-budget':
        mutant = mutant.replace("if len((encode(failure) + '\\n').encode()) > args.max_bytes:", 'if False:')
    if name == 'token-erasure':
        mutant = mutant.replace("        db.execute('VACUUM')", '        pass  # retain obsolete storage')
    if name == 'repeated-event':
        mutant = original.replace("        deduplicated.append(message)", "        if message['mirror'] and any(not m['mirror'] and m['text']==message['text'] for m in deduplicated):\n            continue\n        deduplicated.append(message)")
    patch = folder / (name + '.patch')
    patch.write_text(''.join(difflib.unified_diff(original.splitlines(True), mutant.splitlines(True), fromfile='a/'+subject, tofile='b/'+subject)))
    variants.append({'name': name, 'patch': str(patch), 'red': {'exit_code': 1, 'contains': ['AssertionError: ASSERTION: '+assertion+'\n', 'FAILED (failures='], 'excludes': ['ERROR:', 'skipped', 'SyntaxError', 'ImportError']}})

guard_path = 'tests/fixtures/transcript_search_cli.py'
guard_source = Path(guard_path).read_text()
guard_mutant = guard_source.replace('sys.addaudithook(audit)', 'pass  # disable the independent read guard')
assert guard_mutant != guard_source
guard_patch = folder/'cli-read-control.patch'
guard_patch.write_text(''.join(difflib.unified_diff(guard_source.splitlines(True), guard_mutant.splitlines(True), fromfile='a/'+guard_path, tofile='b/'+guard_path)))
variants.append({'name':'cli-read-control','patch':str(guard_patch),
                 'red':{'exit_code':1,'contains':['AssertionError: ASSERTION: cli-read-control\n','FAILED (failures='],
                        'excludes':['ERROR:','skipped','SyntaxError','ImportError']}})
control = folder / 'comment-control.patch'
control.write_text(''.join(difflib.unified_diff(original.splitlines(True), original.replace('"""Explicit-source,','"""Sample-controlled explicit-source,').splitlines(True), fromfile='a/'+subject, tofile='b/'+subject)))
inputs = [subject, 'tests/transcript_search_test.py', 'tests/fixtures/transcript_search_cli.py', str(folder/'check.sh'), str(folder/'preflight.py'), str(folder/'generate.py'), *[v['patch'] for v in variants], str(control)]
data = {'inputs': inputs, 'check': str(folder/'check.sh'), 'timeout': 60, 'green': {'exit_code': 0, 'contains': ['\nOK\n'], 'excludes': ['ERROR:', 'skipped', 'FAILED']}, 'variants': variants, 'controls': [{'name': 'comment-control', 'patch': str(control)}]}
Path('2026-11-07-transcript-search-plants.json').write_text(json.dumps(data,indent=2)+'\n')
# Refresh only after auditing the trial's artifact guards and doubles.
p = folder/'preflight.py'
s = p.read_text()
a = s.index("hashlib.sha256(trial).hexdigest() != '") + len("hashlib.sha256(trial).hexdigest() != '")
b = s.index("'",a)
p.write_text(s[:a]+hashlib.sha256(Path('tests/transcript_search_test.py').read_bytes()).hexdigest()+s[b:])
