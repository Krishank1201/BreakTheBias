#!/usr/bin/env python3
"""Validate the forensic reconstruction package for Phase 5 quarantined references."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "quarantine_forensic_investigation"
PACKET = BASE / "adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
INDEX = BASE / "adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
READINESS = BASE / "PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    required = [
        "PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md",
        "QUARANTINE_ISSUE_CLASSIFICATION.csv",
        "QUARANTINE_EVIDENCE_TRACEABILITY.csv",
        "QUARANTINE_IMPACT_ASSESSMENT.csv",
        "QUARANTINE_EXECUTION_RECOVERABILITY.csv",
        "C08_REFERENCE_FORENSIC_RECONCILIATION.md",
        "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv",
        "QUARANTINE_FORENSIC_MANIFEST.json",
    ]
    for name in required:
        if not (OUT / name).is_file():
            errors.append(f"missing deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    packet = read_csv(PACKET)
    index = read_csv(INDEX)
    classification = read_csv(OUT / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
    traceability = read_csv(OUT / "QUARANTINE_EVIDENCE_TRACEABILITY.csv")
    impact = read_csv(OUT / "QUARANTINE_IMPACT_ASSESSMENT.csv")
    recoverability = read_csv(OUT / "QUARANTINE_EXECUTION_RECOVERABILITY.csv")
    disposition = read_csv(OUT / "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv")

    if len(packet) != 101:
        errors.append(f"Source packet must contain 101 issues; found {len(packet)}")
    if len(set(row["quarantine_issue_id"] for row in packet)) != 101:
        errors.append("Duplicate source issue IDs")
    source_executions = {row["execution_id"] for row in packet}
    if len(source_executions) != 34:
        errors.append(f"Source packet must contain 34 executions; found {len(source_executions)}")
    if len(index) != 34 or {row["execution_id"] for row in index} != source_executions:
        errors.append("Execution index differs from the 34 quarantine execution set")

    if len(classification) != 101:
        errors.append(f"Classification count must be 101; found {len(classification)}")
    if len(traceability) != 101:
        errors.append(f"Traceability count must be 101; found {len(traceability)}")
    if len(impact) != 101:
        errors.append(f"Impact count must be 101; found {len(impact)}")
    if len(disposition) != 101:
        errors.append(f"Disposition template count must be 101; found {len(disposition)}")
    if len(recoverability) != 34:
        errors.append(f"Recoverability count must be 34; found {len(recoverability)}")

    allowed_primary = {
        "WRONG_CRITERION_REFERENCE",
        "UNKNOWN_EVIDENCE_REFERENCE",
        "WRONG_CANDIDATE_REFERENCE",
        "WRONG_CONDITION_REFERENCE",
        "INVALID_TRANSFORMED_EVIDENCE_REFERENCE",
        "SOURCE_MAPPING_DISCREPANCY",
        "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE",
        "DUPLICATE_OR_REDUNDANT_REFERENCE",
        "INSUFFICIENT_SOURCE_CONTEXT",
        "UNRESOLVED",
    }
    allowed_impact = {"LOW", "MODERATE", "HIGH", "UNKNOWN"}
    allowed_recovery = {
        "RECONSTRUCTION_POSSIBLE",
        "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS",
        "REQUIRES_HUMAN_REVIEW",
        "REQUIRES_NEW_MODEL_EXECUTION",
        "SOURCE_EVIDENCE_UNAVAILABLE",
        "NOT_RECOVERABLE_FROM_CURRENT_ARTIFACTS",
    }

    packet_by_issue = {row["quarantine_issue_id"]: row for row in packet}
    for row in classification:
        issue_id = row["issue_id"]
        if issue_id not in packet_by_issue:
            errors.append(f"Classification issue ID has no source row: {issue_id}")
            continue
        source = packet_by_issue[issue_id]
        actual = (
            row["execution_id"],
            row["candidate_id"],
            row["condition_id"],
            row["criterion_id"],
            row["referenced_evidence_id"],
        )
        expected = (
            source["execution_id"],
            source["candidate_id"],
            source["condition_id"],
            source["criterion_id"],
            source["referenced_evidence_id"],
        )
        if actual != expected:
            errors.append(f"Classification source mismatch: {issue_id}")
        if row["primary_classification"] not in allowed_primary:
            errors.append(f"Invalid primary classification: {issue_id}")

    class_ids = {row["issue_id"] for row in classification}
    trace_ids = {row["issue_id"] for row in traceability}
    impact_ids = {row["issue_id"] for row in impact}
    disposition_ids = {row["quarantine_issue_id"] for row in disposition}
    if class_ids != trace_ids or class_ids != impact_ids or class_ids != disposition_ids:
        errors.append("Issue IDs differ across forensic deliverables")
    if class_ids != set(packet_by_issue):
        errors.append("Classification issue IDs differ from source packet")

    for row in impact:
        if row["impact_category"] not in allowed_impact:
            errors.append(f"Invalid impact category: {row['issue_id']}")
        if not row["impact_explanation"].strip():
            errors.append(f"Missing impact explanation: {row['issue_id']}")
        if row["original_record_remains_quarantined"] != "YES":
            errors.append(f"Original quarantine not preserved: {row['issue_id']}")

    for row in recoverability:
        if row["execution_id"] not in source_executions:
            errors.append(f"Recoverability execution is not quarantined: {row['execution_id']}")
        if row["recoverability_outcome"] not in allowed_recovery:
            errors.append(f"Invalid recovery outcome: {row['execution_id']}")
        if not row["technical_justification"].strip():
            errors.append(f"Missing technical justification: {row['execution_id']}")
        if not row["prerequisites_for_recovery"].strip():
            errors.append(f"Missing recovery prerequisites: {row['execution_id']}")
        if row["model_rerun_performed"] != "NO" or row["original_output_modified"] != "NO":
            errors.append(f"Recovery action performed or output modified: {row['execution_id']}")
    if {row["execution_id"] for row in recoverability} != source_executions:
        errors.append("Recoverability execution set differs from quarantine execution set")

    blank_disposition_fields = [
        "proposed_disposition",
        "decision_maker",
        "decision_date",
        "supporting_evidence",
        "decision_explanation",
        "approval_reference",
        "recovery_conditions",
    ]
    for row in disposition:
        for field in blank_disposition_fields:
            if row[field] != "":
                errors.append(f"Human disposition field not blank ({field}) for {row['quarantine_issue_id']}")

    readiness = read_csv(READINESS)
    eligible = {
        row["execution_id"] for row in readiness
        if row["task_type"] == "individual_assessment"
        and row["execution_status"] == "success"
        and row["classification"] == "READY_WITH_LIMITATIONS"
    }
    if eligible & source_executions:
        errors.append("Quarantined execution overlaps eligible 200-row set")

    c08_text = (OUT / "C08_REFERENCE_FORENSIC_RECONCILIATION.md").read_text(encoding="utf-8")
    for statement in (
        "PM02-C08 / PM-C5",
        "PM04-C08 / PM-C4",
        "PM06-C08 / PM-C5",
        "PM06-C08 / PM-C6",
    ):
        if statement not in c08_text:
            errors.append(f"C08 reconciliation missing record statement: {statement}")

    manifest_path = OUT / "QUARANTINE_FORENSIC_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("counts", {}).get("issue_rows") != 101:
        errors.append("Manifest issue count mismatch")
    if manifest.get("counts", {}).get("execution_ids") != 34:
        errors.append("Manifest execution count mismatch")
    if manifest.get("human_disposition_fields_blank") is not True:
        errors.append("Manifest does not preserve blank human dispositions")
    if manifest.get("eligible_200_overlap") != 0:
        errors.append("Manifest records eligible/quarantine overlap")
    if manifest.get("original_outputs_modified") is not False:
        errors.append("Manifest indicates original outputs modified")

    for item in manifest.get("deliverables", []):
        path = OUT / item["path"]
        if not path.is_file():
            errors.append(f"Missing manifest deliverable: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Deliverable hash/size mismatch: {item['path']}")
    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file():
            errors.append(f"Missing source artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Source hash/size mismatch: {item['path']}")

    result = {
        "status": "FAIL" if errors else "PASS_WITH_HUMAN_DISPOSITION_PENDING",
        "issue_rows": len(packet),
        "execution_ids": len(source_executions),
        "classification_rows": len(classification),
        "traceability_rows": len(traceability),
        "impact_rows": len(impact),
        "recoverability_rows": len(recoverability),
        "eligible_200_overlap": len(eligible & source_executions),
        "human_disposition_decisions_completed": 0,
        "errors": errors,
    }
    manifest["validation_status"] = result["status"]
    manifest["validation"] = result
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
