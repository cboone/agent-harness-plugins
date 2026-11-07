"""Environment contracts for opted-in gates and released receipt compatibility."""

import base64
import contextlib
import copy
import gzip
import io
import json
import os
from pathlib import Path
import secrets
import sys
import unittest
from unittest import mock

from checked_gate_test import GateTests, core, gate


class EnvironmentTests(unittest.TestCase):
    setUp = GateTests.setUp
    git = GateTests.git
    rendered = GateTests.rendered

    def artifact_bytes(self, path):
        self.assertTrue(path.is_file(), 'required test artifact is missing')
        return path.read_bytes()

    def artifact(self, path):
        value = json.loads(self.artifact_bytes(path))
        self.assertIsInstance(value, dict, 'invalid test artifact shape')
        for key in ('cause', 'schema', 'journal', 'checks', 'action_refused'):
            self.assertIn(key, value, 'required receipt field is missing')
        self.assertIsInstance(value['journal'], list)
        self.assertIsInstance(value['checks'], list)
        return value

    def run_gate(self):
        self.count += 1
        self.path.write_text(json.dumps(self.manifest))
        self.out = self.work / f'out-{self.count}'
        with contextlib.redirect_stdout(io.StringIO()):
            self.code = gate.run(self.path, self.out, self.root)
        self.receipt = self.out / 'receipt.json'
        return self.artifact(self.receipt)

    def configure(self, script):
        self.manifest['env'] = {}
        self.manifest['checks'][0]['argv'] = [sys.executable, '-c', script]
        self.manifest['action'] = [sys.executable, '-c', 'pass']

    def test_declared_environment_and_override(self):
        self.configure('import os; assert os.environ["MODE"] == "local"; assert os.environ["EMPTY"] == ""')
        self.manifest['env'] = dict(MODE='global', EMPTY='')
        self.manifest['checks'][0]['env'] = dict(MODE='local')
        value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        self.assertEqual(value['schema'], 2)
        proof = value['before']['environment']
        self.assertEqual(proof['checks'][0]['MODE'], dict(value='local'))
        self.assertEqual(proof['action']['MODE'], dict(value='global'))
        gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_missing_references_are_aggregated_before_checks(self):
        self.configure('raise AssertionError("must not execute")')
        self.manifest['env'] = dict(FIRST=dict(from_env='GATE_ENV_MISSING_A'))
        self.manifest['env_passthrough'] = ['GATE_ENV_MISSING_B']
        self.manifest['checks'].append(dict(argv=[sys.executable, '-c', 'pass'], inputs=['tree'],
                                           env=dict(LAST=dict(from_env='GATE_ENV_MISSING_C'))))
        with mock.patch.dict(os.environ, {}, clear=True):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('EnvironmentUnavailable', value['cause'])
        for name in ('GATE_ENV_MISSING_A', 'GATE_ENV_MISSING_B', 'GATE_ENV_MISSING_C'):
            self.assertIn(name, value['cause'])
        self.assertFalse(any(fact['kind'] == 'command' for fact in value['journal']))

    def test_missing_paths_are_aggregated_before_checks(self):
        self.configure('raise AssertionError("must not execute")')
        self.manifest['env'] = dict(FIRST='${WORKTREE}/absent-a',
                                    SECOND=dict(value='${WORKTREE}/absent-b', path=True))
        value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('EnvironmentUnavailable', value['cause'])
        self.assertIn('FIRST: missing path', value['cause'])
        self.assertIn('SECOND: missing path', value['cause'])
        self.assertFalse(any(fact['kind'] == 'command' for fact in value['journal']))

    def test_undeclared_caller_variable_cannot_make_check_pass(self):
        self.configure('import os; assert "GATE_ENV_UNDECLARED" in os.environ')
        with mock.patch.dict(os.environ, GATE_ENV_UNDECLARED='sample'):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertEqual(value['checks'][0]['exit_code'], 1)
        self.assertTrue(value['action_refused'])

    def test_path_resolution_and_relocation(self):
        self.configure('import os; from pathlib import Path; assert Path(os.environ["SUBJECT"]).read_text() == "valid\\n"')
        self.manifest['env'] = dict(SUBJECT='${WORKTREE}/subject')
        value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        self.assertEqual(value['manifest']['env']['SUBJECT'], '${WORKTREE}/subject')
        self.assertEqual(value['before']['environment']['checks'][0]['SUBJECT']['value'], str(self.root.resolve() / 'subject'))
        gate.verify(gate.load(self.receipt), tree=value['before']['tree'], root=self.root)
        with self.assertRaisesRegex(ValueError, 'EnvironmentUnavailable'):
            gate.verify(gate.load(self.receipt), tree=value['before']['tree'], root=self.work)
        (self.root / 'subject').unlink()
        with self.assertRaisesRegex(ValueError, 'SUBJECT: missing path'):
            gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_environment_change_refuses_verification(self):
        self.configure('import os; assert os.environ["MODE"] == "first"')
        self.manifest['env'] = dict(MODE=dict(from_env='GATE_ENV_SOURCE'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='first'):
            value = self.run_gate()
            self.assertEqual(self.code, 0, value.get('cause'))
            gate.verify(gate.load(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='second'):
            with self.assertRaisesRegex(ValueError, 'receipt environment mismatch'):
                gate.verify(gate.load(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'GATE_ENV_SOURCE'):
                gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_passthrough_values_are_fingerprinted(self):
        self.configure('import os; assert os.environ["GATE_ENV_SOURCE"] == "first"')
        self.manifest['env_passthrough'] = ['GATE_ENV_SOURCE']
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='first'):
            value = self.run_gate()
            self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='second'):
            with self.assertRaisesRegex(ValueError, 'receipt environment mismatch'):
                gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_pipeline_receives_only_declared_environment(self):
        self.configure('pass')
        script = 'import os; assert "GATE_ENV_UNDECLARED" not in os.environ; assert os.environ["MODE"] == "given"; print("checked")'
        self.manifest['env'] = dict(MODE='given')
        self.manifest['checks'][0] = dict(pipeline=[[sys.executable, '-c', script]] * 2, inputs=['tree'])
        with mock.patch.dict(os.environ, GATE_ENV_UNDECLARED='sample'):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        self.assertEqual([row['exit_code'] for row in value['checks'][0]['result']['stages']], [0, 0])
        gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_secret_outputs_never_reach_evidence(self):
        secret = secrets.token_hex(24)
        self.configure('import os; import sys; value=os.environ["TOKEN"]; print(value); print(value, file=sys.stderr)')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        for pipeline in (False, True):
            with self.subTest(pipeline=pipeline), mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secret):
                check = self.manifest['checks'][0]
                if pipeline:
                    command = check.pop('argv')
                    check['pipeline'] = [command, [sys.executable, '-c', 'import sys; print(sys.stdin.read())']]
                value = self.run_gate()
                self.assertEqual(self.code, 0, value.get('cause'))
                gate.verify(gate.load(self.receipt), head=self.head, root=self.root)
                self.assertNotIn(secret, self.rendered())
                self.assertNotIn(secret, json.dumps(value))
                for fact in value['journal']:
                    if fact['kind'] == 'bytes':
                        self.assertNotIn(secret.encode(), base64.b64decode(fact['data']['base64']))
                for path in self.out.rglob('*'):
                    if path.is_file():
                        self.assertNotIn(secret.encode(), self.artifact_bytes(path))
                self.assertEqual(value['before']['environment']['checks'][0]['TOKEN'],
                                 dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True, present=True))

    def test_secret_presence_does_not_fingerprint_value(self):
        self.configure('import os; assert os.environ["TOKEN"]')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            gate.verify(gate.load(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=''):
            with self.assertRaisesRegex(ValueError, 'EnvironmentUnavailable'):
                gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_secret_alias_cannot_enter_plaintext_fingerprint(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True),
                                    ALIAS=dict(from_env='GATE_ENV_SAMPLE_SECRET'))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('mark its references secret', value['cause'])
        self.assertIsNone(value['manifest'])

    def test_scrubber_handles_split_matches_and_failures(self):
        secret = secrets.token_hex(24)
        raw = ('prefix-' + secret + '-suffix').encode()
        for split in range(len(raw) + 1):
            scrubber = core.OutputScrubber([secret])
            result = scrubber.feed(raw[:split]) + scrubber.feed(raw[split:]) + scrubber.feed(b'', final=True)
            self.assertEqual(result, b'prefix-' + b'*' * len(secret) + b'-suffix')
        with core.secret_context([secret]):
            self.assertNotIn(secret, core.failure_cause(ValueError(secret)))

    def test_environment_declaration_validation(self):
        for update in (dict(env={'BAD=NAME': 'x'}), dict(env={'PYTHONDONTWRITEBYTECODE': '0'}),
                       dict(env={'TOKEN': dict(value='sample', secret=True)}),
                       dict(env={'A': dict(from_env='PATH', unknown=True)}), dict(env_passthrough=['PATH', 'PATH'])):
            with self.subTest(update=update):
                declaration = copy.deepcopy(self.manifest)
                declaration.update(update)
                with self.assertRaises(ValueError):
                    gate.validate(declaration)

    def test_legacy_specs_still_inherit_and_keep_schema(self):
        self.manifest['checks'][0]['argv'] = [sys.executable, '-c', 'import os; assert os.environ["GATE_ENV_LEGACY"] == "given"']
        with mock.patch.dict(os.environ, GATE_ENV_LEGACY='given'):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        self.assertEqual(value['schema'], 1)
        self.assertNotIn('environment', value['before'])
        with mock.patch.dict(os.environ, GATE_ENV_LEGACY='changed'):
            gate.verify(gate.load(self.receipt), head=self.head, root=self.root)

    def test_released_receipt_remains_verifiable(self):
        source = Path(__file__).parent / 'data/checked-gate-1.3.0-receipt.json.gz'
        self.receipt = self.work / 'released-receipt.json'
        self.receipt.write_bytes(gzip.decompress(self.artifact_bytes(source)))
        value = self.artifact(self.receipt)
        self.assertEqual(value['schema'], 1)
        gate.verify(gate.load(self.receipt), tree=value['before']['tree'], root=self.root)


if __name__ == '__main__':
    unittest.main()
