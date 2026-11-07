#!/usr/bin/env bash
set -euo pipefail

function main() {
  bash "${PWD}/docs/reviews/2026-11-07-checked-gate-environment-plants/check.sh" \
    test_released_receipt_remains_verifiable \
    test_legacy_specs_still_inherit_and_keep_schema \
    test_missing_references_are_aggregated_before_checks \
    test_missing_paths_are_aggregated_before_checks \
    test_undeclared_caller_variable_cannot_make_check_pass \
    test_environment_change_refuses_verification \
    test_secret_outputs_never_reach_evidence \
    test_command_timeout_keeps_masked_diagnostic \
    test_pipeline_capture_error_keeps_masked_diagnostic \
    test_control_output_is_raw_in_memory_and_masked_in_evidence \
    test_secret_checkout_collision_is_named_before_checks
}

main "$@"
