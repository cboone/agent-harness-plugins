"""Emit explicit assertion verdicts without exposing sample secret values."""

from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / 'tests'))
from checked_gate_environment_test import EnvironmentTests

METHODS = (
    'test_missing_references_are_aggregated_before_checks',
    'test_missing_paths_are_aggregated_before_checks',
    'test_undeclared_caller_variable_cannot_make_check_pass',
    'test_environment_change_refuses_verification',
    'test_secret_outputs_never_reach_evidence',
    'test_legacy_specs_still_inherit_and_keep_schema',
    'test_released_receipt_remains_verifiable',
)


def main():
    suite = unittest.TestSuite(EnvironmentTests(method) for method in METHODS)
    result = unittest.TestResult()
    suite.run(result)
    if result.errors or result.skipped or result.expectedFailures or result.unexpectedSuccesses:
        print('ENVIRONMENT VERDICT: invalid')
        for test, _ in result.errors:
            print('ENVIRONMENT ERROR: ' + test.id().rsplit('.', 1)[-1])
        return 2
    for test, _ in result.failures:
        print('ENVIRONMENT ASSERTION: ' + test.id().rsplit('.', 1)[-1])
    print('ENVIRONMENT VERDICT: ' + ('red' if result.failures else 'green'))
    return 1 if result.failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
