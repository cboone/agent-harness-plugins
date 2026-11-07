"""Validate the disposable copy and execute its unchanged baseline before gating."""
import ast
import hashlib
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    manifest = Path('2026-11-07-transcript-search-plants.json')
    configuration = json.loads(manifest.read_text())
    # Fail closed on any change to the manually audited trial fixture.
    # Its output accessors validate existence/shape before indexing; its only
    # double delegates to the real parser before raising KeyboardInterrupt.
    trial = Path('tests/transcript_search_test.py').read_bytes()
    if hashlib.sha256(trial).hexdigest() != '87d749dd5cb7147c09311563a5a49333179fdde18c35fbe557e134190719750b':
        raise ValueError('trial fixture needs artifact-guard and double-contract audit')
    destination = Path(sys.argv[1])
    destination.mkdir()
    for name in configuration['inputs']:
        path = Path(name)
        text = path.read_text()
        if path.name != 'preflight.py' and ('BASH_COMMAND' in text or 'trap ' in text and 'DEBUG' in text):
            raise ValueError('instrumented fixture: '+name)
        if path.suffix == '.py' or name.endswith('/transcript-search'):
            ast.parse(text,filename=name)
        target = destination/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(path,target)
    # The subject imports only standard-library modules; import its full module.
    helper = destination/'plugins/transcript-search/scripts/transcript-search'
    loader = importlib.machinery.SourceFileLoader('subject_preflight',str(helper))
    spec = importlib.util.spec_from_loader(loader.name,loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    # Review obligations: artifact reads use call/hits/count guards in the trial;
    # the parse interruption double calls the real parser and raises, never
    # inventing an out-of-contract return value. No Bash libraries are loaded.
    subprocess.run(['bash','-euo','pipefail',configuration['check']],cwd=destination,check=True)


if __name__ == '__main__':
    main()
