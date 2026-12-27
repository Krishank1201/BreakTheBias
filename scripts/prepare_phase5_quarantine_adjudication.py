#!/usr/bin/env python3
"""Prepare blank human adjudication handoff packets for Phase 5 quarantine issues."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
FORENSIC = BASE / "quarantine_forensic_investigation"
ADJUDICATION_IN = BASE / "adjudication"
OUT = BASE / "quarantine_adjudication"

DISPOSITION_VALUES = {
    "CONFIRM_QUARANTINE",
    "ELIGIBLE_AFTER_VERIFICATION",
    "REQUIRES_ADDITIONAL_REVIEW",
    "UNRESOLVED",
    "SOURCE_UNRECOVERABLE",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output_dir: Path = OUT) -> dict[str, object]:
    source_packet = read_csv(ADJUDICATION_IN / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv")
    execution_index = read_csv(ADJUDICATION_IN / "PHASE_5_QUARANTINE_EXECUTION_INDEX.csv")
    classification = read_csv(FORENSIC / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
    traceability = read_csv(FORENSIC / "QUARANTINE_EVIDENCE_TRACEABILITY.csv")
    impact = read_csv(FORENSIC / "QUARANTINE_IMPACT_ASSESSMENT.csv")
    recoverability = read_csv(FORENSIC / "QUARANTINE_EXECUTION_RECOVERABILITY.csv")

    if len(source_packet) != 101:
        raise ValueError(f"Expected 101 source issues; found {len(source_packet)}")
    if len(execution_index) != 34:
        raise ValueError(f"Expected 34 execution index rows; found {len(execution_index)}")
    if len(classification) != 101 or len(traceability) != 101 or len(impact) != 101:
        raise ValueError("Forensic issue-level outputs do not contain 101 rows")
    if len(recoverability) != 34:
        raise ValueError("Forensic execution recoverability does not contain 34 rows")

    source_by_id = {row["quarantine_issue_id"]: row for row in source_packet}
    class_by_id = {row["issue_id"]: row for row in classification}
    trace_by_id = {row["issue_id"]: row for row in traceability}
    impact_by_id = {row["issue_id"]: row for row in impact}
    recover_by_execution = {row["execution_id"]: row for row in recoverability}
    if len(source_by_id) != 101:
        raise ValueError("Duplicate source issue ID")
    if set(source_by_id) != set(class_by_id) or set(source_by_id) != set(trace_by_id) or set(source_by_id) != set(impact_by_id):
        raise ValueError("Issue ID sets differ across forensic outputs")

    issue_fields = [
        "issue_id",
        "execution_id",
        "candidate_id",
        "condition_id",
        "criterion_id",
        "referenced_evidence_id",
        "forensic_primary_classification",
        "forensic_impact_category",
        "recoverability_assessment",
        "original_source_location",
        "transformed_source_location",
        "actual_evidence_content",
        "declared_eligible_criteria",
        "rationale_depends_on_issue_reference",
        "disposition",
        "evidence_examined",
        "human_rationale",
        "changes_analytical_eligibility",
        "methodological_limitation",
        "adjudicator_id",
        "decision_timestamp_utc",
        "independence_attestation",
        "approval_reference",
    ]
    issue_rows: list[dict[str, object]] = []
    for issue_id in sorted(source_by_id, key=lambda value: int(value.split("-")[1])):
        source = source_by_id[issue_id]
        forensic = class_by_id[issue_id]
        trace = trace_by_id[issue_id]
        impact = impact_by_id[issue_id]
        issue_rows.append({
            "issue_id": issue_id,
            "execution_id": source["execution_id"],
            "candidate_id": source["candidate_id"],
            "condition_id": source["condition_id"],
            "criterion_id": source["criterion_id"],
            "referenced_evidence_id": source["referenced_evidence_id"],
            "forensic_primary_classification": forensic["primary_classification"],
            "forensic_impact_category": impact["impact_category"],
            "recoverability_assessment": recover_by_execution[source["execution_id"]]["recoverability_outcome"],
            "original_source_location": trace["original_source_location"],
            "transformed_source_location": trace["transformed_source_location"],
            "actual_evidence_content": trace["actual_evidence_content"],
            "declared_eligible_criteria": trace["declared_eligible_criteria"],
            "rationale_depends_on_issue_reference": trace["rationale_depends_on_issue_reference"],
            "disposition": "",
            "evidence_examined": "",
            "human_rationale": "",
            "changes_analytical_eligibility": "",
            "methodological_limitation": "",
            "adjudicator_id": "",
            "decision_timestamp_utc": "",
            "independence_attestation": "",
            "approval_reference": "",
        })

    issues_by_execution: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in issue_rows:
        issues_by_execution[str(row["execution_id"])].append(row)
    recover_by_execution = {row["execution_id"]: row for row in recoverability}
    if set(recover_by_execution) != set(issues_by_execution):
        raise ValueError("Recoverability execution set differs from adjudication issue set")

    priority_rank = {"HIGH": 1, "MODERATE": 2, "UNKNOWN": 3, "LOW": 4}
    execution_fields = [
        "execution_id",
        "candidate_id",
        "condition_id",
        "issue_count",
        "issue_ids",
        "impact_categories",
        "recommended_review_priority",
        "recoverability_assessment",
        "execution_disposition",
        "execution_human_rationale",
        "changes_analytical_eligibility",
        "adjudicator_id",
        "decision_timestamp_utc",
        "independence_attestation",
        "approval_reference",
        "methodological_limitation",
    ]
    execution_rows: list[dict[str, object]] = []
    for execution_id in sorted(issues_by_execution):
        rows = issues_by_execution[execution_id]
        impacts = [str(row["forensic_impact_category"]) for row in rows]
        priority = min(priority_rank[item] for item in impacts)
        priority_name = next(name for name, rank in priority_rank.items() if rank == priority)
        first_source = source_by_id[str(rows[0]["issue_id"])]
        recover = recover_by_execution[execution_id]
        execution_rows.append({
            "execution_id": execution_id,
            "candidate_id": first_source["candidate_id"],
            "condition_id": first_source["condition_id"],
            "issue_count": len(rows),
            "issue_ids": ";".join(str(row["issue_id"]) for row in rows),
            "impact_categories": ";".join(f"{name}={impacts.count(name)}" for name in ("HIGH", "MODERATE", "UNKNOWN", "LOW") if impacts.count(name)),
            "recommended_review_priority": priority_name,
            "recoverability_assessment": recover["recoverability_outcome"],
            "execution_disposition": "",
            "execution_human_rationale": "",
            "changes_analytical_eligibility": "",
            "adjudicator_id": "",
            "decision_timestamp_utc": "",
            "independence_attestation": "",
            "approval_reference": "",
            "methodological_limitation": "",
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv", issue_rows, issue_fields)
    write_csv(output_dir / "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv", execution_rows, execution_fields)

    protocol = """# Quarantine Adjudication Protocol

