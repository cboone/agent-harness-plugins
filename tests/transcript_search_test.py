"""Offline acceptance trial. Every data file is generated inside an owned tree."""
import ast
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import multiprocessing
import shutil
import stat
import uuid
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
            text = f'signal{number:02d} primary{number:02d} common café escaped\nquotation "value"'
            if number == 11:
                text += ' FAKETOKEN_SYNTHETIC_SENTINEL'
            if dialect == 'claude':
                records = [
                    {'type':'system','sessionId':f'session-{number}'}, None,
                    {'type':'assistant','sessionId':f'session-{number}',
                     'message':{'role':'assistant','content':[{'type':'text','text':text}]}},
                    {'type':'user','message':{'role':'user','content':[
                        {'type':'tool_result','content':[{'type':'text','text':f'toolreply{number:02d} common signal{number:02d}'}]}]}}]
            else:
                records = [
                    {'type':'session_meta','payload':{'id':f'session-{number}'}}, None,
                    {'type':'event_msg','payload':{'type':'user_message','message':text}},
                    {'type':'response_item','payload':{'type':'message','role':'user',
                     'content':[{'type':'input_text','text':text}]}},
                    {'type':'response_item','payload':{'type':'function_call_output',
                     'output':f'toolreply{number:02d} common signal{number:02d}'}}]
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
        METRICS.append({'measurement':'in-process-main-wall','case':self._testMethodName,'index_existed':index_existed,
                        'command':command,'exit':code,'runtime_seconds':time.perf_counter()-started,
                        'serialized_bytes':len(raw.encode()),'options':list(options),
                        'truncated':value.get('truncated'),'results_truncated':value.get('results_truncated'),
                        'sources_truncated':value['coverage'].get('sources_truncated'),
                        'coverage_state':value['coverage'].get('state'),'index_bytes':self.db.stat().st_size if self.db.is_file() else 0,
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
        message_hits = 0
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
                         and len(hits) == 2, 'recall')
            recalled += 1
            message_hits += len(hits)
        METRICS.append({'known_answer_queries':12,'recalled':recalled,'message_hits':message_hits,'messages':self.row_count('messages')})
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
            for term in (f'primary{number:02d}', f'toolreply{number:02d}'):
                _,value,_ = self.query(term, '--excerpts')
                hits = self.hits(value)
                self.require(len(hits) == 1, 'citation-hit')
                hit = hits[0]
                data = Path(hit['path']).read_bytes()
                citation = hit['bytes']
                parts = data.split(b'\n')
                lines = [part+b'\n' for part in parts[:-1]]
                if parts[-1]:
                    lines.append(parts[-1])
                index = next(i for i,line in enumerate(lines) if term.encode() in line and
                             (number == 0 or b'response_item' in line))
                start = sum(map(len,lines[:index]))
                self.require(citation['line'] == index+1 and hit['citation'] == hit['path']+':'+str(index+1), 'physical-line')
                self.require(citation['start'] == start and citation['end'] == start+len(lines[index])
                             and citation['sha256'] == hashlib.sha256(data).hexdigest(), 'physical-bytes')
                record = json.loads(data[citation['start']:citation['end']])
                self.require(term in json.dumps(record,ensure_ascii=False) and term in hit.get('excerpt',''), 'decoded-citation')
                if term.startswith('primary'):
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
        _,value,_ = self.query('primary06')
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
        _,live,_ = self.call('status')
        known = [row for row in live['coverage']['sources'] if row.get('path')==str(missing)]
        self.require(len(known)==1 and known[0].get('last_successful')==expected, 'last-successful-live')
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
                    raise subject.SourceError(source, 'unstable')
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

    def test_utf8_manifest_fields(self):
        original = list(self.sources)
        for field in ('path','dialect','project'):
            for invalid in ('\ud800', None, '', ['value']):
                candidate = str(self.root/invalid) if field=='path' and invalid=='\ud800' else invalid
                self.sources = [dict(original[0],**{field:candidate}), *original[1:]]
                self.write_manifest()
                output = io.StringIO()
                args = ['transcript-search','rebuild','--manifest',str(self.manifest),'--db',str(self.db)]
                with patch.object(sys,'argv',args), contextlib.redirect_stdout(output):
                    code = subject.main()
                value = json.loads(output.getvalue())
                self.require(isinstance(value,dict) and isinstance(value.get('diagnostic'),dict), 'utf8-manifest-'+field)
                diagnostic = value['diagnostic']
                self.require(code==2 and diagnostic.get('operation')=='load-manifest'
                             and diagnostic.get('field')=='manifest.'+field
                             and value.get('error') in ('invalid-utf8','expected-string','empty-string'), 'utf8-manifest-'+field)
        self.sources = original

    def source_diagnostic(self, value, path):
        coverage = value.get('coverage')
        self.require(isinstance(coverage,dict) and isinstance(coverage.get('sources'),list), 'diagnostic-shape')
        sources = [s for s in coverage['sources'] if isinstance(s,dict) and s.get('path')==str(path)]
        self.require(len(sources)==1 and isinstance(sources[0].get('diagnostics'),list), 'diagnostic-shape')
        return sources[0]['diagnostics']

    def test_utf8_parser_entries(self):
        bad = '\ud800'
        cases = [
            ('claude-text',0,{'type':'assistant','message':{'role':'assistant','content':bad}},'message.text'),
            ('claude-block',0,{'type':'assistant','message':{'role':'assistant','content':[{'type':'text','text':bad}]}},'message.text'),
            ('claude-user-text',0,{'type':'user','message':{'role':'user','content':bad}},'message.text'),
            ('claude-tool',0,{'type':'user','message':{'role':'user','content':[{'type':'tool_result','content':bad}]}},'message.text'),
            ('claude-input',0,{'type':'assistant','message':{'role':'assistant','content':[{'type':'tool_use','input':{'value':bad}}]}},'message.text'),
            ('claude-session',0,{'type':'system','sessionId':bad},'claude.sessionId'),
            ('codex-message',6,{'type':'response_item','payload':{'type':'message','role':'user','content':[{'type':'input_text','text':bad}]}},'message.text'),
            ('codex-output',6,{'type':'response_item','payload':{'type':'message','role':'assistant','content':[{'type':'output_text','text':bad}]}},'message.text'),
            ('function-call',6,{'type':'response_item','payload':{'type':'function_call','arguments':bad}},'message.text'),
            ('custom-call',6,{'type':'response_item','payload':{'type':'custom_tool_call','input':bad}},'message.text'),
            ('function-output',6,{'type':'response_item','payload':{'type':'function_call_output','output':bad}},'message.text'),
            ('custom-output',6,{'type':'response_item','payload':{'type':'custom_tool_call_output','output':bad}},'message.text'),
            ('user-event',6,{'type':'event_msg','payload':{'type':'user_message','message':bad}},'message.text'),
            ('agent-event',6,{'type':'event_msg','payload':{'type':'agent_message','message':bad}},'message.text'),
            ('codex-session',6,{'type':'session_meta','payload':{'id':bad}},'codex.session_meta.id'),
        ]
        for name,number,record,field in cases:
            path = Path(self.sources[number]['path'])
            original = path.read_bytes()
            line = len(original.splitlines())+1
            path.write_bytes(original+(json.dumps(record)+'\n').encode())
            code,value,_ = self.call('rebuild')
            self.require(code==4, 'utf8-'+name)
            diagnostics = self.source_diagnostic(value,path)
            self.require(code==4 and any(d.get('line')==line and d.get('field')==field
                                        and d.get('outcome')=='invalid-utf8' for d in diagnostics), 'utf8-'+name)
            _,healthy,_ = self.query('primary07')
            self.require(len(self.hits(healthy))==1, 'utf8-'+name)
            path.write_bytes(original)

    def test_session_identity_types(self):
        for number in (0,6):
            path=Path(self.sources[number]['path'])
            original=path.read_bytes()
            for invalid in (None, 42, [], {}, ''):
                record = {'type':'system','sessionId':invalid} if number==0 else {'type':'session_meta','payload':{'id':invalid}}
                path.write_bytes(original+(json.dumps(record)+'\n').encode())
                code,value,_=self.call('rebuild')
                expected='claude.sessionId' if number==0 else 'codex.session_meta.id'
                diagnostics=self.source_diagnostic(value,path)
                self.require(code==4 and any(d.get('field')==expected for d in diagnostics), 'session-type')
            path.write_bytes(original)

    def test_nonfinite_json(self):
        path=Path(self.sources[0]['path'])
        original=path.read_bytes()
        for constant in ('NaN','Infinity','-Infinity'):
            path.write_bytes(original+('{"type":"system","value":'+constant+'}\n').encode())
            code,value,_=self.call('rebuild')
            diagnostics=self.source_diagnostic(value,path)
            self.require(code==4 and any(d.get('outcome')=='invalid-json-number' for d in diagnostics), 'strict-json')
        path.write_bytes(original)

    def test_byte_clipping_flag(self):
        self.build()
        code,value,_=self.query('signal00','--max-bytes','2048')
        self.require(code==0 and value['truncated'] and value['results_truncated'], 'byte-clipping-flag')

    def test_all_terms(self):
        self.build()
        for query,expected in (('signal00 café',1),('toolreply00 common',1),('toolreply00 café',0),('signal00 absentterm',0)):
            code,value,_=self.query(query)
            hits=self.hits(value)
            self.require(code==0 and len(hits)==expected
                         and all(h['path']==self.sources[0]['path'] for h in hits), 'all-terms')

    def test_mixed_health(self):
        self.build()
        path=Path(self.sources[0]['path'])
        original=path.read_bytes()
        for state,code,tail in (('stale',3,b'\n'),('partial',4,b'{bad}\n')):
            path.write_bytes(original+tail)
            if state=='partial':
                self.call('rebuild')
            for options in ((),('--project','beta','--harness','codex')):
                actual,value,_=self.query('primary07',*options)
                self.require(actual==code and value['coverage']['counts'][state]==1, 'global-coverage')
                self.require(len(self.hits(value))==1 and self.hits(value)[0]['path']==self.sources[7]['path'], 'mixed-health')
                _,bad,_=self.query('signal00',*options)
                self.require(not self.hits(bad), 'mixed-health')
            path.write_bytes(original)
            self.build()

    def test_diagnostics(self):
        self.sources[0]['dialect']='unsupported'
        self.write_manifest()
        code,value,_=self.call('rebuild')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict), 'actionable-diagnostic')
        self.require(code==2 and diagnostic.get('operation')=='load-manifest'
                     and 'dialect' in diagnostic.get('reason','') and diagnostic.get('remedy'), 'actionable-diagnostic')

    def test_concurrency(self):
        self.build()
        context=multiprocessing.get_context('fork')
        parent,child=context.Pipe()
        def rebuild_child():
            parent.close()
            real_parse=subject.parse
            paused=False
            def pause_once(*args):
                nonlocal paused
                result=real_parse(*args)
                if not paused:
                    paused=True
                    child.send({'state':'paused'})
                    if not child.poll(10):
                        raise TimeoutError('sample release not received')
                    release=child.recv()
                    if release!={'state':'release'}:
                        raise ValueError('invalid sample release')
                return result
            with patch.object(subject,'parse',pause_once):
                code,value,_=self.call('rebuild')
            child.send({'state':'completed','exit':code,'coverage':value['coverage']['state']})
            child.close()
        process=context.Process(target=rebuild_child)
        process.start()
        child.close()
        try:
            self.require(parent.poll(10), 'concurrency-progress')
            ready=parent.recv()
            self.require(isinstance(ready,dict) and ready.get('state')=='paused', 'concurrency-progress')
            code,_,_=self.call('status')
            self.require(code==2, 'concurrency-lock')
            with contextlib.closing(sqlite3.connect(self.db)) as db:
                row=db.execute('SELECT state FROM attempts ORDER BY generation DESC LIMIT 1').fetchone()
                self.require(row is not None and len(row)==1, 'attempt-shape')
                self.require(row[0]=='running', 'concurrency-lock')
            parent.send({'state':'release'})
            self.require(parent.poll(10), 'concurrency-progress')
            result=parent.recv()
            self.require(isinstance(result,dict) and result.get('state')=='completed'
                         and result.get('exit')==0 and result.get('coverage')=='complete', 'concurrency-completion')
            process.join(10)
            self.require(not process.is_alive() and process.exitcode==0, 'concurrency-completion')
            self.build()
        finally:
            if process.is_alive():
                try:
                    parent.send({'state':'release'})
                except (BrokenPipeError,OSError):
                    pass
                process.join(10)
            if process.is_alive():
                process.terminate()
                process.join(10)
            parent.close()
            self.require(not process.is_alive(), 'concurrency-cleanup')

    def test_error_budget(self):
        self.manifest=self.root/('é'*3000)
        code,value,raw=self.call('status',None,'--max-bytes','2048')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict), 'error-budget')
        self.require(code==2 and len(raw.encode())<=2048 and value.get('truncated')
                     and diagnostic.get('path_truncated'), 'error-budget')

    def test_storage_diagnostics(self):
        self.db.write_bytes(b'sample non-SQLite file')
        code,value,_=self.call('status')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict), 'storage-diagnostic')
        self.require(code==2 and diagnostic.get('operation')=='open-index'
                     and diagnostic.get('sqlite_errorname') and diagnostic.get('remedy'), 'storage-diagnostic')

    def test_fts_diagnostic(self):
        real_connect=sqlite3.connect
        class WithoutFTS(sqlite3.Connection):
            def execute(self,sql,*args,**kwargs):
                if sql=='CREATE VIRTUAL TABLE capability_probe USING fts5(text)':
                    sql='CREATE VIRTUAL TABLE capability_probe USING sample_unavailable_fts(text)'
                return super().execute(sql,*args,**kwargs)
            def executescript(self,sql,*args,**kwargs):
                return super().executescript(sql.replace('USING fts5(', 'USING sample_unavailable_fts('),*args,**kwargs)
        def without_fts(*args,**kwargs):
            return real_connect(*args,factory=WithoutFTS,**kwargs)
        with patch.object(subject.sqlite3,'connect',without_fts):
            code,value,_=self.call('status')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict), 'fts-diagnostic')
        self.require(code==2 and value.get('error')=='fts5-unavailable'
                     and diagnostic.get('field')=='runtime.sqlite' and 'FTS5' in diagnostic.get('remedy',''), 'fts-diagnostic')

    def test_manifest_json(self):
        self.manifest.write_text(json.dumps({'sources':self.sources})[:-1]+',"metadata":NaN}')
        code,value,_=self.call('status')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict), 'strict-manifest-json')
        self.require(code==2 and value.get('error')=='invalid-json-number'
                     and diagnostic.get('field')=='manifest', 'strict-manifest-json')

    def test_lf_citations(self):
        path=Path(self.sources[0]['path'])
        metadata=b'{"type":\r"system","sessionId":"lf-session"}\n'
        message=(json.dumps({'type':'assistant','message':{'role':'assistant','content':'lfneedle'}})+'\n').encode()
        path.write_bytes(metadata+b'\n'+message)
        code,_,_=self.call('rebuild')
        self.require(code==0, 'lf-citations')
        _,value,_=self.query('lfneedle')
        hits=self.hits(value)
        self.require(len(hits)==1, 'lf-citations')
        citation=hits[0]['bytes']
        self.require(citation['line']==3 and citation['start']==len(metadata)+1
                     and citation['end']==len(metadata)+1+len(message), 'lf-citations')

    def test_lf_framing(self):
        path=Path(self.sources[0]['path'])
        metadata=json.dumps({'type':'system','sessionId':'lf-session'})
        message=json.dumps({'type':'assistant','message':{'role':'assistant','content':'lfneedle'}})
        path.write_text(metadata+'\r'+message+'\n')
        code,value,_=self.call('rebuild')
        self.require(code==4 and value['coverage']['counts']['partial']==1, 'lf-framing')

    def test_cli_trial(self):
        self.require(HELPER.resolve()==(ROOT/'plugins/transcript-search/scripts/transcript-search').resolve(), 'cli-helper-scope')
        guard=ROOT/'tests/fixtures/transcript_search_cli.py'
        uv=shutil.which('uv')
        self.require(uv is not None and guard.is_file(), 'cli-progress')
        environment={'PATH':os.environ.get('PATH',os.defpath),'LANG':'C','LC_ALL':'C',
                     'PYTHONDONTWRITEBYTECODE':'1','UV_PYTHON_DOWNLOADS':'never'}
        if os.environ.get('PYTHONPYCACHEPREFIX'):
            environment['PYTHONPYCACHEPREFIX']=os.environ['PYTHONPYCACHEPREFIX']
        for name in ('HOME','TMPDIR','XDG_CACHE_HOME','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_STATE_HOME',
                     'XDG_RUNTIME_DIR','XDG_DATA_DIRS','XDG_CONFIG_DIRS','UV_CACHE_DIR'):
            directory=self.root/('environment-'+name.lower())
            directory.mkdir(mode=0o700)
            environment[name]=str(directory)
        expected_hash=hashlib.sha256(HELPER.read_bytes()).hexdigest()
        expected_mode=stat.S_IMODE(HELPER.stat().st_mode)
        def invoke(command,query=None):
            nonce=uuid.uuid4().hex
            environment['TRANSCRIPT_GUARD_NONCE']=nonce
            arguments=[command]
            if query is not None:
                arguments.append(query)
            if command!='probe':
                arguments += ['--manifest',str(self.manifest),'--db',str(self.db),'--json']
            index_existed=self.db.is_file()
            started=time.perf_counter()
            result=subprocess.run([uv,'run','--offline','--no-project','--python',sys.executable,
                                   'python','-s','-B',str(guard),str(self.root),*arguments],
                                  env=environment,cwd=ROOT,stdin=subprocess.DEVNULL,
                                  capture_output=True,text=True,timeout=20)
            elapsed=time.perf_counter()-started
            report=self.root/'guard-report.json'
            self.require(report.is_file(), 'cli-read-scope')
            observed=json.loads(report.read_bytes())
            self.require(isinstance(observed,dict) and isinstance(observed.get('violations'),list), 'cli-read-scope')
            self.require(observed.get('nonce')==nonce and observed.get('helper_sha256')==expected_hash
                         and observed.get('helper_mode')==expected_mode and observed.get('helper_unchanged'), 'cli-read-scope')
            if command=='probe':
                self.require(len(observed['violations'])==1 and result.returncode==0, 'cli-read-control')
            else:
                self.require(not observed['violations'], 'cli-read-scope')
                self.require(result.returncode==0, 'cli-recall')
            value=json.loads(result.stdout)
            self.require(isinstance(value,dict), 'cli-output-shape')
            if command!='probe':
                self.require(isinstance(value.get('coverage'),dict) and value['coverage'].get('state')=='complete'
                             and isinstance(value.get('results'),list), 'cli-output-shape')
                METRICS.append({'case':'guarded-cli','index_existed':index_existed,'measurement':'guarded-CLI-wall',
                                'command':command,'exit':result.returncode,
                                'runtime_seconds':elapsed,'serialized_bytes':len(result.stdout.encode()),
                                'index_bytes':self.db.stat().st_size,
                                'sidecar_bytes':sum(p.stat().st_size for p in self.root.glob('search.sqlite-*')),
                                'truncated':value.get('truncated'),'results_truncated':value.get('results_truncated'),
                                'sources_truncated':value['coverage'].get('sources_truncated')})
            return value
        (self.root/'unlisted-sentinel.jsonl').write_text('synthetic unlisted data')
        control=invoke('probe')
        self.require(control.get('blocked') is True, 'cli-read-control')
        invoke('rebuild')
        recalled,message_hits=0,0
        for number in range(12):
            value=invoke('search',f'signal{number:02d}')
            hits=self.hits(value)
            self.require(len(hits)==2 and all(h['path']==self.sources[number]['path'] for h in hits), 'cli-recall')
            recalled+=1
            message_hits+=len(hits)
        METRICS.append({'case':'guarded-cli','known_answer_queries':12,'recalled':recalled,'message_hits':message_hits})

    def test_history_reader_owner(self):
        self.require(HELPER.is_file(), 'history-owner')
        tree=ast.parse(HELPER.read_text())
        constants={node.targets[0].id:node.value.value for node in tree.body
                   if isinstance(node,ast.Assign) and len(node.targets)==1
                   and isinstance(node.targets[0],ast.Name) and isinstance(node.value,ast.Constant)
                   and isinstance(node.value.value,str)}
        def sql_value(node):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                return node.value
            if isinstance(node,ast.Name):
                return constants.get(node.id)
            return None
        for function in (node for node in ast.walk(tree) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))):
            for call in (node for node in ast.walk(function) if isinstance(node,ast.Call)
                         and isinstance(node.func,ast.Attribute) and node.func.attr in ('execute','executescript')):
                self.require(bool(call.args), 'history-owner')
                query=sql_value(call.args[0])
                self.require(query is not None, 'history-owner')
                normalized=' '.join(query.upper().split())
                if 'SELECT' in normalized and 'OUTCOMES' in normalized:
                    self.require(function.name=='latest_source_outcomes'
                                 or (function.name=='coverage' and normalized=='SELECT * FROM OUTCOMES WHERE GENERATION=?'), 'history-owner')

    def test_history_index(self):
        self.build()
        with contextlib.closing(sqlite3.connect(self.db)) as db:
            columns=db.execute('PRAGMA index_info(outcomes_source_generation)').fetchall()
            self.require(isinstance(columns,list) and all(len(row)==3 for row in columns), 'history-index-shape')
            self.require([row[2] for row in columns]==['path','generation'], 'history-index')
            plan=db.execute('EXPLAIN QUERY PLAN '+subject.LATEST_SOURCE_SQL).fetchall()
            self.require(isinstance(plan,list) and all(len(row)>=4 and isinstance(row[3],str) for row in plan), 'history-index-shape')
            self.require(any('OUTCOMES_SOURCE_GENERATION' in row[3].upper() and 'SEARCH' in row[3].upper() for row in plan), 'history-index')


    def test_unicode_lexical(self):
        path=Path(self.sources[0]['path'])
        with path.open('a') as stream:
            stream.write(json.dumps({'type':'assistant','message':{'role':'assistant','content':'nai\u0308ve letters'}})+'\n')
        self.build()
        for query in ('nai\u0308ve', 'naïve', 'nai\u0308ve letters'):
            _,value,_=self.query(query)
            self.require(len(self.hits(value))==1, 'unicode-lexical')

    def test_json_depth(self):
        path=Path(self.sources[0]['path'])
        nested='['*(subject.MAX_JSON_DEPTH+1)+'0'+']'*(subject.MAX_JSON_DEPTH+1)
        original=path.read_text()
        path.write_text(original+'{"type":"assistant","message":{"role":"assistant","content":[{"type":"tool_use","input":'+nested+'}]}}\n')
        code,value,_=self.call('rebuild')
        rows=[row for row in value['coverage']['sources'] if row.get('path')==str(path)]
        self.require(code==4 and len(rows)==1 and rows[0].get('outcome')=='partial'
                     and any(d.get('outcome')=='json-depth-limit' and d.get('field')=='record'
                             and isinstance(d.get('line'),int) for d in rows[0].get('diagnostics',[])), 'record-depth')
        self.manifest.write_text(json.dumps({'sources':self.sources})[:-1]+',"metadata":'+nested+'}')
        code,value,_=self.call('status')
        diagnostic=value.get('diagnostic')
        self.require(isinstance(diagnostic,dict) and code==2 and value.get('error')=='json-depth-limit'
                     and diagnostic.get('field')=='manifest', 'manifest-depth')
        self.write_manifest()
        # Brackets inside strings do not consume structural depth.
        self.manifest.write_text(json.dumps({'sources':self.sources,'metadata':'["\\'*subject.MAX_JSON_DEPTH}))
        code,value,_=self.call('status')
        self.require(code in (3,4) and value.get('error')!='json-depth-limit', 'depth-string-literals')

    def test_json_encoding(self):
        path=Path(self.sources[0]['path'])
        path.write_bytes(json.dumps({'type':'assistant','sessionId':'sample',
                                    'message':{'role':'assistant','content':'encodingneedle'}}).encode('utf-16'))
        code,value,_=self.call('rebuild')
        details=[r for r in value['coverage']['sources'] if r.get('path')==str(path)]
        self.require(code==4 and len(details)==1 and any(d.get('outcome')=='invalid-json-encoding'
                     and d.get('field')=='record' for d in details[0].get('diagnostics',[])), 'record-encoding')
        self.manifest.write_bytes(json.dumps({'sources':self.sources}).encode('utf-16'))
        code,value,_=self.call('status')
        diagnostic=value.get('diagnostic')
        self.require(code==2 and value.get('error')=='invalid-json-encoding'
                     and isinstance(diagnostic,dict) and diagnostic.get('field')=='manifest', 'manifest-encoding')

    def test_json_recursion_backstop(self):
        real_loads=json.loads
        for field in ('manifest','record'):
            def limited(raw,*args,**kwargs):
                if isinstance(raw,str) and ((field=='manifest' and raw==self.manifest.read_text())
                                           or (field=='record' and raw.startswith('{"type":'))):
                    raise RecursionError('SAMPLE_RAW_EXCEPTION_SENTINEL')
                return real_loads(raw,*args,**kwargs)
            with patch.object(subject.json,'loads',limited):
                code,value,raw=self.call('rebuild')
            if field=='manifest':
                diagnostic=value.get('diagnostic')
                valid=code==2 and isinstance(diagnostic,dict) and diagnostic.get('field')=='manifest' and value.get('error')=='json-depth-limit'
            else:
                valid=code==4 and all(row.get('outcome')=='partial' for row in value['coverage']['sources'])
            self.require(valid and 'SAMPLE_RAW_EXCEPTION_SENTINEL' not in raw, 'recursion-backstop-'+field)

    def test_source_reader_owner(self):
        self.require(HELPER.is_file(), 'source-reader-owner')
        tree=ast.parse(HELPER.read_text())
        for function in (n for n in tree.body if isinstance(n,ast.FunctionDef)):
            for call in (n for n in ast.walk(function) if isinstance(n,ast.Call)):
                if isinstance(call.func,ast.Name) and call.func.id=='read_regular':
                    self.require(function.name in ('read_source','manifest'), 'source-reader-owner')
                if isinstance(call.func,ast.Attribute) and call.func.attr in ('read','read_bytes','read_text'):
                    self.require(function.name=='read_regular', 'source-reader-owner')

    def test_source_failure_matrix(self):
        self.sources=self.sources[:2]
        self.write_manifest()
        path=Path(self.sources[0]['path'])
        raw_marker='SAMPLE_RAW_EXCEPTION_SENTINEL'
        for stage in ('read','parse','recheck','publish-message','publish-fts','publish-read','status-read'):
            for kind in ('os','decode','hash','recursion','generic'):
                with self.subTest(stage=stage,kind=kind):
                    self.build()
                    expected=hashlib.sha256(path.read_bytes()).hexdigest()
                    def failure():
                        if kind=='os':
                            return OSError(5,raw_marker)
                        if kind=='decode':
                            return UnicodeDecodeError('utf8',b'\xff',0,1,raw_marker)
                        if kind=='hash':
                            return subject.SourceError(str(path),'unstable')
                        if kind=='recursion':
                            return RecursionError(raw_marker)
                        return Exception(raw_marker)
                    read_calls=0
                    real_reader=subject.read_regular
                    real_parse=subject.parse
                    real_connect=sqlite3.connect
                    def reader(source):
                        nonlocal read_calls
                        if source==str(path):
                            read_calls+=1
                            target={'read':1,'recheck':2,'publish-read':3,'status-read':1}.get(stage)
                            if read_calls==target:
                                raise failure()
                        return real_reader(source)
                    def parser(data,dialect):
                        if stage=='parse' and data==path.read_bytes():
                            raise failure()
                        return real_parse(data,dialect)
                    class FaultConnection(sqlite3.Connection):
                        def execute(self,sql,parameters=()):
                            if ((stage=='publish-message' and sql.startswith('INSERT INTO messages') and parameters[0]==str(path))
                                    or (stage=='publish-fts' and sql.startswith('INSERT INTO search_index') and 'primary00' in parameters[-1])):
                                raise failure()
                            return super().execute(sql,parameters)
                    def connector(*args,**kwargs):
                        return real_connect(*args,factory=FaultConnection,**kwargs)
                    try:
                        with patch.object(subject,'read_regular',reader), patch.object(subject,'parse',parser), patch.object(subject.sqlite3,'connect',connector):
                            code,value,output=self.call('status' if stage=='status-read' else 'rebuild')
                    except Exception:
                        self.fail('ASSERTION: source-failure-'+stage)
                    diagnostic=value.get('diagnostic')
                    self.require(code in (2,4) and isinstance(diagnostic,dict) and diagnostic.get('path')==str(path)
                                 and diagnostic.get('stage')==stage and raw_marker not in output, 'source-failure-'+stage)
                    _,later,later_output=self.call('status')
                    details=[r for r in later['coverage']['sources'] if r.get('path')==str(path)]
                    self.require(len(details)==1 and details[0].get('last_successful')==expected
                                 and any(d.get('path')==str(path) and d.get('stage')==stage for d in details[0].get('diagnostics',[]))
                                 and raw_marker not in later_output, 'source-persistence-'+stage)

    def index_artifact_bytes(self,path):
        self.require(path.is_file(), 'artifact-links')
        data=path.read_bytes()
        self.require(data.startswith(b'SQLite format 3\0'), 'artifact-links')
        return data

    def test_artifact_links(self):
        self.build()
        target=self.db
        expected=self.index_artifact_bytes(target)
        self.db=self.root/'candidate.sqlite'
        for suffix in ('','-journal','-wal','-shm','.lock'):
            artifact=Path(str(self.db)+suffix)
            artifact.symlink_to(target)
            code,_,_=self.call('rebuild')
            self.require(code==2 and self.index_artifact_bytes(target)==expected, 'artifact-links')
            artifact.unlink()
        parent=self.root/'linked-parent'
        destination=self.root/'index-directory'
        destination.mkdir()
        parent.symlink_to(destination,target_is_directory=True)
        self.db=parent/'search.sqlite'
        code,_,_=self.call('rebuild')
        self.require(code==2 and not (destination/'search.sqlite').exists(), 'artifact-links')

    def test_erasure_failure(self):
        self.build()
        removed=Path(self.sources[-1]['path'])
        removed.unlink()
        self.sources=self.sources[:-1]
        self.write_manifest()
        real_connect=sqlite3.connect
        class FaultConnection(sqlite3.Connection):
            def execute(self,sql,*args,**kwargs):
                if sql=='VACUUM':
                    raise sqlite3.OperationalError('SAMPLE_ERASURE_FAILURE')
                return super().execute(sql,*args,**kwargs)
        def connector(*args,**kwargs):
            return real_connect(*args,factory=FaultConnection,**kwargs)
        with patch.object(subject.sqlite3,'connect',connector):
            code,_,_=self.call('rebuild')
        self.require(code==2, 'erasure-failure')
        for command in ('status','search'):
            code,value,_=self.call(command,'signal00' if command=='search' else None)
            self.require(code==4 and value['coverage'].get('state')=='incomplete'
                         and value['coverage'].get('attempt_state')!='completed'
                         and not self.hits(value), 'erasure-failure')
        self.build()
        _,value,_=self.query('signal00')
        self.require(bool(self.hits(value)), 'erasure-recovery')

    def test_ambiguous_mirrors(self):
        path=Path(self.sources[6]['path'])
        records=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        meta,event,response=records[:3]
        for middle in ((response,event),(event,{'type':'turn_context','payload':{}},response)):
            path.write_text(''.join(json.dumps(record)+'\n' for record in (meta,*middle)))
            code,value,_=self.call('rebuild')
            details=[r for r in value['coverage']['sources'] if r.get('path')==str(path)]
            self.require(code==4 and len(details)==1 and details[0].get('outcome')=='partial'
                         and any(d.get('outcome')=='ambiguous-mirror-order' and isinstance(d.get('line'),int)
                                 for d in details[0].get('diagnostics',[])), 'ambiguous-mirrors')
            code,value,_=self.query('primary06')
            self.require(code==4 and not self.hits(value), 'ambiguous-mirrors')
            code,value,_=self.query('primary00')
            self.require(code==4 and len(self.hits(value))==1, 'ambiguous-healthy')


if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        destination = os.environ.get('TRANSCRIPT_TRIAL_METRICS')
        if destination:
            Path(destination).write_text(json.dumps({'measurements':METRICS},indent=2)+'\n')
