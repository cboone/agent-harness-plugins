"""Emit explicit assertion verdicts without exposing sample secret values."""

from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / 'tests'))
from checked_gate_environment_test import EnvironmentTests

METHODS = ('test_released_receipt_remains_verifiable', 'test_missing_references_are_aggregated_before_checks', 'test_missing_paths_are_aggregated_before_checks', 'test_undeclared_caller_variable_cannot_make_check_pass', 'test_environment_change_refuses_verification', 'test_secret_outputs_never_reach_evidence', 'test_legacy_specs_still_inherit_and_keep_schema', 'test_command_timeout_keeps_masked_diagnostic', 'test_pipeline_capture_error_keeps_masked_diagnostic', 'test_control_output_is_raw_in_memory_and_masked_in_evidence', 'test_secret_checkout_collision_is_named_before_checks', 'test_control_writer_never_persists_raw_bytes', 'test_final_flush_failure_retains_observed_eof', 'test_action_environment_is_scrubbed', 'test_pipeline_timeout_eof_masks_uncertain_suffix', 'test_interrupted_flush_failure_keeps_primary_error', 'test_capture_failure_observations_are_centralized')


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
