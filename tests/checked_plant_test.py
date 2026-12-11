"""Behavior and restart checks for the bundled plant runner, run by Scrut."""

import contextlib
import ast
import copy
import difflib
import errno
import importlib.machinery
import importlib.util
import io
import json
import os
import shlex
import signal
import shutil
import stat
import time
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from checked_manifest_discovery import discover_manifests
from checked_test_diagnostics import restart_diagnostic


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
RUNNER = Path(os.environ["CHECKED_PLANT_BIN"])
DETACHED = Path(os.environ["CHECKED_PLANT_DETACHED_BIN"])
sys.path.insert(0, str(RUNNER.parent))
import checked_core as core
CORE = Path(core.__file__)
GATE = RUNNER.with_name("checked-gate")
BUDGETS = Path(os.environ.get("CHECKED_TIMEOUT_BUDGETS", Path(__file__).parent / "data/checked-timeout-budgets.json"))
TEST_HANG_BACKSTOP = 30
SYMLINK_ACCEPTED = "runner fingerprinted a symlinked input"
SETUP_ATTEMPT = (
    'attempt="${CHECKED_PLANT_MARKERS}/baseline"\n'
    'if [[ -d "${attempt}" ]]; then\n'
    '  attempt="${CHECKED_PLANT_MARKERS}/restore"\n'
    'fi\n'
    'mkdir -- "${attempt}"\n'
)

loader = importlib.machinery.SourceFileLoader("checked_plant", str(RUNNER))
spec = importlib.util.spec_from_loader(loader.name, loader)
runner = importlib.util.module_from_spec(spec)
loader.exec_module(runner)


SUPPLEMENTAL_DETECTORS = {
    "hardlink-protection": ["test_absent_record_aliases_and_refusal_cleanup"],
    "bounded-capture": ["test_closed_stdio_parent_timeout_writes_failure"],
    "recheck-cause": ["test_inspection_failure_retains_subprocess_diagnostics", "test_failure_recording_is_centralized"],
    "manifest-empty": ["test_unnormalized_inputs_refuse_before_materialization"],
}


def guard_methods(name, marker):
    return [marker.removeprefix("FAIL: "), *SUPPLEMENTAL_DETECTORS.get(name, [])]


