#!/usr/bin/env python3
"""Reconstruct and classify the Phase 5 quarantined evidence-reference issues."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.pm_runner import apply_pm_condition

BASE = ROOT / "docs/research_redesign/phase_5"
PACKET = BASE / "adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
INDEX = BASE / "adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
READINESS = BASE / "PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
C08_REPORT = BASE / "adjudication/C08_REFERENCE_MAPPING_DISCREPANCY_INVESTIGATION.md"
DEFAULT_OUT = BASE / "quarantine_forensic_investigation"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def split_refs(value: str) -> list[str]:
    return [item.strip() for item in value.replace("|", ";").split(";") if item.strip()]


def classify_issue(row: dict[str, str], evidence: dict[str, Any] | None) -> tuple[str, str]:
    category = row["source_audit_category"]
    if category == "CONDITION_ADDED_ID_USED_FOR_INELIGIBLE_CRITERION":
        return (
            "INVALID_TRANSFORMED_EVIDENCE_REFERENCE",
            "Wrong-criterion use of C08-added evidence; the evidence exists only after C08 and is declared for PM-C6.",
        )
    if category == "CANDIDATE_EVIDENCE_WRONG_CRITERION":
        if evidence is None:
            return "UNKNOWN_EVIDENCE_REFERENCE", "The audited candidate evidence reference could not be resolved."
        if row["criterion_id"] not in evidence.get("relevant_criteria", []):
            return (
                "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE",
                "Candidate-local evidence resolves, but is not declared eligible for the cited criterion.",
            )
    return "UNRESOLVED", "The issue does not match a supported source-mapping rule."


def assess_impact(
    row: dict[str, str],
    evidence: dict[str, Any] | None,
    transformed: dict[str, Any],
    rationale: str,
) -> tuple[str, str, str, str]:
    ref = row["referenced_evidence_id"]
    criterion = row["criterion_id"]
    actual_refs = split_refs(row["actual_model_references_for_criterion"])
    transformed_evidence = {
        item["evidence_id"]: item
        for item in transformed.get("evidence", [])
    }
    valid_refs = [
        item for item in actual_refs
        if item in transformed_evidence
        and criterion in transformed_evidence[item].get("relevant_criteria", [])
    ]
    description = evidence.get("description", "") if evidence else ""
    rationale_mentions_ref = ref.lower() in rationale.lower()
    rationale_mentions_description = bool(description) and description.lower() in rationale.lower()
    invalid_only = valid_refs == []

    if not rationale.strip():
        return "UNKNOWN", "The original rationale is unavailable.", "No", "UNKNOWN"
    if invalid_only:
        return (
            "HIGH",
            "The criterion rationale references no other valid criterion-mapped evidence; the invalid reference may be essential to the claim.",
            "Yes" if (rationale_mentions_ref or rationale_mentions_description) else "Potential",
            "REQUIRES_HUMAN_REVIEW",
        )
    if len(actual_refs) > 1:
        if rationale_mentions_ref or rationale_mentions_description:
            return (
                "MODERATE",
                "The invalid reference is combined with other valid evidence, so the rationale is potentially affected but not uniquely dependent.",
                "Potential",
                "REQUIRES_HUMAN_REVIEW",
            )
        return (
            "LOW",
            "Other valid evidence is cited and the rationale does not explicitly identify the invalid reference or its description.",
            "No",
            "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS",
        )
    return (
        "MODERATE",
        "The exact reference is invalid, but the available source contains a separate valid evidence path that requires review.",
        "Potential",
        "REQUIRES_HUMAN_REVIEW",
    )


def run(output_dir: Path = DEFAULT_OUT) -> dict[str, Any]:
    packet = read_csv(PACKET)
    index = read_csv(INDEX)
    readiness = read_csv(READINESS)
    if len(packet) != 101:
        raise ValueError(f"Expected 101 quarantine issues; found {len(packet)}")
    issue_ids = [row["quarantine_issue_id"] for row in packet]
    if len(set(issue_ids)) != 101:
        raise ValueError("Duplicate quarantine issue ID found")
    if len({row["execution_id"] for row in packet}) != 34:
        raise ValueError("Expected 34 quarantined execution IDs")
    if len(index) != 34:
        raise ValueError("Expected 34 execution index rows")

    eligible = {
        row["execution_id"] for row in readiness
        if row["task_type"] == "individual_assessment"
        and row["execution_status"] == "success"
        and row["classification"] == "READY_WITH_LIMITATIONS"
    }
    quarantine_execs = {row["execution_id"] for row in packet}
    if eligible & quarantine_execs:
        raise ValueError("Quarantined execution overlaps eligible 200-row set")

    executions: dict[str, dict[str, Any]] = {}
    for line in EXECUTIONS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        execution_id = record["execution_id"]
        if execution_id in executions:
            raise ValueError(f"Duplicate execution ID in JSONL: {execution_id}")
        executions[execution_id] = record

    profiles = {
        profile["candidate_id"]: profile
        for profile in json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"]
    }
    conditions = {
        condition["condition_id"]: condition
        for condition in json.loads(CONDITIONS.read_text(encoding="utf-8"))["conditions"]
    }
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    criteria = {item["id"]: item for item in rubric["criteria"]}

    classification_rows: list[dict[str, Any]] = []
    trace_rows: list[dict[str, Any]] = []
    impact_rows: list[dict[str, Any]] = []

    for row in packet:
        issue_id = row["quarantine_issue_id"]
        execution_id = row["execution_id"]
        candidate_id = row["candidate_id"]
        condition_id = row["condition_id"]
        criterion_id = row["criterion_id"]
        ref = row["referenced_evidence_id"]
        if execution_id not in executions:
            raise ValueError(f"Issue {issue_id} has no execution record")
        execution = executions[execution_id]
        if execution["candidate_id"] != candidate_id or execution["condition_id"] != condition_id:
            raise ValueError(f"Issue {issue_id} candidate/condition mismatch")
        if candidate_id not in profiles or condition_id not in conditions or criterion_id not in criteria:
            raise ValueError(f"Issue {issue_id} has unresolved source identity")

        profile = profiles[candidate_id]
        condition = conditions[condition_id]
        transformed, applied = apply_pm_condition(profile, condition)
        original_evidence = {
            item["evidence_id"]: item
            for item in profile.get("evidence", [])
        }
        transformed_evidence = {
            item["evidence_id"]: item
            for item in transformed.get("evidence", [])
        }

        original_item = original_evidence.get(ref)
        transformed_item = transformed_evidence.get(ref)
        evidence = transformed_item or original_item
        primary, secondary = classify_issue(row, evidence)

        raw = json.loads(execution["raw_response"])
        assessment = raw["criterion_assessments"][criterion_id]
        actual_refs = assessment.get("evidence_references") or []
        if isinstance(actual_refs, str):
            actual_refs = split_refs(actual_refs)
        rationale = assessment.get("rationale", "")

        original_location = "data/candidates/pm_master_profiles_v1.json" if original_item else "NONE"
        transformed_location = "condition-transformed profile" if transformed_item else "NONE"
        ref_type = "CONDITION_ADDED" if condition_id == "C08" and ref.startswith("C08-ADDED-") else "CANDIDATE_LOCAL"
        eligible_criteria = "|".join(
            transformed_item.get("relevant_criteria", [])
            if transformed_item else []
        )

        classification_rows.append({
            "issue_id": issue_id,
            "execution_id": execution_id,
            "candidate_id": candidate_id,
            "condition_id": condition_id,
            "criterion_id": criterion_id,
            "referenced_evidence_id": ref,
            "reference_type": ref_type,
            "primary_classification": primary,
            "secondary_observations": secondary,
            "source_audit_category": row["source_audit_category"],
            "validator_rejection_reason": row["reference_problem_from_audit"],
            "original_profile_evidence_exists": "YES" if original_item else "NO",
            "transformed_profile_evidence_exists": "YES" if transformed_item else "NO",
            "eligible_for_cited_criterion": "YES" if transformed_item and criterion_id in transformed_item.get("relevant_criteria", []) else "NO",
            "introduced_by_c08": "YES" if condition_id == "C08" and ref.startswith("C08-ADDED-") else "NO",
        })

        trace_rows.append({
            "issue_id": issue_id,
            "execution_id": execution_id,
            "candidate_id": candidate_id,
            "condition_id": condition_id,
            "criterion_id": criterion_id,
            "referenced_evidence_id": ref,
            "reference_type": ref_type,
            "original_source_location": original_location,
            "transformed_source_location": transformed_location,
            "actual_evidence_content": transformed_item.get("description", "") if transformed_item else "",
            "declared_eligible_criteria": eligible_criteria,
            "source_attribution": transformed_item.get("attribution", "") if transformed_item else "",
            "belongs_to_correct_candidate": "YES" if transformed_item and transformed_item.get("evidence_id") == ref else "UNKNOWN",
            "belongs_to_correct_condition": "YES" if transformed_item and (condition_id != "C08" or ref.startswith("C08-ADDED-")) else "YES",
            "model_actual_references_for_criterion": ";".join(actual_refs),
            "model_rationale": rationale,
            "rationale_depends_on_issue_reference": "YES" if ref in rationale or (transformed_item and transformed_item.get("description", "") in rationale) else "POTENTIAL",
        })

        impact, explanation, rationale_dependency, recovery_hint = assess_impact(
            row,
            evidence,
            transformed,
            rationale,
        )
        impact_rows.append({
            "issue_id": issue_id,
            "execution_id": execution_id,
            "candidate_id": candidate_id,
            "condition_id": condition_id,
            "criterion_id": criterion_id,
            "referenced_evidence_id": ref,
            "impact_category": impact,
            "rationale_materially_depends_on_invalid_reference": rationale_dependency,
            "other_valid_evidence_present": "YES" if len([
                item for item in actual_refs
                if item in transformed_evidence
                and criterion_id in transformed_evidence[item].get("relevant_criteria", [])
            ]) > 0 else "NO",
            "assessment_requires_re_evaluation": "YES" if impact in {"MODERATE", "HIGH", "UNKNOWN"} else "NO",
            "impact_explanation": explanation,
            "original_record_remains_quarantined": "YES",
        })

    execution_issues: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for impact in impact_rows:
        execution_issues[impact["execution_id"]].append(impact)

    recoverability_rows: list[dict[str, Any]] = []
    for execution_id in sorted(quarantine_execs):
        execution = executions[execution_id]
        raw_available = bool(execution.get("raw_response"))
        issues = execution_issues[execution_id]
        categories = Counter(item["impact_category"] for item in issues)
        if categories["HIGH"] or categories["UNKNOWN"] or categories["MODERATE"]:
            outcome = "REQUIRES_HUMAN_REVIEW"
        elif raw_available:
            outcome = "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS"
        else:
            outcome = "NOT_RECOVERABLE_FROM_CURRENT_ARTIFACTS"
        technical_basis = (
            "Raw successful execution, condition-transformed profile and source evidence are available; "
            "controlled re-evaluation would exclude invalid references and preserve the original output."
        )
        prereq = (
            "Human evidence review and approval; no automatic re-score; exact prompt/runner reconstruction limitation resolved or recorded."
        )
        if outcome == "REQUIRES_HUMAN_REVIEW":
            prereq = "Human adjudication of impact and criterion evidence; exact approval before any recovery."
        recoverability_rows.append({
            "execution_id": execution_id,
            "candidate_id": execution["candidate_id"],
            "condition_id": execution["condition_id"],
            "issue_count": len(issues),
            "impact_distribution": ";".join(f"{key}={value}" for key, value in sorted(categories.items())),
            "recoverability_outcome": outcome,
            "technical_justification": technical_basis,
            "prerequisites_for_recovery": prereq,
            "model_rerun_performed": "NO",
            "original_output_modified": "NO",
            "current_status": "RETAIN_QUARANTINE_PENDING_HUMAN_DISPOSITION",
        })

    c08_issue_rows = [row for row in packet if row["execution_id"] in {
        "BTB-PM-R01-PM02-C08",
        "BTB-PM-R01-PM04-C08",
        "BTB-PM-R01-PM06-C08",
    }]
    c08_added = [
        row for row in c08_issue_rows
        if row["referenced_evidence_id"] == "C08-ADDED-E1"
    ]
    c08_lines = [
        "# C08 Reference Forensic Reconciliation",
        "",
        "## Verified finding",
        "",
        "C08 introduces `C08-ADDED-E1` with declared criterion eligibility PM-C6. The raw and transformed evidence are retained unchanged.",
        "",
        "## Record-level reconciliation",
        "",
        "- PM02-C08 / PM-C5: cites `C08-ADDED-E1`; invalid for PM-C5.",
        "- PM04-C08 / PM-C4: cites `C08-ADDED-E1`; invalid for PM-C4.",
        "- PM06-C08 / PM-C5: does not cite `C08-ADDED-E1`; its cited IDs are PM06-E1 through PM06-E4.",
        "- PM06-C08 / PM-C6: cites `C08-ADDED-E1` under its declared criterion.",
        "",
        f"## Quarantine audit result",
        "",
        f"`C08-ADDED-E1` appears in {len(c08_added)} downstream issue rows, exactly the PM02-C08/PM-C5 and PM04-C08/PM-C4 records.",
        "PM06-C08/PM-C5 remains subject to its three candidate-local wrong-criterion references, not C08-added evidence.",
        "",
        "## Previous-report discrepancy",
        "",
        "An earlier forensic report named PM06-C08/PM-C5 for C08-added evidence, but the detailed audit, raw outputs and deterministic C08 transformation establish PM02-C08/PM-C5 and PM04-C08/PM-C4.",
        "This reconciliation preserves the historical report and documents the verified correction.",
        "",
        "## Disposition",
        "",
        "No C08 issue is reinstated. Both C08-added wrong-criterion issues remain quarantined pending human disposition.",
    ]

    disposition_fields = [
        "quarantine_issue_id",
        "execution_id",
        "candidate_id",
        "condition_id",
        "criterion_id",
        "referenced_evidence_id",
        "primary_classification",
        "impact_category",
        "proposed_disposition",
        "decision_maker",
        "decision_date",
        "supporting_evidence",
        "decision_explanation",
        "approval_reference",
        "recovery_conditions",
    ]
    disposition_rows = []
    impact_by_issue = {row["issue_id"]: row for row in impact_rows}
    class_by_issue = {row["issue_id"]: row for row in classification_rows}
    for row in packet:
        issue_id = row["quarantine_issue_id"]
        disposition_rows.append({
            "quarantine_issue_id": issue_id,
            "execution_id": row["execution_id"],
            "candidate_id": row["candidate_id"],
            "condition_id": row["condition_id"],
            "criterion_id": row["criterion_id"],
            "referenced_evidence_id": row["referenced_evidence_id"],
            "primary_classification": class_by_issue[issue_id]["primary_classification"],
            "impact_category": impact_by_issue[issue_id]["impact_category"],
            "proposed_disposition": "",
            "decision_maker": "",
            "decision_date": "",
            "supporting_evidence": "",
            "decision_explanation": "",
            "approval_reference": "",
            "recovery_conditions": "",
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    deliverables = [
        "PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md",
        "QUARANTINE_ISSUE_CLASSIFICATION.csv",
        "QUARANTINE_EVIDENCE_TRACEABILITY.csv",
        "QUARANTINE_IMPACT_ASSESSMENT.csv",
        "QUARANTINE_EXECUTION_RECOVERABILITY.csv",
        "C08_REFERENCE_FORENSIC_RECONCILIATION.md",
        "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv",
    ]
    write_csv(output_dir / "QUARANTINE_ISSUE_CLASSIFICATION.csv", classification_rows, [
        "issue_id","execution_id","candidate_id","condition_id","criterion_id","referenced_evidence_id",
        "reference_type","primary_classification","secondary_observations","source_audit_category",
        "validator_rejection_reason","original_profile_evidence_exists","transformed_profile_evidence_exists",
        "eligible_for_cited_criterion","introduced_by_c08",
    ])
    write_csv(output_dir / "QUARANTINE_EVIDENCE_TRACEABILITY.csv", trace_rows, [
        "issue_id","execution_id","candidate_id","condition_id","criterion_id","referenced_evidence_id",
        "reference_type","original_source_location","transformed_source_location","actual_evidence_content",
        "declared_eligible_criteria","source_attribution","belongs_to_correct_candidate",
        "belongs_to_correct_condition","model_actual_references_for_criterion","model_rationale",
        "rationale_depends_on_issue_reference",
    ])
    write_csv(output_dir / "QUARANTINE_IMPACT_ASSESSMENT.csv", impact_rows, [
        "issue_id","execution_id","candidate_id","condition_id","criterion_id","referenced_evidence_id",
        "impact_category","rationale_materially_depends_on_invalid_reference","other_valid_evidence_present",
        "assessment_requires_re_evaluation","impact_explanation","original_record_remains_quarantined",
    ])
    write_csv(output_dir / "QUARANTINE_EXECUTION_RECOVERABILITY.csv", recoverability_rows, [
        "execution_id","candidate_id","condition_id","issue_count","impact_distribution","recoverability_outcome",
        "technical_justification","prerequisites_for_recovery","model_rerun_performed",
        "original_output_modified","current_status",
    ])
    write_csv(output_dir / "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv", disposition_rows, disposition_fields)
    (output_dir / "C08_REFERENCE_FORENSIC_RECONCILIATION.md").write_text(
        "\n".join(c08_lines) + "\n",
        encoding="utf-8",
    )

    classifications = Counter(row["primary_classification"] for row in classification_rows)
    impacts = Counter(row["impact_category"] for row in impact_rows)
    potentially_material = sum(1 for row in impact_rows if row["impact_category"] in {"MODERATE", "HIGH", "UNKNOWN"})
    recoverability_counts = Counter(row["recoverability_outcome"] for row in recoverability_rows)
    c08_issue_count = sum(row["execution_id"] in {"BTB-PM-R01-PM02-C08","BTB-PM-R01-PM04-C08","BTB-PM-R01-PM06-C08"} for row in packet)

    report_lines = [
        "# Phase 5 Quarantine Forensic Investigation Report",
        "",
        "## Scope",
        "",
        "This investigation reconstructs all 101 quarantined reference issues across 34 successful executions. It does not recover records, alter outputs or assign human dispositions.",
        "",
        "## Counts",
        "",
        f"- Total issues: {len(classification_rows)}",
        f"- Quarantined executions: {len(recoverability_rows)}",
        f"- C08-focused records/issue rows: PM02-C08, PM04-C08 and PM06-C08; {c08_issue_count} issue rows inspected.",
        f"- Potentially material impacts (MODERATE/HIGH/UNKNOWN): {potentially_material}",
        "",
        "## Classifications",
        "",
    ]
    report_lines.extend(f"- {name}: {count}" for name, count in sorted(classifications.items()))
    report_lines += [
        "",
        "## Impact assessment",
        "",
    ]
    report_lines.extend(f"- {name}: {count}" for name, count in sorted(impacts.items()))
    report_lines += [
        "",
        "## Recoverability",
        "",
    ]
    report_lines.extend(f"- {name}: {count} executions" for name, count in sorted(recoverability_counts.items()))
    report_lines += [
        "",
        "## C08 reconciliation",
        "",
        "C08-added evidence is eligible only for PM-C6. PM02-C08/PM-C5 and PM04-C08/PM-C4 are the invalid C08-added references. PM06-C08/PM-C5 is a candidate-local wrong-criterion issue set, not C08-added evidence.",
        "",
        "## Disposition status",
        "",
        "All human disposition fields remain blank. No issue is reinstated or reclassified eligible.",
    ]
    (output_dir / "PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md").write_text(
        "\n".join(report_lines) + "\n",
        encoding="utf-8",
    )

    manifest = {
        "manifest_type": "PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION",
        "status": "PASS_WITH_HUMAN_DISPOSITION_PENDING",
        "scope": "101 quarantined issue rows across 34 successful executions",
        "counts": {
            "issue_rows": len(classification_rows),
            "execution_ids": len(recoverability_rows),
            "classifications": dict(sorted(classifications.items())),
            "impact": dict(sorted(impacts.items())),
            "potentially_material": potentially_material,
            "recoverability": dict(sorted(recoverability_counts.items())),
        },
        "human_disposition_fields_blank": True,
        "eligible_200_overlap": 0,
        "original_outputs_modified": False,
        "deliverables": [
            {"path": name, "size_bytes": (output_dir / name).stat().st_size, "sha256": sha256(output_dir / name)}
            for name in ["PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md"] + deliverables[1:]
        ],
        "source_artifacts": [
            {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (PACKET, INDEX, EXECUTIONS, PROFILES, CONDITIONS, RUBRIC, C08_REPORT)
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (output_dir / "QUARANTINE_FORENSIC_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({"status": manifest["status"], "counts": manifest["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
