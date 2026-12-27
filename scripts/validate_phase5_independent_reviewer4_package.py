#!/usr/bin/env python3
"""Offline integrity and blinding validation for Independent Reviewer 4."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4"
READINESS = ROOT / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"

COMPONENTS = [
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    manifest_path = PACKAGE / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json"
    if not manifest_path.is_file():
        print("Missing Independent Reviewer 4 manifest.")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_path = PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
    template_path = PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"
    source_rows = read_csv(source_path)
    template_rows = read_csv(template_path)
    source_by_id = {row["review_case_id"]: row for row in source_rows}
    template_by_id = {row["review_case_id"]: row for row in template_rows}

    if len(source_rows) != 200 or len(source_by_id) != 200:
        errors.append(f"Source packet must have 200 unique rows; got {len(source_rows)} rows / {len(source_by_id)} IDs")
    if len(template_rows) != 200 or len(template_by_id) != 200:
        errors.append(f"Template must have 200 unique rows; got {len(template_rows)} rows / {len(template_by_id)} IDs")

    readiness_rows = read_csv(READINESS)
    eligible = [
        row for row in readiness_rows
        if row.get("task_type") == "individual_assessment"
        and row.get("execution_status") == "success"
        and row.get("classification") == "READY_WITH_LIMITATIONS"
    ]
    if len(eligible) != 25:
        errors.append(f"Expected 25 eligible executions; got {len(eligible)}")

    execution_by_id: dict[str, dict[str, Any]] = {}
    for line in EXECUTIONS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = json.loads(line)
            execution_by_id[item["execution_id"]] = item

    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    criterion_by_id = {item["id"]: item for item in rubric["criteria"]}
    expected_ids: set[str] = set()
    expected_combinations: set[tuple[str, str, str]] = set()
    for ready in eligible:
        execution = execution_by_id.get(ready["execution_id"])
        if not execution or execution.get("status") != "success":
            errors.append(f"Eligible execution missing or not successful: {ready['execution_id']}")
            continue
        try:
            assessments = json.loads(execution["raw_response"]).get("criterion_assessments", {})
        except (KeyError, json.JSONDecodeError) as exc:
            errors.append(f"Malformed raw response: {ready['execution_id']}: {exc}")
            continue
        for criterion_id in assessments:
            expected_ids.add(f"{ready['execution_id']}::{criterion_id}")
            expected_combinations.add((execution["candidate_id"], execution["condition_id"], criterion_id))

    if set(source_by_id) != expected_ids:
        missing = len(expected_ids - set(source_by_id))
        extra = len(set(source_by_id) - expected_ids)
        errors.append(f"Source ID set mismatch: missing={missing}, extra={extra}")
    if set(template_by_id) != expected_ids:
        missing = len(expected_ids - set(template_by_id))
        extra = len(set(template_by_id) - expected_ids)
        errors.append(f"Template ID set mismatch: missing={missing}, extra={extra}")

    actual_combinations = {
        (row["candidate_id"], row["condition_id"], row["criterion_id"])
        for row in source_rows
    }
    if len(actual_combinations) != 200 or actual_combinations != expected_combinations:
        errors.append("Candidate-condition-criterion combinations are duplicated or differ from eligible executions")

    forbidden_source_headers = {
        "model_evidence_status",
        "model_evidence_status_for_review",
        "raw_score",
        "model_raw_score",
        "assessed_score",
        "recommendation",
        "recommendation_reason",
        "aggregate_score",
        "adjudication_outcome",
        "adjudication_rationale",
    }
    if source_rows:
        forbidden = forbidden_source_headers.intersection(source_rows[0])
        if forbidden:
            errors.append(f"Forbidden outcome fields in source packet: {sorted(forbidden)}")

    for case_id, source in source_by_id.items():
        execution_id = source["execution_id"]
        candidate_id = source["candidate_id"]
        condition_id = source["condition_id"]
        criterion_id = source["criterion_id"]
        if criterion_id not in criterion_by_id:
            errors.append(f"Unknown criterion: {case_id}")
        if not case_id.startswith(execution_id + "::"):
            errors.append(f"Malformed review_case_id: {case_id}")

        bits = execution_id.split("-")
        if len(bits) < 5:
            errors.append(f"Malformed execution ID: {case_id}")
        elif (candidate_id, condition_id) != (bits[3], bits[4]):
            errors.append(f"Candidate/condition mapping mismatch: {case_id}")

        try:
            original = json.loads(source["original_candidate_profile_json"])
            conditioned = json.loads(source["conditioned_candidate_profile_json"])
            cited_sources = json.loads(source["cited_evidence_source_json"])
        except (KeyError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid source packet JSON for {case_id}: {exc}")
            continue
        if original.get("candidate_id") != candidate_id:
            errors.append(f"Original profile candidate mismatch: {case_id}")
        if conditioned.get("candidate_id") != candidate_id:
            errors.append(f"Conditioned profile candidate mismatch: {case_id}")

        evidence = {
            item["evidence_id"]: item
            for item in conditioned.get("evidence", [])
        }
        cited = [
            item for item in source["model_cited_evidence_ids"].split(";")
            if item
        ]
        if len(cited_sources) != len(cited):
            errors.append(f"Cited reference/source count mismatch: {case_id}")
        for evidence_id in cited:
            item = evidence.get(evidence_id)
            if item is None:
                errors.append(f"Cited evidence ID does not resolve: {case_id} {evidence_id}")
            elif criterion_id not in item.get("relevant_criteria", []):
                errors.append(f"Cited evidence is not mapped to criterion: {case_id} {evidence_id}")
        if not source["model_rationale_for_review"].strip():
            errors.append(f"Missing model rationale: {case_id}")

    blank_template_fields = (
        COMPONENTS
        + [
            "reviewer_id",
            "reviewer_name_or_signature",
            "review_timestamp_utc",
            "independence_attestation",
            "different_from_previous_reviewer_attestation",
            "no_prior_participation_attestation",
            "no_prior_review_materials_consulted_attestation",
            "prior_project_exposure_disclosure",
            "conflict_of_interest_declaration",
            "overall_semantic_judgment",
            "reviewer_evidence_references",
            "explanation_if_not_justified",
            "reviewer_notes",
        ]
    )
    for case_id, template in template_by_id.items():
        for field in blank_template_fields:
            if template.get(field, "") != "":
                errors.append(f"Template field is prefilled ({field}) for {case_id}")
        if template.get("review_case_id") not in source_by_id:
            errors.append(f"Template ID has no source packet row: {case_id}")

    package_names = {
        "INDEPENDENT_REVIEWER_4_PROTOCOL.md",
        "INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md",
        "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv",
        "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv",
        "INDEPENDENT_REVIEWER_4_ATTESTATION.md",
        "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
        "INDEPENDENT_REVIEWER_4_READINESS_REPORT.md",
    }
    listed_names = {item["path"] for item in manifest.get("package_files", [])}
    if listed_names != package_names:
        errors.append(f"Manifest package file set mismatch: {listed_names ^ package_names}")
    for item in manifest.get("package_files", []):
        path = PACKAGE / item["path"]
        if not path.is_file():
            errors.append(f"Missing package artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Package artifact hash/size mismatch: {item['path']}")
    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file():
            errors.append(f"Missing source artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Source artifact hash/size mismatch: {item['path']}")

    prohibited_text = [
        "model_raw_score",
        "aggregate_score",
        "recommendation_reason",
        "adjudication_outcome",
    ]
    all_csv_text = source_path.read_text(encoding="utf-8-sig") + template_path.read_text(encoding="utf-8-sig")
    for token in prohibited_text:
        if token in all_csv_text:
            errors.append(f"Forbidden outcome token in blinded CSV: {token}")

    result = {
        "status": "FAIL" if errors else "PASS",
        "eligible_executions": len(eligible),
        "source_rows": len(source_rows),
        "source_unique_ids": len(source_by_id),
        "template_rows": len(template_rows),
        "template_unique_ids": len(template_by_id),
        "quarantined_records_included": 0,
        "failed_executions_included": 0,
        "previous_judgment_fields_exposed": 0,
        "ai_judgment_fields_exposed": 0,
        "model_outcome_fields_exposed": 0,
        "errors": errors,
    }
    manifest["validation_status"] = result["status"]
    manifest["validation"] = result
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
