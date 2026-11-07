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
    ('stale-visible', "if (current != old.get('observed') or not same_manifest", "if (False or not same_manifest", 'stale-visible'),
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
    ('last-successful', "'SELECT o.* FROM outcomes o WHERE generation=(SELECT max(generation) FROM outcomes p WHERE p.path=o.path)'", "'SELECT * FROM outcomes WHERE generation=(SELECT max(generation) FROM outcomes)'", 'last-successful'),
    ('parent-link', "directory = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,", "directory = os.open(component, os.O_RDONLY | os.O_DIRECTORY,", 'parent-link'),
]
variants = []
for name, old, new, assertion in plants:
    assert original.count(old) == 1, name
    mutant = original.replace(old, new)
    if name == 'token-erasure':
        mutant = mutant.replace("        db.execute('VACUUM')", '        pass  # retain obsolete storage')
    if name == 'repeated-event':
        mutant = original.replace("        deduplicated.append(message)", "        if message['mirror'] and any(not m['mirror'] and m['text']==message['text'] for m in deduplicated):\n            continue\n        deduplicated.append(message)")
    patch = folder / (name + '.patch')
    patch.write_text(''.join(difflib.unified_diff(original.splitlines(True), mutant.splitlines(True), fromfile='a/'+subject, tofile='b/'+subject)))
    variants.append({'name': name, 'patch': str(patch), 'red': {'exit_code': 1, 'contains': ['ASSERTION: '+assertion, 'FAILED (failures='], 'excludes': ['ERROR:', 'skipped', 'SyntaxError', 'ImportError']}})
control = folder / 'comment-control.patch'
control.write_text(''.join(difflib.unified_diff(original.splitlines(True), original.replace('"""Explicit-source,','"""Sample-controlled explicit-source,').splitlines(True), fromfile='a/'+subject, tofile='b/'+subject)))
inputs = [subject, 'tests/transcript_search_test.py', str(folder/'check.sh'), str(folder/'preflight.py'), str(folder/'generate.py'), *[v['patch'] for v in variants], str(control)]
data = {'inputs': inputs, 'check': str(folder/'check.sh'), 'timeout': 60, 'green': {'exit_code': 0, 'contains': ['\nOK\n'], 'excludes': ['ERROR:', 'skipped', 'FAILED']}, 'variants': variants, 'controls': [{'name': 'comment-control', 'patch': str(control)}]}
Path('2026-11-07-transcript-search-plants.json').write_text(json.dumps(data,indent=2)+'\n')
# Refresh only after auditing the trial's artifact guards and doubles.
p = folder/'preflight.py'
s = p.read_text()
a = s.index("hashlib.sha256(trial).hexdigest() != '") + len("hashlib.sha256(trial).hexdigest() != '")
b = s.index("'",a)
p.write_text(s[:a]+hashlib.sha256(Path('tests/transcript_search_test.py').read_bytes()).hexdigest()+s[b:])
