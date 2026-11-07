"""Offline acceptance trial. Every data file is generated inside an owned tree."""
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HELPER = Path(os.environ.get('TRANSCRIPT_SEARCH_BIN', ROOT / 'plugins/transcript-search/scripts/transcript-search'))
loader = importlib.machinery.SourceFileLoader('transcript_search', str(HELPER))
spec = importlib.util.spec_from_loader(loader.name, loader)
subject = importlib.util.module_from_spec(spec)
loader.exec_module(subject)
METRICS = []



class Trial(unittest.TestCase):
    def require(self, condition, assertion):
        if not condition:
            self.fail('ASSERTION: ' + assertion)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='transcript-search-sample-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.db = self.root / 'search.sqlite'
        self.manifest = self.root / 'sources.json'
        self.sources = []
        for number in range(12):
            dialect = 'claude' if number < 6 else 'codex'
            if number % 3 == 0:
                folder = self.root / 'archives'
            elif number % 3 == 1:
                folder = self.root / 'subagents'
            else:
                folder = self.root / 'active'
            folder.mkdir(exist_ok=True)
            path = folder / f'session-{number}.jsonl'
            text = f'signal{number:02d} common café escaped\nquotation "value"'
            if number == 11:
                text += ' FAKETOKEN_SYNTHETIC_SENTINEL'
            if dialect == 'claude':
                records = [
                    {'type':'system','sessionId':f'session-{number}'}, None,
                    {'type':'assistant','sessionId':f'session-{number}',
                     'message':{'role':'assistant','content':[{'type':'text','text':text}]}},
                    {'type':'user','message':{'role':'user','content':[
                        {'type':'tool_result','content':[{'type':'text','text':f'toolreply{number:02d} common'}]}]}}]
            else:
                records = [
                    {'type':'session_meta','payload':{'id':f'session-{number}'}}, None,
                    {'type':'event_msg','payload':{'type':'user_message','message':text}},
                    {'type':'response_item','payload':{'type':'message','role':'user',
                     'content':[{'type':'input_text','text':text}]}},
                    {'type':'response_item','payload':{'type':'function_call_output',
                     'output':f'toolreply{number:02d} common'}}]
            path.write_text(''.join('\n' if r is None else json.dumps(r,ensure_ascii=False)+'\n' for r in records))
            self.sources.append({'path':str(path),'dialect':dialect,'project':'alpha' if number % 2 == 0 else 'beta'})
        (self.root / 'excluded.md').write_text('outsideonly common FAKETOKEN_UNLISTED')
        self.write_manifest()

    def write_manifest(self):
        self.manifest.write_text(json.dumps({'sources':self.sources}))

    def call(self, command, query=None, *options):
        argv = ['transcript-search',command]
        if query is not None:
            argv.append(query)
        argv += ['--manifest',str(self.manifest),'--db',str(self.db),*options]
        # Guard every source read at the single regular-file reader boundary.
        # A discovered source, history path or Markdown read fails before opening.
        allowed = {str(self.db)+'.lock', str(self.db), str(self.manifest), *(s['path'] for s in self.sources)}
        real_open = os.open
        descriptors = {}
        def guarded_open(path, flags, *args, **kwargs):
            candidate = Path(path)
            if not candidate.is_absolute():
                self.require(kwargs.get('dir_fd') in descriptors, 'directory-ownership')
                candidate = descriptors[kwargs['dir_fd']] / candidate
            if flags & os.O_DIRECTORY:
                self.require(any(Path(p).is_relative_to(candidate) for p in allowed), 'directory-scope')
            elif str(candidate) not in allowed or not candidate.is_relative_to(self.root):
                self.fail('ASSERTION: no-discovery')
            opened = real_open(path, flags, *args, **kwargs)
            descriptors[opened] = candidate
            return opened
        output = io.StringIO()
        index_existed = self.db.is_file()
        started = time.perf_counter()
        with patch.object(sys, 'argv', argv), patch.object(subject.os, 'open', guarded_open), contextlib.redirect_stdout(output):
            code = subject.main()
        raw = output.getvalue()
        value = json.loads(raw)
        self.require(isinstance(value,dict) and isinstance(value.get('coverage'),dict), 'output-shape')
        if value['coverage'].get('state') != 'unavailable':
            self.require({'state','counts','sources'} <= value['coverage'].keys()
                     and isinstance(value['coverage']['counts'],dict)
                     and isinstance(value['coverage']['sources'],list), 'coverage-shape')
        METRICS.append({'case':self._testMethodName,'index_existed':index_existed,
                        'command':command,'exit':code,'runtime_seconds':time.perf_counter()-started,
                        'serialized_bytes':len(raw.encode()),'index_bytes':self.db.stat().st_size if self.db.is_file() else 0,
                        'sidecar_bytes':sum(p.stat().st_size for p in self.root.glob('search.sqlite-*'))})
        return code, value, raw

    def hits(self, value):
        self.require(isinstance(value.get('results'),list), 'results-shape')
        for hit in value['results']:
            self.require(isinstance(hit,dict) and {'path','bytes','citation'} <= hit.keys(), 'hit-shape')
            self.require(isinstance(hit['bytes'],dict) and {'start','end','line','sha256'} <= hit['bytes'].keys(), 'citation-shape')
        return value['results']

    def build(self):
        code,value,_ = self.call('rebuild')
        self.require(code == 0 and value['coverage']['state'] == 'complete', 'baseline-build')

    def query(self, text, *options):
        return self.call('search', text, *options)

    def test_recall(self):
        self.build()
        recalled = 0
        for number in range(12):
            term = f'signal{number:02d}'
            paths = [s['path'] for s in self.sources]
            env = dict(os.environ)
            env.pop('RIPGREP_CONFIG_PATH', None)
            reference = subprocess.run(['rg','--no-config','--no-ignore','--text','--fixed-strings',
                                        '--files-with-matches','--',term,*paths],env=env,capture_output=True,text=True,check=True)
            code,value,_ = self.query(term)
            hits = self.hits(value)
            self.require(code == 0 and {h['path'] for h in hits} == set(reference.stdout.splitlines())
                         and len(hits) == 1, 'recall')
            recalled += 1
        METRICS.append({'known_answer_queries':12,'recalled':recalled,'messages':self.row_count('messages')})
        self.require(self.row_count('messages') == 24, 'mirror-deduplication')

    def row_count(self, table, path=None):
        self.require(table in ('messages','search_index'), 'table-shape')
        with contextlib.closing(sqlite3.connect(self.db)) as db:
            if path is None:
                row = db.execute('SELECT count(*) FROM '+table).fetchone()
            elif table == 'messages':
                row = db.execute('SELECT count(*) FROM messages WHERE path=?',(path,)).fetchone()
            else:
                row = db.execute('SELECT count(*) FROM search_index WHERE text MATCH ?',('signal00',)).fetchone()
            self.require(row is not None and len(row)==1, 'count-shape')
            return row[0]

    def test_citations(self):
        self.build()
        for number in (0,6):
            for term in (f'signal{number:02d}', f'toolreply{number:02d}'):
                _,value,_ = self.query(term, '--excerpts')
                hits = self.hits(value)
                self.require(len(hits) == 1, 'citation-hit')
                hit = hits[0]
                data = Path(hit['path']).read_bytes()
                citation = hit['bytes']
                lines = data.splitlines(keepends=True)
                index = next(i for i,line in enumerate(lines) if term.encode() in line and
                             (number == 0 or b'response_item' in line))
                start = sum(map(len,lines[:index]))
                self.require(citation['line'] == index+1 and hit['citation'] == hit['path']+':'+str(index+1), 'physical-line')
                self.require(citation['start'] == start and citation['end'] == start+len(lines[index])
                             and citation['sha256'] == hashlib.sha256(data).hexdigest(), 'physical-bytes')
                record = json.loads(data[citation['start']:citation['end']])
                self.require(term in json.dumps(record,ensure_ascii=False) and term in hit.get('excerpt',''), 'decoded-citation')
                if term.startswith('signal'):
                    self.require('café' in hit['excerpt'] and '\n' in hit['excerpt']
                                 and '"value"' in hit['excerpt'], 'decoded-citation')

    def test_scope(self):
        self.build()
        _,value,_ = self.query('common','--project','alpha','--harness','codex')
        hits = self.hits(value)
        self.require(len(hits) == 6 and all(h['project']=='alpha' and h['dialect']=='codex' for h in hits), 'scope')
        _,value,_ = self.query('outsideonly')
        self.require(not self.hits(value), 'no-discovery')

    def test_deletion(self):
        self.build()
        deleted = self.sources[0]['path']
        Path(deleted).unlink()
        code,value,_ = self.call('rebuild')
        self.require(code == 4 and value['coverage']['counts']['missing'] == 1, 'missing-coverage')
        _,value,_ = self.query('signal00')
        self.require(not self.hits(value) and self.row_count('messages',deleted)==0
                     and self.row_count('search_index',deleted)==0, 'deletion')
        self.sources = self.sources[1:]
        self.write_manifest()
        self.build()
        _,value,_ = self.query('signal00')
        self.require(not self.hits(value), 'removed-entry')

    def test_fake_token(self):
        self.build()
        _,value,_ = self.query('FAKETOKEN_SYNTHETIC_SENTINEL')
        self.require(len(self.hits(value))==1, 'token-positive-control')
        self.sources = self.sources[:-1]
        self.write_manifest()
        self.build()
        _,value,raw = self.query('FAKETOKEN_SYNTHETIC_SENTINEL')
        self.require(not self.hits(value) and 'FAKETOKEN_SYNTHETIC_SENTINEL' not in raw
                     and b'FAKETOKEN_SYNTHETIC_SENTINEL' not in self.db.read_bytes(), 'fake-token-erasure')

    def assert_coverage(self, state, term, assertion):
        for command,query in [('search',term),('search','absentterm'),('status',None)]:
            code,value,_ = self.call(command,query)
            self.require(code in (3,4) and value['coverage']['state']==state, assertion)
            if command == 'search':
                self.require(not self.hits(value), assertion)

    def test_stale(self):
        self.build()
        path = Path(self.sources[0]['path'])
        path.write_text(path.read_text()+'\n')
        self.assert_coverage('stale','signal00','stale-visible')

    def test_partial(self):
        self.build()
        path = Path(self.sources[0]['path'])
        for tail in ('{"truncated":', '{"type":"unknown"}\n', '{bad}\n'):
            original = path.read_text()
            path.write_text(original+tail)
            code,value,_ = self.call('rebuild')
            self.require(code==4 and value['coverage']['counts']['partial']==1, 'partial-visible')
            self.assert_coverage('incomplete','signal00','partial-visible')
            path.write_text(original)
            self.build()

    def test_unreadable(self):
        self.build()
        path = Path(self.sources[0]['path'])
        path.chmod(0)
        self.addCleanup(path.chmod,0o600)
        self.assert_coverage('incomplete','signal00','unreadable-visible')
        self.call('rebuild')
        self.assert_coverage('incomplete','signal00','unreadable-visible')

    def test_interruption(self):
        self.build()
        real_parse = subject.parse
        def interrupted(*args):
            real_parse(*args)
            raise KeyboardInterrupt()
        with patch.object(subject,'parse',interrupted):
            with self.assertRaises(KeyboardInterrupt):
                self.call('rebuild')
        self.assert_coverage('incomplete','signal00','interruption-visible')

    def test_bounded_json(self):
        self.build()
        code,value,raw = self.query('common','--limit','1','--max-bytes','2048','--json','--excerpts')
        self.require(code==0 and len(raw.encode())<=2048 and len(self.hits(value))<=1
                     and value['results_truncated'] and value['truncated'], 'bounded-json')
        _,value,_ = self.query('common')
        self.require(all('excerpt' not in h for h in self.hits(value)), 'explicit-excerpts')

    def test_source_types(self):
        self.build()
        path = Path(self.sources[0]['path'])
        target = self.root/'unlisted.jsonl'
        target.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(target)
        self.assert_coverage('incomplete','signal00','symlink-refusal')

    def test_manifest_shape(self):
        self.manifest.write_text(json.dumps({'sources':[['path','dialect','project']]}))
        output = io.StringIO()
        args = ['transcript-search','status','--manifest',str(self.manifest),'--db',str(self.db)]
        with patch.object(sys,'argv',args), contextlib.redirect_stdout(output):
            try:
                code = subject.main()
            except Exception:
                self.fail('ASSERTION: manifest-shape')
        value = json.loads(output.getvalue())
        self.require(isinstance(value,dict) and isinstance(value.get('coverage'),dict), 'manifest-shape')
        self.require(code==2 and value['coverage'].get('state')=='unavailable', 'manifest-shape')

    def test_message_shapes(self):
        path = Path(self.sources[6]['path'])
        original = path.read_text()
        for payload in ({'type':'user_message','message':None}, {'type':'agent_message','message':None}):
            path.write_text(original+json.dumps({'type':'event_msg','payload':payload})+'\n')
            code,value,_ = self.call('rebuild')
            self.require(code==4 and value['coverage']['counts']['partial']==1, 'null-text')
        path.write_text(original+json.dumps({'type':'response_item','payload':{'type':'function_call','arguments':None}})+'\n')
        code,value,_ = self.call('rebuild')
        self.require(code==4 and value['coverage']['counts']['partial']==1, 'null-text')
        path.write_text(original+json.dumps({'type':'response_item','payload':{'type':'custom_tool_call','input':'customneedle'}})+'\n')
        self.build()
        _,value,_ = self.query('customneedle')
        self.require(len(self.hits(value))==1, 'custom-tool-input')

    def test_repeated_event(self):
        path = Path(self.sources[6]['path'])
        records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        event = next(r for r in records if r['type']=='event_msg')
        with path.open('a') as stream:
            stream.write(json.dumps(event)+'\n')
        self.build()
        _,value,_ = self.query('signal06')
        self.require(len(self.hits(value))==2, 'repeated-event')

    def test_provenance(self):
        self.build()
        missing = Path(self.sources[-1]['path'])
        expected = hashlib.sha256(missing.read_bytes()).hexdigest()
        real_parse = subject.parse
        calls = 0
        def interrupted(*args):
            nonlocal calls
            calls += 1
            if calls==2:
                raise KeyboardInterrupt()
            return real_parse(*args)
        with patch.object(subject,'parse',interrupted):
            with self.assertRaises(KeyboardInterrupt):
                self.call('rebuild')
        missing.unlink()
        _,value,_ = self.call('rebuild')
        details = [row for row in value['coverage']['sources'] if row.get('path')==str(missing)]
        self.require(len(details)==1 and details[0].get('last_successful')==expected, 'last-successful')

    def test_parent_link(self):
        self.build()
        directory = Path(self.sources[0]['path']).parent
        moved = self.root/'moved'
        directory.rename(moved)
        directory.symlink_to(moved, target_is_directory=True)
        code,value,_ = self.query('signal00')
        self.require(code==4 and not self.hits(value), 'parent-link')

    def test_rollback_provenance(self):
        self.build()
        path = Path(self.sources[0]['path'])
        expected = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open('a') as stream:
            stream.write('\n')
        real_reader = subject.read_regular
        calls = 0
        def unstable(source):
            nonlocal calls
            data = real_reader(source)
            if source==str(path):
                calls += 1
                if calls==3:
                    raise subject.SourceError('unstable')
            return data
        with patch.object(subject,'read_regular',unstable):
            code,_,_ = self.call('rebuild')
        self.require(code==2, 'rollback-response')
        code,value,_ = self.call('status')
        details = [row for row in value['coverage']['sources'] if row.get('path')==str(path)]
        self.require(code==4 and len(details)==1 and details[0].get('last_successful')==expected, 'rollback-provenance')

    def test_completion_order(self):
        real_connect = sqlite3.connect
        states = []
        test = self
        class TrackingConnection(sqlite3.Connection):
            def execute(self, sql, *args, **kwargs):
                if sql=='VACUUM':
                    row = super().execute('SELECT state FROM attempts ORDER BY generation DESC LIMIT 1').fetchone()
                    test.require(row is not None and len(row)==1, 'attempt-shape')
                    states.append(row[0])
                return super().execute(sql,*args,**kwargs)
        def tracked_connect(*args, **kwargs):
            return real_connect(*args, factory=TrackingConnection, **kwargs)
        with patch.object(subject.sqlite3,'connect',tracked_connect):
            self.build()
        self.require(states==['publishing'], 'completion-after-erasure')

    def artifact_bytes(self, path):
        self.require(path.is_file(), 'artifact-collision')
        data = path.read_bytes()
        try:
            record = json.loads(data.splitlines()[0]) if data else None
        except (ValueError, UnicodeError):
            self.fail('ASSERTION: artifact-collision')
        self.require(isinstance(record,dict) and ('sources' in record or 'type' in record), 'artifact-collision')
        return data

    def test_artifact_collisions(self):
        original_manifest = self.manifest
        original_sources = list(self.sources)
        for suffix in ('', '-journal', '-wal', '-shm', '.lock'):
            target = Path(str(self.db)+suffix)
            self.manifest = target
            self.write_manifest()
            expected = self.artifact_bytes(target)
            code,value,_ = self.call('rebuild')
            self.require(code==2 and value['coverage'].get('state')=='unavailable'
                         and self.artifact_bytes(target)==expected, 'artifact-collision')
            target.unlink()
        self.manifest = original_manifest
        for suffix in ('-journal', '-wal', '-shm', '.lock'):
            target = Path(str(self.db)+suffix)
            target.write_bytes(Path(original_sources[0]['path']).read_bytes())
            self.sources = [dict(original_sources[0],path=str(target)), *original_sources[1:]]
            self.write_manifest()
            expected = self.artifact_bytes(target)
            code,_,_ = self.call('rebuild')
            self.require(code==2 and self.artifact_bytes(target)==expected, 'artifact-collision')
            target.unlink()
        self.sources = original_sources
        self.write_manifest()
        target = Path(str(self.db)+'-journal')
        os.link(self.sources[0]['path'],target)
        expected = self.artifact_bytes(target)
        code,_,_ = self.call('rebuild')
        self.require(code==2 and self.artifact_bytes(target)==expected, 'artifact-collision')


if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        destination = os.environ.get('TRANSCRIPT_TRIAL_METRICS')
        if destination:
            Path(destination).write_text(json.dumps({'measurements':METRICS},indent=2)+'\n')
