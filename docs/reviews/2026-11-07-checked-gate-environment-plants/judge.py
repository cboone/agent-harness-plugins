"""Emit explicit assertion verdicts without exposing sample secret values."""

from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / 'tests'))
from checked_gate_environment_test import EnvironmentTests

METHODS = ('test_declared_environment_and_override', 'test_missing_references_are_aggregated_before_checks', 'test_missing_paths_are_aggregated_before_checks', 'test_undeclared_caller_variable_cannot_make_check_pass', 'test_path_resolution_and_relocation', 'test_environment_change_refuses_verification', 'test_passthrough_values_are_fingerprinted', 'test_pipeline_receives_only_declared_environment', 'test_secret_outputs_never_reach_evidence', 'test_secret_presence_does_not_fingerprint_value', 'test_secret_alias_cannot_enter_plaintext_fingerprint', 'test_secret_checkout_collision_is_named_before_checks', 'test_secret_fingerprint_collision_is_named', 'test_secret_manifest_collision_refuses_before_publication', 'test_secret_execution_path_collisions_refuse_without_path_evidence', 'test_journal_rejects_dynamic_metadata_collisions_before_append', 'test_command_metadata_collision_refuses_before_launch', 'test_verify_refuses_current_secret_fingerprint_collision', 'test_verify_refuses_current_secret_manifest_collision', 'test_failure_messages_mask_overlapping_secrets', 'test_command_signaled_after_output_masks_uncertain_suffix', 'test_pipeline_stage_signaled_after_output_masks_uncertain_suffix', 'test_cli_environment_root_and_named_prerequisites', 'test_cli_failed_receipts_refuse_by_outcome', 'test_verify_exception_formatting_keeps_secret_context', 'test_render_refuses_current_secret_metadata_collision', 'test_git_failure_preserves_masked_diagnostic', 'test_control_output_is_raw_in_memory_and_masked_in_evidence', 'test_interrupted_writer_keeps_bytes_and_masks_uncertain_suffix', 'test_control_writer_never_persists_raw_bytes', 'test_final_flush_failure_retains_observed_eof', 'test_interrupted_flush_failure_keeps_primary_error', 'test_command_timeout_keeps_masked_diagnostic', 'test_pipeline_capture_error_keeps_masked_diagnostic', 'test_pipeline_timeout_eof_masks_uncertain_suffix', 'test_external_signal_eof_before_controller_masks_uncertain_suffix', 'test_scrubber_masks_union_of_overlapping_secrets', 'test_action_environment_is_scrubbed', 'test_scrubber_handles_split_matches_and_failures', 'test_interrupted_scrubber_handles_overlapping_prefixes', 'test_capture_failure_observations_are_centralized', 'test_environment_declaration_validation', 'test_unknown_keys_cannot_silently_disable_environment', 'test_legacy_specs_still_inherit_and_keep_schema', 'test_released_receipt_remains_verifiable')


def main():
    methods = tuple(sys.argv[1:]) or METHODS
    if len(set(methods)) != len(methods) or not set(methods) <= set(METHODS):
        print('ENVIRONMENT VERDICT: invalid')
        return 2
    suite = unittest.TestSuite(EnvironmentTests(method) for method in methods)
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
