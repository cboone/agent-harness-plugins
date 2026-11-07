#!/usr/bin/env bash
set -euo pipefail

function main() {
  bash "${PWD}/docs/reviews/2026-11-07-checked-gate-environment-plants/check.sh" \
    test_released_receipt_remains_verifiable \
    test_legacy_specs_still_inherit_and_keep_schema \
    test_control_writer_never_persists_raw_bytes \
    test_final_flush_failure_retains_observed_eof \
    test_action_environment_is_scrubbed \
    test_external_signal_eof_before_controller_masks_uncertain_suffix \
    test_interrupted_flush_failure_keeps_primary_error \
    test_capture_failure_observations_are_centralized \
    test_command_signaled_after_output_masks_uncertain_suffix \
    test_scrubber_masks_union_of_overlapping_secrets \
    test_failure_messages_mask_overlapping_secrets
}

main "$@"
