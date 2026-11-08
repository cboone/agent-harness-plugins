"""Check snapshot command policy through the actual catalog validator."""

import os
from pathlib import Path
import subprocess
import sys
import unittest

from helper_snapshot_judge import prerequisite

ROOT = Path(__file__).resolve().parents[1]


class InvocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = dict(os.environ, REPO_ROOT=str(ROOT))
        result = subprocess.run([str(ROOT / "tests/fixtures/validate-plugin-fixture"), "snapshot-verified"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        if result.returncode != 0 or "All plugin validations passed." not in result.stdout:
            raise RuntimeError("verified-invocation-control: " + result.stdout + result.stderr)

    def scenario(self, name):
        env = dict(os.environ, REPO_ROOT=str(ROOT))
        result = subprocess.run([str(ROOT / "tests/fixtures/validate-plugin-fixture"), name],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        if result.returncode not in (0, 1) or "Codex skill inventory:" not in result.stdout:
            raise RuntimeError("validator-instrument-active: " + result.stdout + result.stderr)
        return result

    def test_direct_cache_is_refused(self):
        result = self.scenario("snapshot-direct-cache")
        self.assertEqual(result.returncode, 1, "direct-cache-refusal: " + result.stdout + result.stderr)
        self.assertIn("invokes a snapshot helper directly", result.stdout)

    def test_direct_alias_is_refused(self):
        result = self.scenario("snapshot-direct-alias")
        self.assertEqual(result.returncode, 1, "direct-alias-refusal: " + result.stdout + result.stderr)
        self.assertIn("invokes a snapshot helper directly", result.stdout)

    def test_script_guard_is_enforced(self):
        for scenario in ("script", "scope-pr", "scope-until", "edit"):
            with self.subTest(scenario=scenario):
                result = self.scenario("snapshot-unguarded-" + scenario)
                self.assertEqual(result.returncode, 1, "script-guard-refusal: " + result.stdout + result.stderr)
                self.assertIn("snapshot guard must stop explicitly", result.stdout)

    def test_guard_presence_is_enforced(self):
        result = self.scenario("snapshot-missing-guard")
        self.assertEqual(result.returncode, 1, "guard-presence-refusal: " + result.stdout + result.stderr)
        self.assertIn("requires one explicit snapshot guard", result.stdout)
        for path in ("review-pr-with-codex/scripts/codex-aspects", "review-pr-with-codex/scripts/review-scope",
                     "review-until-clean/scripts/review-scope", "review-anti-patterns/scripts/check-edit-worktree",
                     "review-pr-with-codex/scripts/review-git.bash", "review-until-clean/scripts/review-git.bash"):
            self.assertIn("plugins/" + path + " requires one explicit snapshot guard", result.stdout)

    def test_library_load_stop_is_enforced(self):
        result = self.scenario("snapshot-unguarded-load")
        self.assertEqual(result.returncode, 1, "library-load-stop-refusal: " + result.stdout + result.stderr)
        self.assertIn("policy load must stop explicitly", result.stdout)
        for path in ("review-pr-with-codex/scripts/codex-aspects", "review-pr-with-codex/scripts/review-scope",
                     "review-until-clean/scripts/review-scope"):
            self.assertIn("plugins/" + path + ":", result.stdout)

    def test_library_guard_is_enforced(self):
        result = self.scenario("snapshot-unguarded-library")
        self.assertEqual(result.returncode, 1, "library-guard-refusal: " + result.stdout + result.stderr)
        self.assertIn("snapshot guard must stop explicitly", result.stdout)
        for plugin in ("review-pr-with-codex", "review-until-clean"):
            self.assertIn("plugins/" + plugin + "/scripts/review-git.bash:", result.stdout)

    def test_direct_library_is_refused(self):
        result = self.scenario("snapshot-direct-library")
        self.assertEqual(result.returncode, 1, "direct-library-refusal: " + result.stdout + result.stderr)
        self.assertIn("directly loads review-git.bash", result.stdout)

    def test_wrapped_settings_are_enforced(self):
        for setting in ("approval", "offline"):
            with self.subTest(setting=setting):
                result = self.scenario("snapshot-wrapped-no-" + setting)
                self.assertEqual(result.returncode, 1, "wrapped-setting-refusal: " + result.stdout + result.stderr)
                self.assertIn("runs codex exec without", result.stdout)

    def test_evidence_guards_are_enforced(self):
        for command in ("allow-fallback", "reply-failure"):
            with self.subTest(command=command):
                result = self.scenario("snapshot-unguarded-" + command)
                self.assertEqual(result.returncode, 1, "evidence-guard-refusal: " + result.stdout + result.stderr)
                self.assertIn("snapshot guard without explicit exit 1", result.stdout)

    def test_verified_command_is_accepted(self):
        result = self.scenario("snapshot-verified")
        self.assertEqual(result.returncode, 0, "verified-invocation-control: " + result.stdout + result.stderr)
        self.assertIn("All plugin validations passed.", result.stdout)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--case" and sys.argv[2] in unittest.defaultTestLoader.getTestCaseNames(InvocationTests):
        suite = unittest.TestSuite([InvocationTests(sys.argv[2])])
    elif sys.argv[1:] == ["--resume"]:
        suite = unittest.TestSuite(InvocationTests(name) for name in (
            "test_script_guard_is_enforced", "test_library_guard_is_enforced",
            "test_direct_library_is_refused", "test_wrapped_settings_are_enforced",
            "test_verified_command_is_accepted"))
    elif sys.argv[1:]:
        raise SystemExit("unknown invocation test selection")
    else:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(InvocationTests)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    for test, detail in result.failures:
        print("ASSERTION verdict: " + getattr(test, "test_case", test).id().rsplit(".", 1)[-1] + ": fail")
    if result.errors:
        print("SETUP verdict: error")
        raise SystemExit(2)
    if result.wasSuccessful():
        print("ASSERTION verdict: helper-invocations: pass")
    raise SystemExit(0 if result.wasSuccessful() else 1)
