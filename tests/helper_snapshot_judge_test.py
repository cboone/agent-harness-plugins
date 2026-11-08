"""Prerequisites are errors in fixtures and bodies; contract assertions are failures."""

import io
import unittest

from helper_snapshot_judge import prerequisite


class JudgeTests(unittest.TestCase):
    def run_case(self, case):
        return unittest.TextTestRunner(stream=io.StringIO()).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(case))

    def test_contract_assertion_is_failure(self):
        class Case(unittest.TestCase):
            def test_selected(self):
                self.assertEqual(1, 0, "contract-status")
        result = self.run_case(Case)
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(result.errors, [])

    def test_body_prerequisite_is_error(self):
        class Case(unittest.TestCase):
            def test_selected(self):
                prerequisite(False, "copied input missing")
        result = self.run_case(Case)
        self.assertEqual(result.failures, [], "body prerequisite credited")
        self.assertEqual(len(result.errors), 1)

    def test_subtest_prerequisite_is_error(self):
        class Case(unittest.TestCase):
            def test_selected(self):
                with self.subTest(value=1):
                    prerequisite(False, "fixture tool missing")
        result = self.run_case(Case)
        self.assertEqual(result.failures, [], "subtest prerequisite credited")
        self.assertEqual(len(result.errors), 1)

    def test_fixture_prerequisites_are_errors(self):
        for phase in ("setUp", "setUpClass", "tearDown", "tearDownClass", "cleanup", "classCleanup"):
            with self.subTest(phase=phase):
                def invalid_prerequisite(*args):
                    prerequisite(False, "fixture prerequisite")
                class Case(unittest.TestCase):
                    def test_selected(self):
                        pass
                if phase == "cleanup":
                    def setup(case):
                        case.addCleanup(invalid_prerequisite)
                    Case.setUp = setup
                elif phase == "classCleanup":
                    def setup_class(cls):
                        cls.addClassCleanup(invalid_prerequisite)
                    Case.setUpClass = classmethod(setup_class)
                elif phase.endswith("Class"):
                    setattr(Case, phase, classmethod(invalid_prerequisite))
                else:
                    setattr(Case, phase, invalid_prerequisite)
                result = self.run_case(Case)
                self.assertEqual(result.failures, [], "fixture prerequisite credited")
                self.assertEqual(len(result.errors), 1)

    def test_async_prerequisites_are_errors(self):
        for phase in ("asyncSetUp", "asyncTearDown", "asyncCleanup"):
            with self.subTest(phase=phase):
                async def invalid_prerequisite(*args):
                    prerequisite(False, "async prerequisite")
                class Case(unittest.IsolatedAsyncioTestCase):
                    async def test_selected(self):
                        pass
                if phase == "asyncCleanup":
                    async def setup(case):
                        case.addAsyncCleanup(invalid_prerequisite)
                    Case.asyncSetUp = setup
                else:
                    setattr(Case, phase, invalid_prerequisite)
                result = self.run_case(Case)
                self.assertEqual(result.failures, [], "async prerequisite credited")
                self.assertEqual(len(result.errors), 1)


if __name__ == "__main__":
    unittest.main()
