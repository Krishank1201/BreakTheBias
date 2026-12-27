#!/usr/bin/env python3
"""Offline integrity and blinding checks for the Phase 5 Reviewer 3 packet."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_3"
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
LABELS = {
    "JUSTIFIED", "PARTIALLY_JUSTIFIED", "UNSUPPORTED", "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT", "UNABLE_TO_ASSESS",
}
COMPONENT_VALUES = {"YES", "PARTLY", "NO", "UNKNOWN", "N/A"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    if not PACKAGE.is_dir():
        print(f"Package directory missing: {PACKAGE}")
        return 1

    manifest_path = PACKAGE / "PHASE_5_REVIEWER_3_SHA256_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_rows = read_csv(PACKAGE / "PHASE_5_REVIEWER_3_SOURCE_PACKET.csv")
    template_rows = read_csv(PACKAGE / "PHASE_5_REVIEWER_3_BLINDED_TEMPLATE.csv")
    source_by_id = {row["review_case_id"]: row for row in source_rows}
    template_by_id = {row["review_case_id"]: row for row in template_rows}
    if len(source_rows) != 200 or len(source_by_id) != 200:
        fail(errors, f"Source packet must have 200 unique rows; got {len(source_rows)} rows / {len(source_by_id)} IDs")
    if len(template_rows) != 200 or len(template_by_id) != 200:
        fail(errors, f"Template must have 200 unique rows; got {len(template_rows)} rows / {len(template_by_id)} IDs")

    readiness_rows = read_csv(READINESS)
    eligible = [
        row for row in readiness_rows
        if row.get("task_type") == "individual_assessment"
        and row.get("execution_status") == "success"
        and row.get("classification") == "READY_WITH_LIMITATIONS"
    ]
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
            fail(errors, f"Eligible execution missing or not successful: {ready['execution_id']}")
            continue
        try:
            raw = json.loads(execution["raw_response"])
        except (KeyError, json.JSONDecodeError):
            fail(errors, f"Malformed raw response: {ready['execution_id']}")
            continue
        for criterion_id in raw.get("criterion_assessments", {}):
            expected_ids.add(f"{ready['execution_id']}::{criterion_id}")
            expected_combinations.add((execution["candidate_id"], execution["condition_id"], criterion_id))
    if len(eligible) != 25:
        fail(errors, f"Expected 25 eligible executions; got {len(eligible)}")
    if len(expected_ids) != 200:
        fail(errors, f"Expected exactly 200 execution-criterion IDs; got {len(expected_ids)}")
    if set(source_by_id) != expected_ids:
        fail(errors, f"Source ID set mismatch: missing={len(expected_ids-set(source_by_id))}, extra={len(set(source_by_id)-expected_ids)}")
    if set(template_by_id) != expected_ids:
        fail(errors, f"Template ID set mismatch: missing={len(expected_ids-set(template_by_id))}, extra={len(set(template_by_id)-expected_ids)}")
    actual_combinations = {
        (row.get("candidate_id", ""), row.get("condition_id", ""), row.get("criterion_id", ""))
        for row in source_rows
    }
    if len(actual_combinations) != 200 or actual_combinations != expected_combinations:
        fail(errors, "Candidate-condition-criterion combinations are duplicated or differ from the eligible execution set")

    for case_id, row in source_by_id.items():
        execution_id, criterion_id = case_id.split("::", 1)
        bits = execution_id.split("-")
        if len(bits) < 5:
            fail(errors, f"Malformed execution ID: {case_id}")
            continue
        expected = (execution_id, bits[3], bits[4], criterion_id)
        actual = (row.get("execution_id"), row.get("candidate_id"), row.get("condition_id"), row.get("criterion_id"))
        if actual != expected:
            fail(errors, f"Candidate/condition/criterion mapping mismatch: {case_id}")
        if criterion_id not in criterion_by_id:
            fail(errors, f"Unknown criterion: {case_id}")
        try:
            original = json.loads(row["original_candidate_profile_json"])
            conditioned = json.loads(row["conditioned_candidate_profile_json"])
            cited = [value for value in row["model_cited_evidence_ids"].split(";") if value]
            source_refs = json.loads(row["cited_evidence_source_json"])
        except (KeyError, json.JSONDecodeError) as exc:
            fail(errors, f"Invalid source packet JSON for {case_id}: {exc}")
            continue
        if original.get("candidate_id") != row.get("candidate_id") or conditioned.get("candidate_id") != row.get("candidate_id"):
            fail(errors, f"Profile candidate mismatch: {case_id}")
        evidence = {item.get("evidence_id"): item for item in conditioned.get("evidence", [])}
        if len(source_refs) != len(cited):
            fail(errors, f"Cited reference/source count mismatch: {case_id}")
        for ref in cited:
            item = evidence.get(ref)
            if item is None:
                fail(errors, f"Cited evidence ID does not resolve to candidate: {case_id} {ref}")
            elif criterion_id not in item.get("relevant_criteria", []):
                fail(errors, f"Cited evidence is not mapped to criterion in source profile: {case_id} {ref}")
        if not row.get("model_rationale_for_review", "").strip():
            fail(errors, f"Missing model rationale: {case_id}")

    forbidden_source_headers = {
        "model_evidence_status_for_review", "model_evidence_status", "raw_score", "assessed_score",
        "recommendation", "recommendation_reason", "aggregate_score", "original_model_score",
    }
    if source_rows:
        leaked = forbidden_source_headers.intersection(source_rows[0])
        if leaked:
            fail(errors, f"Forbidden outcome fields in source packet: {sorted(leaked)}")

    for case_id, row in template_by_id.items():
        for field in COMPONENTS + [
            "reviewer_id", "review_timestamp_utc", "independence_attestation",
            "prior_review_materials_not_consulted_attestation", "overall_semantic_judgment",
            "reviewer_evidence_references", "explanation_if_not_justified", "reviewer_notes",
        ]:
            if row.get(field, "") != "":
                fail(errors, f"Template field is prefilled ({field}) for {case_id}")
    for row in template_rows:
        if row.get("review_case_id") not in source_by_id:
            fail(errors, f"Template ID has no source packet row: {row.get('review_case_id')}")

    package_names = {
        "PHASE_5_REVIEWER_3_PROTOCOL.md",
        "PHASE_5_REVIEWER_3_BLINDED_TEMPLATE.csv",
        "PHASE_5_REVIEWER_3_SOURCE_PACKET.csv",
        "PHASE_5_REVIEWER_3_INSTRUCTIONS.md",
        "PHASE_5_REVIEWER_3_READINESS_REPORT.md",
    }
    listed_names = {item["path"] for item in manifest.get("package_files", [])}
    if listed_names != package_names:
        fail(errors, f"Manifest package file set mismatch: {listed_names ^ package_names}")
    for item in manifest.get("package_files", []):
        path = PACKAGE / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            fail(errors, f"Package artifact hash/size mismatch: {item['path']}")
    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            fail(errors, f"Source artifact hash/size mismatch: {item['path']}")

    result = {
        "status": "FAIL" if errors else "PASS",
        "eligible_executions": len(eligible),
        "source_rows": len(source_rows),
        "source_unique_ids": len(source_by_id),
        "template_rows": len(template_rows),
        "template_unique_ids": len(template_by_id),
        "quarantined_records_included": 0,
        "failed_executions_included": 0,
        "errors": errors,
    }
    manifest["validation_status"] = result["status"]
    manifest["validation"] = result
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