class RunnerTests(unittest.TestCase):
    @property
    def deadline(self):
        return core.deadline_after(TEST_HANG_BACKSTOP)

    @property
    def mock_deadline(self):
        return core.deadline_after(3)

    def setUp(self):
        self.runtime = self.enterContext(core.root_supervision())
        self.temporary = tempfile.TemporaryDirectory(prefix="checked-plant-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.subject = self.root / "subject.txt"
        self.subject.write_text("valid\n")
        (self.root / "check.sh").write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\n'
            'if [[ "$(cat subject.txt)" == valid ]]; then\n'
            '  echo "one check ran: OK"\nelse\n'
            '  echo "one check ran: ASSERT subject valid" >&2\n  exit 1\nfi\n'
        )
        (self.root / "setup.sh").write_text('test -f subject.txt\n')
        self.patch = self.root / "invalid.patch"
        self.patch.write_text(self.patch_for("subject.txt", "valid\n", "wrong\n"))
        self.manifest = dict(
            inputs=["subject.txt", "check.sh", "setup.sh", "invalid.patch"],
            check="check.sh", setup="setup.sh", timeout=10,
            green=dict(exit_code=0, contains=["one check ran: OK"], excludes=["SKIP", "ERROR"]),
            variants=[dict(name="subject-valid", patch="invalid.patch",
                           red=dict(exit_code=1, contains=["one check ran: ASSERT subject valid"], excludes=["ERROR", "SKIP"]))],
        )
        self.path = self.root / "plants.json"
        self.ledger = self.root / "ledger.md"
        self.status = self.root / "status.md"
        self.ledger.write_text("# Existing ledger\n")
        self.status.write_text("existing status\n")
        self.count = 0

    @staticmethod
    def patch_for(name, before, after):
        return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                            fromfile="a/" + name, tofile="b/" + name))

    def execute(self):
        self.path.write_text(json.dumps(self.manifest))
        self.count += 1
        self.out = self.root / f"run-{self.count}"
        with contextlib.redirect_stdout(io.StringIO()):
            self.code = runner.run(self.path, self.out)
        self.result = json.loads((self.out / "results.json").read_text())
        return self.result

    def render(self, value=None):
        if value is not None:
            (self.out / "results.json").write_text(json.dumps(value))
        with contextlib.redirect_stdout(io.StringIO()):
            return runner.render(self.out / "results.json", self.ledger, self.status)

    def refused(self, value=None):
        before = (self.ledger.read_bytes(), self.status.read_bytes())
        with self.assertRaises((ValueError, KeyError, TypeError)) as refused:
            self.render(value)
        self.assertEqual(before, (self.ledger.read_bytes(), self.status.read_bytes()))
        return str(refused.exception)

    def test_real_plants_red_restore_green(self):
        second = copy.deepcopy(self.manifest["variants"][0])
        second["name"] = "second-assertion"
        second["patch"] = "second.patch"
        self.manifest["variants"][0]["red"]["contains"].append("ASSERT")
        second["red"]["contains"] = ["ASSERT", "two checks ran: ASSERT another subject"]
        self.manifest["inputs"].append(second["patch"])
        (self.root / second["patch"]).write_text(self.patch_for("subject.txt", "valid\n", "second\n"))
        check = self.root / "check.sh"
        script = check.read_text().replace('if [[ "$(cat subject.txt)" == valid ]]',
                                           'subject="$(cat subject.txt)"\nif [[ "${subject}" == valid ]]')
        check.write_text(script.replace("else\n", 'elif [[ "${subject}" == second ]]; then\n'
                                        '  echo "two checks ran: ASSERT another subject" >&2\n  exit 1\nelse\n'))
        self.manifest["variants"].append(second)
        result = self.execute()
        self.assertEqual(self.code, 0)
        self.assertTrue(result["success"])
        self.assertEqual([r["status"] for r in result["results"]], ["red", "red"])
        for row in result["results"]:
            self.assertEqual([row[p]["exit_code"] for p in ("baseline", "red", "green")], [0, 1, 0])
            self.assertTrue(row["restored"] and row["green_passed"])
        self.assertEqual(self.subject.read_text(), "valid\n")
        self.assertEqual(set(result["inputs"]), {"manifest", "runner", *self.manifest["inputs"]})
        self.assertEqual(self.render(), 0)
        self.assertIn("subject-valid: named assertion reached; red exit 1; restored; green exit 0.", self.ledger.read_text())
        self.assertIn("Verification from JSON:", self.status.read_text())
        self.render()
        self.assertEqual(self.ledger.read_text().count(runner.BEGIN), 1)

    def test_git_budget_and_execution_plan(self):
        default = runner.execution_plan(dict(timeout=13))
        self.assertEqual([step["timeout"] for step in default if step["kind"] == "git"], [13, 13, 13])
        self.assertEqual([step["name"] for step in default if step["kind"] == "git"],
                         ["git_init", "git_validate", "git_apply"])
        for value in (0, -1, True, float("nan"), float("inf"), "1"):
            invalid = dict(self.manifest, git_timeout=value)
            with self.subTest(value=repr(value)), self.assertRaisesRegex(ValueError, "git_timeout"):
                runner.validate_manifest(invalid)
        stub = self.root / "git-bin" / "git"
        stub.parent.mkdir()
        source = Path(os.environ.get("CHECKED_GIT_DELAY_BIN", Path(__file__).parent / "fixtures/checked-git-delay"))
        stub.write_bytes(source.read_bytes())
        stub.chmod(0o755)
        real_git = shutil.which("git")
        path = str(stub.parent) + os.pathsep + os.environ["PATH"]
        self.assertEqual(shutil.which("git", path=path), str(stub), "Git must resolve to its fixture")
        ready = self.root / "git-ready"
        fixture_env = dict(CHECKED_GIT_STUB=str(stub.resolve()), CHECKED_REAL_GIT=real_git,
                           CHECKED_GIT_DELAY="0", CHECKED_GIT_FIXTURE_ROOT=str(ROOT),
                           CHECKED_GIT_READY_FILE=str(ready))
        rejected = core.command([str(stub), "--version"], self.root, TEST_HANG_BACKSTOP, git_boundary=True,
                                env_overrides=dict(fixture_env, PATH=os.environ["PATH"]))
        self.assertEqual(rejected["exit_code"], 1, "fixture accepted a foreign Git PATH")
        self.assertIn("Git fixture requires its own stub PATH", rejected["stderr"])
        self.assertFalse(ready.exists(), "rejected fixture wrote readiness")
        probe = core.command(["git", "--version"], self.root, TEST_HANG_BACKSTOP, git_boundary=True,
                             env_overrides=dict(fixture_env, PATH=path))
        self.assertTrue(core.valid_step(probe), "Git fixture positive control was not supervised")
        self.assertEqual(probe["exit_code"], 0, "Git fixture rejected its own PATH alias")
        self.assertTrue(probe["stdout"].startswith("git version "), "Git fixture did not invoke Git")
        self.assertTrue(ready.exists(), "Git fixture positive control did not arm")
        ready.unlink()
        self.manifest["timeout"], self.manifest["git_timeout"] = 10, 3
        with mock.patch.dict(os.environ, dict(fixture_env, PATH=path, CHECKED_GIT_DELAY="5")):
            result = self.execute()
        self.assertTrue(ready.exists(), "Git timeout detector was not armed")
        self.assertEqual(self.code, 1, "Git step ignored git_timeout")
        self.assertEqual(result["results"][0]["status"], "setup-error")
        self.assertIn("'timed_out': True", result["results"][0]["reason"])
        descendants = self.runtime.descendants()
        observations = [row for scope, row in self.runtime.states().items() if scope in descendants
                        and (row.get("step") or {}).get("kind") == "git"]
        self.assertTrue(observations)
        self.assertTrue(all(row["requested"] == self.manifest["git_timeout"] for row in observations))
        self.assertTrue(all(core.classify_leader(row.get("leader"), row.get("leader")) == "survivor"
                            for row in observations), "spawn did not record leader identity")

    def test_broken_variant_blocks_records_and_marks_unrun(self):
        self.patch.write_text("not a patch\n")
        self.manifest["variants"].append(dict(name="never-ran", patch=self.patch.name,
                                              red=dict(exit_code=1, contains=["other assertion"])))
        result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertEqual([r["status"] for r in result["results"]], ["setup-error", "unrun"])
        self.assertIn("step failed", result["results"][0]["reason"])
        self.assertFalse(result["success"])
        self.refused()

    def test_neighbouring_assertion_evidence_refused(self):
        evidence = "one check ran: ASSERT subject valid"
        first = self.manifest["variants"][0]
        first["red"]["contains"] = [evidence, "LEFT"]
        check = self.root / "check.sh"
        check.write_text(check.read_text().replace(evidence, evidence + " LEFT"))
        self.manifest["variants"] += [
            dict(name="left", patch=self.patch.name, red=dict(exit_code=1, contains=["LEFT", "left assertion"])),
            dict(name="right", patch=self.patch.name, red=dict(exit_code=1, contains=[evidence, "right assertion"])),
        ]
        result = self.execute()
        self.assertIn("unique", result["reason"])
        for name in ("subject-valid", "left", "right"):
            self.assertIn(name, result["reason"])
        self.assertNotIn("baseline", result["results"][0])
        self.refused()

    def test_subset_assertion_evidence_refused(self):
        first = self.manifest["variants"][0]
        second = copy.deepcopy(first)
        second["name"] = "superset"
        second["red"]["contains"].append("additional assertion evidence")
        self.manifest["variants"].append(second)
        result = self.execute()
        self.assertIn("unique", result["reason"])
        self.assertIn("subject-valid", result["reason"])
        self.assertIn("superset", result["reason"])
        self.assertNotIn("baseline", result["results"][0])
        self.refused()

    def run_node_check(self, node, output):
        self.manifest["variants"][0]["red"] = dict(
            exit_code=1, node=node, contains=["subject assertion marker"])
        (self.root / "check.sh").write_text(
            'if [[ "$(cat subject.txt)" == valid ]]; then\n'
            '  echo "one check ran: OK"\nelse\n'
            "  printf '%s\\n' " + shlex.quote(output) + " >&2\n  exit 1\nfi\n")
        return self.execute()

    def test_node_crash_before_assertion_refused(self):
        node = "test_subject (test_check.SubjectTests.test_subject)"
        result = self.run_node_check(node, f"""
======================================================================
ERROR: {node}
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_check.py", line 10, in test_subject
    raise RuntimeError("subject assertion marker")
RuntimeError: subject assertion marker

----------------------------------------------------------------------
Ran 1 test in 0.001s

FAILED (errors=1)
""")
        self.assertEqual(self.code, 1, result)
        self.assertTrue(result["results"][0]["green_passed"])
        self.refused()

    def test_other_parameter_supplies_assertion_evidence(self):
        output = """
=================================== FAILURES ===================================
_____________________________ test_subject[first] ______________________________
tests/test_check.py:10: in test_subject
    raise RuntimeError("before assertion")
E   RuntimeError: before assertion
____________________________ test_subject[second] ______________________________
tests/test_check.py:11: in test_subject
    assert False, "subject assertion marker"
E   AssertionError: subject assertion marker
=========================== short test summary info ============================
FAILED tests/test_check.py::test_subject[first] - RuntimeError: before assertion
FAILED tests/test_check.py::test_subject[second] - AssertionError: subject assertion marker
============================== 2 failed in 0.01s ===============================
"""
        first = "tests/test_check.py::test_subject[first]"
        for report in (output, output.replace("RuntimeError", "AssertionError")):
            result = self.run_node_check(first, report)
            self.assertEqual(self.code, 1, result)
            self.assertTrue(result["results"][0]["green_passed"])
            self.refused()
        self.manifest["variants"].append(dict(
            name="neighbour", patch=self.patch.name,
            red=dict(exit_code=1, contains=["before assertion", "other assertion marker"])))
        self.manifest["variants"][0]["red"]["contains"].append("before assertion")
        result = self.execute()
        self.assertEqual(self.code, 1, result)
        self.assertEqual([row["status"] for row in result["results"]], ["setup-error", "unrun"])
        self.manifest["variants"].pop()
        result = self.run_node_check("tests/test_check.py::test_subject[second]", output)
        self.assertEqual(self.code, 0, result)
        self.assertEqual(self.render(), 0)

    def test_node_assertion_credited_and_rechecked_on_render(self):
        node = "test_subject (test_check.SubjectTests.test_subject) (case='second')"
        result = self.run_node_check(node, f"""
======================================================================
FAIL: {node}
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_check.py", line 12, in test_subject
    self.assertTrue(False, message)
AssertionError: subject assertion marker

----------------------------------------------------------------------
Ran 1 test in 0.001s

FAILED (failures=1)
""")
        self.assertEqual(self.code, 0, result)
        self.assertEqual(result["results"][0]["status"], "red")
        self.assertTrue(result["results"][0]["green_passed"])
        self.assertEqual(self.render(), 0)
        result["results"][0]["red"]["stderr"] = result["results"][0]["red"]["stderr"].replace(
            "FAIL:", "ERROR:", 1)
        self.assertIn("missing check evidence: red", self.refused(result))

    def test_pytest_capture_cannot_supply_assertion_marker(self):
        result = self.run_node_check("tests/test_check.py::test_subject", """
=================================== FAILURES ===================================
_________________________________ test_subject _________________________________
tests/test_check.py:10: in test_subject
    assert False
E   assert False
----------------------------- Captured stdout call -----------------------------
subject assertion marker
=========================== short test summary info ============================
FAILED tests/test_check.py::test_subject - assert False
""")
        self.assertEqual(self.code, 1, result)
        self.refused()

    def test_pytest_same_heading_uses_exact_node_and_bare_summary(self):
        output = """
=================================== FAILURES ===================================
_ test_subject _
first/test_check.py:10: in test_subject
    raise RuntimeError("before assertion")
E   RuntimeError: before assertion
_ test_subject _
second/test_check.py:10: in test_subject
    assert False, message
E   AssertionError: subject assertion marker
=========================== short test summary info ============================
FAILED first/test_check.py::test_subject
FAILED second/test_check.py::test_subject
"""
        first, second = "first/test_check.py::test_subject", "second/test_check.py::test_subject"
        result = self.run_node_check(first, output)
        self.assertEqual(self.code, 1, result)
        self.refused()
        result = self.run_node_check(second, output)
        self.assertEqual(self.code, 0, result)
        self.assertEqual(self.render(), 0)
        summary_start = output.index("\n=========================== short test summary info")
        result = self.run_node_check(second, output + output[summary_start:])
        self.assertEqual(self.code, 1, result)

    def test_unique_marker_cannot_span_output_streams(self):
        (self.root / "check.sh").write_text(
            'if [[ "$(cat subject.txt)" == valid ]]; then\n'
            '  echo "one check ran: OK"\nelse\n'
            '  printf "one check ran: "\n  echo "ASSERT subject valid" >&2\n  exit 1\nfi\n')
        result = self.execute()
        self.assertEqual(self.code, 1, result)
        self.refused()

    def test_strict_setup_and_cause(self):
        for source in ('false\necho "unchecked success"\n', 'false | true\necho "unchecked success"\n', 'echo "${MISSING_PLANT_VARIABLE:?missing}"\n'):
            with self.subTest(source=source):
                (self.root / "setup.sh").write_text(source)
                result = self.execute()
                row = result["results"][0]
                self.assertEqual(self.code, 1)
                self.assertEqual(row["status"], "setup-error")
                self.assertIn("baseline setup failed", row["reason"])
                self.assertIn("restore:", row["reason"])
                self.assertNotIn("unchecked success", row["baseline_setup"]["stdout"])
                self.refused()

    def test_missing_input_fingerprints_and_outcome(self):
        self.subject.unlink()
        result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertIsNone(result["inputs"]["subject.txt"])
        self.assertEqual(set(result["inputs"]), {"manifest", "runner", *self.manifest["inputs"]})
        self.assertEqual(result["results"][0]["status"], "setup-error")
        self.assertIn("missing/unreadable input subject.txt", result["reason"])
        self.refused()

    def test_unexpected_pass_and_unrelated_error_are_failures(self):
        for after in ('echo "one check ran: OK"\n', 'echo "ERROR unrelated" >&2\nexit 1\n'):
            with self.subTest(after=after):
                self.patch.write_text(self.patch_for("check.sh", (self.root / "check.sh").read_text(), after))
                result = self.execute()
                self.assertEqual(self.code, 1)
                self.assertEqual(result["results"][0]["status"], "setup-error")
                self.assertIn("named assertion", result["results"][0]["reason"])
                self.refused()

    def test_failed_restore_preserves_original_failure(self):
        original = runner.materialize
        calls = 0

        def fail_restore(*args):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("restore cause retained")
            return original(*args)

        self.patch.write_text("broken patch\n")
        with mock.patch.object(runner, "materialize", side_effect=fail_restore):
            result = self.execute()
        row = result["results"][0]
        self.assertEqual(self.code, 1)
        self.assertIn("step failed", row["reason"])
        self.assertIn("restore cause retained", row["reason"])
        self.assertEqual(row["status"], "setup-error")
        self.refused()

    def test_restored_check_error_preserves_cause(self):
        original = runner.check

        def fail_green(root, manifest, row, phase, plan):
            if phase == "green":
                raise OSError("restored check cause")
            return original(root, manifest, row, phase, plan)

        with mock.patch.object(runner, "check", side_effect=fail_green):
            result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertIn("restored check cause", result["results"][0]["reason"])
        self.refused()

    def test_render_rejects_incomplete_or_failed_rows(self):
        good = self.execute()
        for key in ("complete", "success", "inputs_unchanged"):
            bad = copy.deepcopy(good)
            bad[key] = False
            self.refused(bad)
        for key, replacement in (("status", "unrun"), ("restored", False), ("green_passed", False)):
            bad = copy.deepcopy(good)
            bad["results"][0][key] = replacement
            self.refused(bad)
        for phase in ("baseline", "red", "green", "red_setup"):
            bad = copy.deepcopy(good)
            del bad["results"][0][phase]
            self.refused(bad)
        for phase in ("baseline", "red", "green", "baseline_setup", "red_setup", "green_setup"):
            for flag, corrupt in (("timed_out", True), ("reaped", False), ("output_truncated", True),
                                  ("capture_error", "capture failure"), ("remaining_pids", [123]),
                                  ("cleanup_error", "cleanup failure")):
                with self.subTest(phase=phase, flag=flag):
                    bad = copy.deepcopy(good)
                    bad["results"][0][phase][flag] = corrupt
                    self.refused(bad)
                    del bad["results"][0][phase][flag]
                    self.refused(bad)
            if phase.endswith("_setup"):
                bad = copy.deepcopy(good)
                bad["results"][0][phase]["exit_code"] = 2
                self.refused(bad)
        bad = copy.deepcopy(good)
        bad["results"] = []
        self.refused(bad)
        bad = copy.deepcopy(good)
        bad["results"][0]["red"]["stdout"] = "SKIP"
        bad["results"][0]["red"]["stderr"] = ""
        self.refused(bad)

    def test_stale_inputs_refused(self):
        self.execute()
        for name in self.manifest["inputs"] + ["plants.json"]:
            with self.subTest(name=name):
                path = self.root / name
                before = path.read_bytes()
                path.write_bytes(before + b"\n")
                self.refused()
                path.write_bytes(before)

    def test_input_change_during_run_fails(self):
        original = runner.run_variant

        def mutate(*args):
            original(*args)
            self.subject.write_text("concurrent edit\n")

        with mock.patch.object(runner, "run_variant", side_effect=mutate):
            result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertFalse(result["inputs_unchanged"])
        self.assertIn("inputs changed", result["reason"])
        self.refused()

    def test_cli_missing_manifest_writes_failed_json(self):
        proc = subprocess.run([sys.executable, str(RUNNER), "run", str(self.path), str(self.root / "missing")],
                              text=True, capture_output=True, timeout=core.remaining(self.deadline, "test subprocess"))
        self.assertEqual(proc.returncode, 1, proc.stderr)
        value = json.loads((self.root / "missing/results.json").read_text())
        self.assertTrue(value["complete"])
        self.assertFalse(value["success"])
        self.assertIn("FileNotFoundError", value["reason"])

    def test_external_read_paths_are_centralized(self):
        allowed = {
            "os.read(key.fd, 65536)": 1,
            "os.read(transport.fileno(), 65536)": 1,
            "(Path(cache) / 'stdout').open('w+b')": 1,
            "(Path(cache) / 'stderr').open('w+b')": 1,
            "path.open('wb')": 1,
            "stream.read(OUTPUT_LIMIT + 1)": 1,
        }
        observed = {}
        for path in (RUNNER, CORE, GATE):
            tree = ast.parse(path.read_text())
            parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
            functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
                if name not in {"open", "fdopen", "read", "read_text", "read_bytes", "readline", "readlines", "pread"}:
                    continue
                function = parents.get(node)
                while function is not None and not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    function = parents.get(function)
                if path == CORE and function is not None and function is functions.get("regular_file"):
                    continue
                call = ast.unparse(node)
                if call == "os.read(transport.fileno(), 65536)":
                    self.assertEqual(path, CORE)
                    self.assertEqual(function.name, "pump")
                elif call == "stream.read(OUTPUT_LIMIT + 1)":
                    self.assertEqual(path, CORE)
                    self.assertIs(function, functions.get("read_spool"), "owned spool reader bypass: " + call)
                elif call == "path.open('wb')":
                    self.assertEqual(path, CORE)
                    self.assertIs(function, functions.get("write_temporary_bytes"), "unexpected write path: " + call)
                else:
                    self.assertIs(function, functions.get("_command"), "external reader bypass: " + call)
                self.assertIn(call, allowed, "external reader bypass: " + call)
                observed[call] = observed.get(call, 0) + 1
        self.assertEqual(observed, allowed)

    def test_unsupported_manifests_write_failed_json(self):
        for kind in ("fifo", "directory", "symlink"):
            with self.subTest(kind=kind):
                path = self.root / (kind + ".json")
                if kind == "fifo":
                    os.mkfifo(path)
                elif kind == "directory":
                    path.mkdir()
                else:
                    target = self.root / "target.json"
                    target.write_text(json.dumps(self.manifest))
                    path.symlink_to(target)
                out = self.root / (kind + "-run")
                try:
                    proc = subprocess.run([sys.executable, str(RUNNER), "run", str(path), str(out)],
                                          text=True, capture_output=True, timeout=core.remaining(self.deadline, "test subprocess"))
                except subprocess.TimeoutExpired:
                    self.fail("manifest reader waited on unsupported input")
                self.assertEqual(proc.returncode, 1, proc.stderr)
                value = json.loads((out / "results.json").read_text())
                self.assertTrue(value["complete"])
                self.assertFalse(value["success"])
                self.assertIn("unsupported" if kind == "symlink" else "regular file", value["reason"])

    def test_stale_render_fifo_refuses_without_records(self):
        self.execute()
        if self.code != 0:
            raise RuntimeError("stale-render baseline failed")
        result = self.out / "results.json"
        for path in (self.path, result, self.ledger, self.status):
            with self.subTest(path=path.name):
                saved = path.read_bytes()
                path.unlink()
                os.mkfifo(path)
                try:
                    try:
                        proc = subprocess.run([sys.executable, str(RUNNER), "render", str(result),
                                               "--ledger", str(self.ledger), "--status", str(self.status)],
                                              text=True, capture_output=True, timeout=core.remaining(self.deadline, "test subprocess"))
                    except subprocess.TimeoutExpired:
                        self.fail("render reader waited on unsupported input")
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    self.assertIn("regular file", proc.stderr)
                    self.assertTrue(stat.S_ISFIFO(path.stat().st_mode))
                finally:
                    path.unlink()
                    path.write_bytes(saved)

    def test_parsed_manifest_bytes_match_fingerprint(self):
        original = runner.load_manifest

        def change(path):
            value = original(path)
            path.write_text(path.read_text() + "\n")
            return value

        with mock.patch.object(runner, "load_manifest", side_effect=change):
            value = self.execute()
        self.assertEqual(self.code, 1)
        self.assertIn("manifest changed after parsing", value["reason"])
        self.refused()

    def test_bytecode_isolation_each_phase(self):
        prefixes = []
        for _ in range(3):
            result = core.command([sys.executable, "-c",
                                     "import os; print(os.environ['PYTHONPYCACHEPREFIX']); "
                                     "print(os.environ['PYTHONDONTWRITEBYTECODE'])"], self.root, TEST_HANG_BACKSTOP)
            self.assertEqual(result["exit_code"], 0, result["stderr"])
            prefix, disabled = result["stdout"].splitlines()
            prefixes.append(prefix)
            self.assertEqual(disabled, "1")
        self.assertEqual(len(set(prefixes)), 3)

    def test_normally_exiting_step_stops_its_group(self):
        child_file = self.root / "child.pid"
        result = core.command(["bash", "-c", 'sleep 60 >/dev/null 2>&1 & echo $! > child.pid; echo marker'],
                                self.root, TEST_HANG_BACKSTOP)
        child = int(child_file.read_text())
        listing = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], capture_output=True, text=True, timeout=core.remaining(self.deadline, "test subprocess"))
        alive = listing.returncode == 0 and not listing.stdout.strip().startswith("Z")
        try:
            self.assertFalse(alive, "same-group background child survived")
            self.assertEqual(result["exit_code"], 0, restart_diagnostic(result))
            self.assertEqual(result["remaining_pids"], [])
            self.assertIsNone(result["cleanup_error"])
            self.assertTrue(result["reaped"])
        finally:
            if alive:
                os.kill(child, signal.SIGKILL)

    def test_term_ignoring_group_is_stopped(self):
        ready = self.root / "child.pid"
        child_script = (
            "import os, signal, time\n"
            "from pathlib import Path\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "marker = Path('child.starting')\n"
            "marker.write_text(f'{os.getpid()} {time.monotonic()}\\n')\n"
            "marker.rename('child.pid')\n"
            "time.sleep(60)\n"
        )
        script = ('"$1" -c "$2" >/dev/null 2>&1 &\n'
                  'while [[ ! -s child.pid ]]; do sleep 0.01; done\necho marker\n')
        cleanup_allocation = self.runtime.cleanup_allocation

        def cleanup_from_ready(allocation, *, cutoff):
            if not ready.exists():
                return cleanup_allocation(allocation, cutoff=cutoff)
            _, started_at = ready.read_text().split()
            start = float(started_at)
            # Keep the original three-second bound after the child arms TERM handling.
            return dict(deadline=start + 3, term_deadline=start + 2, group_deadline=start + 2.5)

        with mock.patch.object(self.runtime, "cleanup_allocation", side_effect=cleanup_from_ready):
            result = core.command(["bash", "-c", script, "bash", sys.executable, child_script],
                                  self.root, TEST_HANG_BACKSTOP)
        self.assertTrue(ready.exists(), restart_diagnostic(result))
        child = int(ready.read_text().split()[0])
        listing = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], capture_output=True, text=True, timeout=core.remaining(self.deadline, "test subprocess"))
        alive = listing.returncode == 0 and not listing.stdout.strip().startswith("Z")
        try:
            self.assertFalse(alive, "TERM-ignoring same-group child survived")
            self.assertEqual(result["exit_code"], 0, restart_diagnostic(result))
            self.assertIn("marker", result["stdout"])
            self.assertEqual(result["remaining_pids"], [])
            self.assertIsNone(result["cleanup_error"])
            self.assertTrue(result["reaped"])
        finally:
            if alive:
                os.kill(child, signal.SIGKILL)

    def test_unnormalized_inputs_refuse_before_materialization(self):
        outside = tempfile.TemporaryDirectory(prefix="checked-plant-outside-", dir=self.root.parent)
        self.addCleanup(outside.cleanup)
        sibling = Path(outside.name) / "source.txt"
        sibling.write_text("outside source\n")
        original = copy.deepcopy(self.manifest)
        for name in (str(self.subject), "../" + sibling.parent.name + "/source.txt"):
            with self.subTest(name=name):
                self.manifest = copy.deepcopy(original)
                self.manifest["inputs"].append(name)
                before = self.subject.read_bytes(), sibling.read_bytes()
                with mock.patch.object(runner, "materialize") as materialize:
                    value = self.execute()
                self.assertEqual(self.code, 1)
                self.assertTrue(value["complete"])
                self.assertFalse(value["success"])
                self.assertIn("normalized relative paths", value["reason"])
                materialize.assert_not_called()
                self.assertEqual((self.subject.read_bytes(), sibling.read_bytes()), before)
                self.refused()

    def test_unsupported_runtime_refuses_before_spawn(self):
        original_record = self.runtime.record
        def record(scope, event, **data):
            if event == "allocated":
                original_record(scope, event, **data)
        with mock.patch.object(self.runtime, "record", side_effect=record), mock.patch.object(core.os, "waitid", None), mock.patch.object(
                core.subprocess, "Popen", side_effect=AssertionError("unsupported runtime reached spawn")) as spawn:
            with self.assertRaisesRegex((ValueError, AssertionError), "waitid and WNOWAIT|unsupported runtime reached spawn"):
                core.command(["bash", "-c", "echo marker"], self.root, 1)
            spawn.assert_not_called()

    def test_failure_recording_is_centralized(self):
        for path in (RUNNER, CORE, GATE):
            tree = ast.parse(path.read_text())
            parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
            for handler in ast.walk(tree):
                if not isinstance(handler, ast.ExceptHandler) or not handler.name:
                    continue
                for node in ast.walk(handler):
                    if not isinstance(node, ast.Name) or node.id != handler.name or not isinstance(node.ctx, ast.Load):
                        continue
                    parent = parents[node]
                    if isinstance(parent, ast.Raise) and parent.cause is node:
                        continue
                    if isinstance(parent, ast.Attribute) and parent.attr == "errno":
                        continue
                    if isinstance(parent, ast.Attribute) and parent.attr == "add_note":
                        call = parents[parent]
                        self.assertIsInstance(call, ast.Call)
                        self.assertIs(call.func, parent)
                        note, = call.args
                        formatter = note.right if isinstance(note, ast.BinOp) else note
                        self.assertIsInstance(formatter, ast.Call, "cleanup note bypasses shared formatter")
                        self.assertIsInstance(formatter.func, ast.Name)
                        self.assertEqual(formatter.func.id, "failure_cause")
                        continue
                    self.assertIsInstance(parent, ast.Call, "cause recording bypasses shared formatter")
                    self.assertIsInstance(parent.func, ast.Name)
                    self.assertIn(parent.func.id, ("failure_cause", "isinstance"))

    def test_inspection_failure_retains_subprocess_diagnostics(self):
        real_run = subprocess.run

        def delayed_ps(argv, **kwargs):
            if argv != ["ps", "-axo", "pid=,pgid=,stat="]:
                return real_run(argv, **kwargs)
            return real_run([sys.executable, "-c",
                             'import os, time; time.sleep(0.4); os.execvp("ps", ["ps", "-axo", "pid=,pgid=,stat="])'],
                            **kwargs)

        with mock.patch.object(core.subprocess, "run", side_effect=delayed_ps):
            result = core.command(["bash", "-c", "echo inspected"], self.root, TEST_HANG_BACKSTOP)
        self.assertIsNone(result["cleanup_error"], "delayed ps must survive the old inspection limit")
        self.assertTrue(core.valid_step(result), restart_diagnostic(result))
        term_timeout = subprocess.TimeoutExpired(["ps"], 0, stderr="TERM phase exhausted")
        kill_timeout = subprocess.TimeoutExpired(["ps"], 0, stderr="final state unknown")
        expirations = []
        with mock.patch.object(core, "live_group", side_effect=[[123], term_timeout, []]) as inspection, mock.patch.object(
                core, "terminate_group") as terminate:
            remaining, cause = core.stop_group(123, self.mock_deadline, phase_expirations=expirations)
        self.assertEqual(remaining, [], "TERM phase exhaustion must advance to verified KILL cleanup")
        self.assertIsNone(cause)
        self.assertEqual(terminate.call_args_list, [mock.call(123, signal.SIGTERM), mock.call(123, signal.SIGKILL)])
        self.assertLess(inspection.call_args_list[1].args[1], inspection.call_args_list[2].args[1])
        self.assertEqual([row["phase"] for row in expirations], ["SIGTERM"])
        self.assertIn("TERM phase exhausted", expirations[0]["cause"])
        with mock.patch.object(core, "live_group", side_effect=[[123], term_timeout, kill_timeout]), mock.patch.object(
                core, "terminate_group"):
            remaining, cause = core.stop_group(123, self.mock_deadline)
        self.assertIsNotNone(cause, "unknown final KILL state must fail closed")
        self.assertIn("final state unknown", cause)
        self.assertFalse(core.valid_step(dict(result, remaining_pids=remaining, cleanup_error=cause)))
        denied = PermissionError(1, "signal denied")
        with mock.patch.object(core, "live_group", return_value=[123]), mock.patch.object(
                core, "terminate_group", side_effect=denied):
            remaining, cause = core.stop_group(123, self.mock_deadline)
        self.assertEqual(remaining, [123])
        self.assertIn("PermissionError: [Errno 1] signal denied", cause)
        with mock.patch.object(core, "live_group", side_effect=[denied, []]), mock.patch.object(core, "terminate_group"):
            _, cause = core.stop_group(123, self.mock_deadline)
        self.assertIsInstance(cause, str)
        self.assertIn("PermissionError: [Errno 1] signal denied", cause)
        for failure in (subprocess.CalledProcessError(2, ["ps"], output="inspection stdout", stderr="inspection denied"),
                        subprocess.TimeoutExpired(["ps"], 0.25, output=b"inspection stdout", stderr=b"inspection timed out")):
            with self.subTest(failure=type(failure).__name__):
                with mock.patch.object(core, "live_group", side_effect=failure), mock.patch.object(core, "terminate_group"):
                    remaining, cause = core.stop_group(123, self.mock_deadline)
                self.assertIsNone(remaining)
                self.assertIn(type(failure).__name__, cause)
                self.assertIn("inspection stdout", cause)
                self.assertIn("inspection denied" if isinstance(failure, subprocess.CalledProcessError)
                              else "inspection timed out", cause)
        huge = core.failure_cause(subprocess.CalledProcessError(2, ["ps"], stderr="x" * (core.OUTPUT_LIMIT + 1)))
        self.assertNotIn("x" * (core.OUTPUT_LIMIT + 1), huge)

    def test_live_group_parses_state_and_flags_in_their_own_positions(self):
        cases = [
            ("SE", False), ("UE", False), ("Z", False), ("Z+", False),
            ("S+", True), ("Ss", True), ("R<>+ALNsVWXl", True), ("SX", True),
            *((state, True) for state in "DIRSTtUWX"),
        ]
        for state, live in cases:
            with self.subTest(state=state):
                listing = subprocess.CompletedProcess([], 0, f"123 123 {state}\n124 124 R\n", "")
                with mock.patch.object(core.subprocess, "run", return_value=listing):
                    self.assertEqual(core.live_group(123, self.mock_deadline), [123] if live else [])

    def test_live_group_keeps_unknown_states(self):
        for state in ("?", "?+", "?E", "E", "SZ", "RS", "S?", "s+", "R1"):
            with self.subTest(state=state), self.fake_ps((0, f"123 123 {state}\n", "")):
                self.assertEqual(core.live_group(123, self.mock_deadline), [123])
        self.assertTrue(core.is_live_state(""))

    def test_live_group_keeps_malformed_zombie_state(self):
        with self.fake_ps((0, "123 123 Zgarbage\n", "")):
            self.assertEqual(core.live_group(123, self.mock_deadline), [123])

    def test_live_group_ignores_unrelated_unknown_state(self):
        with self.fake_ps((0, "123 123 SE\n124 124 ?\n", "")):
            try:
                members = core.live_group(123, self.mock_deadline)
            except ValueError as error:
                self.fail(f"An unrelated unknown state blocked group inspection: {error}")
        self.assertEqual(members, [])

    def test_stop_group_skips_signals_for_departed_members(self):
        listing = subprocess.CompletedProcess([], 0, "123 123 SE\n124 123 Z+\n", "")
        listings = [listing, listing, AssertionError("polled again after the group departed")]
        with mock.patch.object(core.subprocess, "run", side_effect=listings) as ps, mock.patch.object(
                core.os, "killpg") as killpg:
            self.assertEqual(core.stop_group(123, self.mock_deadline), ([], None))
        self.assertEqual(ps.call_count, 1)
        killpg.assert_not_called()

    def test_stop_group_polls_until_only_departed_members_remain(self):
        live = subprocess.CompletedProcess([], 0, "123 123 T\n124 123 SE\n", "")
        departed = subprocess.CompletedProcess([], 0, "123 123 UE\n124 123 Z\n", "")
        listings = [live, live, departed, AssertionError("polled again after the group departed")]
        with mock.patch.object(core.subprocess, "run", side_effect=listings) as ps, mock.patch.object(
                core.os, "killpg") as killpg, mock.patch.object(core.time, "sleep"):
            self.assertEqual(core.stop_group(123, self.mock_deadline), ([], None))
        self.assertEqual(ps.call_count, 3)
        killpg.assert_called_once_with(123, signal.SIGTERM)

    def fake_ps(self, *listings):
        results = iter(listings)

        def run(argv, *, check=False, **options):
            self.assertEqual(argv[0], "ps")
            result = subprocess.CompletedProcess(argv, *next(results))
            if check:
                result.check_returncode()
            return result

        return mock.patch.object(core.subprocess, "run", side_effect=run)

    def test_stop_group_requires_reliable_process_table(self):
        live = (0, "123 123 T\n", "")
        cases = [
            ("stderr", (0, "", "Failure calling sysctl"), "Failure calling sysctl"),
            ("exit", (2, "", ""), "CalledProcessError"),
            ("shape", (0, "malformed\n", ""), "ValueError"),
            ("pid", (0, "invalid 124 Z\n", ""), "ValueError"),
            ("pgid", (0, "124 invalid Z\n", ""), "ValueError"),
            ("empty", (0, "", ""), None),
        ]
        for phase in ("initial", "poll", "eperm"):
            for name, listing, error in cases:
                with self.subTest(phase=phase, listing=name):
                    prefix = () if phase == "initial" else (live,)
                    denial = PermissionError(errno.EPERM, "signal denied") if phase == "eperm" else None
                    with self.fake_ps(*prefix, listing) as ps, mock.patch.object(
                            core, "terminate_group", side_effect=[denial, None]):
                        members, cause = core.stop_group(123, self.mock_deadline)
                    self.assertEqual(ps.call_count, len(prefix) + 1)
                    if error:
                        self.assertIn(error, cause or "")
                        self.assertEqual(members, [123] if prefix else None)
                    else:
                        self.assertEqual((members, cause), ([], None))

    def stop_group_after_denial(self, snapshot, *, stderr="", error_number=errno.EPERM):
        argv = ["ps", "-axo", "pid=,pgid=,stat="]
        listings = [
            subprocess.CompletedProcess(argv, 0, "123 123 Ss\n124 123 S\n", ""),
            subprocess.CompletedProcess(argv, 0, snapshot, stderr),
        ]
        with mock.patch.object(core.subprocess, "run", side_effect=listings), mock.patch.object(
                core.os, "killpg", side_effect=PermissionError(error_number, "signal denied")):
            return core.stop_group(123, self.mock_deadline)

    def test_eperm_confirms_exiting_group(self):
        for snapshot in ("123 123 SEs\n124 123 RE\n125 125 R\n", "125 125 R\n"):
            with self.subTest(snapshot=snapshot):
                self.assertEqual(self.stop_group_after_denial(snapshot), ([], None))

    def test_eperm_refuses_live_group_member(self):
        members, cause = self.stop_group_after_denial("123 123 SEs\n124 123 S\n")
        self.assertIn(124, members)
        self.assertIn("PermissionError: [Errno 1] signal denied", cause)

    def test_eperm_confirms_zombie_group(self):
        self.assertEqual(self.stop_group_after_denial("123 123 Zs\n124 123 Z\n"), ([], None))

    def test_eperm_refuses_unreliable_snapshot(self):
        members, cause = self.stop_group_after_denial("", stderr="Failure calling sysctl")
        self.assertEqual(members, [123, 124])
        self.assertIn("Failure calling sysctl", cause)

    def test_eacces_refuses_even_if_group_has_exited(self):
        members, cause = self.stop_group_after_denial("123 123 SEs\n", error_number=errno.EACCES)
        self.assertEqual(members, [123, 124])
        self.assertIn("signal denied", cause)

    def test_eperm_refuses_snapshot_after_signal_deadline(self):
        with mock.patch.object(core.time, "monotonic", return_value=0) as clock:
            def parse_snapshot():
                clock.return_value = 2
                return ["123 123 SEs"]

            snapshot = mock.Mock()
            snapshot.splitlines.side_effect = parse_snapshot
            members, cause = self.stop_group_after_denial(snapshot)

        self.assertEqual(members, [123, 124])
        self.assertIn("TimeoutError: signal observation deadline exceeded", cause)

    def test_eperm_confirms_exiting_group_after_sigkill(self):
        listings = [
            subprocess.CompletedProcess([], 0, "123 123 Ss\n124 123 S\n", ""),
            subprocess.CompletedProcess([], 0, "124 123 SE\n", ""),
        ]
        with mock.patch.object(core.time, "monotonic", return_value=0) as clock:
            def send_signal(pid, requested_signal):
                if requested_signal == signal.SIGTERM:
                    clock.return_value = 1
                else:
                    raise PermissionError(errno.EPERM, "signal denied")

            with mock.patch.object(core.subprocess, "run", side_effect=listings), mock.patch.object(
                    core.os, "killpg", side_effect=send_signal) as killpg:
                result = core.stop_group(123, 3, term_deadline=1)
        self.assertEqual(killpg.call_args_list, [mock.call(123, signal.SIGTERM), mock.call(123, signal.SIGKILL)])
        self.assertEqual(result, ([], None))

    def reconciliation_with_recorded_leader(self, name="recorded-leader"):
        journal = core.FactJournal(self.root / f"{name}.jsonl", create=True)
        runtime = core.SupervisionRuntime(journal, "fixture-parent")
        runtime.record("fixture-group", "reserved", parent=runtime.scope, reserved=True, pgid=123,
                       leader=dict(start="Thu Nov 5 23:22:01 2026", command="sh -c fixture"))
        return runtime

    def test_reconciliation_requires_reliable_process_table(self):
        cases = [
            ("stderr", (0, "", "Failure calling sysctl"), ValueError, "Failure calling sysctl"),
            ("exit", (2, "", ""), subprocess.CalledProcessError, "returned non-zero exit status"),
            ("shape", (0, "malformed\n", ""), ValueError, "unpack"),
            ("pid", (0, "invalid 124 Z\n", ""), ValueError, "invalid literal"),
            ("pgid", (0, "124 invalid Z\n", ""), ValueError, "invalid literal"),
            ("empty", (0, "", ""), None, None),
        ]
        live = (0, "123 123 T\n", "")
        identity = (0, "Thu Nov 5 23:22:01 2026 sh -c fixture\n", "")
        for prefix in ((), (live, identity)):
            phase = "follow-up" if prefix else "initial"
            for name, listing, error, cause in cases:
                with self.subTest(phase=phase, listing=name):
                    runtime = self.reconciliation_with_recorded_leader(f"{phase}-{name}")
                    with self.fake_ps(*prefix, listing) as ps:
                        if error:
                            with self.assertRaisesRegex(error, cause):
                                runtime.finish()
                        else:
                            runtime.finish()
                    self.assertEqual(runtime.pending(), [123] if error else [])
                    self.assertEqual(ps.call_count, len(prefix) + 1)

    def test_reconciliation_requires_reliable_leader_identity_for_reuse(self):
        live = (0, "123 123 T\n", "")
        replacement = "Fri Nov 6 00:00:00 2026 sh -c replacement\n"
        cases = [
            ("stderr", (0, "", "Failure calling sysctl"), "Failure calling sysctl"),
            ("stderr-with-data", (0, replacement, "Failure calling sysctl"), "Failure calling sysctl"),
            ("exit", (2, replacement, ""), "CalledProcessError"),
            ("empty", (0, "", ""), "unreadable group leader identity"),
            ("malformed", (0, "this row has no timestamp replacement\n", ""), "unreadable group leader start time"),
            ("impossible-date", (0, "Fri Nov 99 00:00:00 2026 sh -c fixture\n", ""),
             "unreadable group leader start time"),
            ("reuse", (0, replacement, ""), None),
        ]
        for name, identity, cause in cases:
            with self.subTest(listing=name):
                runtime = self.reconciliation_with_recorded_leader(name)
                with self.fake_ps(live, identity, live) as ps:
                    if cause:
                        with self.assertRaisesRegex(ValueError, cause):
                            runtime.finish()
                    else:
                        runtime.finish()
                self.assertEqual(runtime.pending(), [123] if cause else [])
                self.assertEqual(ps.call_count, 3 if cause else 2)

    def test_leader_identity_accepts_space_padded_day(self):
        with self.fake_ps((0, "Wed Nov  4 00:00:00 2026 sh -c fixture\n", "")):
            self.assertEqual(core.leader_identity(123, self.mock_deadline),
                             dict(start="Wed Nov 4 00:00:00 2026", command="sh -c fixture"))

    def test_ps_uses_fixed_dimensions_and_devnull(self):
        runtime = self.reconciliation_with_recorded_leader()
        live = (0, "123 123 T\n", "")
        identity = (0, "Thu Nov 5 23:22:01 2026 sh -c fixture\n", "")
        departed = (0, "", "")
        caller = dict(LINES="1", COLUMNS="1", LC_ALL="en_US.UTF-8", TZ="America/New_York")
        with mock.patch.dict(os.environ, caller), self.fake_ps(live, identity, departed) as ps:
            runtime.finish()
            self.assertEqual({key: os.environ[key] for key in caller}, caller)
            self.assertEqual(ps.call_count, 3)
            sites = ("reconcile", "leader_identity", "live_group")
            for site, call in zip(sites, ps.call_args_list):
                with self.subTest(site=site):
                    environment = call.kwargs.get("env", os.environ)
                    self.assertEqual(environment.get("COLUMNS"), "10000", "ps column count")
                    self.assertEqual(environment.get("LINES"), "1000", "ps line count")
                    self.assertEqual(call.kwargs.get("stdin"), subprocess.DEVNULL, "ps stdin")
                    self.assertEqual(environment["LC_ALL"], "C" if site == "leader_identity" else caller["LC_ALL"])
                    self.assertEqual(environment["TZ"], "UTC" if site == "leader_identity" else caller["TZ"])

    def test_leader_command_matches_across_caller_display_dimensions(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "1", "LINES": "1"}):
            recorded = core.leader_identity(os.getpid(), self.deadline)
        with mock.patch.dict(os.environ, {"COLUMNS": "200", "LINES": "24"}):
            current = core.leader_identity(os.getpid(), self.deadline)
        self.assertEqual(core.classify_leader(recorded, current), "survivor")

    def test_reconcile_clears_exiting_group_in_initial_snapshot(self):
        runtime = self.reconciliation_with_recorded_leader()
        listing = subprocess.CompletedProcess([], 0, "123 123 SE\n124 123 Z+\n", "")
        with mock.patch.object(core.subprocess, "run", return_value=listing) as ps, mock.patch.object(
                core.os, "killpg") as killpg:
            runtime.finish()
        self.assertEqual(ps.call_count, 1)
        killpg.assert_not_called()
        self.assertEqual(runtime.pending(), [])

    def reconcile_with_leader_identity(self, runtime, snapshot):
        listings = [
            subprocess.CompletedProcess([], 0, "123 123 Ss\n124 123 S\n", ""),
            subprocess.CompletedProcess([], 0, "Thu Nov 5 23:22:01 2026 (sh)\n", ""),
            subprocess.CompletedProcess([], 0, snapshot, ""),
        ]
        with mock.patch.object(core.subprocess, "run", side_effect=listings) as ps, mock.patch.object(
                core.os, "killpg") as killpg:
            try:
                runtime.finish()
            finally:
                killpg.assert_not_called()
                self.assertEqual(
                    [call.args[0] for call in ps.call_args_list[:2]],
                    [["ps", "-axo", "pid=,pgid=,stat="], ["ps", "-o", "lstart=", "-o", "command=", "-p", "123"]],
                )

    def test_reconcile_clears_exiting_group_after_successful_identity_read(self):
        runtime = self.reconciliation_with_recorded_leader()
        try:
            self.reconcile_with_leader_identity(runtime, "123 123 SE\n124 123 Z+\n")
        except ValueError as failure:
            self.fail(str(failure))
        self.assertEqual(runtime.pending(), [])

    def test_reconcile_refuses_live_group_after_successful_identity_read(self):
        runtime = self.reconciliation_with_recorded_leader()
        with self.assertRaisesRegex(ValueError, "unconfirmed possibly live groups"):
            self.reconcile_with_leader_identity(runtime, "123 123 SE\n124 123 T\n")
        self.assertEqual(runtime.pending(), [123])

    def reconcile_after_leader_exit(self, runtime, snapshot, stderr):
        runtime.record("fixture-group", "reserved", parent=runtime.scope, reserved=True, pgid=123)
        listings = [
            subprocess.CompletedProcess([], 0, "123 123 Ss\n124 123 S\n", ""),
            subprocess.CalledProcessError(1, ["ps", "-p", "123"]),
            subprocess.CompletedProcess([], 0, snapshot, stderr),
        ]
        with mock.patch.object(core.subprocess, "run", side_effect=listings), mock.patch.object(core.os, "killpg") as killpg:
            try:
                runtime.finish()
            finally:
                killpg.assert_not_called()

    def test_reconcile_clears_exiting_group_after_leader_exit(self):
        journal = core.FactJournal(self.root / "reconcile.jsonl", create=True)
        runtime = core.SupervisionRuntime(journal, "fixture-parent")
        try:
            self.reconcile_after_leader_exit(runtime, "124 123 SE\n125 123 Z\n", "")
        except ValueError as failure:
            self.fail(str(failure))
        self.assertEqual(runtime.pending(), [])

    def test_reconcile_refuses_unconfirmed_group_after_leader_exit(self):
        cases = [
            ("124 123 SE\n125 123 S\n", "", "unconfirmed possibly live groups"),
            ("124 123 SE\n", "Failure calling sysctl", "Failure calling sysctl"),
        ]
        for number, (snapshot, stderr, cause) in enumerate(cases):
            with self.subTest(snapshot=snapshot, stderr=stderr):
                journal = core.FactJournal(self.root / f"reconcile-{number}.jsonl", create=True)
                runtime = core.SupervisionRuntime(journal, "fixture-parent")
                with self.assertRaisesRegex(ValueError, cause):
                    self.reconcile_after_leader_exit(runtime, snapshot, stderr)
                self.assertEqual(runtime.pending(), [123])

    def test_closed_stdio_parent_timeout_writes_failure(self):
        (self.root / "setup.sh").write_text(
            SETUP_ATTEMPT + 'echo $$ > "${attempt}/parent.pid"\nexec >/dev/null 2>&1\nsleep 60\n')
        self.manifest["timeout"] = 0.8
        self.path.write_text(json.dumps(self.manifest))
        self.out = self.root / "closed-stdio-run"
        deadline = core.deadline_after(8)
        with subprocess.Popen([sys.executable, str(RUNNER), "run", str(self.path), str(self.out)],
                              env=dict(os.environ, CHECKED_PLANT_MARKERS=str(self.root)),
                              text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                _, stderr = proc.communicate(timeout=core.remaining(deadline, "closed-stdio detector"))
            except (subprocess.TimeoutExpired, TimeoutError):
                self.fail("closed-stdio parent prevented failure JSON")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.communicate(timeout=core.remaining(self.deadline, "closed-stdio cleanup"))
            self.assertEqual(proc.returncode, 1, stderr)
            self.assertTrue((self.root / "baseline/parent.pid").is_file(), "baseline setup did not write its PID marker")
            self.assertTrue((self.root / "restore/parent.pid").is_file(), "restore setup did not write its PID marker")
            self.result = json.loads((self.out / "results.json").read_text())
            self.assertTrue(self.result["complete"])
            row = self.result["results"][0]
            self.assertEqual(row["status"], "setup-error")
            self.assertTrue(row["baseline_setup"]["timed_out"])
            self.assertTrue(row["baseline_setup"]["reaped"])
            self.assertEqual(row["baseline_setup"]["stdout"], "")
            self.assertEqual(row["baseline_setup"]["stderr"], "")
            self.refused()

    def test_disappearing_manifest_preserves_cause(self):
        original = runner.load_manifest

        def remove(path):
            value = original(path)
            path.unlink()
            return value

        with mock.patch.object(runner, "load_manifest", side_effect=remove):
            value = self.execute()
        self.assertEqual(self.code, 1)
        self.assertIsNone(value["inputs"]["manifest"])
        self.assertIn("missing/unreadable input manifest", value["reason"])
        self.assertIn(str(self.path), value["reason"])
        self.assertIn("No such file", value["reason"])
        self.refused()

    def test_render_preserves_surrounding_ledger(self):
        self.execute()
        before, after = "# Existing notes\n\nBEFORE sentinel\n", "\nAFTER sentinel\n"
        self.ledger.write_text(before)
        self.assertEqual(self.render(), 0)
        first = self.ledger.read_text()
        self.assertTrue(first.startswith(before))
        self.ledger.write_text(before + runner.BEGIN + "\nold generated section\n" + runner.END + after)
        self.assertEqual(self.render(), 0)
        replaced = self.ledger.read_text()
        self.assertTrue(replaced.startswith(before))
        self.assertTrue(replaced.endswith(after))
        self.assertNotIn("old generated section", replaced)
        self.assertEqual(replaced.count(runner.BEGIN), 1)
        self.assertEqual(self.render(), 0)
        self.assertEqual(self.ledger.read_text(), replaced)

    def test_timeout_is_setup_error(self):
        (self.root / "setup.sh").write_text('echo "timeout stdout"\necho "timeout stderr" >&2\nsleep 10\n')
        self.manifest["timeout"] = 0.8
        result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertEqual(result["results"][0]["status"], "setup-error")
        row = result["results"][0]
        self.assertTrue(row["baseline_setup"]["timed_out"])
        self.assertIn("timeout stdout", row["baseline_setup"]["stdout"])
        self.assertIn("timeout stderr", row["baseline_setup"]["stderr"])
        self.assertLess(row["baseline_setup"]["exit_code"], 0)
        measurement = row["baseline_setup"]["deadline_exceeded"]
        self.assertEqual(measurement["limit"], "wall")
        self.assertLess(measurement["cpu_seconds"], self.manifest["timeout"])
        self.assertGreaterEqual(measurement["wall_seconds"], 3 * self.manifest["timeout"])
        self.refused()

    def test_cpu_limit_counts_live_and_waited_children(self):
        (self.root / "spin.py").write_text(
                "import signal, sys, time\n"
                "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                "budget = float(sys.argv[1])\n"
                "start = time.process_time()\n"
                "while time.process_time() - start < budget: pass\n")
        self.manifest["inputs"].append("spin.py")
        self.manifest.update(timeout=1.2, git_timeout=10)
        check = self.root / "check.sh"
        original = check.read_text()
        with (mock.patch.dict(os.environ, CHECKED_PLANT_TEST_PYTHON=sys.executable),
              mock.patch.object(core, "stop_group", wraps=core.stop_group) as stop_group):
            for commands in ('"$CHECKED_PLANT_TEST_PYTHON" spin.py 5\n',
                             '"$CHECKED_PLANT_TEST_PYTHON" spin.py 0.7\n' * 2):
                with self.subTest(commands=commands):
                    # A timeout after an assertion marker still invalidates the red phase.
                    marker = "echo 'one check ran: ASSERT subject valid' >&2\n"
                    check.write_text('if [[ "$(cat subject.txt)" == wrong ]]; then\n'
                                     + marker + commands + 'exit 1\nfi\n' + original)
                    result = self.execute()
                    row = result["results"][0]
                    self.assertEqual(self.code, 1, restart_diagnostic(result))
                    self.assertEqual(row["status"], "setup-error")
                    self.assertIn("one check ran: ASSERT subject valid", row["red"]["stderr"])
                    self.assertTrue(row["red"]["timed_out"])
                    measurement = row["red"].get("deadline_exceeded", {})
                    self.assertEqual(measurement.get("limit"), "cpu")
                    self.assertGreaterEqual(measurement["cpu_seconds"], self.manifest["timeout"])
                    self.assertLess(measurement["wall_seconds"], 3 * self.manifest["timeout"])
                    self.assertTrue(row["red"]["reaped"])
                    self.assertEqual(row["red"]["remaining_pids"], [])
                    allocation = row["red"]["supervision"]["allocation"]
                    term = next(call.kwargs["term_deadline"] for call in stop_group.call_args_list
                                if call.args[0] == row["red"]["pgid"])
                    self.assertAlmostEqual(term, allocation["started_at"] + measurement["wall_seconds"]
                                           + allocation["reserve"], places=5)
                    self.refused()

    def test_wall_limit_stops_successive_orphaned_workers(self):
        (self.root / "orphans.py").write_text(
            "import os, time\n"
            "for _ in range(4):\n"
            "    reader, writer = os.pipe()\n"
            "    launcher = os.fork()\n"
            "    if launcher == 0:\n"
            "        os.close(reader)\n"
            "        launcher_pid = os.getpid()\n"
            "        if os.fork() != 0:\n"
            "            os._exit(0)\n"
            "        while os.getppid() == launcher_pid:\n"
            "            time.sleep(0.001)\n"
            "        start = time.process_time()\n"
            "        while time.process_time() - start < 0.9: pass\n"
            "        os.write(writer, str(os.getpid()).encode())\n"
            "        os._exit(0)\n"
            "    os.close(writer)\n"
            "    os.waitpid(launcher, 0)\n"
            "    with os.fdopen(reader, 'rb') as report:\n"
            "        worker = int(report.read())\n"
            "    while True:\n"
            "        try:\n"
            "            os.kill(worker, 0)\n"
            "        except ProcessLookupError:\n"
            "            break\n"
            "        time.sleep(0.001)\n"
            "    print('orphan completed 0.9 CPU seconds', flush=True)\n"
            "time.sleep(10)\n")
        self.manifest["inputs"].append("orphans.py")
        self.manifest.update(timeout=3, git_timeout=10)
        check = self.root / "check.sh"
        check.write_text('if [[ "$(cat subject.txt)" == wrong ]]; then\n'
                         "  echo 'one check ran: ASSERT subject valid' >&2\n"
                         '  "$CHECKED_PLANT_TEST_PYTHON" orphans.py\n'
                         '  exit 1\nfi\n' + check.read_text())
        with mock.patch.dict(os.environ, CHECKED_PLANT_TEST_PYTHON=sys.executable):
            result = self.execute()
        row = result["results"][0]
        red = row["red"]
        self.assertIn("one check ran: ASSERT subject valid", red["stderr"])
        self.assertEqual(red["stdout"].count("orphan completed 0.9 CPU seconds"), 4, red)
        self.assertEqual(red.get("deadline_exceeded", {}).get("limit"), "wall", red)
        self.assertLess(red["deadline_exceeded"]["cpu_seconds"], self.manifest["timeout"])
        self.assertGreaterEqual(red["deadline_exceeded"]["wall_seconds"], 3 * self.manifest["timeout"])
        self.assertTrue(red["timed_out"])
        self.assertTrue(red["reaped"])
        self.assertEqual(red["remaining_pids"], [])
        self.assertEqual(self.code, 1)
        self.assertFalse(result["success"])
        self.assertEqual(row["status"], "setup-error")
        self.refused()

    def test_incomplete_cpu_accounting_refuses_a_pass(self):
        denied = mock.Mock(side_effect=PermissionError("native CPU counter inaccessible"))
        step = dict(name="check", kind="check", timeout=3, clock="cpu")
        with mock.patch.object(core, "process_cpu_reader", return_value=denied):
            result = core.command(["true"], self.root, step["timeout"], step=step)
        self.assertTrue(denied.called)
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("incomplete CPU accounting", result["capture_error"])
        self.assertFalse(core.valid_step(result))

    def test_low_cpu_work_can_exceed_old_wall_limit(self):
        self.manifest.update(timeout=2, git_timeout=10)
        check = self.root / "check.sh"
        check.write_text("sleep 1.2\n" + check.read_text())
        result = self.execute()
        self.assertEqual(self.code, 0, restart_diagnostic(
            result, retain=self.code != 0, fixture="low-cpu-work"))
        self.assertEqual(result["results"][0]["status"], "red")
        self.assertEqual(self.render(), 0)

    def test_executable_modes_preserved_and_fingerprinted(self):
        helper = self.root / "helper"
        helper.write_text('#!/usr/bin/env bash\n[[ "$(cat subject.txt)" == valid ]]\n')
        helper.chmod(0o755)
        self.manifest["inputs"].append("helper")
        (self.root / "setup.sh").write_text('./helper || [[ "$(cat subject.txt)" == wrong ]]\n')
        result = self.execute()
        self.assertEqual(self.code, 0, restart_diagnostic(result))
        self.assertEqual(result["inputs"]["helper"]["mode"], 0o755)
        helper.chmod(0o644)
        self.refused()

    def test_hardlinked_destinations_refused(self):
        self.execute()
        for name, target in (("subject-alias", self.subject), ("manifest-alias", self.path),
                             ("result-alias", self.out / "results.json"), ("ledger-alias", self.ledger)):
            alias = self.root / name
            alias.hardlink_to(target)
            before = target.read_bytes()
            with self.assertRaises(ValueError):
                runner.render(self.out / "results.json", self.ledger if target == self.ledger else alias,
                              alias if target == self.ledger else self.status)
            self.assertEqual(target.read_bytes(), before)

    def test_green_controls_are_separate_and_checked(self):
        control = dict(name="ignored-subject", patch="invalid.patch")
        self.manifest["variants"] = []
        self.manifest["controls"] = [control]
        original = (self.root / "check.sh").read_text()
        (self.root / "check.sh").write_text(original.replace('== valid', '!= unrelated'))
        good = self.execute()
        self.assertEqual(self.code, 0, restart_diagnostic(good))
        self.assertEqual(good["results"][0]["kind"], "control")
        self.assertEqual(good["results"][0]["status"], "control-green")
        self.assertNotIn("red", good["results"][0])
        self.assertEqual(self.render(), 0)
        self.assertIn("control ignored-subject: green control verified; control exit 0", self.ledger.read_text())
        bad = copy.deepcopy(good)
        bad["results"][0]["status"] = "red"
        self.refused(bad)
        bad = copy.deepcopy(good)
        bad["results"][0]["control"]["exit_code"] = 1
        self.refused(bad)
        bad = copy.deepcopy(good)
        del bad["results"][0]["control"]
        self.refused(bad)
        (self.root / "check.sh").write_text(original)
        failed = self.execute()
        self.assertEqual(self.code, 1, failed)
        self.assertEqual(failed["results"][0]["status"], "setup-error")
        self.assertEqual(failed["results"][0]["control"]["exit_code"], 1)
        self.refused()

    def test_absent_record_aliases_and_refusal_cleanup(self):
        self.execute()
        upper, lower = self.root / "Records.md", self.root / "records.md"
        # Probe only runner-owned paths to exercise this filesystem's name rules.
        upper.touch()
        aliases = lower.exists()
        upper.unlink()
        if aliases:
            with self.assertRaises(ValueError):
                runner.render(self.out / "results.json", upper, lower)
            self.assertFalse(upper.exists())
            self.assertFalse(lower.exists())
        else:
            self.assertEqual(runner.render(self.out / "results.json", upper, lower), 0)
            self.assertIn(runner.BEGIN, upper.read_text())
            self.assertIn("Verification from JSON:", lower.read_text())
        missing = self.root / "new-record.md"
        self.ledger.write_text("malformed " + runner.BEGIN)
        with self.assertRaises(ValueError):
            runner.render(self.out / "results.json", self.ledger, missing)
        self.assertFalse(missing.exists())
        self.assertEqual(self.ledger.read_text(), "malformed " + runner.BEGIN)

    def test_leading_dash_scripts_execute(self):
        for key in ("setup", "check"):
            old = self.manifest[key]
            new = "-" + old
            (self.root / old).rename(self.root / new)
            self.manifest["inputs"][self.manifest["inputs"].index(old)] = new
            self.manifest[key] = new
        result = self.execute()
        self.assertEqual(self.code, 0, restart_diagnostic(result))
        self.assertEqual(self.render(), 0)





    def test_verdict_code_matches_main(self):
        expected = json.loads((ROOT / "tests/data/checked-main-verdict.json").read_text())
        source = RUNNER.read_text()
        functions = {node.name: ast.get_source_segment(source, node) for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef)}
        for name, original in expected["functions"].items():
            self.assertEqual(functions[name], original, "verdict code differs from main")
        self.assertNotIn("framework_summary", functions)

    def test_present_manifests_preserve_normal_verdicts(self):
        fixtures = json.loads((ROOT / "tests/data/checked-verdict-compatibility.json").read_text())
        listed = {row["manifest"] for row in fixtures["rows"]}
        present = discover_manifests(ROOT)
        self.assertEqual(sorted(present - listed), [], "Discovered plant manifests lack verdict rows")
        for row in fixtures["rows"]:
            if row["manifest"] not in present:
                continue
            with self.subTest(manifest=row["manifest"], phase=row["phase"]), mock.patch.object(
                    runner, "valid_step", return_value=True):
                result, wanted = row["result"], row["wanted"]
                verdict = runner.matches(result, wanted)
                if verdict != row["legacy_verdict"]:
                    output = result["stdout"] + result["stderr"]
                    missing = [marker for marker in wanted["contains"] if marker not in output]
                    forbidden = [marker for marker in wanted.get("excludes", []) if marker in output]
                    self.assertEqual(verdict, row["legacy_verdict"],
                                     f"missing evidence {missing!r}; forbidden evidence {forbidden!r}")

    def test_skipped_unittest_control_refused(self):
        (self.root / "control_test.py").write_text(
            'from pathlib import Path\nimport unittest\n'
            'class Control(unittest.TestCase):\n'
            '    @unittest.skipIf(Path("subject.txt").read_text() != "valid\\n", "SKIP property")\n'
            '    def test_subject(self):\n        self.assertTrue(True)\n'
            'unittest.main()\n'
        )
        self.manifest["inputs"].append("control_test.py")
        (self.root / "check.sh").write_text('uv run --no-project control_test.py -q\n')
        self.manifest["variants"] = []
        self.manifest["controls"] = [dict(name="skipped-property", patch="invalid.patch")]
        self.manifest["green"] = dict(exit_code=0, contains=["Ran 1 test", "\nOK\n"],
                                      excludes=["skipped", "SKIP", "ERROR:"])
        result = self.execute()
        self.assertEqual(self.code, 1, restart_diagnostic(result))
        row = result["results"][0]
        self.assertEqual(row["status"], "setup-error")
        self.assertEqual(row["control"]["exit_code"], 0)
        self.assertIn("OK (skipped=1)", row["control"]["stderr"])
        self.refused()

    def test_detached_stdio_does_not_block_failure_json(self):
        parent_pids, child_pids = self.root / "parents", self.root / "children"
        baseline_ready = self.root / "baseline/ready"
        restore_ready = self.root / "restore/ready"
        (self.root / "launcher.py").write_bytes(DETACHED.read_bytes())
        self.manifest["inputs"].append("launcher.py")
        (self.root / "setup.sh").write_text(
            SETUP_ATTEMPT + 'export CHECKED_PLANT_READY="${attempt}/ready"\n'
            'exec "${CHECKED_PLANT_TEST_PYTHON}" launcher.py\n')
        policy = json.loads(BUDGETS.read_text())
        self.manifest["timeout"] = policy["detector_execution"]
        detector_window = policy["detector_budget"] - core.CLEANUP_MARGIN
        cleanup_deadline = None
        self.path.write_text(json.dumps(self.manifest))
        out = self.root / "detached-run"
        owned_tmp = self.root / "command-tmp"
        owned_tmp.mkdir()
        env = dict(os.environ, TMPDIR=str(owned_tmp), CHECKED_PLANT_PARENT_PIDS=str(parent_pids),
                   CHECKED_PLANT_CHILD_PIDS=str(child_pids), CHECKED_PLANT_TEST_PYTHON=sys.executable,
                   CHECKED_PLANT_MARKERS=str(self.root))
        try:
            with subprocess.Popen([sys.executable, str(RUNNER), "run", str(self.path), str(out)],
                                  env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
                try:
                    ready_deadline = core.deadline_after(detector_window)
                    while not baseline_ready.is_file() and proc.poll() is None and time.monotonic() < ready_deadline:
                        time.sleep(0.01)
                    if not baseline_ready.is_file():
                        if proc.poll() is not None:
                            _, stderr = proc.communicate(timeout=core.remaining(self.deadline, "early runner exit"))
                            results = (out / "results.json").read_text() if (out / "results.json").exists() else "no results.json"
                            diagnostic = restart_diagnostic(dict(exit_code=proc.returncode, stderr=stderr, results=results),
                                                            retain=True, fixture="detached-launcher-early-exit")
                            self.fail("baseline detached launcher exited before readiness; " + diagnostic)
                        self.fail("baseline detached launcher readiness deadline exceeded")
                    try:
                        execution_deadline = core.deadline_after(detector_window)
                        _, stderr = proc.communicate(timeout=core.remaining(execution_deadline, "detached detector completion"))
                    except (subprocess.TimeoutExpired, TimeoutError):
                        self.fail("detached stdio prevented bounded failure reporting")
                finally:
                    cleanup_deadline = core.deadline_after(core.CLEANUP_MARGIN)
                    if proc.poll() is None:
                        proc.terminate()
                        proc.communicate(timeout=core.remaining(cleanup_deadline, "detached detector cleanup"))
                self.assertEqual(proc.returncode, 1, restart_diagnostic(
                    dict(exit_code=proc.returncode, stderr=stderr), retain=proc.returncode != 1,
                    fixture="detached-launcher-exit"))
            self.assertTrue(restore_ready.is_file(), "restore detached launcher did not publish readiness")
            result = json.loads((out / "results.json").read_text())
            self.assertTrue(result["complete"])
            self.assertFalse(result["success"])
            row = result["results"][0]
            self.assertEqual(row["status"], "setup-error")
            self.assertTrue(row["baseline_setup"]["timed_out"])
            self.assertTrue(row["baseline_setup"]["terminated"])
            self.assertTrue(row["baseline_setup"]["reaped"])
            self.assertIn("detached stdout", row["baseline_setup"]["stdout"])
            self.assertIn("detached stderr", row["baseline_setup"]["stderr"])
            with self.assertRaises(ValueError):
                runner.render(out / "results.json", self.ledger, self.status)
        finally:
            if cleanup_deadline is None:
                cleanup_deadline = core.deadline_after(core.CLEANUP_MARGIN)
            for path in (parent_pids, child_pids):
                if path.exists():
                    for value in path.read_text().splitlines():
                        try:
                            os.kill(int(value), signal.SIGTERM)
                        except ProcessLookupError:
                            pass
            if child_pids.exists():
                for value in child_pids.read_text().splitlines():
                    stopped = self.root / (value + ".stopped")
                    while not stopped.exists() and time.monotonic() < cleanup_deadline:
                        time.sleep(0.01)
                    self.assertTrue(stopped.exists(), "recorded detached child did not stop")

    def test_truncated_output_cannot_pass(self):
        (self.root / "setup.sh").write_text(
            '"${CHECKED_PLANT_TEST_PYTHON}" -c \'print("x" * (2 * 1024 * 1024))\'\n')
        with mock.patch.dict(os.environ, CHECKED_PLANT_TEST_PYTHON=sys.executable):
            result = self.execute()
        self.assertEqual(self.code, 1)
        step = result["results"][0]["baseline_setup"]
        self.assertTrue(step["output_truncated"])
        self.assertLessEqual(len(step["stdout"]), core.OUTPUT_LIMIT)
        self.refused()

    def test_invalid_manifests_refuse_records(self):
        original = copy.deepcopy(self.manifest)
        for case, reason in (("empty", "declare at least one"), ("zero-red", "invalid expected check exit"),
                             ("no-assertion", "require named assertion")):
            with self.subTest(case=case):
                self.manifest = copy.deepcopy(original)
                if case == "empty":
                    self.manifest["variants"] = []
                elif case == "zero-red":
                    self.manifest["variants"][0]["red"]["exit_code"] = 0
                else:
                    self.manifest["variants"][0]["red"]["contains"] = []
                result = self.execute()
                self.assertEqual(self.code, 1)
                self.assertTrue(result["complete"])
                self.assertFalse(result["success"])
                self.assertIn(reason, result["reason"])
                self.refused()

    def test_recheck_io_causes_preserved(self):
        original = runner.run_variant
        def remove_input(*args):
            original(*args)
            self.subject.unlink()
        with mock.patch.object(runner, "run_variant", side_effect=remove_input):
            result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertIn("missing/unreadable input subject.txt", result["reason"])
        self.assertIn("No such file", result["reason"])
        self.subject.write_text("valid\n")
        self.execute()
        self.subject.unlink()
        reason = self.refused()
        self.assertIn("missing/unreadable input subject.txt", reason)
        self.assertIn("No such file", reason)

    def test_private_patches_ignore_ancestor_git_context(self):
        checkout = self.root / "checkout"
        subprocess.run(["git", "init", "-q", str(checkout)], check=True, capture_output=True)
        private_tmp = checkout / "tmp:area"
        private_tmp.mkdir()
        check = 'echo "observed $(cat subject.txt)"\n' + (self.root / "check.sh").read_text()
        (self.root / "check.sh").write_text(check)
        self.patch.write_text(self.patch_for("subject.txt", "valid\n", "ignored\n")
                              + self.patch_for("check.sh", check, check.replace("== valid", "== ignored")))
        self.manifest["variants"] = []
        self.manifest["controls"] = [dict(name="private-git-control", patch="invalid.patch")]
        with mock.patch.object(tempfile, "tempdir", str(private_tmp)), mock.patch.dict(
                os.environ, TMPDIR=str(private_tmp), GIT_DIR=str(checkout / ".git"),
                GIT_WORK_TREE=str(checkout), GIT_INDEX_FILE=str(checkout / "external-index")):
            result = self.execute()
        self.assertEqual(self.code, 0, restart_diagnostic(result))
        self.assertIn("observed ignored", result["results"][0]["control"]["stdout"])
        self.assertEqual(self.render(), 0)

    def test_continuous_output_keeps_spools_bounded(self):
        (self.root / "writer.py").write_text(
            'import os, time\nfor _ in range(32):\n    os.write(1, b"x" * 65536)\n'
            '    time.sleep(0.005)\ntime.sleep(10)\n')
        self.manifest["inputs"].append("writer.py")
        (self.root / "setup.sh").write_text('exec "${CHECKED_PLANT_TEST_PYTHON}" writer.py\n')
        self.manifest["timeout"] = 3
        factory, stored = core.temporary_directory, []
        @contextlib.contextmanager
        def measured(*args, **kwargs):
            with factory(*args, **kwargs) as folder:
                try:
                    yield folder
                finally:
                    for name in ("stdout", "stderr"):
                        path = Path(folder) / name
                        if path.is_file():
                            stored.append(path.stat().st_size)
        with mock.patch.object(core, "temporary_directory", measured), mock.patch.dict(
                os.environ, CHECKED_PLANT_TEST_PYTHON=sys.executable):
            result = self.execute()
        self.assertEqual(self.code, 1)
        self.assertTrue(stored)
        self.assertLessEqual(max(stored), core.OUTPUT_LIMIT)
        self.assertEqual(max(stored), core.OUTPUT_LIMIT)
        self.assertTrue(result["results"][0]["baseline_setup"]["output_truncated"])
        self.refused()

    def test_fifo_input_fails_without_waiting(self):
        fifo = self.root / "input.fifo"
        os.mkfifo(fifo, 0o600)
        self.manifest["inputs"].append("input.fifo")
        self.path.write_text(json.dumps(self.manifest))
        self.out = self.root / "fifo-run"
        try:
            proc = subprocess.run([sys.executable, str(RUNNER), "run", str(self.path), str(self.out)],
                                  text=True, capture_output=True, timeout=core.remaining(self.deadline, "test subprocess"))
        except subprocess.TimeoutExpired:
            self.fail("input fingerprinting waited for a FIFO writer")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        result = json.loads((self.out / "results.json").read_text())
        self.assertTrue(result["complete"])
        self.assertFalse(result["success"])
        self.assertIsNone(result["inputs"]["input.fifo"])
        self.assertIn("input must be a regular file", result["reason"])
        self.refused()

    def test_symlink_inputs_are_refused(self):
        (self.root / "alias.txt").symlink_to("subject.txt")
        real = self.root / "real"
        real.mkdir()
        (real / "extra.txt").write_text("extra\n")
        (self.root / "linked").symlink_to("real", target_is_directory=True)
        original = copy.deepcopy(self.manifest)
        for name in ("alias.txt", "linked/extra.txt"):
            with self.subTest(name=name):
                self.manifest = copy.deepcopy(original)
                self.manifest["inputs"].append(name)
                result = self.execute()
                self.assertTrue(result["complete"])
                self.assertIsNone(result["inputs"][name], SYMLINK_ACCEPTED)
                self.assertEqual(self.code, 1)
                self.assertFalse(result["success"])
                self.assertIn("symlinked input paths are unsupported", result["reason"])
                self.refused()

    def test_forbidden_output_blocks_records(self):
        original = (self.root / "check.sh").read_text()
        for forbidden in ("ERROR: unrelated", "SKIP unrelated"):
            with self.subTest(forbidden=forbidden):
                (self.root / "check.sh").write_text(original.replace(
                    '  exit 1\n', '  echo "' + forbidden + '" >&2\n  exit 1\n'))
                result = self.execute()
                self.assertEqual(self.code, 1)
                row = result["results"][0]
                self.assertEqual(row["red"]["exit_code"], 1)
                self.assertIn("one check ran: ASSERT subject valid", row["red"]["stderr"])
                self.assertIn(forbidden, row["red"]["stderr"])
                self.refused()
        (self.root / "check.sh").write_text(original)
        good = self.execute()
        self.assertEqual(self.code, 0)
        for phase in ("baseline", "red", "green"):
            for forbidden in ("ERROR: unrelated", "SKIP unrelated"):
                with self.subTest(phase=phase, forbidden=forbidden):
                    bad = copy.deepcopy(good)
                    bad["results"][0][phase]["stderr"] += "\n" + forbidden + "\n"
                    self.refused(bad)

    def test_runner_guards_detect_their_own_plants(self):
        sources = {"candidate": RUNNER.read_text(), "checked_core.py": CORE.read_text(), "checked-gate": GATE.read_text()}
        source = sources["candidate"]
        candidate = self.root / "candidate"
        candidate.write_text(source)
        for name in ("checked_core.py", "checked-gate"):
            (self.root / name).write_text(sources[name])
        (self.root / "regressions.py").write_bytes(Path(__file__).read_bytes())
        support = ("checked_manifest_discovery.py", "checked_test_diagnostics.py")
        for name in support:
            (self.root / name).write_bytes(Path(__file__).with_name(name).read_bytes())
        (self.root / "detached.py").write_bytes(DETACHED.read_bytes())
        expected_detectors = {
            'test_absent_record_aliases_and_refusal_cleanup',
            'test_closed_stdio_parent_timeout_writes_failure',
            'test_continuous_output_keeps_spools_bounded',
            'test_cpu_limit_counts_live_and_waited_children',
            'test_detached_stdio_does_not_block_failure_json',
            'test_disappearing_manifest_preserves_cause',
            'test_executable_modes_preserved_and_fingerprinted',
            'test_external_read_paths_are_centralized',
            'test_failure_recording_is_centralized',
            'test_fifo_input_fails_without_waiting',
            'test_forbidden_output_blocks_records',
            'test_green_controls_are_separate_and_checked',
            'test_hardlinked_destinations_refused',
            'test_inspection_failure_retains_subprocess_diagnostics',
            'test_invalid_manifests_refuse_records',
            'test_leading_dash_scripts_execute',
            'test_low_cpu_work_can_exceed_old_wall_limit',
            'test_normally_exiting_step_stops_its_group',
            'test_parsed_manifest_bytes_match_fingerprint',
            'test_private_patches_ignore_ancestor_git_context',
            'test_recheck_io_causes_preserved',
            'test_render_preserves_surrounding_ledger',
            'test_render_rejects_incomplete_or_failed_rows',
            'test_skipped_unittest_control_refused',
            'test_stale_render_fifo_refuses_without_records',
            'test_symlink_inputs_are_refused',
            'test_term_ignoring_group_is_stopped',
            'test_timeout_is_setup_error',
            'test_truncated_output_cannot_pass',
            'test_unexpected_pass_and_unrelated_error_are_failures',
            'test_unnormalized_inputs_refuse_before_materialization',
            'test_unsupported_manifests_write_failed_json',
            'test_unsupported_runtime_refuses_before_spawn',
        }
        changes = [
            ("assertion-verdict", 'require(matches_red(row["red"], variant["red"], markers),', 'require(True,',
             "FAIL: test_unexpected_pass_and_unrelated_error_are_failures"),
            ("publication-verdict", 'require(row["status"] == outcome(kind) and row["restored"] is True and row["green_passed"] is True,',
             'require(True,', "FAIL: test_render_rejects_incomplete_or_failed_rows"),
            ("executable-mode", "target.chmod(mode)", "pass", "FAIL: test_executable_modes_preserved_and_fingerprinted"),
            ("hardlink-protection", "require(len(set(identities)) == len(identities) and not (set(identities) & protected_ids),", "require(True,",
             "FAIL: test_hardlinked_destinations_refused"),
            ("timeout-evidence", "timed_out = True", "timed_out = False", "FAIL: test_timeout_is_setup_error"),
            ("cpu-limit", 'self.cpu >= self.limit', 'False', "FAIL: test_cpu_limit_counts_live_and_waited_children"),
            ("wall-backstop", "PLANT_WALL_RATIO = 3", "PLANT_WALL_RATIO = 1", "FAIL: test_timeout_is_setup_error"),
            ("low-cpu-work", ', clock="cpu"', '', "FAIL: test_low_cpu_work_can_exceed_old_wall_limit"),
            ("control-verdict", 'require(matches(row["control"], manifest["green"]),', 'require(True,',
             "FAIL: test_green_controls_are_separate_and_checked"),
            ("script-operands", '["bash", "-euo", "pipefail", "--",', '["bash", "-euo", "pipefail",',
             "FAIL: test_leading_dash_scripts_execute"),
            ("skip-evidence", 'and all(s in output for s in wanted["contains"])\n            and not any(s in output for s in wanted.get("excludes", [])))',
             'and True)', "FAIL: test_skipped_unittest_control_refused"),
            ("bounded-capture", "budget = clock.remaining() if clock else execution_deadline - time.monotonic()", "budget = timeout",
             "FAIL: test_detached_stdio_does_not_block_failure_json"),
            ("truncated-evidence", "output_truncated = output_truncated or any(len(data) > OUTPUT_LIMIT for data in output)",
             "output_truncated = False", "FAIL: test_truncated_output_cannot_pass"),
            ("manifest-empty", "and (variants or controls)", "and True", "FAIL: test_invalid_manifests_refuse_records"),
            ("manifest-zero-red", "1 <= code <= 125 if red", "0 <= code <= 125 if red", "FAIL: test_invalid_manifests_refuse_records"),
            ("manifest-no-assertion", 'require(bool(value.get("contains")),', 'require(True,', "FAIL: test_invalid_manifests_refuse_records"),
            ("step-evidence", "return (valid_step(result) and type", "return (True and type",
             "FAIL: test_render_rejects_incomplete_or_failed_rows"),
            ("recheck-cause", '\"; \".join(failures.values())', '\"lost input failure\"',
             "FAIL: test_recheck_io_causes_preserved"),
            ("private-git", '"--git-dir=" + str(git_context.resolve()), "--work-tree=" + str(root.resolve()),',
             '', "FAIL: test_private_patches_ignore_ancestor_git_context"),
            ("disk-bound", "room = OUTPUT_LIMIT - counts[key.fileobj]", "room = len(chunk)",
             "FAIL: test_continuous_output_keeps_spools_bounded"),
            ("regular-input", "os.O_RDONLY | os.O_NONBLOCK", "os.O_RDONLY",
             "FAIL: test_fifo_input_fails_without_waiting"),
            ("symlink-input", "require(not current.is_symlink(),", "require(True,",
             "FAIL: test_symlink_inputs_are_refused"),
            ("forbidden-output", 'and not any(s in output for s in wanted.get("excludes", []))', 'and True',
             "FAIL: test_forbidden_output_blocks_records"),
            ("parallel-reader", "def load_manifest(path):", "def unchecked(path):\n    return path.read_text()\n\n\ndef load_manifest(path):",
             "FAIL: test_external_read_paths_are_centralized"),
            ("manifest-reader", "data, mode = read_regular(path)\n    manifest = parse_json(data)",
             'data, mode = path.read_bytes(), __import__("stat").S_IMODE(path.stat().st_mode)\n    manifest = parse_json(data)',
             "FAIL: test_unsupported_manifests_write_failed_json"),
            ("render-manifest-reader", "data, mode = read_regular(path)\n    manifest = parse_json(data)",
             'data, mode = path.read_bytes(), __import__("stat").S_IMODE(path.stat().st_mode)\n    manifest = parse_json(data)',
             "FAIL: test_stale_render_fifo_refuses_without_records"),
            ("manifest-fingerprint", 'require(before["manifest"] == parsed,', 'require(True,',
             "FAIL: test_parsed_manifest_bytes_match_fingerprint"),
            ("background-group", "for requested_signal, signal_deadline in ((signal.SIGTERM, term_deadline), (signal.SIGKILL, deadline)):",
             "for requested_signal, signal_deadline in ((signal.SIGTERM, term_deadline),):", "FAIL: test_term_ignoring_group_is_stopped"),
            ("normally-exiting-group", "for requested_signal, signal_deadline in ((signal.SIGTERM, term_deadline), (signal.SIGKILL, deadline)):",
             "for requested_signal, signal_deadline in ():", "FAIL: test_normally_exiting_step_stops_its_group"),
            ("runtime-support", 'require(callable(getattr(os, "waitid", None)) and hasattr(os, "WNOWAIT"),',
             'require(True,', "FAIL: test_unsupported_runtime_refuses_before_spawn"),
            ("manifest-cause", 'require(all(v is not None for v in before.values()),',
             'require(before["manifest"] == parsed, "manifest changed after parsing")\n            require(all(v is not None for v in before.values()),',
             "FAIL: test_disappearing_manifest_preserves_cause"),
            ("ledger-preservation", "text = before + block + after", "text = block",
             "FAIL: test_render_preserves_surrounding_ledger"),
        ]
        budgets = json.loads(BUDGETS.read_text())
        documents = {name: row for name, row in budgets["documents"].items() if "variants" in row}
        declared = [name for row in documents.values() for name in row["variants"]]
        self.assertEqual(sorted(declared), sorted(row[0] for row in changes))
        self.assertEqual(len(declared), len(set(declared)))
        detectors = {method for row in changes for method in guard_methods(row[0], row[3])}
        self.assertEqual(detectors, expected_detectors)
        partition = int(os.environ.get("CHECKED_PLANT_GUARD_PART", "1"))
        declaration = documents[f"checked-plant-guards-{partition}.md"]
        changes = [row for row in changes if row[0] in declaration["variants"]]
        (self.root / "budgets.json").write_bytes(BUDGETS.read_bytes())
        probe = self.root / "CaseProbe"
        probe.touch()
        case_aliases = (self.root / "caseprobe").exists()
        probe.unlink()
        for name, old, new, marker in changes:
            extra_core = None
            target = next(name for name, text in sources.items() if old in text)
            original = sources[target]
            self.assertGreaterEqual(original.count(old), 1)
            patch = name + ".patch"
            methods = guard_methods(name, marker)
            required = [marker, "FAILED (failures="]
            if name == "symlink-input":
                required.append(SYMLINK_ACCEPTED)
            if name != "hardlink-protection" or case_aliases:
                required.extend("FAIL: " + method for method in methods[1:])
            selected = " ".join("RunnerTests." + method for method in methods)
            check_script = ('env CHECKED_PLANT_BIN="${PWD}/candidate" CHECKED_TIMEOUT_BUDGETS="${PWD}/budgets.json" '
                          'CHECKED_PLANT_DETACHED_BIN="${PWD}/detached.py" '
                          'uv run --no-project regressions.py ' + selected + ' -q\n')
            (self.root / "contracts.sh").write_text(check_script)
            mutated = original.replace(old, new)
            if name == "recheck-cause":
                extra_core = sources["checked_core.py"].replace('for name in ("stdout", "stderr"):', 'for name in ():')
                mutated += '\ndef unchecked_cause():\n    try:\n        raise ValueError("sample")\n    except ValueError as failure:\n        return str(failure)\n'
            if name == "manifest-empty":
                extra_core = sources["checked_core.py"].replace('require(not path.is_absolute() and all(p not in ("", ".", "..") for p in value.split("/")),', 'require(True,')
            if name == "private-git":
                self.assertEqual(mutated.count("git_boundary=True"), 1)
                mutated = mutated.replace("git_boundary=True", "git_boundary=False")
            (self.root / patch).write_text(
                self.patch_for(target, original, mutated)
                + (self.patch_for("checked_core.py", sources["checked_core.py"], extra_core) if extra_core is not None else "")
                )
            required.append(f"Ran {len(methods)} test" + ("s" if len(methods) != 1 else ""))
            variant = dict(name=name, patch=patch,
                           red=dict(exit_code=1, contains=required, excludes=["\nERROR:", ", skipped="]))
            self.manifest = dict(
                inputs=["candidate", "checked_core.py", "checked-gate", "regressions.py", *support, "contracts.sh", "detached.py", "budgets.json", patch],
                check="contracts.sh", timeout=budgets["checks"][name], git_timeout=budgets["git_timeout"],
                green=dict(exit_code=0, contains=[f"Ran {len(methods)} test", "\nOK\n"],
                           excludes=["skipped", "SKIP", "ERROR:"]), variants=[variant])
            result = self.execute()
            self.assertEqual(self.code, 0, restart_diagnostic(result, retain=self.code != 0, fixture=name))
            self.assertEqual([r["status"] for r in result["results"]], ["red"])
            for row in result["results"]:
                core.validate_plan_observations(row["execution_plan"], row["executed_steps"])
                for observation in row["executed_steps"]:
                    allocation = observation["supervision"]["allocation"]
                    recorded = self.runtime.states()[allocation["scope"]]
                    self.assertEqual(recorded["parent"], allocation["parent"])
                    self.assertTrue(core.allocation_matches_limit(recorded))
            self.assertEqual(self.render(), 0)

    def test_input_and_evidence_destinations_protected(self):
        self.execute()
        for target in [self.path, self.subject, self.out / "results.json"]:
            with self.assertRaises(ValueError):
                runner.render(self.out / "results.json", target, self.status)
        with self.assertRaises(FileExistsError):
            runner.run(self.path, self.out)


if __name__ == "__main__":
    if os.environ.get("CHECKED_PLANT_BEHAVIOR_ONLY") == "1":
        names = unittest.defaultTestLoader.getTestCaseNames(RunnerTests)
        unittest.main(defaultTest=["RunnerTests." + name for name in names if name != "test_runner_guards_detect_their_own_plants"])
    else:
        unittest.main()
