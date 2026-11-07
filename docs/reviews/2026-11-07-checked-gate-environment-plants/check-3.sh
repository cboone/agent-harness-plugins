#!/usr/bin/env bash
set -euo pipefail

function main() {
  bash "${PWD}/docs/reviews/2026-11-07-checked-gate-environment-plants/check.sh" \
    test_released_receipt_remains_verifiable \
    test_legacy_specs_still_inherit_and_keep_schema \
    test_journal_rejects_dynamic_metadata_collisions_before_append \
    test_command_metadata_collision_refuses_before_launch \
    test_secret_manifest_collision_refuses_before_publication \
    test_secret_execution_path_collisions_refuse_without_path_evidence \
    test_verify_refuses_current_secret_manifest_collision \
    test_verify_refuses_current_secret_fingerprint_collision \
    test_cli_environment_root_and_named_prerequisites \
    test_cli_failed_receipts_refuse_by_outcome \
    test_unknown_keys_cannot_silently_disable_environment
}

main "$@"
