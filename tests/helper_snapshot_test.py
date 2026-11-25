"""Exercise complete helper snapshots, release survival and evidence identity."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import io

from helper_snapshot_judge import prerequisite

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "plugins/plant-defects/scripts/helper-snapshot"


def json_artifact(path, keys):
    if not path.is_file():
        raise RuntimeError(f"missing JSON artifact: {path}")
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict) or not set(keys) <= value.keys():
        raise RuntimeError(f"invalid JSON artifact shape: {path}")
    for key in set(keys) & {"snapshot", "head", "version", "status", "aspect"}:
        if not isinstance(value[key], str):
            raise RuntimeError(f"invalid string artifact field: {key}")
    if "sha256" in keys and (not isinstance(value["sha256"], str) or len(value["sha256"]) != 64
                             or not all(char in "0123456789abcdef" for char in value["sha256"])):
        raise RuntimeError(f"invalid SHA-256 artifact field: {path}")
    for key in set(keys) & {"eligible", "success", "complete", "review_complete", "scope_changed"}:
        if type(value[key]) is not bool:
            raise RuntimeError(f"invalid boolean artifact field: {key}")
    if "membership_paths" in keys and (not isinstance(value["membership_paths"], list)
                                      or not all(isinstance(item, str) for item in value["membership_paths"])):
        raise RuntimeError(f"invalid membership artifact: {path}")
    if "helper_bundle" in keys and value["helper_bundle"] is not None:
        bundle = value["helper_bundle"]
        if not isinstance(bundle, dict) or set(bundle) != {"name", "version", "sha256"}:
            raise RuntimeError(f"invalid bundle artifact: {path}")
    for key in set(keys) & {"files", "directories"}:
        if not isinstance(value[key], dict):
            raise RuntimeError(f"invalid manifest artifact: {path}")
    if "statuses" in keys and (not isinstance(value["statuses"], list) or not value["statuses"]
                               or not all(isinstance(row, dict) and isinstance(row.get("aspect"), str)
                                          and row.get("status") in ("ok", "failed") for row in value["statuses"])):
        raise RuntimeError(f"invalid status array artifact: {path}")
    if "before" in keys:
        before = value["before"]
        if not isinstance(before, dict) or not isinstance(before.get("tree"), str):
            raise RuntimeError(f"invalid receipt tree shape: {path}")
    return value


def text_artifact(path):
    if not path.is_file():
        raise RuntimeError(f"missing text artifact: {path}")
    return path.read_text()


def documented_block(path):
    text = text_artifact(path)
    marker = "```bash\ntmp='<codex_tmp>'\n"
    if text.count(marker) != 1:
        raise RuntimeError("missing documented invocation block")
    remainder = text.split(marker, 1)[1]
    if "\n```" not in remainder:
        raise RuntimeError("unterminated documented invocation block")
    return remainder.split("\n```", 1)[0]


def creation_record(text):
    value = json.loads(text)
    if not isinstance(value, dict) or not {"manifest_sha256", "helper_bundle", "snapshot"} <= value.keys():
        raise RuntimeError("invalid snapshot creation record")
    bundle = value["helper_bundle"]
    if not isinstance(bundle, dict) or set(bundle) != {"name", "version", "sha256"}:
        raise RuntimeError("invalid producing bundle identity")
    if not all(isinstance(item, str) and item for item in [*bundle.values(), value["manifest_sha256"], value["snapshot"]]):
        raise RuntimeError("invalid snapshot creation values")
    return value


def identity_record(text):
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {"name", "version", "sha256"}:
        raise RuntimeError("invalid invocation identity")
    return value


class HelperSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="helper-snapshot-test-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name).resolve()
        self.source = self.work / "cache"
        shutil.copytree(ROOT / "plugins/plant-defects", self.source)
        self.snapshot = self.work / "snapshot"
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith("HELPER_")}
        self.env.pop("CODEX_ASPECTS_DIR", None)
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"

    def command(self, *args, launcher=LAUNCHER, invocation_env=None, **kwargs):
        return subprocess.run([sys.executable, "-B", str(launcher), *map(str, args)],
                              env=self.env if invocation_env is None else invocation_env,
                              capture_output=True, text=True, timeout=120, **kwargs)

    def plugin_snapshot(self, name):
        source = self.work / (name + "-source")
        snapshot = self.work / name
        shutil.copytree(ROOT / "plugins" / name, source)
        created = self.command("create", source, snapshot)
        prerequisite(created.returncode == 0, created.stderr)
        return creation_record(created.stdout)

    def clean_repository(self, name="repo"):
        repo = self.work / name
        repo.mkdir()
        for args in (["init", "-q"], ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                                      "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "fixture"]):
            result = subprocess.run(["git", "-c", "maintenance.auto=false", "-c", "gc.auto=0", "-C", str(repo), *args],
                                    env=self.env, capture_output=True, text=True, timeout=30)
            prerequisite(result.returncode == 0, result.stderr)
        return repo

    def review_captures(self, repo=None):
        repo = self.clean_repository() if repo is None else repo
        captures = {}
        for name in ("review-until-clean", "review-pr-with-codex"):
            record = self.plugin_snapshot(name)
            launcher = Path(record["snapshot"]) / "bundle/scripts/helper-snapshot"
            result = self.command("run", record["snapshot"], record["manifest_sha256"],
                                  "scripts/review-scope", "--base", "HEAD", launcher=launcher, cwd=repo)
            prerequisite(result.returncode == 0, result.stderr)
            scope_path = self.work / (name + "-scope.json")
            scope_path.write_text(result.stdout)
            scope = json_artifact(scope_path, ["snapshot", "helper_bundle", "head"])
            prerequisite(scope["helper_bundle"] == record["helper_bundle"], "scope producer prerequisite")
            captures[name] = dict(record=record, scope=scope, scope_path=scope_path, launcher=launcher)
        return repo, captures

    def create(self):
        result = self.command("create", self.source, self.snapshot)
        prerequisite(result.returncode == 0, result.stderr)
        value = creation_record(result.stdout)
        self.hash = value["manifest_sha256"]
        self.launcher = self.snapshot / "bundle/scripts/helper-snapshot"
        return value

    def run_entry(self, entry, *args):
        return self.command("run", self.snapshot, self.hash, entry, *args, launcher=self.launcher)

    def test_complete_bundle_and_modes(self):
        result = self.create()
        value = json_artifact(self.snapshot / "manifest.json", ["files", "directories", "version"])
        source_files = {str(p.relative_to(self.source)) for p in self.source.rglob("*") if p.is_file()}
        self.assertEqual(set(value["files"]), source_files)
        self.assertEqual(result["helper_bundle"]["version"], value["version"])
        self.assertEqual(hashlib.sha256(text_artifact(self.snapshot / "manifest.json").encode()).hexdigest(), self.hash)
        verified = self.command("verify", self.snapshot, self.hash, launcher=self.launcher)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(json.loads(verified.stdout), result["helper_bundle"])

    def test_existing_destination_is_refused(self):
        self.create()
        result = self.command("create", self.source, self.snapshot)
        self.assertNotEqual(result.returncode, 0)

    def test_source_symlink_is_refused(self):
        (self.source / "linked").symlink_to(self.source / "README.md")
        result = self.command("create", self.source, self.snapshot)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink", result.stderr)

    def test_tampered_snapshot_is_refused(self):
        self.create()
        control = self.run_entry("scripts/checked-gate", "--help")
        prerequisite(control.returncode == 0, "valid-snapshot-control: " + control.stderr)
        reference = self.snapshot / "bundle/README.md"
        reference.write_text("changed snapshot bytes\n")
        result = self.run_entry("scripts/checked-gate", "--help")
        self.assertNotEqual(result.returncode, 0, "snapshot-byte-refusal")
        self.assertIn("snapshot file membership, SHA-256 or mode mismatch", result.stderr)

    def test_tampered_mode_is_refused(self):
        self.create()
        control = self.run_entry("scripts/checked-plant", "--help")
        prerequisite(control.returncode == 0, "valid-snapshot-control: " + control.stderr)
        (self.snapshot / "bundle/README.md").chmod(0o600)
        result = self.run_entry("scripts/checked-plant", "--help")
        self.assertNotEqual(result.returncode, 0, "snapshot-mode-refusal")
        self.assertIn("snapshot file membership, SHA-256 or mode mismatch", result.stderr)

    def test_added_file_is_refused(self):
        self.create()
        (self.snapshot / "bundle/new-file").write_text("unexpected\n")
        result = self.command("verify", self.snapshot, self.hash, launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0)

    def test_manifest_tampering_is_refused(self):
        self.create()
        manifest = self.snapshot / "manifest.json"
        manifest.write_text("{}\n")
        result = self.command("verify", self.snapshot, self.hash, launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("manifest hash mismatch", result.stderr)

    def test_entry_escape_is_refused(self):
        self.create()
        result = self.run_entry("../outside", "--help")
        self.assertNotEqual(result.returncode, 0)

    def test_inherited_context_is_refused(self):
        self.create()
        result = self.command("exec", self.snapshot, self.hash, sys.executable, "-B",
                              self.source / "scripts/checked-gate", "--help", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "inherited-context-refusal")
        self.assertIn("executing helper is outside the verified snapshot bundle", result.stderr)

    def caller_check(self, caller):
        return self.command("exec", self.snapshot, self.hash, sys.executable, "-B", self.launcher,
                            "check", self.snapshot, self.hash, caller, launcher=self.launcher)

    def test_caller_membership_is_refused(self):
        self.create()
        result = self.caller_check(self.source / "scripts/checked-gate")
        self.assertNotEqual(result.returncode, 0, "caller-membership-refusal")
        self.assertIn("outside the verified snapshot bundle", result.stderr)

    def test_verifier_symlink_is_refused(self):
        self.create()
        verifier = self.source / "scripts/helper-snapshot"
        verifier.unlink()
        verifier.symlink_to(self.launcher)
        result = self.command("exec", self.snapshot, self.hash, sys.executable, "-B",
                              self.source / "scripts/checked-gate", "--help", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "verifier-symlink-refusal")

    def test_entry_symlink_is_refused(self):
        self.create()
        entry = self.work / "entry-link"
        entry.symlink_to(self.snapshot / "bundle/scripts/checked-gate")
        result = self.caller_check(entry)
        self.assertNotEqual(result.returncode, 0, "entry-symlink-refusal")
        self.assertIn("symlinked helper path", result.stderr)

    def test_parent_symlink_is_refused(self):
        self.create()
        parent = self.work / "parent-link"
        parent.symlink_to(self.snapshot / "bundle", target_is_directory=True)
        result = self.caller_check(parent / "scripts/checked-gate")
        self.assertNotEqual(result.returncode, 0, "parent-symlink-refusal")
        self.assertIn("symlinked helper path", result.stderr)

    def test_hardlinked_caller_is_refused(self):
        self.create()
        entry = self.work / "hardlinked-caller"
        os.link(self.snapshot / "bundle/scripts/checked-gate", entry)
        result = self.caller_check(entry)
        self.assertNotEqual(result.returncode, 0, "hardlinked-caller-refusal")

    def test_caller_inode_change_is_refused(self):
        self.create()
        caller = self.snapshot / "bundle/scripts/checked-gate"
        # The interleaving returns the real reader's bytes and stat result.
        program = '''from pathlib import Path
import runpy,stat,sys
namespace=runpy.run_path(sys.argv[1])
checker=namespace["check_invocation"]
state=checker.__globals__
original=state["regular_file"]
caller=Path(sys.argv[2])
replacement=Path(sys.argv[3])
calls=0
def observed_read(path):
    global calls
    data,info=original(path)
    if Path(path).resolve()==caller:
        calls+=1
        if calls==2:
            replacement.write_bytes(data)
            replacement.chmod(stat.S_IMODE(info.st_mode))
            replacement.replace(caller)
    return data,info
state["regular_file"]=observed_read
checker(str(caller))
'''
        result = self.command("exec", self.snapshot, self.hash, sys.executable, "-B", "-c", program,
                              self.launcher, caller, self.work / "replacement", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "caller-inode-refusal")
        self.assertIn("snapshot member device or inode changed", result.stderr)

    def test_valid_snapshot_context_is_accepted(self):
        self.create()
        for entry in ("checked-gate", "checked-plant"):
            result = self.run_entry("scripts/" + entry, "--help")
            self.assertEqual(result.returncode, 0, "valid-context-accepted: " + result.stderr)
        result = self.caller_check(self.snapshot / "bundle/scripts/checked-gate")
        self.assertEqual(result.returncode, 0, "valid-caller-accepted: " + result.stderr)
        print("CONTEXT control: valid-snapshot: pass")

    def test_sourced_bash_caller_is_accepted(self):
        record = self.plugin_snapshot("review-pr-with-codex")
        snapshot = Path(record["snapshot"])
        launcher = snapshot / "bundle/scripts/helper-snapshot"
        entry = snapshot / "bundle/scripts/codex-aspects"
        result = self.command("exec", snapshot, record["manifest_sha256"], "bash", "-c",
                              'source "$1" --help', str(self.work / "invoker-controlled-name"), entry,
                              launcher=launcher)
        self.assertEqual(result.returncode, 0, "sourced-caller-accepted: " + result.stderr)

    def test_conditional_source_is_refused(self):
        captures = {}
        for plugin, entry in (("review-pr-with-codex", "codex-aspects"),
                              ("review-pr-with-codex", "review-scope"),
                              ("review-until-clean", "review-scope"),
                              ("review-anti-patterns", "check-edit-worktree")):
            with self.subTest(plugin=plugin):
                if plugin not in captures:
                    captures[plugin] = self.plugin_snapshot(plugin)
                record = captures[plugin]
                snapshot = Path(record["snapshot"])
                launcher = snapshot / "bundle/scripts/helper-snapshot"
                foreign = self.work / (plugin + "-source/scripts/" + entry)
                repo = self.clean_repository(plugin + "-" + entry + "-repo")
                args = [] if entry == "check-edit-worktree" else ["--help"]
                invocation = 'entry=$1; shift; if source "$entry" "$@"; then printf "accepted foreign caller\\n"; fi'
                result = self.command("exec", snapshot, record["manifest_sha256"], "bash", "-c",
                                      invocation, "_", foreign, *args, launcher=launcher, cwd=repo)
                self.assertNotEqual(result.returncode, 0, "conditional-source-refusal: " + result.stdout)
                self.assertIn("Refused helper snapshot", result.stderr)
                valid = self.command("exec", snapshot, record["manifest_sha256"], "bash", "-c",
                                     invocation, "_", snapshot / "bundle/scripts" / entry, *args,
                                     launcher=launcher, cwd=repo)
                self.assertEqual(valid.returncode, 0, "conditional-source-control: " + valid.stderr)

    def test_loaded_library_returns_on_refusal(self):
        for plugin in ("review-pr-with-codex", "review-until-clean"):
            with self.subTest(plugin=plugin):
                record = self.plugin_snapshot(plugin)
                snapshot = Path(record["snapshot"])
                launcher = snapshot / "bundle/scripts/helper-snapshot"
                script = 'printf "child entered\\n"; if source "$1"; then exit 0; else printf "library refused\\n"; exit 23; fi'
                result = self.command("exec", snapshot, record["manifest_sha256"], "bash", "-c", script, "_",
                                      self.work / (plugin + "-source/scripts/review-git.bash"), launcher=launcher)
                prerequisite("child entered" in result.stdout, "child shell did not enter")
                self.assertEqual(result.returncode, 23, "loaded-library-refusal: " + result.stderr)
                self.assertIn("library refused", result.stdout)
                valid = self.command("exec", snapshot, record["manifest_sha256"], "bash", "-c", script, "_",
                                     snapshot / "bundle/scripts/review-git.bash", launcher=launcher)
                self.assertEqual(valid.returncode, 0, "loaded-library-control: " + valid.stderr)
                for variable, value in (("HELPER_SNAPSHOT_PATH", str(snapshot)),
                                        ("HELPER_SNAPSHOT_HASH", record["manifest_sha256"]),
                                        ("HELPER_BUNDLE_IDENTITY", json.dumps(record["helper_bundle"]))):
                    partial = subprocess.run(["bash", "-c", script, "_", str(snapshot / "bundle/scripts/review-git.bash")],
                                             env=dict(self.env, **{variable: value}), capture_output=True,
                                             text=True, timeout=120)
                    self.assertEqual(partial.returncode, 23, "loaded-library-partial-return: " + partial.stderr)
                    self.assertIn("library refused", partial.stdout)


    def documented_refusal(self, plugin, fault, transient=False):
        record = self.plugin_snapshot(plugin)
        snapshot = Path(record["snapshot"])
        reference = self.work / (plugin + "-source/skills/" + plugin + "/references/codex-exec.md")
        block = documented_block(reference).replace("<model>", "gpt-6.1-sol").replace("<effort>", "high").replace("<window>", "872000")
        out = self.work / (plugin + "-documented-out")
        out.mkdir()
        executable = self.work / (plugin + "-stub-bin")
        executable.mkdir()
        shutil.copy2(ROOT / "tests/fixtures/helper-snapshot-codex", executable / "codex")
        env = dict(self.env, launcher=str(snapshot / "bundle/scripts/helper-snapshot"),
                   snapshot=str(snapshot), snapshot_hash=record["manifest_sha256"],
                   PATH=str(executable) + os.pathsep + self.env["PATH"])
        prerequisite(shutil.which("codex", path=env["PATH"]) == str(executable / "codex"), "Codex stub resolution")
        (out / "prompt.md").write_text("fixture prompt\n")
        repo = self.clean_repository(plugin + "-documented-repo")
        script = 'tmp="$1"\n' + block
        valid = subprocess.run(["bash", "-c", script, "_", str(out)], env=env, cwd=repo,
                               capture_output=True, text=True, timeout=120)
        prerequisite(valid.returncode == 0, "documented-launch-control: " + valid.stderr)
        prerequisite(text_artifact(out / "reply") == "fixture response\n", "documented stub response")
        backend = subprocess.run(["bash", "-c", script, "_", str(out)],
                                 env=dict(env, SNAPSHOT_FIXTURE_BACKEND_STATUS="1"), cwd=repo,
                                 capture_output=True, text=True, timeout=120)
        prerequisite(backend.returncode == 0, "backend-fallback-control: " + backend.stderr)
        prerequisite("codex_status=1" in backend.stdout, "backend fallback observation")
        if transient:
            real_uv = shutil.which("uv", path=self.env["PATH"])
            prerequisite(real_uv is not None, "real uv prerequisite")
            shutil.copy2(ROOT / "tests/fixtures/helper-snapshot-uv", executable / "uv")
            prerequisite(shutil.which("uv", path=env["PATH"]) == str(executable / "uv"), "uv stub resolution")
            env.update(SNAPSHOT_FIXTURE_REAL_UV=real_uv, SNAPSHOT_FIXTURE_UV_FAILURE="once",
                       SNAPSHOT_FIXTURE_UV_MARKER=str(out / "uv-startup-failed"))
        launch = 'if uv run --script "${launcher}" exec-recorded '
        prerequisite(script.count(launch) == 1, "documented launch injection anchor")
        # Change the private snapshot after preverification and before exec.
        script = script.replace(launch, fault + launch)
        refused = subprocess.run(["bash", "-c", script + '\nprintf "fallback continued\\n"\n', "_", str(out)],
                                 env=env, cwd=repo, capture_output=True, text=True, timeout=120)
        if transient:
            prerequisite(text_artifact(out / "uv-startup-failed") == "startup failed\n", "startup failure was not injected")
        self.assertNotEqual(refused.returncode, 0, "documented-refusal-terminal: " + refused.stdout)
        self.assertNotIn("fallback continued", refused.stdout)

    def test_documented_refusal_is_terminal(self):
        for plugin in ("review-anti-patterns", "trim-comments", "trim-text"):
            with self.subTest(plugin=plugin):
                self.documented_refusal(plugin, 'printf changed > "${snapshot}/bundle/README.md"\n')

    def test_documented_launcher_deletion_is_terminal(self):
        for plugin in ("review-anti-patterns", "trim-comments", "trim-text"):
            with self.subTest(plugin=plugin):
                self.documented_refusal(plugin, 'rm "${launcher}"\n')

    def test_documented_launcher_invalidity_is_terminal(self):
        for plugin in ("review-anti-patterns", "trim-comments", "trim-text"):
            with self.subTest(plugin=plugin):
                self.documented_refusal(plugin, 'printf "invalid Python\\n" > "${launcher}"\n')

    def test_documented_transient_startup_is_terminal(self):
        for plugin in ("review-anti-patterns", "trim-comments", "trim-text"):
            with self.subTest(plugin=plugin):
                self.documented_refusal(plugin, '', transient=True)

    def recorded_backend(self, status=1):
        record = self.create()
        directory = self.work / "invocation"
        directory.mkdir(mode=0o700)
        nonce = "a" * 64
        result = self.command("exec-recorded", self.snapshot, self.hash, directory, nonce,
                              sys.executable, "-B", "-c", "raise SystemExit(" + str(status) + ")",
                              launcher=self.launcher)
        prerequisite(result.returncode == status, "recorded backend setup: " + result.stderr)
        return directory, nonce, record

    def test_stale_invocation_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        valid = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "1", launcher=self.launcher)
        prerequisite(valid.returncode == 0, "valid backend fallback control: " + valid.stderr)
        current = self.work / "next-invocation"
        current.mkdir(mode=0o700)
        for name in ("started.json", "backend.json"):
            shutil.copy2(directory / name, current / name)
        stale = self.command("allow-fallback", self.snapshot, self.hash, current, "b" * 64, "1", launcher=self.launcher)
        self.assertNotEqual(stale.returncode, 0, "stale-invocation-refusal")
        self.assertIn("foreign invocation nonce", stale.stderr)

    def test_missing_start_record_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        (directory / "started.json").unlink()
        result = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "1", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "missing-start-refusal")

    def test_backend_status_mismatch_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        result = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "2", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "backend-status-refusal")
        self.assertIn("invalid backend exit status", result.stderr)

    def test_reply_failure_requires_record(self):
        directory, nonce, _ = self.recorded_backend(status=0)
        missing = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "0", launcher=self.launcher)
        self.assertNotEqual(missing.returncode, 0, "reply-record-refusal")
        recorded = self.command("reply-failure", self.snapshot, self.hash, directory, nonce, "invalid", launcher=self.launcher)
        prerequisite(recorded.returncode == 0, "reply failure record control: " + recorded.stderr)
        allowed = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "0", launcher=self.launcher)
        self.assertEqual(allowed.returncode, 0, "recorded-reply-control: " + allowed.stderr)

    def test_invocation_record_forms_are_refused(self):
        directory, nonce, _ = self.recorded_backend()
        valid = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "1", launcher=self.launcher)
        prerequisite(valid.returncode == 0, "record form control: " + valid.stderr)
        cases = ("directory-mode", "record-mode", "marker-shape", "backend-shape", "backend-identity", "backend-status-type")
        for case in cases:
            with self.subTest(case=case):
                target = self.work / case
                shutil.copytree(directory, target)
                if case == "directory-mode":
                    target.chmod(0o755)
                elif case == "record-mode":
                    (target / "started.json").chmod(0o644)
                else:
                    name = "started.json" if case == "marker-shape" else "backend.json"
                    value = json_artifact(target / name, ["nonce"])
                    if case.endswith("shape"):
                        value["unexpected"] = True
                    elif case == "backend-identity":
                        value["helper_bundle"] = dict(name="foreign", version="0", sha256="0" * 64)
                    else:
                        value["exit_code"] = True
                    (target / name).write_text(json.dumps(value))
                refused = self.command("allow-fallback", self.snapshot, self.hash, target, nonce, "1", launcher=self.launcher)
                self.assertNotEqual(refused.returncode, 0, "invocation-form-refusal: " + case)

    def test_missing_backend_record_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        (directory / "backend.json").unlink()
        result = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "1", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "missing-backend-refusal")

    def test_reused_invocation_directory_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        result = self.command("exec-recorded", self.snapshot, self.hash, directory, nonce,
                              sys.executable, "-B", "-c", "pass", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "reused-invocation-refusal")

    def test_invocation_records_are_private(self):
        directory, _, _ = self.recorded_backend()
        for name in ("started.json", "backend.json"):
            self.assertEqual((directory / name).stat().st_mode & 0o777, 0o600, "private-invocation-record")

    def test_recorded_backend_requires_verification(self):
        self.create()
        directory = self.work / "invocation"
        directory.mkdir(mode=0o700)
        (self.snapshot / "bundle/README.md").write_text("invalid bundle\n")
        result = self.command("exec-recorded", self.snapshot, self.hash, directory, "a" * 64,
                              sys.executable, "-B", "-c", "pass", launcher=self.launcher)
        self.assertEqual(result.returncode, 78, "recorded-backend-verification")
        self.assertFalse((directory / "backend.json").exists(), "unverified-backend-record")

    def test_reserved_backend_status_is_terminal(self):
        directory, nonce, _ = self.recorded_backend(status=78)
        result = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "78", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "reserved-backend-refusal")

    def test_invalid_invocation_nonce_is_refused(self):
        self.create()
        directory = self.work / "invocation"
        directory.mkdir(mode=0o700)
        result = self.command("exec-recorded", self.snapshot, self.hash, directory, "invalid",
                              sys.executable, "-B", "-c", "pass", launcher=self.launcher)
        self.assertNotEqual(result.returncode, 0, "invalid-invocation-nonce")

    def test_signalled_backend_is_terminal(self):
        self.create()
        directory = self.work / "invocation"
        directory.mkdir(mode=0o700)
        result = self.command("exec-recorded", self.snapshot, self.hash, directory, "a" * 64,
                              sys.executable, "-B", "-c", "import os,signal; os.kill(os.getpid(),signal.SIGTERM)",
                              launcher=self.launcher)
        self.assertEqual(result.returncode, -signal.SIGTERM, "signalled-backend-status")
        self.assertFalse((directory / "backend.json").exists(), "signalled-backend-record")

    def test_invalid_reply_record_is_refused(self):
        directory, nonce, _ = self.recorded_backend(status=0)
        recorded = self.command("reply-failure", self.snapshot, self.hash, directory, nonce, "empty", launcher=self.launcher)
        prerequisite(recorded.returncode == 0, "reply record setup: " + recorded.stderr)
        for case in ("reason", "shape"):
            with self.subTest(case=case):
                target = self.work / ("reply-" + case)
                shutil.copytree(directory, target)
                value = json_artifact(target / "reply-failure.json", ["nonce", "reason"])
                if case == "reason":
                    value["reason"] = "unknown"
                else:
                    value["extra"] = True
                (target / "reply-failure.json").write_text(json.dumps(value))
                refused = self.command("allow-fallback", self.snapshot, self.hash, target, nonce, "0", launcher=self.launcher)
                self.assertNotEqual(refused.returncode, 0, "invalid-reply-record-refusal")

    def test_reply_record_requires_completed_backend(self):
        directory, nonce, _ = self.recorded_backend(status=1)
        refused = self.command("reply-failure", self.snapshot, self.hash, directory, nonce, "invalid", launcher=self.launcher)
        self.assertNotEqual(refused.returncode, 0, "reply-backend-status-refusal")
        self.assertFalse((directory / "reply-failure.json").exists(), "uncompleted-reply-record")

    def test_plant_producer_mismatch_is_refused(self):
        record = self.create()
        subject = self.work / "plant-subject"
        subject.mkdir()
        (subject / "value").write_text("valid\n")
        (subject / "check").write_text('if grep -qx valid value; then echo valid-proof; else echo invalid-proof; exit 1; fi\n')
        (subject / "change.patch").write_text("--- a/value\n+++ b/value\n@@ -1 +1 @@\n-valid\n+invalid\n")
        manifest = dict(inputs=["value", "check", "change.patch"], check="check", timeout=10,
                        green=dict(exit_code=0, contains=["valid-proof"]),
                        variants=[dict(name="value", patch="change.patch",
                                       red=dict(exit_code=1, contains=["invalid-proof"]))])
        path = subject / "manifest.json"
        path.write_text(json.dumps(manifest))
        out = self.work / "plant-out"
        result = self.run_entry("scripts/checked-plant", "run", path, out)
        prerequisite(result.returncode == 0, "plant-producer-setup: " + result.stderr)
        evidence = json_artifact(out / "results.json", ["success", "helper_bundle"])
        prerequisite(evidence["success"], "plant producer evidence setup")
        prerequisite(evidence["helper_bundle"] == record["helper_bundle"], "plant producer identity setup")
        ledger, status = self.work / "ledger.md", self.work / "status.md"
        result = self.run_entry("scripts/checked-plant", "render", out / "results.json",
                                "--ledger", ledger, "--status", status)
        prerequisite(result.returncode == 0, "plant-producer-control: " + result.stderr)
        previous = text_artifact(ledger), text_artifact(status)
        (self.source / "README.md").write_text("another complete producer\n")
        other = self.work / "other-producer"
        created = self.command("create", self.source, other)
        prerequisite(created.returncode == 0, created.stderr)
        identity = creation_record(created.stdout)
        refused = self.command("run", other, identity["manifest_sha256"], "scripts/checked-plant",
                               "render", out / "results.json", "--ledger", ledger, "--status", status,
                               launcher=other / "bundle/scripts/helper-snapshot")
        self.assertNotEqual(refused.returncode, 0, "plant-producer-refusal")
        self.assertIn("helper bundle mismatch", refused.stderr)
        self.assertEqual((text_artifact(ledger), text_artifact(status)), previous, "plant-render-keeps-destinations")

    def test_partial_snapshot_context_is_refused(self):
        record = self.create()
        full = dict(HELPER_SNAPSHOT_PATH=str(self.snapshot), HELPER_SNAPSHOT_HASH=self.hash,
                    HELPER_BUNDLE_IDENTITY=json.dumps(record["helper_bundle"]))
        contexts = [{name: value} for name, value in full.items()]
        contexts.extend({**full, name: ""} for name in full)
        helpers = [(self.source / "scripts" / name, ["--help"])
                   for name in ("checked-gate", "checked-plant")]
        for plugin, names in {"review-pr-with-codex": ["review-scope", "codex-aspects"],
                              "review-anti-patterns": ["check-edit-worktree"]}.items():
            source = self.work / plugin
            shutil.copytree(ROOT / "plugins" / plugin, source)
            helpers.extend((source / "scripts" / name, [] if name == "check-edit-worktree" else ["--help"])
                           for name in names)
        repo = self.clean_repository()
        for helper, args in helpers:
            for context in contexts:
                with self.subTest(helper=helper.name, fields=sorted(context)):
                    command = [str(helper), *args]
                    if helper.name.startswith("checked-"):
                        command = [sys.executable, "-B", *command]
                    result = subprocess.run(command, cwd=repo, env={**self.env, **context},
                                            capture_output=True, text=True, timeout=60)
                    self.assertNotEqual(result.returncode, 0, "partial-context-refusal")

    def test_repository_identity_is_shared(self):
        _, captures = self.review_captures()
        first = captures["review-until-clean"]["scope"]
        second = captures["review-pr-with-codex"]["scope"]
        self.assertEqual(first["snapshot"], second["snapshot"], "repository-id-composition")
        self.assertNotEqual(first["helper_bundle"], second["helper_bundle"])

    def test_recursive_repository_identity_is_shared(self):
        repo = self.clean_repository()
        child = self.clean_repository("child-source")
        for args in (["-c", "protocol.file.allow=always", "submodule", "add", str(child), "child"],
                     ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "-c", "commit.gpgsign=false", "commit", "-q", "-am", "fixture submodule"]):
            result = subprocess.run(["git", "-c", "maintenance.auto=false", "-c", "gc.auto=0", "-C", str(repo), *args],
                                    env=self.env, capture_output=True, text=True, timeout=60)
            prerequisite(result.returncode == 0, result.stderr)
        _, captures = self.review_captures(repo)
        first = captures["review-until-clean"]["scope"]
        second = captures["review-pr-with-codex"]["scope"]
        self.assertTrue(first.get("submodules"), "recursive-scope-covered")
        self.assertEqual(first["snapshot"], second["snapshot"], "recursive-id-composition")

    def aspect_command(self, repo, capture, *args, env=None):
        record = capture["record"]
        return self.command("run", record["snapshot"], record["manifest_sha256"], "scripts/codex-aspects", *args,
                            launcher=capture["launcher"], cwd=repo, invocation_env=env)

    def producer_setup(self):
        repo, captures = self.review_captures()
        current = captures["review-pr-with-codex"]
        prerequisite(current["scope"]["snapshot"] == captures["review-until-clean"]["scope"]["snapshot"],
                     "equal repository identity setup")
        prerequisite(current["record"]["helper_bundle"] != captures["review-until-clean"]["record"]["helper_bundle"],
                     "distinct scope producer setup")
        reply = dict(aspect="code", reviewed=current["scope"]["snapshot"],
                     helper_bundle=current["record"]["helper_bundle"], findings=[], strengths=[], summary="Fixture review.")
        reply_path = self.work / "producer-reply.json"
        reply_path.write_text(json.dumps(reply))
        validated = self.aspect_command(repo, current, "validate", "--aspect", "code", "--scope", current["scope_path"], reply_path)
        prerequisite(validated.returncode == 0, "current producer validation control: " + validated.stdout + validated.stderr)
        status_path = self.work / "producer-status.json"
        status_path.write_text(validated.stdout)
        status = json_artifact(status_path, ["status", "aspect", "membership_paths"])
        prerequisite(status["status"] == "ok", "producer status control")
        results = self.work / "producer-results.json"
        statuses = self.work / "producer-statuses.json"
        results.write_text(json.dumps([reply]))
        statuses.write_text(json.dumps([status]))
        return dict(repo=repo, current=current, foreign=captures["review-until-clean"], reply=reply_path,
                    results=results, statuses=statuses, status=status)

    def producer_gate(self, fixture, before=None, after=None, finish=False):
        scope = fixture["current"]["scope_path"]
        prefix = ("finish", "--validation", "passed") if finish else ("gate",)
        return self.aspect_command(fixture["repo"], fixture["current"], *prefix,
                                   "--scope", scope if before is None else before,
                                   "--after", scope if after is None else after,
                                   "--results", fixture["results"], "--statuses", fixture["statuses"], "--aspect", "code")

    def scope_producer_case(self, command, side="scope"):
        fixture = self.producer_setup()
        current = fixture["current"]["scope_path"]
        foreign = fixture["foreign"]["scope_path"]
        executable = self.work / "scope-backend-bin"
        executable.mkdir()
        shutil.copy2(ROOT / "tests/fixtures/helper-snapshot-codex", executable / "codex")
        env = dict(self.env, PATH=str(executable) + os.pathsep + self.env["PATH"], SNAPSHOT_FIXTURE_REVIEW_MODE="1")
        prerequisite(shutil.which("codex", path=env["PATH"]) == str(executable / "codex"), "scope backend stub resolution")
        def invoke(scope, label):
            if command in ("gate", "finish"):
                return self.producer_gate(fixture, before=scope if side == "before" else None,
                                          after=scope if side == "after" else None, finish=command == "finish")
            if command == "changes":
                return self.aspect_command(fixture["repo"], fixture["current"], "changes",
                                           "--before", scope if side == "before" else current,
                                           "--after", scope if side == "after" else current)
            args = [command, "--aspect", "code", "--scope", scope]
            if command == "validate":
                args.append(fixture["reply"])
            elif command == "run":
                out = self.work / ("scope-run-" + label)
                out.mkdir()
                args.extend(["--out-dir", out, "--model", "gpt-6.1-sol", "--effort", "high", "--window", "872000"])
            return self.aspect_command(fixture["repo"], fixture["current"], *args, env=env)
        control = invoke(current, "current")
        prerequisite(control.returncode == 0, "same scope producer control: " + control.stdout + control.stderr)
        control_path = self.work / "scope-control.json"
        if command in ("gate", "finish", "changes"):
            control_path.write_text(control.stdout)
            key = {"gate": "eligible", "finish": "complete", "changes": "scope_changed"}[command]
            observed = json_artifact(control_path, [key])
            prerequisite(observed[key] is (command != "changes"), "same producer outcome control")
        elif command == "run":
            control_path.write_text(json.dumps(dict(statuses=json.loads(control.stdout))))
            observed = json_artifact(control_path, ["statuses"])
            prerequisite(all(row["status"] == "ok" for row in observed["statuses"]), "same producer run control")
        elif command == "prompt":
            prerequisite(fixture["current"]["scope"]["snapshot"] in control.stdout, "same producer prompt control")
        refused = invoke(foreign, "foreign")
        self.assertNotEqual(refused.returncode, 0, "scope-producer-refusal: " + command + "/" + side)
        self.assertIn("helper bundle mismatch", refused.stderr)

    def test_foreign_scope_validate_is_refused(self):
        self.scope_producer_case("validate", "scope")

    def test_foreign_scope_prompt_is_refused(self):
        self.scope_producer_case("prompt", "scope")

    def test_foreign_scope_run_is_refused(self):
        self.scope_producer_case("run", "scope")

    def test_foreign_scope_gate_before_is_refused(self):
        self.scope_producer_case("gate", "before")

    def test_foreign_scope_gate_after_is_refused(self):
        self.scope_producer_case("gate", "after")

    def test_foreign_scope_finish_before_is_refused(self):
        self.scope_producer_case("finish", "before")

    def test_foreign_scope_finish_after_is_refused(self):
        self.scope_producer_case("finish", "after")

    def test_foreign_scope_changes_before_is_refused(self):
        self.scope_producer_case("changes", "before")

    def test_foreign_scope_changes_after_is_refused(self):
        self.scope_producer_case("changes", "after")

    def test_status_records_include_producer(self):
        fixture = self.producer_setup()
        self.assertEqual(fixture["status"].get("helper_bundle"), fixture["current"]["record"]["helper_bundle"], "status-producer-record")

    def test_missing_status_producer_is_refused(self):
        fixture = self.producer_setup()
        valid = self.producer_gate(fixture)
        prerequisite(valid.returncode == 0, "gate control: " + valid.stderr)
        path = self.work / "producer-gate-control.json"
        path.write_text(valid.stdout)
        prerequisite(json_artifact(path, ["eligible"])["eligible"], "same status producer gate control")
        status = dict(fixture["status"])
        status.pop("helper_bundle", None)
        fixture["statuses"].write_text(json.dumps([status]))
        refused = self.producer_gate(fixture)
        prerequisite(refused.returncode == 0, "gate outcome record: " + refused.stderr)
        path.write_text(refused.stdout)
        result = json_artifact(path, ["eligible", "reason"])
        self.assertIs(result["eligible"], False, "missing-status-producer-refusal")
        self.assertIn("status names a different helper bundle", result["reason"])

    def test_foreign_status_producer_is_refused(self):
        fixture = self.producer_setup()
        source = self.work / "other-review-source"
        shutil.copytree(ROOT / "plugins/review-pr-with-codex", source)
        (source / "README.md").write_text(text_artifact(source / "README.md") + "\nOther complete producer.\n")
        snapshot = self.work / "other-review"
        created = self.command("create", source, snapshot)
        prerequisite(created.returncode == 0, created.stderr)
        record = creation_record(created.stdout)
        capture = dict(record=record, launcher=snapshot / "bundle/scripts/helper-snapshot")
        scope = self.command("run", snapshot, record["manifest_sha256"], "scripts/review-scope", "--base", "HEAD",
                             launcher=capture["launcher"], cwd=fixture["repo"])
        prerequisite(scope.returncode == 0, scope.stderr)
        scope_path = self.work / "other-review-scope.json"
        scope_path.write_text(scope.stdout)
        scope_value = json_artifact(scope_path, ["snapshot", "helper_bundle"])
        prerequisite(scope_value["snapshot"] == fixture["current"]["scope"]["snapshot"], "foreign status equal repository setup")
        reply = dict(aspect="code", reviewed=scope_value["snapshot"], helper_bundle=record["helper_bundle"],
                     findings=[], strengths=[], summary="Other fixture review.")
        reply_path = self.work / "other-review-reply.json"
        reply_path.write_text(json.dumps(reply))
        foreign = self.aspect_command(fixture["repo"], capture, "validate", "--aspect", "code", "--scope", scope_path, reply_path)
        prerequisite(foreign.returncode == 0, "foreign producer control: " + foreign.stdout + foreign.stderr)
        path = self.work / "other-review-status.json"
        path.write_text(foreign.stdout)
        status = json_artifact(path, ["status", "membership_paths"])
        prerequisite(status["status"] == "ok" and status.get("helper_bundle") == record["helper_bundle"], "foreign review complete control")
        prerequisite(status["membership_paths"] == fixture["status"]["membership_paths"], "foreign status equal membership setup")
        valid = self.producer_gate(fixture)
        prerequisite(valid.returncode == 0, "gate control: " + valid.stderr)
        gate_path = self.work / "foreign-status-gate.json"
        gate_path.write_text(valid.stdout)
        prerequisite(json_artifact(gate_path, ["eligible"])["eligible"], "same producer eligibility control")
        fixture["statuses"].write_text(json.dumps([status]))
        refused = self.producer_gate(fixture)
        prerequisite(refused.returncode == 0, "gate outcome record: " + refused.stderr)
        gate_path.write_text(refused.stdout)
        result = json_artifact(gate_path, ["eligible", "reason"])
        self.assertIs(result["eligible"], False, "foreign-status-producer-refusal")
        self.assertIn("status names a different helper bundle", result["reason"])

    def gate_producer_case(self, command):
        record = self.create()
        repo = self.clean_repository()
        manifest = self.work / "producer-gate.json"
        manifest.write_text(json.dumps(dict(checks=[dict(argv=[sys.executable, "-B", "-c", "pass"], inputs=["HEAD", "tree"])],
                                            action=[sys.executable, "-B", "-c", "pass"])))
        out = self.work / "producer-gate-out"
        produced = self.run_entry("scripts/checked-gate", "run", manifest, out, "--root", repo)
        prerequisite(produced.returncode == 0, "receipt producer setup: " + produced.stderr)
        receipt = json_artifact(out / "receipt.json", ["helper_bundle", "before", "success"])
        prerequisite(receipt["success"], "receipt producer setup success")
        prerequisite(receipt["helper_bundle"] == record["helper_bundle"], "receipt producer setup identity")
        args = [command, out / "receipt.json"]
        if command == "verify":
            args.extend(["--tree", receipt["before"]["tree"]])
        control = self.run_entry("scripts/checked-gate", *args)
        prerequisite(control.returncode == 0, "receipt same producer control: " + control.stderr)
        (self.source / "README.md").write_text(text_artifact(self.source / "README.md") + "\nAnother receipt producer.\n")
        other = self.work / "receipt-other"
        created = self.command("create", self.source, other)
        prerequisite(created.returncode == 0, created.stderr)
        identity = creation_record(created.stdout)
        refused = self.command("run", other, identity["manifest_sha256"], "scripts/checked-gate", *args,
                               launcher=other / "bundle/scripts/helper-snapshot")
        self.assertNotEqual(refused.returncode, 0, "gate-producer-refusal: " + command)
        self.assertIn("helper bundle mismatch", refused.stderr)

    def test_gate_render_producer_is_refused(self):
        self.gate_producer_case("render")

    def test_gate_verify_producer_is_refused(self):
        self.gate_producer_case("verify")

    def test_invocation_context_producer_is_refused(self):
        record = self.create()
        other = self.plugin_snapshot("review-until-clean")
        env = dict(self.env, HELPER_SNAPSHOT_PATH=str(self.snapshot), HELPER_SNAPSHOT_HASH=self.hash,
                   HELPER_BUNDLE_IDENTITY=json.dumps(record["helper_bundle"]))
        args = ("check", self.snapshot, self.hash, self.snapshot / "bundle/scripts/checked-gate")
        control = self.command(*args, launcher=self.launcher, invocation_env=env)
        prerequisite(control.returncode == 0, "context producer control: " + control.stderr)
        env["HELPER_BUNDLE_IDENTITY"] = json.dumps(other["helper_bundle"])
        refused = self.command(*args, launcher=self.launcher, invocation_env=env)
        self.assertNotEqual(refused.returncode, 0, "context-producer-refusal")
        self.assertIn("invocation helper bundle mismatch", refused.stderr)

    def test_backend_record_producer_is_refused(self):
        directory, nonce, _ = self.recorded_backend()
        control = self.command("allow-fallback", self.snapshot, self.hash, directory, nonce, "1", launcher=self.launcher)
        prerequisite(control.returncode == 0, "backend producer control: " + control.stderr)
        (self.source / "README.md").write_text(text_artifact(self.source / "README.md") + "\nAnother backend producer.\n")
        other = self.work / "backend-other"
        created = self.command("create", self.source, other)
        prerequisite(created.returncode == 0, created.stderr)
        identity = creation_record(created.stdout)
        refused = self.command("allow-fallback", other, identity["manifest_sha256"], directory, nonce, "1",
                               launcher=other / "bundle/scripts/helper-snapshot")
        self.assertNotEqual(refused.returncode, 0, "backend-producer-refusal")
        self.assertIn("invalid backend identity", refused.stderr)

    def test_legacy_direct_status_is_accepted(self):
        repo = self.clean_repository()
        scope = self.work / "legacy-status-scope.json"
        captured = subprocess.run([str(ROOT / "plugins/review-pr-with-codex/scripts/review-scope"), "--base", "HEAD"],
                                  cwd=repo, env=self.env, capture_output=True, text=True, timeout=120)
        prerequisite(captured.returncode == 0, captured.stderr)
        scope.write_text(captured.stdout)
        value = json_artifact(scope, ["snapshot", "helper_bundle"])
        reply = self.work / "legacy-status-reply.json"
        reply.write_text(json.dumps(dict(aspect="code", reviewed=value["snapshot"], findings=[], strengths=[], summary="Legacy fixture.")))
        helper = ROOT / "plugins/review-pr-with-codex/scripts/codex-aspects"
        validated = subprocess.run([str(helper), "validate", "--aspect", "code", "--scope", str(scope), str(reply)],
                                   cwd=repo, env=self.env, capture_output=True, text=True, timeout=120)
        prerequisite(validated.returncode == 0, validated.stdout + validated.stderr)
        path = self.work / "legacy-status.json"
        path.write_text(validated.stdout)
        status = json_artifact(path, ["status", "aspect", "membership_paths"])
        status.pop("helper_bundle", None)
        statuses = self.work / "legacy-statuses.json"
        statuses.write_text(json.dumps([status]))
        results = self.work / "legacy-status-results.json"
        results.write_text("[" + text_artifact(reply) + "]")
        gate = subprocess.run([str(helper), "gate", "--scope", str(scope), "--after", str(scope),
                               "--results", str(results), "--statuses", str(statuses), "--aspect", "code"],
                              cwd=repo, env=self.env, capture_output=True, text=True, timeout=120)
        prerequisite(gate.returncode == 0, gate.stderr)
        path.write_text(gate.stdout)
        self.assertIs(json_artifact(path, ["eligible"])["eligible"], True, "legacy-status-acceptance")
        cleanup = self.work / "legacy-cleanup"
        cleanup.mkdir()
        cleanup_statuses = []
        for angle in ("cleanup-reuse", "cleanup-simplification", "cleanup-efficiency", "cleanup-altitude"):
            output = cleanup / (angle + ".json")
            output.write_text(json.dumps(dict(aspect=angle, reviewed=value["snapshot"], findings=[], strengths=[], summary="Legacy cleanup.")))
            checked = subprocess.run([str(helper), "validate", "--aspect", angle, "--scope", str(scope), str(output)],
                                     cwd=repo, env=self.env, capture_output=True, text=True, timeout=120)
            prerequisite(checked.returncode == 0, checked.stdout + checked.stderr)
            status_file = self.work / (angle + "-legacy-status.json")
            status_file.write_text(checked.stdout)
            legacy_status = json_artifact(status_file, ["status", "aspect", "membership_paths"])
            legacy_status.pop("helper_bundle", None)
            cleanup_statuses.append(legacy_status)
        (cleanup / "statuses.json").write_text(json.dumps(cleanup_statuses))
        rendered = subprocess.run([str(helper), "prompt", "--aspect", "simplify", "--scope", str(scope), "--cleanup-dir", str(cleanup)],
                                  cwd=repo, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(rendered.returncode, 0, "legacy-cleanup-status-acceptance: " + rendered.stderr)
        self.assertIn("four independent read-only cleanup reviewers completed", rendered.stdout)

    def context_producer_case(self, field):
        record = self.create()
        other = self.plugin_snapshot("review-until-clean")
        env = dict(self.env, HELPER_SNAPSHOT_PATH=str(self.snapshot), HELPER_SNAPSHOT_HASH=self.hash,
                   HELPER_BUNDLE_IDENTITY=json.dumps(record["helper_bundle"]))
        args = ("check", self.snapshot, self.hash, self.snapshot / "bundle/scripts/checked-gate")
        control = self.command(*args, launcher=self.launcher, invocation_env=env)
        prerequisite(control.returncode == 0, "context control: " + control.stderr)
        if field == "path":
            duplicate = self.work / "context-copy"
            copied = self.command("create", self.source, duplicate)
            prerequisite(copied.returncode == 0, copied.stderr)
            env["HELPER_SNAPSHOT_PATH"] = str(duplicate)
        else:
            env["HELPER_SNAPSHOT_HASH"] = other["manifest_sha256"]
        refused = self.command(*args, launcher=self.launcher, invocation_env=env)
        self.assertNotEqual(refused.returncode, 0, "invocation-context-refusal: " + field)
        self.assertIn("invocation snapshot context mismatch", refused.stderr)

    def test_invocation_context_path_is_refused(self):
        self.context_producer_case("path")

    def test_invocation_context_hash_is_refused(self):
        self.context_producer_case("hash")

    def test_snapshot_producer_metadata_is_refused(self):
        self.create()
        control = self.command("verify", self.snapshot, self.hash, launcher=self.launcher)
        prerequisite(control.returncode == 0, "snapshot metadata control: " + control.stderr)
        path = self.snapshot / "manifest.json"
        original = text_artifact(path)
        for field in ("name", "version", "sha256"):
            with self.subTest(field=field):
                path.write_text(original)
                value = json_artifact(path, ["name", "version", "sha256", "files", "directories"])
                value[field] = "0" * 64 if field == "sha256" else "foreign"
                path.write_text(json.dumps(value))
                expected = hashlib.sha256(text_artifact(path).encode()).hexdigest()
                refused = self.command("verify", self.snapshot, expected, launcher=self.launcher)
                self.assertNotEqual(refused.returncode, 0, "snapshot-producer-metadata-refusal")
                self.assertIn("snapshot bundle hash mismatch" if field == "sha256" else "snapshot version mismatch", refused.stderr)

    def cleanup_producer_case(self, missing=False):
        fixture = self.producer_setup()
        angles = ("cleanup-reuse", "cleanup-simplification", "cleanup-efficiency", "cleanup-altitude")
        directory = self.work / "cleanup-producer"
        directory.mkdir()
        current_statuses = []
        for angle in angles:
            reply = directory / (angle + ".json")
            reply.write_text(json.dumps(dict(aspect=angle, reviewed=fixture["current"]["scope"]["snapshot"],
                                            helper_bundle=fixture["current"]["record"]["helper_bundle"],
                                            findings=[], strengths=[], summary="Cleanup fixture.")))
            observed = self.aspect_command(fixture["repo"], fixture["current"], "validate", "--aspect", angle,
                                           "--scope", fixture["current"]["scope_path"], reply)
            prerequisite(observed.returncode == 0, "cleanup current producer control: " + observed.stdout + observed.stderr)
            path = self.work / (angle + "-status.json")
            path.write_text(observed.stdout)
            current_statuses.append(json_artifact(path, ["status", "aspect", "membership_paths"]))
        statuses_path = directory / "statuses.json"
        statuses_path.write_text(json.dumps(current_statuses))
        def prompt():
            return self.aspect_command(fixture["repo"], fixture["current"], "prompt", "--aspect", "simplify",
                                       "--scope", fixture["current"]["scope_path"], "--cleanup-dir", directory)
        control = prompt()
        prerequisite(control.returncode == 0 and "four independent read-only cleanup reviewers completed" in control.stdout,
                     "cleanup render control: " + control.stdout + control.stderr)
        if missing:
            for status in current_statuses:
                status.pop("helper_bundle", None)
            statuses_path.write_text(json.dumps(current_statuses))
        else:
            source = self.work / "cleanup-foreign-source"
            shutil.copytree(ROOT / "plugins/review-pr-with-codex", source)
            (source / "README.md").write_text(text_artifact(source / "README.md") + "\nOther cleanup producer.\n")
            snapshot = self.work / "cleanup-foreign"
            created = self.command("create", source, snapshot)
            prerequisite(created.returncode == 0, created.stderr)
            record = creation_record(created.stdout)
            capture = dict(record=record, launcher=snapshot / "bundle/scripts/helper-snapshot")
            scope_result = self.command("run", snapshot, record["manifest_sha256"], "scripts/review-scope", "--base", "HEAD",
                                        launcher=capture["launcher"], cwd=fixture["repo"])
            prerequisite(scope_result.returncode == 0, scope_result.stderr)
            scope_path = self.work / "cleanup-foreign-scope.json"
            scope_path.write_text(scope_result.stdout)
            scope = json_artifact(scope_path, ["snapshot", "helper_bundle"])
            prerequisite(scope["snapshot"] == fixture["current"]["scope"]["snapshot"], "cleanup equal repository setup")
            foreign_statuses = []
            for angle in angles:
                reply = self.work / (angle + "-foreign.json")
                reply.write_text(json.dumps(dict(aspect=angle, reviewed=scope["snapshot"], helper_bundle=record["helper_bundle"],
                                                findings=[], strengths=[], summary="Other cleanup fixture.")))
                observed = self.aspect_command(fixture["repo"], capture, "validate", "--aspect", angle, "--scope", scope_path, reply)
                prerequisite(observed.returncode == 0, "cleanup foreign producer setup: " + observed.stdout + observed.stderr)
                path = self.work / (angle + "-foreign-status.json")
                path.write_text(observed.stdout)
                foreign_statuses.append(json_artifact(path, ["status", "aspect", "membership_paths"]))
            statuses_path.write_text(json.dumps(foreign_statuses))
        refused = prompt()
        self.assertNotEqual(refused.returncode, 0, "cleanup-status-producer-refusal")
        self.assertIn("cleanup status names a different helper bundle", refused.stderr)

    def test_missing_cleanup_status_producer_is_refused(self):
        self.cleanup_producer_case(missing=True)

    def test_foreign_cleanup_status_producer_is_refused(self):
        self.cleanup_producer_case()

    def test_result_provenance_is_independent(self):
        repo, captures = self.review_captures()
        other = captures["review-until-clean"]["scope"]["helper_bundle"]
        current = captures["review-pr-with-codex"]
        result_file = self.work / "aspect.json"
        reply = dict(aspect="code", reviewed=current["scope"]["snapshot"], findings=[],
                     strengths=[], summary="Complete empty-scope fixture review.")

        def validate():
            record = current["record"]
            return self.command("run", record["snapshot"], record["manifest_sha256"],
                                "scripts/codex-aspects", "validate", "--aspect", "code", "--scope",
                                current["scope_path"], result_file, launcher=current["launcher"], cwd=repo)

        result_file.write_text(json.dumps(reply))
        missing = validate()
        self.assertNotEqual(missing.returncode, 0, "missing-result-provenance")
        self.assertIn("the output has no helper_bundle provenance", missing.stdout)
        reply["helper_bundle"] = other
        result_file.write_text(json.dumps(reply))
        wrong = validate()
        self.assertNotEqual(wrong.returncode, 0, "different-result-producer")
        self.assertIn("the output names a different helper bundle", wrong.stdout)
        reply["helper_bundle"] = current["record"]["helper_bundle"]
        result_file.write_text(json.dumps(reply))
        valid = validate()
        self.assertEqual(valid.returncode, 0, "same-result-producer: " + valid.stdout + valid.stderr)

        status_file = self.work / "validated-status.json"
        status_file.write_text(valid.stdout)
        status = json_artifact(status_file, ["status", "aspect", "membership_paths"])
        statuses = self.work / "statuses.json"
        statuses.write_text(json.dumps([status]))
        results = self.work / "results.json"
        record = current["record"]

        def eligibility():
            results.write_text(json.dumps([reply]))
            gate = self.command("run", record["snapshot"], record["manifest_sha256"],
                                "scripts/codex-aspects", "gate", "--scope", current["scope_path"],
                                "--after", current["scope_path"], "--results", results, "--statuses", statuses,
                                "--aspect", "code", launcher=current["launcher"], cwd=repo)
            self.assertEqual(gate.returncode, 0, gate.stdout + gate.stderr)
            gate_file = self.work / "eligibility.json"
            gate_file.write_text(gate.stdout)
            return json_artifact(gate_file, ["eligible", "reason", "membership_paths"])

        self.assertIs(eligibility()["eligible"], True, "same-producer-gate")
        reply["helper_bundle"] = other
        self.assertIs(eligibility()["eligible"], False, "gate-result-producer-refusal")
        reply.pop("helper_bundle")
        self.assertIs(eligibility()["eligible"], False, "gate-missing-result-provenance")

        # Check compatibility with replies from direct captures.
        raw_scope = self.work / "raw-scope.json"
        raw = subprocess.run([str(ROOT / "plugins/review-pr-with-codex/scripts/review-scope"), "--base", "HEAD"],
                             cwd=repo, env=self.env, capture_output=True, text=True, timeout=60)
        prerequisite(raw.returncode == 0, raw.stderr)
        raw_scope.write_text(raw.stdout)
        captured = json_artifact(raw_scope, ["snapshot", "helper_bundle"])
        reply["reviewed"] = captured["snapshot"]
        result_file.write_text(json.dumps(reply))
        legacy = subprocess.run([str(ROOT / "plugins/review-pr-with-codex/scripts/codex-aspects"), "validate",
                                 "--aspect", "code", "--scope", str(raw_scope), str(result_file)],
                                cwd=repo, env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(legacy.returncode, 0, "legacy-direct-reply: " + legacy.stdout + legacy.stderr)

    def test_unbundled_aspects_are_refused(self):
        record = self.plugin_snapshot("review-pr-with-codex")
        outside = self.work / "outside-aspects"
        shutil.copytree(ROOT / "plugins/review-pr-with-codex/skills/review-pr-with-codex/references/aspects", outside)
        env = dict(self.env, CODEX_ASPECTS_DIR=str(outside))
        result = self.command("run", record["snapshot"], record["manifest_sha256"],
                              "scripts/codex-aspects", "--help", invocation_env=env,
                              launcher=Path(record["snapshot"]) / "bundle/scripts/helper-snapshot")
        self.assertNotEqual(result.returncode, 0, "unbundled-aspects-refusal")
        self.assertIn("aspect references are outside the verified snapshot bundle", result.stderr)

    def test_fixture_launcher_clears_context(self):
        self.create()
        script = ('source "$1"\n'
                  '[[ -z "${HELPER_SNAPSHOT_PATH+x}" && -z "${HELPER_SNAPSHOT_HASH+x}" '
                  '&& -z "${HELPER_BUNDLE_IDENTITY+x}" ]]\n')
        result = self.command("exec", self.snapshot, self.hash, "bash", "-euo", "pipefail", "-c", script,
                              "_", ROOT / "bin/lib/git-environment.bash", launcher=self.launcher)
        self.assertEqual(result.returncode, 0, "fixture-context-reset: " + result.stderr)

    def test_consumer_bundles_survive_deleted_cache(self):
        entries = {
            "plant-defects": ["checked-plant", "checked-gate"],
            "review-pr-with-codex": ["review-scope", "codex-aspects"],
            "review-until-clean": ["review-scope"],
            "review-anti-patterns": ["check-edit-worktree"], "trim-comments": [], "trim-text": [],
        }
        for name, helpers in entries.items():
            with self.subTest(plugin=name):
                source = self.work / (name + "-cache")
                snapshot = self.work / name
                shutil.copytree(ROOT / "plugins" / name, source)
                created = self.command("create", source, snapshot)
                prerequisite(created.returncode == 0, created.stderr)
                record = creation_record(created.stdout)
                shutil.rmtree(source)
                launcher = snapshot / "bundle/scripts/helper-snapshot"
                for helper in helpers:
                    args = [] if helper == "check-edit-worktree" else ["--help"]
                    cwd = self.clean_repository() if helper == "check-edit-worktree" else None
                    result = self.command("run", snapshot, record["manifest_sha256"],
                                          "scripts/" + helper, *args, launcher=launcher, cwd=cwd)
                    self.assertEqual(result.returncode, 0, f"{name}/{helper}: {result.stderr}")
                result = self.command("exec", snapshot, record["manifest_sha256"], sys.executable,
                                      "-c", "import os; print(os.environ['HELPER_BUNDLE_IDENTITY'])", launcher=launcher)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(identity_record(result.stdout)["name"], name)

    def release_during_run(self, replace):
        record = self.create()
        repo = self.clean_repository()
        ready, release = self.work / "ready", self.work / "release"
        check = ("from pathlib import Path; import time; "
                 f"Path({str(ready)!r}).write_text('ready'); "
                 f"deadline=time.monotonic()+60\nwhile not Path({str(release)!r}).is_file():\n"
                 " if time.monotonic()>deadline: raise SystemExit('release handshake timed out')\n time.sleep(0.02)\n")
        manifest = self.work / "gate.json"
        manifest.write_text(json.dumps(dict(checks=[dict(argv=[sys.executable, "-c", check],
                                                        inputs=["HEAD", "tree"], timeout=90)],
                                            action=[sys.executable, "-c", "print('action ran')"])))
        out = self.work / "gate"
        process = subprocess.Popen([sys.executable, "-B", str(self.launcher), "run", str(self.snapshot), self.hash,
                                    "scripts/checked-gate", "run", str(manifest), str(out), "--root", str(repo)],
                                   env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 90
            while not ready.is_file() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            if not ready.is_file():
                release.write_text("release")
                stdout, stderr = process.communicate(timeout=120)
                raise RuntimeError("release-handshake-ready: " + stdout + stderr)
            prerequisite(text_artifact(ready) == "ready", "release handshake contents")
            shutil.rmtree(self.source)
            if replace:
                shutil.copytree(ROOT / "plugins/plant-defects", self.source)
                (self.source / "scripts/checked-gate").write_text("raise SystemExit('replacement bundle')\n")
            release.write_text("release")
            stdout, stderr = process.communicate(timeout=120)
            self.assertEqual(process.returncode, 0, "release-survival: " + stdout + stderr)
            receipt = json_artifact(out / "receipt.json", ["helper_bundle", "success", "before"])
            self.assertTrue(receipt["success"])
            self.assertEqual(receipt["helper_bundle"], record["helper_bundle"])
            rendered = self.run_entry("scripts/checked-gate", "render", out / "receipt.json")
            self.assertEqual(rendered.returncode, 0, "release-survival: " + rendered.stderr)
            verified = self.run_entry("scripts/checked-gate", "verify", out / "receipt.json",
                                      "--tree", receipt["before"]["tree"])
            self.assertEqual(verified.returncode, 0, "release-survival: " + verified.stderr)
            other = self.work / "other-cache"
            shutil.copytree(ROOT / "plugins/plant-defects", other)
            (other / "README.md").write_text("a different complete bundle\n")
            other_snapshot = self.work / "other-snapshot"
            created = self.command("create", other, other_snapshot)
            prerequisite(created.returncode == 0, created.stderr)
            other_record = creation_record(created.stdout)
            refused = self.command("run", other_snapshot, other_record["manifest_sha256"],
                                   "scripts/checked-gate", "render", out / "receipt.json",
                                   launcher=other_snapshot / "bundle/scripts/helper-snapshot")
            self.assertNotEqual(refused.returncode, 0, "different-bundle-refusal")
            self.assertIn("helper bundle mismatch", refused.stderr)
        finally:
            release.write_text("release")
            if process.poll() is None:
                process.terminate()
            process.communicate(timeout=120)

    def test_fixture_phase_failures_are_refused(self):
        from helper_snapshot_judge_test import JudgeTests
        output = io.StringIO()
        result = unittest.TextTestRunner(stream=output).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(JudgeTests))
        self.assertTrue(result.wasSuccessful(), "fixture-phase-refusal: " + output.getvalue())

    def test_release_during_run_deletes_cache(self):
        self.release_during_run(replace=False)

    def test_release_during_run_replaces_cache(self):
        self.release_during_run(replace=True)


if __name__ == "__main__":
    if (os.environ.get("GIT_CONFIG_GLOBAL") != os.devnull
            or os.environ.get("GIT_CONFIG_SYSTEM") != os.devnull
            or os.environ.get("GIT_CONFIG_NOSYSTEM") != "1"):
        print("SETUP verdict: source bin/lib/git-environment.bash before running snapshot fixtures")
        raise SystemExit(2)
    if len(sys.argv) == 3 and sys.argv[1] == "--case" and sys.argv[2] in unittest.defaultTestLoader.getTestCaseNames(HelperSnapshotTests):
        suite = unittest.TestSuite([HelperSnapshotTests(sys.argv[2])])
    elif sys.argv[1:] == ["--resume"]:
        selected = ("test_conditional_source_is_refused", "test_loaded_library_returns_on_refusal",
                    "test_documented_refusal_is_terminal", "test_plant_producer_mismatch_is_refused",
                    "test_release_during_run_deletes_cache", "test_release_during_run_replaces_cache",
                    "test_tampered_snapshot_is_refused", "test_tampered_mode_is_refused",
                    "test_valid_snapshot_context_is_accepted", "test_partial_snapshot_context_is_refused")
        suite = unittest.TestSuite(HelperSnapshotTests(name) for name in selected)
    elif sys.argv[1:]:
        raise SystemExit("unknown snapshot test selection")
    else:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(HelperSnapshotTests)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    for test, detail in result.failures:
        case = getattr(test, "test_case", test)
        print("ASSERTION verdict: " + case.id().rsplit(".", 1)[-1] + ": fail")
    if result.errors:
        print("SETUP verdict: error")
        raise SystemExit(2)
    if result.wasSuccessful():
        print("ASSERTION verdict: helper-snapshots: pass")
    raise SystemExit(0 if result.wasSuccessful() else 1)
