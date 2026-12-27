#!/usr/bin/env python3
"""Validate the blank Phase 5 quarantine adjudication handoff."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "quarantine_adjudication"
SOURCE_PACKET = BASE / "adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
SOURCE_INDEX = BASE / "adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
CLASSIFICATION = BASE / "quarantine_forensic_investigation/QUARANTINE_ISSUE_CLASSIFICATION.csv"
TRACEABILITY = BASE / "quarantine_forensic_investigation/QUARANTINE_EVIDENCE_TRACEABILITY.csv"
IMPACT = BASE / "quarantine_forensic_investigation/QUARANTINE_IMPACT_ASSESSMENT.csv"
RECOVERABILITY = BASE / "quarantine_forensic_investigation/QUARANTINE_EXECUTION_RECOVERABILITY.csv"

DISPOSITION_VALUES = {
    "CONFIRM_QUARANTINE",
    "ELIGIBLE_AFTER_VERIFICATION",
    "REQUIRES_ADDITIONAL_REVIEW",
    "UNRESOLVED",
    "SOURCE_UNRECOVERABLE",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_disposition_row(row: dict[str, str], is_execution: bool = False) -> list[str]:
    errors: list[str] = []
    if is_execution:
        disposition = row["execution_disposition"]
        human_rationale = row["execution_human_rationale"]
        eligibility = row["changes_analytical_eligibility"]
        adjudicator = row["adjudicator_id"]
        timestamp = row["decision_timestamp_utc"]
    else:
        disposition = row["disposition"]
        human_rationale = row["human_rationale"]
        eligibility = row["changes_analytical_eligibility"]
        adjudicator = row["adjudicator_id"]
        timestamp = row["decision_timestamp_utc"]

    if disposition:
        if disposition not in DISPOSITION_VALUES:
            errors.append(f"Invalid disposition value: {disposition}")
        if not human_rationale.strip():
            errors.append("Completed disposition missing human rationale")
        if not adjudicator.strip():
            errors.append("Completed disposition missing adjudicator ID")
        if not timestamp.strip():
            errors.append("Completed disposition missing decision timestamp")
        if eligibility not in {"YES", "NO"}:
            errors.append("Completed disposition missing eligibility-change YES/NO")
    else:
        if human_rationale or adjudicator or timestamp:
            errors.append("Blank disposition has completed decision fields")
    return errors


def main() -> int:
    errors: list[str] = []
    required = [
        "QUARANTINE_ADJUDICATION_PROTOCOL.md",
        "QUARANTINE_ADJUDICATOR_INSTRUCTIONS.md",
        "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv",
        "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv",
        "QUARANTINE_ADJUDICATION_DECISION_GUIDE.md",
        "QUARANTINE_ADJUDICATION_READINESS_REPORT.md",
        "QUARANTINE_ADJUDICATION_MANIFEST.json",
    ]
    for name in required:
        if not (OUT / name).is_file():
            errors.append(f"missing deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    source = read_csv(SOURCE_PACKET)
    source_index = read_csv(SOURCE_INDEX)
    issue_template = read_csv(OUT / "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv")
    execution_summary = read_csv(OUT / "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv")
    classification = read_csv(CLASSIFICATION)
    traceability = read_csv(TRACEABILITY)
    impact = read_csv(IMPACT)
    recoverability = read_csv(RECOVERABILITY)

    if len(source) != 101:
        errors.append(f"Source packet must contain 101 issues; found {len(source)}")
    if len(source_index) != 34:
        errors.append(f"Source index must contain 34 executions; found {len(source_index)}")
    if len(issue_template) != 101:
        errors.append(f"Issue template must contain 101 rows; found {len(issue_template)}")
    if len(execution_summary) != 34:
        errors.append(f"Execution summary must contain 34 rows; found {len(execution_summary)}")

    source_ids = [row["quarantine_issue_id"] for row in source]
    template_ids = [row["issue_id"] for row in issue_template]
    if len(set(source_ids)) != 101:
        errors.append("Duplicate source issue ID")
    if len(set(template_ids)) != 101:
        errors.append("Duplicate adjudication issue ID")
    if set(template_ids) != set(source_ids):
        errors.append("Adjudication issue ID set differs from source packet")

    source_by_id = {row["quarantine_issue_id"]: row for row in source}
    for row in issue_template:
        issue_id = row["issue_id"]
        source_row = source_by_id.get(issue_id)
        if source_row is None:
            errors.append(f"Unknown issue ID: {issue_id}")
            continue
        for field in ("execution_id", "candidate_id", "condition_id", "criterion_id", "referenced_evidence_id"):
            source_field = "quarantine_issue_id" if field == "issue_id" else field
            if field in source_row and row[field] != source_row[field]:
                errors.append(f"Source mapping mismatch ({field}) for {issue_id}")
        if row["disposition"]:
            if row["disposition"] not in DISPOSITION_VALUES:
                errors.append(f"Invalid issue disposition for {issue_id}: {row['disposition']}")
        else:
            if any(row[field] for field in (
                "evidence_examined", "human_rationale", "changes_analytical_eligibility",
                "methodological_limitation", "adjudicator_id", "decision_timestamp_utc",
                "independence_attestation", "approval_reference",
            )):
                errors.append(f"Blank issue disposition has completed decision fields: {issue_id}")

    source_execution_ids = {row["execution_id"] for row in source}
    summary_execution_ids = {row["execution_id"] for row in execution_summary}
    if len(summary_execution_ids) != 34 or summary_execution_ids != source_execution_ids:
        errors.append("Execution summary IDs differ from 34 source execution IDs")
    for row in execution_summary:
        if row["execution_disposition"]:
            if row["execution_disposition"] not in DISPOSITION_VALUES:
                errors.append(f"Invalid execution disposition: {row['execution_id']}")
            if not row["execution_human_rationale"].strip():
                errors.append(f"Missing execution human rationale: {row['execution_id']}")
            if not row["adjudicator_id"].strip() or not row["decision_timestamp_utc"].strip():
                errors.append(f"Missing execution adjudicator or timestamp: {row['execution_id']}")
        else:
            if any(row[field] for field in (
                "execution_human_rationale", "changes_analytical_eligibility",
                "adjudicator_id", "decision_timestamp_utc", "independence_attestation",
                "approval_reference", "methodological_limitation",
            )):
                errors.append(f"Blank execution disposition has completed fields: {row['execution_id']}")

    if len(classification) != 101 or len(traceability) != 101 or len(impact) != 101 or len(recoverability) != 34:
        errors.append("Forensic source coverage mismatch")

    manifest = json.loads((OUT / "QUARANTINE_ADJUDICATION_MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("counts", {}).get("issue_rows") != 101:
        errors.append("Manifest issue count mismatch")
    if manifest.get("counts", {}).get("execution_rows") != 34:
        errors.append("Manifest execution count mismatch")
    if manifest.get("counts", {}).get("human_decisions_completed") != 0:
        errors.append("Manifest reports completed human decisions")
    if manifest.get("phase5_status") != "OPEN" or manifest.get("execution_authorized") is not False:
        errors.append("Manifest phase or execution authorization status changed")

    for item in manifest.get("deliverables", []):
        path = OUT / item["path"]
        if not path.is_file():
            errors.append(f"Missing adjudication deliverable: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Adjudication deliverable hash/size mismatch: {item['path']}")
    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file():
            errors.append(f"Missing source artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Source artifact hash/size mismatch: {item['path']}")

    result = {
        "status": "FAIL" if errors else "PASS_PREPARATION_ONLY",
        "issue_rows": len(issue_template),
        "execution_rows": len(execution_summary),
        "duplicate_issue_ids": len(template_ids) - len(set(template_ids)),
        "human_decisions_completed": 0,
        "eligibility_changes_completed": 0,
        "phase5_status": "OPEN",
        "execution_authorized": False,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
