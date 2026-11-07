"""Environment contracts for opted-in gates and released receipt compatibility."""

import base64
import ast
import contextlib
import copy
import gzip
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
GATE = Path(os.environ['CHECKED_GATE_BIN'])
PUMP_ERROR = Path(os.environ.get('CHECKED_GATE_PUMP_ERROR_BIN', Path(__file__).parent / 'fixtures/checked-gate-pump-error.py'))
sys.path.insert(0, str(GATE.parent))
import checked_core as core
loader = importlib.machinery.SourceFileLoader('checked_gate', str(GATE))
spec = importlib.util.spec_from_loader(loader.name, loader)
gate = importlib.util.module_from_spec(spec)
loader.exec_module(gate)


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(core.root_supervision())
        temporary = tempfile.TemporaryDirectory(prefix='checked-gate-env-test-')
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.root = self.work / 'repo'
        self.root.mkdir()
        self.git('init', '--quiet', '--template=')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        (self.root / 'subject').write_text('valid\n')
        self.git('add', 'subject')
        tree = self.git('write-tree')
        self.head = self.git('commit-tree', tree, '-m', 'fixture')
        self.git('update-ref', 'HEAD', self.head)
        self.manifest = dict(checks=[dict(argv=['true'], inputs=['tree'])], action=['true'])
        self.path = self.work / 'manifest.json'
        self.count = 0

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, text=True, capture_output=True, check=True).stdout.strip()

    def rendered(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            gate.render(self.artifact(self.receipt))
        return output.getvalue()

    def artifact_bytes(self, path):
        self.assertIsInstance(path, Path, 'artifact path has the wrong shape')
        self.assertTrue(path.is_file(), 'required test artifact is missing')
        value = path.read_bytes()
        self.assertIsInstance(value, bytes, 'artifact data has the wrong shape')
        return value

    def artifact(self, path):
        value = json.loads(self.artifact_bytes(path))
        self.assertIsInstance(value, dict, 'invalid test artifact shape')
        for key in ('cause', 'schema', 'journal', 'checks', 'action_refused'):
            self.assertIn(key, value, 'required receipt field is missing')
        self.assertIsInstance(value['journal'], list)
        self.assertIsInstance(value['checks'], list)
        return gate.load(path)

    def assert_private(self, secret, value):
        self.assertTrue(secret not in self.printed, 'marked value reached the printed receipt path')
        self.assertTrue(secret not in getattr(self, 'reported_errors', ''), 'marked value reached a diagnostic')
        self.assertTrue(secret not in json.dumps(value), 'marked value reached receipt metadata')
        for fact in value['journal']:
            if fact['kind'] == 'bytes':
                self.assertTrue(secret.encode() not in base64.b64decode(fact['data']['base64']),
                                'marked value reached decoded journal data')
        for path in self.out.rglob('*'):
            if path.is_file():
                self.assertTrue(secret.encode() not in self.artifact_bytes(path), 'marked value reached an output file')

    def run_gate(self):
        self.count += 1
        self.path.write_text(json.dumps(self.manifest))
        self.out = self.work / getattr(self, 'output_name', f'out-{self.count}')
        with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as errors:
            try:
                self.code = gate.run(self.path, self.out, self.root)
            except (OSError, ValueError):
                self.fail('gate API refused without publishing its failed receipt')
        self.printed = output.getvalue()
        self.reported_errors = errors.getvalue()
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
        gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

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
        gate.verify(self.artifact(self.receipt), tree=value['before']['tree'], root=self.root)
        with self.assertRaisesRegex(ValueError, 'EnvironmentUnavailable'):
            gate.verify(self.artifact(self.receipt), tree=value['before']['tree'], root=self.work)
        (self.root / 'subject').unlink()
        with self.assertRaisesRegex(ValueError, 'SUBJECT: missing path'):
            gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

    def test_environment_change_refuses_verification(self):
        self.configure('import os; assert os.environ["MODE"] == "first"')
        self.manifest['env'] = dict(MODE=dict(from_env='GATE_ENV_SOURCE'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='first'):
            value = self.run_gate()
            self.assertEqual(self.code, 0, value.get('cause'))
            gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='second'):
            with self.assertRaisesRegex(ValueError, 'receipt environment mismatch'):
                gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'GATE_ENV_SOURCE'):
                gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

    def test_passthrough_values_are_fingerprinted(self):
        self.configure('import os; assert os.environ["GATE_ENV_SOURCE"] == "first"')
        self.manifest['env_passthrough'] = ['GATE_ENV_SOURCE']
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='first'):
            value = self.run_gate()
            self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='second'):
            with self.assertRaisesRegex(ValueError, 'receipt environment mismatch'):
                gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

    def test_pipeline_receives_only_declared_environment(self):
        self.configure('pass')
        script = 'import os; assert "GATE_ENV_UNDECLARED" not in os.environ; assert os.environ["MODE"] == "given"; print("checked")'
        self.manifest['env'] = dict(MODE='given')
        self.manifest['checks'][0] = dict(pipeline=[[sys.executable, '-c', script]] * 2, inputs=['tree'])
        with mock.patch.dict(os.environ, GATE_ENV_UNDECLARED='sample'):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        self.assertEqual([row['exit_code'] for row in value['checks'][0]['result']['stages']], [0, 0])
        gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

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
                gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)
                self.assertTrue(secret not in self.rendered(), 'secret leak reached rendered evidence')
                self.assertTrue(secret not in json.dumps(value), 'secret leak reached receipt')
                for fact in value['journal']:
                    if fact['kind'] == 'bytes':
                        self.assertTrue(secret.encode() not in base64.b64decode(fact['data']['base64']),
                                        'secret leak reached decoded journal bytes')
                for path in self.out.rglob('*'):
                    if path.is_file():
                        self.assertTrue(secret.encode() not in self.artifact_bytes(path), 'secret leak reached an output file')
                self.assertEqual(value['before']['environment']['checks'][0]['TOKEN'],
                                 dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True, present=True))

    def test_secret_presence_does_not_fingerprint_value(self):
        self.configure('import os; assert os.environ["TOKEN"]')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=''):
            with self.assertRaisesRegex(ValueError, 'EnvironmentUnavailable'):
                gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

    def test_secret_alias_cannot_enter_plaintext_fingerprint(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True),
                                    ALIAS=dict(from_env='GATE_ENV_SAMPLE_SECRET'))
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('SecretEvidenceConflict', value['cause'])
        self.assertIsNone(value['manifest'])

    def test_secret_checkout_collision_is_named_before_checks(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True, path=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE='${WORKTREE}'):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('SecretEvidenceConflict (checkout root): TOKEN', value['cause'])
        self.assertFalse(any(fact['kind'] == 'command' for fact in value['journal']))

    def test_secret_fingerprint_collision_is_named(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=self.head):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('SecretEvidenceConflict (fingerprint): TOKEN', value['cause'])
        self.assertFalse(any(fact['target'] == 'check/0' and fact['kind'] == 'command' for fact in value['journal']))
        self.assert_private(self.head, value)

    def test_secret_manifest_collision_refuses_before_publication(self):
        secret = secrets.token_hex(24)
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        self.manifest['checks'][0]['argv'].append(secret)
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secret):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertIn('SecretEvidenceConflict (manifest): TOKEN', value['cause'])
        self.assertIsNone(value['manifest'])
        self.assertFalse(any(fact['kind'] == 'command' for fact in value['journal']))
        self.assert_private(secret, value)

    def test_secret_execution_path_collisions_refuse_without_path_evidence(self):
        for site in ('manifest', 'output'):
            with self.subTest(site=site):
                secret = secrets.token_hex(24)
                self.configure('pass')
                self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
                self.path = self.work / ('manifest-' + (secret if site == 'manifest' else 'public') + '.json')
                self.output_name = 'output-' + secret if site == 'output' else 'output-public'
                with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secret):
                    value = self.run_gate()
                self.assertEqual(self.code, 1)
                self.assertIn('SecretEvidenceConflict (execution paths): TOKEN', value['cause'])
                self.assertIsNone(value['manifest'])
                self.assertFalse(any(fact['kind'] == 'command' for fact in value['journal']))
                self.assert_private(secret, value)

    def test_journal_rejects_dynamic_metadata_collisions_before_append(self):
        secret = secrets.token_hex(24)
        journal = core.FactJournal(self.work / 'metadata.jsonl', create=True)
        with core.secret_context([secret], names={secret: {'TOKEN'}}):
            for kind, data in (('command', dict(argv=[sys.executable, '/temporary/' + secret])),
                               ('cleanup', dict(supervision=dict(audit='/temporary/' + secret))),
                               ('error', dict(cause=secret))):
                with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'SecretEvidenceConflict.*TOKEN'):
                    journal.append(kind, 'check/0', **data)
        self.assertEqual(journal.facts(), [])
        self.assertTrue(secret.encode() not in self.artifact_bytes(journal.path), 'rejected metadata was persisted')

    def test_command_metadata_collision_refuses_before_launch(self):
        secret = secrets.token_hex(24)
        journal = core.FactJournal(self.work / 'argv.jsonl', create=True)
        with core.secret_context([secret], names={secret: {'TOKEN'}}), \
                mock.patch.object(core, 'launch', mock.create_autospec(core.launch, side_effect=core.launch)) as launch:
            with self.assertRaisesRegex(ValueError, 'SecretEvidenceConflict.*TOKEN'):
                core.command([sys.executable, '-c', 'pass', secret], self.root, 10, journal=journal, target='check/0')
        launch.assert_not_called()

    def test_verify_refuses_current_secret_fingerprint_collision(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=self.head):
            with self.assertRaisesRegex(ValueError, 'SecretEvidenceConflict.*TOKEN'):
                gate.verify(value, head=self.head, root=self.root)

    def test_verify_refuses_current_secret_manifest_collision(self):
        self.configure('pass')
        sample = secrets.token_hex(24)
        self.manifest['checks'][0]['argv'].append(sample)
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=sample):
            with self.assertRaisesRegex(ValueError, 'SecretEvidenceConflict.*TOKEN'):
                gate.verify(value, head=self.head, root=self.root)

    def test_failure_messages_mask_overlapping_secrets(self):
        sample = secrets.token_hex(24)
        with core.secret_context([sample[:24], sample[12:]]):
            result = core.failure_cause(ValueError(sample))
        self.assertTrue(result == 'ValueError: ' + '*' * len(sample), 'overlapping values reached an error message')

    def test_command_signaled_after_output_masks_uncertain_suffix(self):
        self.configure('import os,signal; os.write(1,b"notice "+os.environ["TOKEN"][:12].encode()); os.kill(os.getpid(),signal.SIGTERM)')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        row = value['checks'][0]
        self.assertTrue(row['captures']['stdout']['eof_observed'])
        self.assertEqual(row['exit_code'], -15)
        self.assertTrue(row['result']['stdout'] == 'notice ' + '*' * 12, 'signaled command exposed a secret suffix')

    def test_pipeline_stage_signaled_after_output_masks_uncertain_suffix(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        self.manifest['checks'][0] = dict(inputs=['tree'], pipeline=[
            [sys.executable, '-c', 'import os,signal; os.write(1,b"notice "+os.environ["TOKEN"][:12].encode()); os.kill(os.getpid(),signal.SIGTERM)'],
            [sys.executable, '-c', 'import sys; sys.stdin.read()']])
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        row = value['checks'][0]['result']['stages'][0]
        self.assertTrue(row['captures']['stdout']['eof_observed'])
        self.assertEqual(row['exit_code'], -15)
        self.assertTrue(row['result']['stdout'] == 'notice ' + '*' * 12, 'signaled stage exposed a secret suffix')

    def test_cli_environment_root_and_named_prerequisites(self):
        self.configure('import os; from pathlib import Path; assert Path(os.environ["SUBJECT"]).is_file(); assert os.environ["TOKEN"]')
        self.manifest['env'] = dict(SUBJECT='${WORKTREE}/subject', TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True),
                                    MODE=dict(from_env='GATE_ENV_MODE'))
        self.path.write_text(json.dumps(self.manifest))
        self.out = self.work / 'cli-output'
        secret = secrets.token_hex(24)
        environment = dict(os.environ, GATE_ENV_SOURCE=secret, GATE_ENV_MODE='given')
        def cli(*args, env=environment):
            return subprocess.run([sys.executable, str(GATE), *map(str, args)], cwd=self.work, env=env,
                                  text=True, capture_output=True, timeout=60)
        result = cli('run', self.path, self.out, '--root', self.root)
        self.assertEqual(result.returncode, 0, 'CLI run unavailable')
        self.printed = result.stdout
        self.receipt = self.out / 'receipt.json'
        value = self.artifact(self.receipt)
        self.assert_private(secret, value)
        result = cli('verify', self.receipt, '--tree', value['before']['tree'], '--root', self.root)
        self.assertEqual(result.returncode, 0, 'CLI root was not honored')
        for environment in (dict(environment, GATE_ENV_MODE='changed'),
                            {key: value for key, value in environment.items() if key != 'GATE_ENV_SOURCE'}):
            result = cli('verify', self.receipt, '--tree', value['before']['tree'], '--root', self.root, env=environment)
            self.assertEqual(result.returncode, 1)
            self.assertTrue('receipt environment mismatch' in result.stderr or 'GATE_ENV_SOURCE' in result.stderr)
            self.assertTrue(secret not in result.stdout + result.stderr, 'CLI refusal exposed the marked value')

    def test_cli_failed_receipts_refuse_by_outcome(self):
        for refused in (False, True):
            with self.subTest(refused=refused):
                self.configure('raise SystemExit(1)')
                if refused:
                    self.manifest['env'] = dict(MODE=dict(from_env='GATE_ENV_MISSING_A'))
                else:
                    self.manifest['env'] = dict(MODE=dict(from_env='GATE_ENV_SOURCE'))
                with mock.patch.dict(os.environ, GATE_ENV_SOURCE='given'):
                    self.run_gate()
                result = subprocess.run([sys.executable, str(GATE), 'verify', str(self.receipt), '--head', self.head],
                                        cwd=self.work, text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 1)
                self.assertIn('incomplete or failed receipt', result.stderr)
                self.assertNotIn('TypeError', result.stderr)
        self.receipt.write_text(json.dumps(dict(schema=0, manifest=None)))
        result = subprocess.run([sys.executable, str(GATE), 'verify', str(self.receipt), '--head', self.head],
                                text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertIn('unknown receipt schema', result.stderr)
        self.assertNotIn('TypeError', result.stderr)

    def test_verify_exception_formatting_keeps_secret_context(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        secret = secrets.token_hex(24)
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secret):
            value = self.run_gate()
            self.assertEqual(self.code, 0, value.get('cause'))
            original_argv = sys.argv[:]
            sys.argv[:] = [str(GATE), 'verify', str(self.receipt), '--head', self.head]
            try:
                with mock.patch.object(gate, 'verify', mock.create_autospec(gate.verify, side_effect=ValueError(secret))), \
                        contextlib.redirect_stderr(io.StringIO()) as errors:
                    code = gate.main()
            finally:
                sys.argv[:] = original_argv
        self.assertEqual(code, 1)
        self.assertTrue(secret not in errors.getvalue(), 'verify exception was formatted outside the secret context')

    def test_render_refuses_current_secret_metadata_collision(self):
        self.configure('pass')
        sample = secrets.token_hex(24)
        self.manifest['checks'][0]['argv'].append(sample)
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secrets.token_hex(24)):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))
        original_argv = sys.argv[:]
        sys.argv[:] = [str(GATE), 'render', str(self.receipt)]
        try:
            with mock.patch.dict(os.environ, GATE_ENV_SOURCE=sample), \
                    contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as errors:
                code = gate.main()
        finally:
            sys.argv[:] = original_argv
        self.assertEqual(code, 1)
        self.assertTrue(sample not in output.getvalue() + errors.getvalue(), 'render exposed a current marked value')

    def test_git_failure_preserves_masked_diagnostic(self):
        secret = secrets.token_hex(24)
        with core.secret_context([secret]):
            with self.assertRaises(ValueError) as captured:
                gate.git(self.work, 'rev-parse', '--verify', 'HEAD')
        self.assertIn('not a git repository', str(captured.exception))

    def test_control_output_is_raw_in_memory_and_masked_in_evidence(self):
        secret = secrets.token_hex(24)
        journal = core.FactJournal(self.work / 'control.jsonl', create=True)
        with core.secret_context([secret]):
            result = core.command([sys.executable, '-c', 'import os; print(os.environ["TOKEN"])'],
                                  self.root, 10, environment={'TOKEN': secret}, control_output=True,
                                  journal=journal, target='control')
        self.assertTrue(core.valid_step(result), 'control command did not complete')
        self.assertTrue(result['stdout'] == secret + '\n', 'internal control output was changed')
        for fact in journal.facts():
            if fact['kind'] == 'bytes':
                self.assertTrue(secret.encode() not in base64.b64decode(fact['data']['base64']), 'raw control data leaked')
        self.assertTrue(secret.encode() not in self.artifact_bytes(journal.path), 'raw control data reached the journal')

    def test_interrupted_writer_keeps_bytes_and_masks_uncertain_suffix(self):
        secret = secrets.token_hex(24)
        payload = b'notice ' + secret[:12].encode()
        journal = core.FactJournal(self.work / 'writer.jsonl', create=True)
        path = self.work / 'spool'
        with core.regular_file(path, reserve=True) as (stream, _, _, _):
            writer = core.CaptureWriter(stream, journal, 'capture', 'stdout', secrets=[secret])
            self.assertFalse(writer.feed(payload))
            self.assertFalse(writer.finish())
            self.assertEqual(writer.count, len(payload))
        self.assertTrue(self.artifact_bytes(path) == b'notice ' + b'*' * 12, 'interrupted suffix was lost or exposed')

    def test_control_writer_never_persists_raw_bytes(self):
        secret = secrets.token_hex(24)
        journal = core.FactJournal(self.work / 'writer.jsonl', create=True)
        path = self.work / 'spool'
        with core.regular_file(path, reserve=True) as (stream, _, _, _):
            writer = core.CaptureWriter(stream, journal, 'capture', 'stdout', secrets=[secret], control=True)
            self.assertFalse(writer.feed(secret.encode()))
            self.assertFalse(writer.finish())
            self.assertTrue(bytes(writer.raw) == secret.encode(), 'raw memory control changed')
        self.assertTrue(self.artifact_bytes(path) == b'*' * len(secret), 'raw bytes reached the spool')

    def test_final_flush_failure_retains_observed_eof(self):
        for pipeline in (False, True):
            with self.subTest(pipeline=pipeline):
                self.configure('print("diagnostic", end="")')
                self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
                if pipeline:
                    command = self.manifest['checks'][0].pop('argv')
                    self.manifest['checks'][0]['pipeline'] = [command, [sys.executable, '-c', 'import sys; sys.stdout.write(sys.stdin.read())']]
                original = core.command if pipeline else core.os.write
                def operation(*args, **options):
                    if pipeline:
                        if len(args[0]) > 2 and args[0][2] == 'pipeline-worker':
                            args = ([args[0][0], str(PUMP_ERROR), str(GATE.parent), *args[0][3:], 'write'], *args[1:])
                    elif args[1] == b'diagnostic':
                        raise OSError('injected spool write failure')
                    return original(*args, **options)
                with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)), \
                        mock.patch.object(core if pipeline else core.os, 'command' if pipeline else 'write',
                                          mock.create_autospec(original, side_effect=operation)):
                    value = self.run_gate()
                self.assertEqual(self.code, 1)
                row = value['checks'][0]['result']['stages'][0] if pipeline else value['checks'][0]
                self.assertTrue(row['captures']['stdout']['eof_observed'])
                self.assertEqual(row['result']['stdout'], 'diagnostic')
                self.assertIn('injected spool write failure', row['result']['capture_error'])

    def test_interrupted_flush_failure_keeps_primary_error(self):
        sentinel = self.work / 'observed'
        self.configure('import os,sys,time; from pathlib import Path; os.write(1,b"notice!"); Path(sys.argv[1]).write_text("observed"); time.sleep(60)')
        self.manifest['checks'][0]['argv'].append(str(sentinel))
        self.manifest['checks'][0]['timeout'] = 12
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        original = core.os.write
        def write(descriptor, data):
            if data == b'notice!':
                raise OSError('injected interrupted flush failure')
            return original(descriptor, data)
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)), \
                mock.patch.object(core.os, 'write', mock.create_autospec(original, side_effect=write)):
            value = self.run_gate()
        self.assertEqual(self.artifact_bytes(sentinel), b'observed')
        self.assertEqual(self.code, 1)
        self.assertTrue(value['checks'][0]['result']['timed_out'])
        self.assertEqual(value['checks'][0]['result']['stdout'], 'notice!')
        self.assertIn('injected interrupted flush failure', value['checks'][0]['result']['capture_error'])

    def interrupted_capture(self, pipeline, timeout=False):
        sentinel = self.work / 'observed'
        script = ('import os,sys,time; from pathlib import Path; '
                  'os.write(1,b"notice "+os.environ["TOKEN"][:12].encode()); '
                  'Path(sys.argv[1]).write_text("observed"); time.sleep(60)')
        self.configure('pass')
        command = [sys.executable, '-c', script, str(sentinel)]
        check = self.manifest['checks'][0]
        check['timeout'] = 24 if pipeline and not timeout else 12
        if pipeline:
            del check['argv']
            check['pipeline'] = [command, [sys.executable, '-c', 'import sys; sys.stdin.read()']]
        else:
            check['argv'] = command
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        original = core.command
        def worker(args, root, limit, **options):
            if not timeout and len(args) > 2 and args[2] == 'pipeline-worker':
                args = [args[0], str(PUMP_ERROR), str(GATE.parent), *args[3:]]
            return original(args, root, limit, **options)
        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)), \
                mock.patch.object(core, 'command', mock.create_autospec(original, side_effect=worker)):
            value = self.run_gate()
        self.assertEqual(self.artifact_bytes(sentinel), b'observed')
        self.assertEqual(self.code, 1)
        result = (value['checks'][0]['result']['stages'][0]['result'] if pipeline
                  else value['checks'][0]['result'])
        self.assertTrue(result['stdout'] == 'notice ' + '*' * 12, 'interrupted diagnostic was lost or exposed')
        if pipeline and not timeout:
            self.assertIn('injected capture read failure', result['capture_error'])
        else:
            self.assertTrue(value['checks'][0]['result']['timed_out'])
        self.assertTrue(value['action_refused'])

    def test_command_timeout_keeps_masked_diagnostic(self):
        self.interrupted_capture(False)

    def test_pipeline_capture_error_keeps_masked_diagnostic(self):
        self.interrupted_capture(True)

    def test_pipeline_timeout_eof_masks_uncertain_suffix(self):
        self.interrupted_capture(True, timeout=True)

    def test_external_signal_eof_before_controller_masks_uncertain_suffix(self):
        self.configure('pass')
        self.manifest['env'] = dict(TOKEN=dict(from_env='GATE_ENV_SAMPLE_SECRET', secret=True))
        self.manifest['checks'][0] = dict(inputs=['tree'], timeout=24, pipeline=[
            [sys.executable, '-c', 'import os,time; os.write(1,b"notice "+os.environ["TOKEN"][:12].encode()); time.sleep(60)'],
            [sys.executable, '-c', 'import sys; sys.stdin.read()']])
        original = core.command

        def worker(args, root, limit, **options):
            if len(args) > 2 and args[2] == 'pipeline-worker':
                args = [args[0], str(PUMP_ERROR), str(GATE.parent), *args[3:], 'signal-race']
            return original(args, root, limit, **options)

        with mock.patch.dict(os.environ, GATE_ENV_SAMPLE_SECRET=secrets.token_hex(24)), \
                mock.patch.object(core, 'command', mock.create_autospec(original, side_effect=worker)):
            value = self.run_gate()
        self.assertEqual(self.code, 1)
        stage = value['checks'][0]['result']['stages'][0]
        self.assertTrue(stage['captures']['stdout']['eof_observed'], 'race did not reach EOF')
        self.assertEqual(stage['exit_code'], -15, 'race did not reach the external signal')
        self.assertTrue(stage['result']['stdout'] == 'notice ' + '*' * 12,
                        'external-signal EOF exposed an uncertain secret suffix')

    def test_scrubber_masks_union_of_overlapping_secrets(self):
        sample = secrets.token_hex(24)
        raw = sample.encode()
        values = [sample[:24], sample[12:]]
        for split in range(len(raw) + 1):
            scrubber = core.OutputScrubber(values)
            result = scrubber.feed(raw[:split]) + scrubber.feed(raw[split:]) + scrubber.feed(b'', final=True)
            self.assertTrue(result == b'*' * len(raw), 'overlapping secrets exposed unmatched secret bytes')

    def test_action_environment_is_scrubbed(self):
        self.configure('pass')
        self.manifest['env'] = dict(MODE='global')
        self.manifest['checks'][0]['env'] = dict(MODE='local')
        self.manifest['action'] = [sys.executable, '-c', 'import os; assert os.environ["MODE"] == "global"; assert "GATE_ENV_UNDECLARED" not in os.environ']
        with mock.patch.dict(os.environ, GATE_ENV_UNDECLARED='sample'):
            value = self.run_gate()
        self.assertEqual(self.code, 0, value.get('cause'))

    def test_scrubber_handles_split_matches_and_failures(self):
        secret = secrets.token_hex(24)
        raw = ('prefix-' + secret + '-suffix').encode()
        for split in range(len(raw) + 1):
            scrubber = core.OutputScrubber([secret])
            result = scrubber.feed(raw[:split]) + scrubber.feed(raw[split:]) + scrubber.feed(b'', final=True)
            self.assertTrue(result == b'prefix-' + b'*' * len(secret) + b'-suffix', 'secret masking failed')
        with core.secret_context([secret]):
            self.assertTrue(secret not in core.failure_cause(ValueError(secret)), 'secret leak reached a failure message')

    def test_interrupted_scrubber_handles_overlapping_prefixes(self):
        samples = ('aab' + secrets.token_hex(4), 'ababababac', 'aaaaaaaab')
        for sample in samples:
            for left in range(len(sample)):
                for right in range(len(sample)):
                    raw = ('notice!' + sample[:left] + sample[:right]).encode()
                    pattern = sample.encode()
                    mask = [False] * len(raw)
                    for start in range(len(raw)):
                        if raw.startswith(pattern, start):
                            mask[start:start + len(pattern)] = [True] * len(pattern)
                    uncertain = max((count for count in range(1, len(pattern))
                                     if raw.endswith(pattern[:count])), default=0)
                    if uncertain:
                        mask[-uncertain:] = [True] * uncertain
                    expected = bytes(42 if hidden else byte for byte, hidden in zip(raw, mask, strict=True))
                    scrubber = core.OutputScrubber([sample])
                    split = len(raw) // 2
                    actual = scrubber.feed(raw[:split]) + scrubber.feed(raw[split:]) + scrubber.finish(interrupted=True)
                    self.assertTrue(actual == expected, 'interrupted suffix differs from the independent oracle')

    def source_tree(self, path):
        self.assertIn(path, (GATE, GATE.with_name('checked_core.py')))
        self.assertTrue(path.is_file(), 'source input is missing')
        source, _ = core.read_regular(path)
        tree = ast.parse(source)
        self.assertIsInstance(tree, ast.Module, 'invalid source shape')
        return tree

    def test_capture_failure_observations_are_centralized(self):
        violations = []
        for path in (GATE, GATE.with_name('checked_core.py')):
            tree = self.source_tree(path)
            parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != 'append':
                    continue
                kind = node.args[0] if node.args else next((item.value for item in node.keywords if item.arg == 'kind'), None)
                parent = parents.get(node)
                while parent is not None and not isinstance(parent, ast.FunctionDef):
                    parent = parents.get(parent)
                shared = parent is not None and parent.name == 'observe'
                literal_capture = isinstance(kind, ast.Constant) and kind.value == 'capture-error'
                dynamic_journal = ast.unparse(node.func.value) in ('journal', 'self.journal') and not isinstance(kind, ast.Constant)
                if not shared and (literal_capture or dynamic_journal):
                    violations.append((path.name, node.lineno))
        self.assertEqual(violations, [], 'capture failures bypass the shared observer')

    def test_environment_declaration_validation(self):
        updates = (dict(env={'BAD=NAME': 'x'}), dict(env={'PYTHONDONTWRITEBYTECODE': '0'}),
                   dict(env={'TOKEN': dict(value='sample', secret=True)}), dict(env=[]),
                   dict(env={'A': dict(from_env='PATH', unknown=True)}), dict(env_passthrough=['PATH', 'PATH']),
                   dict(env_passthrough='PATH'), dict(env={'A': 'a\0b'}), dict(env={'A': {}}),
                   dict(env={'A': dict(value='a', from_env='B')}), dict(env={'A': dict(from_env='B', path='yes')}),
                   dict(env={'A': dict(from_env='B', secret='yes')}), dict(env={'A': dict(from_env='BAD=NAME')}),
                   dict(env={'A': dict(from_env='PYTHONPYCACHEPREFIX')}), dict(env={'A': dict(value=1)}))
        for update in updates:
            with self.subTest(update=update):
                declaration = copy.deepcopy(self.manifest)
                declaration.update(update)
                with self.assertRaises(ValueError):
                    gate.validate(declaration)
        declaration = copy.deepcopy(self.manifest)
        declaration['env'] = {}
        declaration['checks'][0]['env_passthrough'] = ['PATH']
        with self.assertRaises(ValueError):
            gate.validate(declaration)

    def test_unknown_keys_cannot_silently_disable_environment(self):
        for owner, key in (('spec', 'envs'), ('spec', 'Env'), ('spec', 'environment'),
                           ('spec', 'env_passthru'), ('check', 'envs'), ('check', 'env_passthrough')):
            with self.subTest(owner=owner, key=key):
                declaration = copy.deepcopy(self.manifest)
                declaration['env'] = {}
                target = declaration if owner == 'spec' else declaration['checks'][0]
                target[key] = {}
                with self.assertRaisesRegex(ValueError, 'unknown environment'):
                    gate.validate(declaration)
        for owner in ('spec', 'check'):
            declaration = copy.deepcopy(self.manifest)
            declaration['env'] = {}
            (declaration if owner == 'spec' else declaration['checks'][0])['unexpected'] = True
            with self.assertRaisesRegex(ValueError, 'unknown environment-spec keys'):
                gate.validate(declaration)
        legacy = copy.deepcopy(self.manifest)
        legacy['extension'] = True
        self.assertEqual(gate.validate(legacy), legacy)
        legacy['envs'] = {}
        self.assertEqual(gate.validate(legacy), legacy)
        secret = secrets.token_hex(24)
        self.manifest['envs'] = dict(TOKEN=dict(from_env='GATE_ENV_SOURCE', secret=True))
        with mock.patch.dict(os.environ, GATE_ENV_SOURCE=secret):
            value = self.run_gate()
        self.assertEqual(self.code, 0, 'legacy extension keys stopped working')
        self.assertEqual(value['schema'], 1)
        self.assertNotIn('environment', value['before'])
        self.assertIn('legacy spec ignores environment-like keys: spec.envs', self.reported_errors)
        self.assert_private(secret, value)

    def test_legacy_specs_still_inherit_and_keep_schema(self):
        command = [sys.executable, '-c', 'import os; assert os.environ["GATE_ENV_LEGACY"] == "given"']
        self.manifest['opaque_metadata'] = dict(TOKEN=dict(from_env='GATE_ENV_LEGACY', secret=True))
        self.manifest['action'] = command
        for pipeline in (False, True):
            with self.subTest(pipeline=pipeline):
                self.manifest['checks'][0] = dict(inputs=['tree'], **({'pipeline': [command, command]} if pipeline else {'argv': command}))
                with mock.patch.dict(os.environ, GATE_ENV_LEGACY='given'):
                    value = self.run_gate()
                self.assertEqual(self.code, 0, value.get('cause'))
                self.assertEqual(value['schema'], 1)
                self.assertNotIn('environment', value['before'])
                with mock.patch.dict(os.environ, GATE_ENV_LEGACY='changed'):
                    gate.verify(self.artifact(self.receipt), head=self.head, root=self.root)

    def test_released_receipt_remains_verifiable(self):
        source = Path(__file__).parent / 'data/checked-gate-1.3.0-receipt.json.gz'
        self.receipt = self.work / 'released-receipt.json'
        self.receipt.write_bytes(gzip.decompress(self.artifact_bytes(source)))
        value = self.artifact(self.receipt)
        self.assertEqual(value['schema'], 1)
        gate.verify(self.artifact(self.receipt), tree=value['before']['tree'], root=self.root)
        # These extension keys were inert in the released legacy format.
        for fact in value['journal']:
            if fact['kind'] == 'manifest':
                fact['data']['value']['envs'] = dict(TOKEN=dict(from_env='GATE_ENV_LEGACY', secret=True),
                                                    LITERAL='given')
                fact['data']['sha256'] = core.digest(json.dumps(fact['data']['value']).encode())
        extended = core.fold_receipt(value['journal'])
        self.assertEqual(extended['schema'], 1)
        try:
            gate.verify(extended, tree=extended['before']['tree'], root=self.root)
        except ValueError:
            self.fail('released legacy extension keys no longer verify')
        self.receipt.write_text(core.encode_json(extended))
        with mock.patch.dict(os.environ, GATE_ENV_LEGACY='given'):
            result = subprocess.run([sys.executable, str(GATE), 'render', str(self.receipt)],
                                    text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, 'legacy receipt CLI reinterprets inert metadata')


if __name__ == '__main__':
    unittest.main()