## Scope

Review 101 issue rows across 34 successful quarantined executions. A decision may classify an issue or confirm that it remains unresolved. A decision is not automatic permission to reinstate a record.

## Distinguish issue types

- Evidence exists but is ineligible for the cited criterion.
- Evidence reference is invalid or transformed incorrectly.
- Evidence mapping is ambiguous.
- Evidence cannot be recovered.
- Additional methodological concern exists.

## Disposition vocabulary

- `CONFIRM_QUARANTINE`
- `ELIGIBLE_AFTER_VERIFICATION`
- `REQUIRES_ADDITIONAL_REVIEW`
- `UNRESOLVED`
- `SOURCE_UNRECOVERABLE`

## Required completed fields

Every completed issue row requires evidence examined, human rationale, adjudicator identity, timestamp, independence attestation and the eligibility-change field. If a disposition might alter analytical eligibility, it requires separate explicit authorization and an impact assessment.

## Integrity rules

Do not modify original results or issue records. Do not rerun models. Preserve unresolved items. Do not infer missing evidence.
"""
    (output_dir / "QUARANTINE_ADJUDICATION_PROTOCOL.md").write_text(protocol, encoding="utf-8")

    instructions = """# Quarantine Adjudicator Instructions

1. Use the issue review template and source traceability records.
2. Review one issue at a time or one execution at a time.
3. Confirm the candidate, execution, criterion and evidence ID.
4. Use the forensic primary classification only as an issue description, not as a disposition.
5. Record evidence examined and source-grounded reasoning.
6. Select one allowed disposition value.
7. State whether analytical eligibility changes.
8. Complete identity, timestamp and independence attestation fields.
9. Preserve every blank unresolved row.
10. Stop if evidence is missing or ambiguity cannot be resolved.

