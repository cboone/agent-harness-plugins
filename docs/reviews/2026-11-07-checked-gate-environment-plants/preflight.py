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
    prefix = 'docs/reviews/2026-11-07-checked-gate-environment-plants/'
    declarations, combined, controls = [], [], []
    for number in range(1, 5):
        part = json.loads((root / f'2026-11-07-checked-gate-environment-plants-{number}.json').read_text())
        for key in set(manifest) - {'variants', 'controls', 'check'}:
            if part[key] != manifest[key]:
                raise ValueError('partition changes the plant contract: ' + key)
        if part['check'] != prefix + f'check-{number}.sh':
            raise ValueError('unexpected partition check')
        combined.extend(part['variants'])
        controls.extend(part['controls'])
        declarations.extend((part['check'], row) for row in [*part['variants'], *part['controls']])
    if combined != manifest['variants'] or controls != manifest['controls']:
        raise ValueError('missing, reordered or duplicated partition cases')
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
                       CHECKED_GATE_BIN=str(destination / 'plugins/plant-defects/scripts/checked-gate'),
                       CHECKED_GATE_PUMP_ERROR_BIN=str(destination / 'tests/fixtures/checked-gate-pump-error.py'))
    fixtures = [prefix + name for name in ('check.sh', 'check-1.sh', 'check-2.sh', 'check-3.sh', 'check-4.sh', 'judge.py')] + ['tests/checked_gate_environment_test.py',
               'tests/fixtures/checked-gate-pump-error.py']
    for name in fixtures:
        source = (destination / name).read_text()
        if 'BASH_COMMAND' in source or 'trap ' in source and 'DEBUG' in source:
            raise ValueError('unsupported fixture instrumentation: ' + name)
        if not name.endswith('.py'):
            continue
        tree = ast.parse(source)
        bindings = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bindings[alias.asname or alias.name.split('.')[0]] = alias.name if alias.asname else alias.name.split('.')[0]
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    bindings[alias.asname or alias.name] = (node.module or '') + '.' + alias.name
        def qualified(node):
            spelling = ast.unparse(node)
            first, dot, rest = spelling.partition('.')
            return bindings.get(first, first) + dot + rest
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
            spelling = qualified(call.func)
            if spelling == 'open' or spelling.endswith(('.read_bytes', '.read_text', '.open', '.read_regular')):
                parent = parents.get(call)
                while parent is not None and not isinstance(parent, ast.FunctionDef):
                    parent = parents.get(parent)
                guarded = parent is not None and parent.name in ('artifact_bytes', 'source_tree') and any(
                    isinstance(part, ast.Call) and ast.unparse(part.func) == 'self.assertTrue'
                    and part.args and isinstance(part.args[0], ast.Call)
                    and ast.unparse(part.args[0].func) == 'path.is_file' for part in ast.walk(parent)) and any(
                        isinstance(part, ast.Call) and ast.unparse(part.func) == 'self.assertIsInstance'
                        for part in ast.walk(parent))
                if not guarded:
                    raise ValueError('unguarded fixture artifact read: ' + name)
            if spelling.startswith('unittest.mock.') and spelling not in ('unittest.mock.patch.dict', 'unittest.mock.create_autospec'):
                autospecced = spelling == 'unittest.mock.patch.object' and len(call.args) == 3 and isinstance(call.args[2], ast.Call) \
                    and qualified(call.args[2].func) == 'unittest.mock.create_autospec'
                if not autospecced:
                    raise ValueError('test double needs a contract: ' + name)
            if spelling == 'unittest.mock.create_autospec':
                effects = [item.value for item in call.keywords if item.arg == 'side_effect']
                valid = len(call.args) == 1 and isinstance(call.args[0], (ast.Name, ast.Attribute)) \
                    and len(call.keywords) == 1 and len(effects) == 1
                effect = effects[0] if effects else None
                if valid and ast.dump(effect) == ast.dump(call.args[0]):
                    pass
                elif valid and isinstance(effect, ast.Name):
                    scope = parents.get(call)
                    while scope is not None and not isinstance(scope, ast.FunctionDef):
                        scope = parents.get(scope)
                    wrappers = [part for part in ast.walk(scope or tree)
                                if isinstance(part, ast.FunctionDef) and part.name == effect.id]
                    returns = [part.value for wrapper in wrappers for part in ast.walk(wrapper) if isinstance(part, ast.Return)]
                    valid = len(wrappers) == 1 and bool(returns) and all(
                        isinstance(value, ast.Call) and ast.dump(value.func) == ast.dump(call.args[0]) for value in returns)
                else:
                    valid = valid and isinstance(effect, ast.Call) and qualified(call.args[0]) == 'gate.verify' \
                        and qualified(effect.func) == 'ValueError'
                if not valid:
                    raise ValueError('test double can return outside its real contract: ' + name)
            if spelling in ('json.loads', 'json.load', 'checked_gate.load', 'gate.load'):
                parent = parents.get(call)
                while parent is not None and not isinstance(parent, ast.FunctionDef):
                    parent = parents.get(parent)
                if parent is None or parent.name != 'artifact':
                    raise ValueError('artifact shape must be validated in its guarded helper: ' + name)
        # These wrappers delegate real return values or raise documented OS errors.
        # Hashes bind the full wrapper bodies, so an unconstrained return needs review.
        contracts = {
            'read': '4bb34b5b313c251d9ebe2f22081751afd5eb13b8cd2bab600164c8ff6fa0e6f9',
            'write': 'ecab6721460522204a079c26329b45b7f219e48bf32b980442b3a86dcb2df5cf',
            'observe': '5b2091d2e4ade1070cadca0d58f01b6027270b038fb123f49bb2d11c47747e95',
            'unwind': '2aea050c5c1d67ab492ee0c64d8212713b41877d5b028b81e8373cf71d411806',
        } if name == 'tests/fixtures/checked-gate-pump-error.py' else {}
        if not set(contracts) <= {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}:
            raise ValueError('missing test double contract')
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in contracts:
                if hashlib.sha256(ast.dump(node).encode()).hexdigest() != contracts[node.name]:
                    raise ValueError('test double contract changed: ' + node.name)
        allowed = {'checked_core.os.read': {'read', 'original'}, 'checked_core.os.write': {'write', 'original_write'},
                   'checked_core.observe': {'observe', 'original_observe'}, 'checked_core.term_unwind': {'unwind', 'original_unwind'}}
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                pairs = zip(target.elts, node.value.elts, strict=True) if isinstance(target, ast.Tuple) \
                    and isinstance(node.value, ast.Tuple) else [(target, node.value)]
                for left, right in pairs:
                    if not isinstance(left, ast.Attribute):
                        continue
                    spelling = qualified(left)
                    if spelling == 'sys.dont_write_bytecode' and isinstance(right, ast.Constant) and right.value is True:
                        continue
                    if spelling.split('.')[0] in {value.split('.')[0] for value in bindings.values()}:
                        if not contracts or spelling not in allowed or not isinstance(right, ast.Name) or right.id not in allowed[spelling]:
                            raise ValueError('module replacement needs an explicit contract: ' + spelling)
    for script in {manifest['check'], *(check for check, _ in declarations)}:
        subprocess.run(['bash', '-n', str(destination / script)], check=True)
    subprocess.run(['bash', '-c', 'set -euo pipefail\nsource "$1"', '_',
                    str(destination / 'bin/lib/git-environment.bash')], env=environment, check=True)
    # Import the Python entry and its core through the judge before running any test.
    subprocess.run(['uv', 'run', '--no-project', '--python', '>=3.13', 'python', '-c',
                    'import runpy; runpy.run_path("tests/fixtures/checked-gate-pump-error.py", run_name="preflight"); '
                    'runpy.run_path("' + prefix + 'judge.py", run_name="preflight")'],
                   cwd=destination, env=environment, check=True)
    commands = []
    for check, declaration in declarations:
        for name, expected in identities.items():
            path = destination / name
            if (path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256']
                    or stat.S_IMODE(path.stat().st_mode) != expected['mode']):
                raise ValueError('disposable input changed: ' + name)
        argv = ['bash', '-euo', 'pipefail', check]
        result = subprocess.run(argv, cwd=destination, env=environment, check=True)
        commands.append(dict(name=declaration['name'], argv=argv, exit_code=result.returncode))
        print('UNCHANGED BASELINE: ' + declaration['name'], flush=True)
    (destination.parent / (destination.name + '.commands.json')).write_text(json.dumps(commands, indent=2) + '\n')
    (destination.parent / (destination.name + '.inputs.json')).write_text(json.dumps(identities, indent=2) + '\n')


if __name__ == '__main__':
    main()
