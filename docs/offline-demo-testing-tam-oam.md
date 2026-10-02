(base) PS D:\STUDY\KLTN> .\.venv\Scripts\python.exe -m netpolguard validate-tam examples/tam/minimal.yaml
{
  "issues": [],
  "valid": true,
  "validationScope": "offline-structure-and-references"
}
(base) PS D:\STUDY\KLTN> .\.venv\Scripts\python.exe -m netpolguard validate-oam --tam examples/tam/minimal.yaml --oam examples/oam/match.json
{
  "issues": [],
  "valid": true,
  "validationScope": "offline-structure-and-references"
}
(base) PS D:\STUDY\KLTN> .\.venv\Scripts\python.exe -m netpolguard diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json --format markdown
# NetPolGuard TAM/OAM report

Status: **pass**; exit code: 0.

Coverage: 2/2 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| database-to-frontend | deny | match |
| frontend-to-database | allow | match |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.

(base) PS D:\STUDY\KLTN> $LASTEXITCODE
0
(base) PS D:\STUDY\KLTN> .\.venv\Scripts\python.exe docs/demo-offline.py
OFFLINE DEMO: synthetic observations; no Kubernetes connectivity measured.

CASE: match
# NetPolGuard TAM/OAM report

Status: **pass**; exit code: 0.

Coverage: 2/2 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| database-to-frontend | deny | match |
| frontend-to-database | allow | match |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.

CLI exit code: 0; expected: 0

CASE: under-and-over-permission
# NetPolGuard TAM/OAM report

Status: **drift**; exit code: 1.

Coverage: 2/2 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| database-to-frontend | deny | over-permission |
| frontend-to-database | allow | under-permission |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.

CLI exit code: 1; expected: 1

CASE: missing-attempt
# NetPolGuard TAM/OAM report

Status: **inconclusive**; exit code: 3.

Coverage: 1/2 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| database-to-frontend | deny | match |
| frontend-to-database | allow | inconclusive |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.

CLI exit code: 3; expected: 3

CASE: wrong-tam-hash
# NetPolGuard TAM/OAM report

Status: **invalid**; exit code: 2.

| Path | Code | Message |
|---|---|---|
| /metadata/tamSha256 | tam.mismatch | OAM belongs to different TAM content. |

CLI exit code: 2; expected: 2
(base) PS D:\STUDY\KLTN> .\.venv\Scripts\python.exe -m unittest discover -s tests -v
test_bad_timestamps_and_time_order (test_oam_diff.OamDiffTests.test_bad_timestamps_and_time_order) ... ok
test_cli_json_markdown_and_file_error (test_oam_diff.OamDiffTests.test_cli_json_markdown_and_file_error) ... ok
test_duplicate_probes_attempts_and_out_of_range (test_oam_diff.OamDiffTests.test_duplicate_probes_attempts_and_out_of_range) ... ok
test_empty_plan_has_zero_coverage (test_oam_diff.OamDiffTests.test_empty_plan_has_zero_coverage) ... ok
test_failed_controls_and_application_errors_are_not_deny (test_oam_diff.OamDiffTests.test_failed_controls_and_application_errors_are_not_deny) ... ok
test_identity_and_connection_mismatch (test_oam_diff.OamDiffTests.test_identity_and_connection_mismatch) ... ok
test_invalid_input_is_report_not_crash (test_oam_diff.OamDiffTests.test_invalid_input_is_report_not_crash) ... ok
test_known_drift_not_masked_by_other_incomplete_probe (test_oam_diff.OamDiffTests.test_known_drift_not_masked_by_other_incomplete_probe) ... ok
test_missing_attempt_is_inconclusive (test_oam_diff.OamDiffTests.test_missing_attempt_is_inconclusive) ... ok
test_missing_relation_never_passes_even_when_full_mode_claimed (test_oam_diff.OamDiffTests.test_missing_relation_never_passes_even_when_full_mode_claimed) ... ok
test_mixed_attempts_are_not_majority_vote (test_oam_diff.OamDiffTests.test_mixed_attempts_are_not_majority_vote) ... ok
test_order_independent_and_markdown (test_oam_diff.OamDiffTests.test_order_independent_and_markdown) ... ok
test_plan_and_attempt_references (test_oam_diff.OamDiffTests.test_plan_and_attempt_references) ... ok
test_refused_or_error_is_inconclusive_with_controls (test_oam_diff.OamDiffTests.test_refused_or_error_is_inconclusive_with_controls) ... ok
test_schema_example_and_nonmutation (test_oam_diff.OamDiffTests.test_schema_example_and_nonmutation) ... ok
test_tam_hash_binds_content_not_only_revision (test_oam_diff.OamDiffTests.test_tam_hash_binds_content_not_only_revision) ... ok
test_udp_silence_is_inconclusive_but_response_allows (test_oam_diff.OamDiffTests.test_udp_silence_is_inconclusive_but_response_allows) ... ok
test_under_and_over_permission (test_oam_diff.OamDiffTests.test_under_and_over_permission) ... ok
test_ambiguous_or_unsafe_yaml_is_rejected (test_tam.LoadingAndCliTests.test_ambiguous_or_unsafe_yaml_is_rejected) ... ok
test_cli_success_invalid_and_read_error (test_tam.LoadingAndCliTests.test_cli_success_invalid_and_read_error) ... ok
test_duplicate_json_and_nonfinite_numbers_are_rejected (test_tam.LoadingAndCliTests.test_duplicate_json_and_nonfinite_numbers_are_rejected) ... ok
test_extremely_long_integer_reports_input_error (test_tam.LoadingAndCliTests.test_extremely_long_integer_reports_input_error) ... ok
test_json_and_yaml_same_contract (test_tam.LoadingAndCliTests.test_json_and_yaml_same_contract) ... ok
test_size_encoding_extension_missing_file (test_tam.LoadingAndCliTests.test_size_encoding_extension_missing_file) ... ok
test_dangling_source_and_destination (test_tam.TamValidationTests.test_dangling_source_and_destination) ... ok
test_direction_port_protocol_and_namespace_are_distinct (test_tam.TamValidationTests.test_direction_port_protocol_and_namespace_are_distinct) ... ok
test_duplicate_and_conflicting_edges (test_tam.TamValidationTests.test_duplicate_and_conflicting_edges) ... ok
test_duplicate_ids_and_workload_aliases (test_tam.TamValidationTests.test_duplicate_ids_and_workload_aliases) ... ok
test_errors_are_deterministic (test_tam.TamValidationTests.test_errors_are_deterministic) ... ok
test_identifier_and_label_must_not_end_in_newline (test_tam.TamValidationTests.test_identifier_and_label_must_not_end_in_newline) ... ok
test_invalid_structure (test_tam.TamValidationTests.test_invalid_structure) ... ok
test_json_compatible_api_input_only (test_tam.TamValidationTests.test_json_compatible_api_input_only) ... ok
test_label_keys_values_and_escaped_error_paths (test_tam.TamValidationTests.test_label_keys_values_and_escaped_error_paths) ... ok
test_schema_is_valid_and_example_does_not_mutate (test_tam.TamValidationTests.test_schema_is_valid_and_example_does_not_mutate) ... ok
test_schema_rejects_unknown_missing_empty_and_version (test_tam.TamValidationTests.test_schema_rejects_unknown_missing_empty_and_version) ... ok

----------------------------------------------------------------------
Ran 35 tests in 0.387s

OK