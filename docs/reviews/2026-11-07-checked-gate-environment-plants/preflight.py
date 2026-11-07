"""Load the exact disposable inputs and run each unchanged baseline first."""

import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


def main():
    root, destination = Path.cwd(), Path(sys.argv[1])
    manifest_path = root / '2026-11-07-checked-gate-environment-plants.json'
    manifest = json.loads(manifest_path.read_text())
    destination.mkdir()
    identities = {}
    for name in manifest['inputs']:
        source, target = root / name, destination / name
        if source.is_symlink() or not source.is_file():
            raise ValueError('invalid disposable input: ' + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        identities[name] = dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                                mode=stat.S_IMODE(source.stat().st_mode))
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                       CHECKED_GATE_BIN=str(destination / 'plugins/plant-defects/scripts/checked-gate'))
    prefix = 'docs/reviews/2026-11-07-checked-gate-environment-plants/'
    fixtures = [prefix + name for name in ('check.sh', 'judge.py')] + ['tests/checked_gate_environment_test.py',
               'tests/fixtures/checked-gate-pump-error.py']
    for name in fixtures:
        source = (destination / name).read_text()
        if 'BASH_COMMAND' in source or 'trap ' in source and 'DEBUG' in source:
            raise ValueError('unsupported fixture instrumentation: ' + name)
        if not name.endswith('.py'):
            continue
        tree = ast.parse(source)
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
            spelling = ast.unparse(call.func)
            if spelling.endswith(('.read_bytes', '.read_text', '.open')):
                parent = parents.get(call)
                while parent is not None and not isinstance(parent, ast.FunctionDef):
                    parent = parents.get(parent)
                guarded = parent is not None and parent.name == 'artifact_bytes' and any(
                    isinstance(part, ast.Call) and ast.unparse(part.func) == 'self.assertTrue'
                    and part.args and isinstance(part.args[0], ast.Call)
                    and ast.unparse(part.args[0].func) == 'path.is_file' for part in ast.walk(parent))
                if not guarded:
                    raise ValueError('unguarded fixture artifact read: ' + name)
            if spelling.startswith('mock.') and spelling not in ('mock.patch.dict', 'mock.create_autospec'):
                autospecced = spelling == 'mock.patch.object' and len(call.args) == 3 and isinstance(call.args[2], ast.Call) \
                    and ast.unparse(call.args[2].func) == 'mock.create_autospec'
                if not autospecced:
                    raise ValueError('test double needs a contract: ' + name)
    subprocess.run(['bash', '-n', str(destination / manifest['check'])], check=True)
    subprocess.run(['bash', '-c', 'set -euo pipefail\nsource "$1"', '_',
                    str(destination / 'bin/lib/git-environment.bash')], env=environment, check=True)
    # Import the Python entry and its core through the judge before running any test.
    subprocess.run(['uv', 'run', '--no-project', '--python', '>=3.13', 'python', '-c',
                    'import runpy; runpy.run_path("tests/fixtures/checked-gate-pump-error.py", run_name="preflight"); '
                    'runpy.run_path("' + prefix + 'judge.py", run_name="preflight")'],
                   cwd=destination, env=environment, check=True)
    for declaration in [*manifest['variants'], *manifest['controls']]:
        for name, expected in identities.items():
            path = destination / name
            if (path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256']
                    or stat.S_IMODE(path.stat().st_mode) != expected['mode']):
                raise ValueError('disposable input changed: ' + name)
        subprocess.run(['bash', '-euo', 'pipefail', manifest['check']], cwd=destination,
                       env=environment, check=True)
        print('UNCHANGED BASELINE: ' + declaration['name'])
    (destination.parent / (destination.name + '.inputs.json')).write_text(json.dumps(identities, indent=2) + '\n')


if __name__ == '__main__':
    main()