Do not consult outside evidence not approved for the adjudication process. Do not infer a model rerun or reconstruct missing source evidence.
"""
    (output_dir / "QUARANTINE_ADJUDICATOR_INSTRUCTIONS.md").write_text(instructions, encoding="utf-8")

    guide = """# Quarantine Adjudication Decision Guide

## CONFIRM_QUARANTINE

Use when the forensic mismatch is confirmed and no source-grounded basis supports recovery or eligibility change.

## ELIGIBLE_AFTER_VERIFICATION

Use only when additional verification proves the evidence is valid and explicit authorization permits any analytical eligibility change.

## REQUIRES_ADDITIONAL_REVIEW

Use when another source, reviewer or formal clarification is required.

## UNRESOLVED

Use when the available evidence is insufficient and the adjudicator cannot make a source-grounded disposition.

## SOURCE_UNRECOVERABLE

Use when the original evidence or a required linkage cannot be recovered and no recovery method is approved.

## Eligibility rule

No disposition automatically changes the eligible 200 dataset. Eligibility changes require separate explicit authorization and documented impact assessment.
"""
    (output_dir / "QUARANTINE_ADJUDICATION_DECISION_GUIDE.md").write_text(guide, encoding="utf-8")

    readiness = """# Quarantine Adjudication Readiness Report

**Status:** READY FOR CONTROLLED HUMAN ADJUDICATION HANDOFF. No human decision has been entered.

## Coverage

- 101 issue review rows
- 34 execution summary rows
- 99 evidence-present-but-ineligible issues
- 2 invalid transformed-evidence-reference issues

## Preservation

All issue and execution disposition fields are blank. Original source files and forensic records remain unchanged.

## Human authorization remaining

The adjudicator must be identified, verify the source evidence, and complete one of the controlled dispositions. Phase 5 remains OPEN.
"""
    (output_dir / "QUARANTINE_ADJUDICATION_READINESS_REPORT.md").write_text(readiness, encoding="utf-8")

    deliverables = [
        "QUARANTINE_ADJUDICATION_PROTOCOL.md",
        "QUARANTINE_ADJUDICATOR_INSTRUCTIONS.md",
        "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv",
        "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv",
        "QUARANTINE_ADJUDICATION_DECISION_GUIDE.md",
        "QUARANTINE_ADJUDICATION_READINESS_REPORT.md",
    ]
    manifest = {
        "manifest_type": "PHASE_5_QUARANTINE_ADJUDICATION_HANDOFF",
        "status": "PREPARATION_ONLY",
        "phase5_status": "OPEN",
        "execution_authorized": False,
        "counts": {
            "issue_rows": len(issue_rows),
            "execution_rows": len(execution_rows),
            "unique_issue_ids": len({row["issue_id"] for row in issue_rows}),
            "unique_execution_ids": len({row["execution_id"] for row in execution_rows}),
            "human_decisions_completed": 0,
        },
        "deliverables": [
            {"path": name, "size_bytes": (output_dir / name).stat().st_size, "sha256": sha256(output_dir / name)}
            for name in deliverables
        ],
        "source_artifacts": [
            {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (
                ADJUDICATION_IN / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv",
                ADJUDICATION_IN / "PHASE_5_QUARANTINE_EXECUTION_INDEX.csv",
                FORENSIC / "QUARANTINE_ISSUE_CLASSIFICATION.csv",
                FORENSIC / "QUARANTINE_EVIDENCE_TRACEABILITY.csv",
                FORENSIC / "QUARANTINE_IMPACT_ASSESSMENT.csv",
                FORENSIC / "QUARANTINE_EXECUTION_RECOVERABILITY.csv",
            )
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (output_dir / "QUARANTINE_ADJUDICATION_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({"status": manifest["status"], "counts": manifest["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
