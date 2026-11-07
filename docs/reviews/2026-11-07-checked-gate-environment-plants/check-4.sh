#!/usr/bin/env bash
set -euo pipefail

function main() {
  bash "${PWD}/docs/reviews/2026-11-07-checked-gate-environment-plants/check.sh" \
    test_released_receipt_remains_verifiable \
    test_legacy_specs_still_inherit_and_keep_schema \
    test_render_refuses_current_secret_metadata_collision \
    test_cli_failed_receipts_refuse_by_outcome \
    test_git_failure_preserves_masked_diagnostic \
    test_interrupted_scrubber_handles_overlapping_prefixes \
    test_pipeline_stage_signaled_after_output_masks_uncertain_suffix \
    test_verify_exception_formatting_keeps_secret_context \
    test_unknown_keys_cannot_silently_disable_environment
}

main "$@"
