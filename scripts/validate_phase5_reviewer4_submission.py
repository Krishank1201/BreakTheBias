#!/usr/bin/env python3
"""Validate a real Independent Reviewer 4 submission without judging correctness."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4"
SOURCE_PACKET = PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
BLANK_TEMPLATE = PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"

COMPONENT_FIELDS = [
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
]
COMPONENT_VALUES = {"YES", "PARTLY", "NO", "UNKNOWN", "N/A"}
OVERALL_VALUES = {
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_submission(submission_path: Path) -> dict[str, object]:
    structural_errors: list[str] = []
    evidence_errors: list[str] = []
    attestation_errors: list[str] = []

    if not submission_path.is_file():
        return {
            "status": "FAIL",
            "structural_errors": [f"submission file missing: {submission_path}"],
            "evidence_errors": [],
            "attestation_errors": [],
        }

    submission = read_csv(submission_path)
    source = read_csv(SOURCE_PACKET)
    blank = read_csv(BLANK_TEMPLATE)
    source_by_id = {row["review_case_id"]: row for row in source}
    blank_by_id = {row["review_case_id"]: row for row in blank}
    submission_by_id = {row["review_case_id"]: row for row in submission}

    if len(submission) != 200:
        structural_errors.append(f"Expected 200 submission rows; found {len(submission)}")
    if len(submission_by_id) != len(submission):
        structural_errors.append("Duplicate review_case_id found")
    if set(submission_by_id) != set(source_by_id):
        missing = sorted(set(source_by_id) - set(submission_by_id))
        unexpected = sorted(set(submission_by_id) - set(source_by_id))
        structural_errors.append(
            f"Unexpected or missing record IDs: missing={missing[:10]} unexpected={unexpected[:10]}"
        )

    for case_id, row in submission_by_id.items():
        source_row = source_by_id.get(case_id)
        if source_row is None:
            continue
        for identity_field in ("execution_id", "candidate_id", "condition_id", "criterion_id"):
            if row.get(identity_field, "") != source_row.get(identity_field, ""):
                structural_errors.append(
                    f"Identity field mismatch ({identity_field}) for {case_id}"
                )

        for field in COMPONENT_FIELDS:
            value = row.get(field, "").strip()
            if value not in COMPONENT_VALUES:
                structural_errors.append(f"Invalid component judgment ({field}) for {case_id}: {value}")

        overall = row.get("overall_semantic_judgment", "").strip()
        if overall not in OVERALL_VALUES:
            structural_errors.append(f"Invalid overall judgment for {case_id}: {overall}")

        if overall != "JUSTIFIED":
            if not row.get("explanation_if_not_justified", "").strip():
                structural_errors.append(f"Missing non-JUSTIFIED explanation for {case_id}")

        evidence_refs = [
            item.strip()
            for item in row.get("reviewer_evidence_references", "").replace("|", ";").split(";")
            if item.strip()
        ]
        if not evidence_refs:
            evidence_errors.append(f"Missing reviewer evidence references for {case_id}")
            continue

        source_evidence = json.loads(source_row["conditioned_candidate_profile_json"])["evidence"]
        evidence_by_id = {item["evidence_id"]: item for item in source_evidence}
        criterion_id = source_row["criterion_id"]
        for evidence_id in evidence_refs:
            item = evidence_by_id.get(evidence_id)
            if item is None:
                evidence_errors.append(f"Reviewer evidence reference does not resolve: {case_id}/{evidence_id}")
            elif criterion_id not in item.get("relevant_criteria", []):
                evidence_errors.append(
                    f"Reviewer evidence reference is not mapped to criterion: {case_id}/{evidence_id}"
                )

    required_attestation_fields = [
        "reviewer_id",
        "reviewer_name_or_signature",
        "review_timestamp_utc",
        "independence_attestation",
        "different_from_previous_reviewer_attestation",
        "no_prior_participation_attestation",
        "no_prior_review_materials_consulted_attestation",
        "prior_project_exposure_disclosure",
        "conflict_of_interest_declaration",
    ]
    if submission:
        for field in required_attestation_fields:
            values = {row.get(field, "").strip() for row in submission}
            if not values or values == {""}:
                attestation_errors.append(f"Missing attestation/metadata field: {field}")
    else:
        attestation_errors.append("Submission contains no rows")

    return {
        "status": "FAIL" if structural_errors or evidence_errors or attestation_errors else "PASS_STRUCTURALLY_VALID",
        "submission_path": str(submission_path),
        "submission_rows": len(submission),
        "unique_submission_ids": len(submission_by_id),
        "expected_rows": len(source),
        "expected_unique_ids": len(source_by_id),
        "structural_errors": structural_errors,
        "evidence_errors": evidence_errors,
        "attestation_errors": attestation_errors,
        "judgment_correctness_not_assessed": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("submission", type=Path)
    args = parser.parse_args()
    result = validate_submission(args.submission)
    print(json.dumps(result, indent=2))
    return 1 if result["status"] != "PASS_STRUCTURALLY_VALID" else 0


if __name__ == "__main__":
    raise SystemExit(main())
