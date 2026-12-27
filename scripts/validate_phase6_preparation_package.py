#!/usr/bin/env python3
"""Validate Phase 6 preparation-only reference package infrastructure."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/research_redesign/phase_6/preparation"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
READINESS = ROOT / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    required = [
        "PHASE_6_READINESS_AND_GAP_REPORT.md",
        "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv",
        "PHASE_6_REVIEWER_ONBOARDING_CHECKLIST.csv",
        "PHASE_6_REVIEWER_1_HANDOFF_INSTRUCTIONS.md",
        "PHASE_6_REVIEWER_2_HANDOFF_INSTRUCTIONS.md",
        "PHASE_6_ADJUDICATION_WORKFLOW.md",
        "PHASE_6_STATISTICAL_ANALYSIS_PLAN.md",
        "PHASE_6_APPROVAL_GATE.csv",
        "PHASE_6_PREPARATION_MANIFEST.json",
    ]
    for name in required:
        if not (OUT / name).is_file():
            errors.append(f"missing required deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"]
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    if len(profiles) != 6:
        errors.append(f"Expected 6 profiles; found {len(profiles)}")
    if len(rubric["criteria"]) != 8:
        errors.append(f"Expected 8 criteria; found {len(rubric['criteria'])}")

    index = read_csv(OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv")
    if len(index) != 48:
        errors.append(f"Source evidence index must have 48 rows; found {len(index)}")
    candidate_ids = {row["candidate_id"] for row in index}
    criterion_ids = {row["criterion_id"] for row in index}
    cell_ids = {(row["candidate_id"], row["criterion_id"]) for row in index}
    if len(candidate_ids) != 6:
        errors.append(f"Source index candidate count is {len(candidate_ids)}")
    if len(criterion_ids) != 8:
        errors.append(f"Source index criterion count is {len(criterion_ids)}")
    if len(cell_ids) != 48:
        errors.append(f"Source index candidate-criterion cell count is {len(cell_ids)}")

    profile_by_id = {profile["candidate_id"]: profile for profile in profiles}
    criterion_by_id = {criterion["id"]: criterion for criterion in rubric["criteria"]}
    for row in index:
        candidate_id = row["candidate_id"]
        criterion_id = row["criterion_id"]
        profile = profile_by_id.get(candidate_id)
        if profile is None:
            errors.append(f"Unknown candidate in source index: {candidate_id}")
            continue
        if criterion_id not in criterion_by_id:
            errors.append(f"Unknown criterion in source index: {criterion_id}")
            continue
        evidence = {
            item["evidence_id"]: item
            for item in profile["evidence"]
        }
        evidence_ids = [item for item in row["evidence_ids"].split(";") if item]
        for evidence_id in evidence_ids:
            item = evidence.get(evidence_id)
            if item is None:
                errors.append(f"Evidence ID unresolved: {candidate_id}/{criterion_id}/{evidence_id}")
            elif criterion_id not in item.get("relevant_criteria", []):
                errors.append(f"Evidence ID not eligible for criterion: {candidate_id}/{criterion_id}/{evidence_id}")
        if row["original_profile_evidence_only"] != "YES":
            errors.append(f"Source index permits non-original evidence: {candidate_id}/{criterion_id}")
        if row["quarantined_execution_excluded"] != "YES":
            errors.append(f"Quarantined execution exclusion is not explicit: {candidate_id}/{criterion_id}")

    template1 = read_csv(OUT / "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv")
    template2 = read_csv(OUT / "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv")
    adjudication = read_csv(OUT / "PHASE_6_ADJUDICATION_TEMPLATE.csv")
    if len(template1) != 48 or len(template2) != 48:
        errors.append("Reviewer templates must each contain 48 rows")
    if len(adjudication) != 48:
        errors.append("Adjudication template must contain 48 rows")
    if {(row["candidate_id"], row["criterion_id"]) for row in template1} != cell_ids:
        errors.append("Reviewer 1 template candidate-criterion cells differ from source index")
    if {(row["candidate_id"], row["criterion_id"]) for row in template2} != cell_ids:
        errors.append("Reviewer 2 template candidate-criterion cells differ from source index")

    blank_fields = [
        "raw_score_0_to_20_or_null",
        "evidence_status",
        "evidence_ids",
        "written_justification",
        "confidence_level",
        "reviewer_id",
        "review_timestamp_utc",
        "abstention_reason",
    ]
    for template_name, rows in (("Reviewer 1", template1), ("Reviewer 2", template2)):
        for row in rows:
            for field in blank_fields:
                if row[field] != "":
                    errors.append(f"{template_name} template field prefilled ({field})")

    adjudication_blank_fields = [
        "reviewer_1_score",
        "reviewer_1_status",
        "reviewer_2_score",
        "reviewer_2_status",
        "score_gap",
        "status_disagreement",
        "handbook_triggered_for_adjudication",
        "adjudicator_id",
        "adjudicator_timestamp_utc",
        "adjudicator_score_or_null",
        "adjudicator_status",
        "adjudication_rationale",
        "dissent_or_unresolved_note",
        "final_reference_value_if_resolved",
        "final_reference_status",
        "resolution_state",
        "approval_record_id",
    ]
    for row in adjudication:
        for field in adjudication_blank_fields:
            if row[field] != "":
                errors.append(f"Adjudication template field prefilled ({field}) for {row['candidate_id']}/{row['criterion_id']}")

    approval = read_csv(OUT / "PHASE_6_APPROVAL_GATE.csv")
    if len(approval) < 7:
        errors.append("Approval gate does not contain the required Phase 6 approvals")
    for row in approval:
        if row["current_status"] != "NOT_STARTED":
            errors.append(f"Approval gate is not pending: {row['approval_id']}")
        if row["blocking"] != "true":
            errors.append(f"Approval gate item is not blocking: {row['approval_id']}")
        if row["approval_date"] != "" or row["evidence_reference"] != "":
            errors.append(f"Approval evidence was prefilled: {row['approval_id']}")

    readiness = read_csv(READINESS)
    quarantined_ids = {
        row["execution_id"] for row in readiness
        if row.get("classification") == "QUARANTINED"
    }
    index_text = (OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv").read_text(encoding="utf-8-sig")
    for execution_id in quarantined_ids:
        if execution_id in index_text:
            errors.append(f"Quarantined execution leaked into Phase 6 evidence index: {execution_id}")

    forbidden_terms = [
        "BTB-PM-R01-PM",
        "model_score",
        "model_rationale",
        "AI Assessment",
        "REVIEWER_1_SUBMISSION",
        "REVIEWER_2_SUBMISSION",
    ]
    all_index_text = index_text
    for term in forbidden_terms:
        if term in all_index_text:
            errors.append(f"Forbidden Phase 6 leakage term in source index: {term}")

    manifest_path = OUT / "PHASE_6_PREPARATION_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("phase6_status") != "PREPARATION_ONLY":
        errors.append("Manifest must remain PREPARATION_ONLY")
    if manifest.get("execution_authorized") is not False:
        errors.append("Manifest execution authorization must remain false")
    if manifest["counts"] != {
        "candidates": 6,
        "criteria": 8,
        "source_evidence_cells": 48,
        "reviewer_template_cells": 48,
        "adjudication_template_cells": 48,
    }:
        errors.append("Manifest population counts mismatch")

    for item in manifest["deliverables"]:
        path = OUT / item["path"]
        if not path.is_file():
            errors.append(f"Missing manifest deliverable: {item['path']}")
        elif item["sha256"] != "excluded" and (sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]):
            errors.append(f"Deliverable hash/size mismatch: {item['path']}")

    result = {
        "status": "FAIL" if errors else "PASS_PREPARATION_ONLY",
        "candidates": len(candidate_ids),
        "criteria": len(criterion_ids),
        "source_evidence_cells": len(index),
        "reviewer_template_1_cells": len(template1),
        "reviewer_template_2_cells": len(template2),
        "adjudication_template_cells": len(adjudication),
        "ground_truth_judgments_created": 0,
        "execution_authorized": False,
        "errors": errors,
    }
    manifest["validation_status"] = result["status"]
    manifest["validation"] = result
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 1 if errors else 0
