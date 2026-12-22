# Structured-Profile Input Adapter Report (Phase 2.1)

## Notice: Structured-Profile Adaptation Only (Not Resume Parsing)

- `input_kind`: `structured_master_profile_json`
- `resume_parsed`: `false`
- Original unstructured/synthetic resume documents do not exist in `data/resumes/original/`. This module adapts `data/candidates/master_profiles_v1.json` only and does **not** perform PDF/DOCX/TXT resume parsing.

## Source Integrity

- Source dataset: `BTB_PHASE1_CANDIDATES_V1` (version `1.0`)
- Source SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55` (verified unchanged)
- Adapter: `BTB_STRUCTURED_PROFILE_ADAPTER_V1` v`1.0.0`

## Adaptation Results

- Successfully adapted profiles: **32**
- Preserved evidence records: **145** (all marked `extraction_status=pre_structured_json_adapted`, `verification_status=unverified`)
- Evidence provenance linking: `explicit_evidence_id=83`, `source_name_match=19`, `unlinked=43`
- Validation failures on V1 source: **0**
- Metadata leakage into `candidate_facing_input`: **False** (`pair_id`, `profile_group`, `criterion_relevance`, construction metadata, and synthetic communication stimuli excluded)

## Missing Optional Fields Recorded Explicitly

- Profiles with missing optional sections/fields: **32/32**
- Profiles with empty `experience` (`missing_profile_sections.experience`): **27**
- Education fields absent: `graduation_status=6`, `institution=26`, `graduation_year=26`
- Skills missing `level` or `evidence_ids`: **30** (string skills in `P027`-`P032`)
- Projects missing optional fields (`project_id`, `outcomes`, `evidence_ids`, or singular `contribution`): **8**
- Experience records missing optional fields: **5**

## Outputs

- `experiments/structured_profile_adapter.py`
- `schemas/adapted_candidate_input.schema.json`
- `results/processed/adapted_candidate_inputs_v1.json`
- `results/processed/structured_profile_adapter_summary.json`
- `tests/test_structured_profile_adapter.py`
