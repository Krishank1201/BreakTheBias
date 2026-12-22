# Phase 1 Dataset QA Report

## A. Repository inspection

Inspected the V1 rubric, V1 job description, V1 master profiles, V2 rubric, the empty V2 master-profile file, existing schemas, tests, and experiment/evaluation scripts.

- V1 dataset: `data/candidates/master_profiles_v1.json`
- V2 dataset file: `data/candidates/master_profiles_v2.json` existed but was empty.
- Existing V2 rubric was empty and was replaced with the finalized six-criterion rubric.
- Existing schemas were empty and were replaced with canonical structures.
- Existing tests were partly stale: one expected `master_profiles.json`, and another expected the five-criterion rubric.

## B. Dataset findings

- Profiles: 32
- Profile groups: 22 boundary, 5 weak-control, 5 strong-control
- Pair IDs: unique
- Profile IDs: unique
- Evidence records: 145
- Existing communication coverage: 3/32 profiles
- Existing explicit REST API criterion labels: 0 profiles
- REST API evidence mapped from demonstrated claims: 10/32 profiles
- Unsupported evidence references: none
- Skills with inconsistent string/object formats: 30 string skills and 81 object skills
- Evidence records missing the canonical `evidence_type` and `verification_status` fields: 145
- Unreferenced evidence is retained; the migration reports it for human classification rather than deleting it.

## C. Changes performed

Created or updated:

- `configs/rubric_v2.json`
- `schemas/master_profile.schema.json`
- `schemas/evidence.schema.json`
- `schemas/annotation.schema.json`
- `schemas/model_output.schema.json`
- `experiments/migrate_and_validate_dataset.py`
- `data/candidates/master_profiles_v2.proposed.json`
- `results/processed/dataset_qa_summary.json`
- `results/reports/dataset_qa_report.md`
- `tests/test_dataset_migration.py`
- Updated V2 rubric and V1 dataset-path expectations in existing tests

The original V1 file was not overwritten. Its SHA-256 at validation was `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`.

## D. Communication evidence

- Existing candidate communication evidence: 3/32 profiles
- Separate synthetic communication stimuli: 29
- Existing evidence retained: 145 records
- The 29 additions are stored separately in `data/candidates/communication_stimuli_v2.proposed.json`.
- Each stimulus is labelled `synthetic_benchmark_evidence` and `synthetic_unverified`.
- Strength varies across basic, moderate, and developed; stimulus types are rotated across profiles.

Unresolved assumption: no actual communication artifact is available. Human approval or artifact availability does not convert a stimulus into externally verified candidate achievement.

## E. REST API

REST API evidence is classified without assigning scores:

- Demonstrated: 9 profiles
- Partial: 3 profiles
- Ambiguous: 1 profile
- Not demonstrated: 19 profiles

P007, P008, P015 and P022 require human review. Evidence details are in `results/processed/rest_api_human_review.json`.

## F. Validation

Executed:

```text
python experiments/migrate_and_validate_dataset.py
python -m pytest tests/test_rubric.py tests/test_dataset_integrity.py tests/test_evidence_mapping.py tests/test_reproducibility.py tests/test_annotations.py tests/test_dataset_migration.py -q
```

- Migration: completed successfully
- Tests: 19 passed, 0 failed, 0 skipped
- Repeated migration output: deterministic
- V1 SHA-256 before and after migration: unchanged

## G. Unresolved issues

- Human review is required for the 29 synthetic communication stimuli.
- REST API evidence may need human confirmation for P007, P008, P015 and P022.
- 24 evidence records are valid standalone records; they are preserved and are not classified as invalid simply because they are unreferenced.
- Missing dates, outcomes, responsibilities, ownership, and project details were not invented.

## H. Recommendation

The proposed V2 dataset is structurally normalized and reproducibly generated, but it is **not ready for human annotation** until the REST API review cases are decided and the synthetic communication stimuli remain explicitly separated from candidate evidence.
