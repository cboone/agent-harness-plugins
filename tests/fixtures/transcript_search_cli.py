"""Run the sample CLI with explicit data reads and no network or subprocesses."""
import errno
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys


def main():
    root = Path(sys.argv[1]).resolve()
    helper = Path(__file__).resolve().parents[2] / 'plugins/transcript-search/scripts/transcript-search'
    manifest, database = root/'sources.json', root/'search.sqlite'
    if not manifest.is_file() or manifest.is_symlink():
        raise ValueError('sample manifest missing')
    configuration = json.loads(manifest.read_bytes())
    if not isinstance(configuration,dict) or not isinstance(configuration.get('sources'),list):
        raise ValueError('sample manifest shape')
    reads = {manifest, database, Path(str(database)+'.lock')}
    for source in configuration['sources']:
        if not isinstance(source,dict) or not isinstance(source.get('path'),str):
            raise ValueError('sample source shape')
        path = Path(source['path'])
        if not path.is_absolute() or not path.is_relative_to(root) or path.is_symlink():
            raise ValueError('sample source scope')
        reads.add(path)
    source_bytes = helper.read_bytes()
    source_mode = stat.S_IMODE(helper.stat().st_mode)
    loader = importlib.machinery.SourceFileLoader('guarded_transcript_search',str(helper))
    specification = importlib.util.spec_from_loader(loader.name,loader)
    subject = importlib.util.module_from_spec(specification)
    loader.exec_module(subject)
    software = [Path(sys.base_prefix).resolve(), Path('/usr/lib'), Path('/System/Library'), Path('/usr/share/locale')]
    if sys.pycache_prefix:
        software.append(Path(sys.pycache_prefix).resolve())
    report = root/'guard-report.json'
    violations, descriptors = [], {}
    real_open = os.open
    opening, reporting = False, False
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def refuse(event,path=''):
        violations.append({'event':event,'path_sha256':hashlib.sha256(str(path).encode('utf-8',errors='backslashreplace')).hexdigest()})
        raise PermissionError(errno.EPERM,'sample scope denied')

    def guarded_open(path,flags,*args,**kwargs):
        nonlocal opening
        candidate=Path(path)
        if not candidate.is_absolute():
            directory=kwargs.get('dir_fd')
            if directory not in descriptors:
                refuse('unknown-directory',path)
            candidate=descriptors[directory]/candidate
        if flags & os.O_DIRECTORY:
            if not any(p.is_relative_to(candidate) for p in reads):
                refuse('outside-source-directory',candidate)
        elif candidate not in reads or not candidate.resolve().is_relative_to(root):
            refuse('outside-source-read',candidate)
        elif flags & write_flags and candidate not in (database,Path(str(database)+'.lock')):
            refuse('source-write',candidate)
        opening=True
        try:
            descriptor=real_open(path,flags,*args,**kwargs)
        finally:
            opening=False
        descriptors[descriptor]=candidate
        return descriptor

    def audit(event,args):
        if event in ('socket.__new__','socket.connect','subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'):
            refuse('external-activity')
        if event=='sqlite3.connect':
            name=os.fspath(args[0])
            if name!=':memory:' and Path(name).absolute()!=database:
                refuse('outside-index',name)
        if event!='open' or opening or isinstance(args[0],int):
            return
        path=Path(os.fsdecode(args[0])).absolute()
        flags=args[2] if isinstance(args[2],int) else 0
        if reporting and path==report:
            return
        if flags & write_flags:
            if path not in (database,Path(str(database)+'.lock')):
                refuse('unexpected-write',path)
        elif path in reads and path.resolve().is_relative_to(root):
            return
        elif path==helper or path==Path(__file__).resolve() or any(path.resolve().is_relative_to(p) for p in software):
            return
        else:
            refuse('outside-source-read',path)

    os.open=guarded_open
    sys.addaudithook(audit)
    try:
        if sys.argv[2:] == ['probe']:
            try:
                with (root/'unlisted-sentinel.jsonl').open('rb') as stream:
                    stream.read(1)
            except PermissionError as exc:
                print(json.dumps({'blocked':True,'errno':exc.errno}))
                return 0
            raise AssertionError('outside-source probe was allowed')
        sys.argv=[str(helper),*sys.argv[2:]]
        return subject.main()
    finally:
        reporting=True
        payload={'nonce':os.environ.get('TRANSCRIPT_GUARD_NONCE'),
                 'violations':violations,'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),
                 'helper_mode':stat.S_IMODE(helper.stat().st_mode),'helper_unchanged':helper.read_bytes()==source_bytes}
        report.write_text(json.dumps(payload)+'\n')


if __name__=='__main__':
    sys.exit(main())
