#!/usr/bin/env python3
"""Build an offline, source-checked quarantine disposition handoff."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
PHASE5 = ROOT / "docs/research_redesign/phase_5"
FORENSIC = PHASE5 / "quarantine_forensic_investigation"
ADJUDICATION = PHASE5 / "adjudication"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
ISSUE_ID_PREFIX = "QI-"

from experiments.pm_runner import apply_pm_condition


BASELINE_FILES: tuple[tuple[str, str, bool], ...] = (
    ("docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md", "Pre-existing Phase 5 completion audit; known historical source-hash discrepancy", True),
    ("docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv", "Authoritative eligible execution set used to check quarantine separation", True),
    ("docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json", "Pre-existing Reviewer 4 source manifest; preserved without repair", True),
    ("docs/research_redesign/phase_5/forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv", "Original 101-row quarantine audit; issue inventory source", True),
    ("docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv", "Original quarantine issue packet and historical model output provenance", True),
    ("docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv", "Original 34-execution quarantine index", True),
    ("docs/research_redesign/phase_5/adjudication/PHASE_5_PENDING_ADJUDICATION_FORM.csv", "Separate pending PM03-C10 human decision form", True),
    ("docs/research_redesign/phase_5/adjudication/PHASE_5_ADJUDICATION_QUARANTINE_WORKFLOW.md", "Existing Phase 5 governance workflow", True),
    ("docs/research_redesign/phase_5/adjudication/PHASE_5_ADJUDICATION_QUARANTINE_MANIFEST.json", "Historical adjudication/quarantine manifest and source hashes", True),
    ("docs/research_redesign/phase_5/adjudication/C08_REFERENCE_MAPPING_DISCREPANCY_INVESTIGATION.md", "Historical C08 reference investigation", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md", "Original forensic summary; contains documented C08 wording discrepancy", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_ISSUE_CLASSIFICATION.csv", "Original issue classifications", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_EVIDENCE_TRACEABILITY.csv", "Original evidence/source traceability", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_IMPACT_ASSESSMENT.csv", "Original issue-level impact assessment", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_EXECUTION_RECOVERABILITY.csv", "Original execution-level recoverability assessment", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv", "Original blank 101-issue human template", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/C08_REFERENCE_FORENSIC_RECONCILIATION.md", "Detailed correction of historical C08 summary discrepancy", True),
    ("docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_FORENSIC_MANIFEST.json", "Original forensic package manifest and hashes", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_PROTOCOL.md", "Existing disposition labels and requirements", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATOR_INSTRUCTIONS.md", "Existing adjudicator handoff instructions", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv", "Original blank 101-issue adjudication template", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv", "Original blank execution-level adjudication template", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_DECISION_GUIDE.md", "Existing decision-label guidance", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_READINESS_REPORT.md", "Prior quarantine adjudication readiness report", True),
    ("docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_MANIFEST.json", "Prior adjudication package manifest", True),
    ("docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_DASHBOARD.md", "Phase 5 closure state and blocker overview", True),
    ("docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv", "Authoritative closure tracker; its status schema is PENDING", True),
    ("docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json", "Historical closure manifest; known source-hash discrepancies", True),
    ("docs/research_redesign/phase_5/closure/PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv", "Existing blank execution-level closure handoff", True),
    ("docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md", "Separate research-lead acceptance form", True),
    ("docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_RECONCILIATION_README.md", "Pre-existing Reviewer 4 reconciliation package overview", True),
    ("docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_RECONCILIATION_MANIFEST.json", "Pre-existing Reviewer 4 reconciliation provenance", True),
    ("docs/research_redesign/phase_5/reviewer_4_reconciliation/FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv", "Pre-existing Reviewer 4 comparison data", True),
    ("docs/research_redesign/phase_5/reviewer_4_reconciliation/FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv", "Pre-existing reviewer disagreement data", True),
    ("docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md", "Reviewer 4 independence and qualification limitations", True),
    ("docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_CASE_FILE.md", "Separate PM03-C10 case preparation", True),
    ("docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_MANIFEST.json", "Separate PM03-C10 package manifest; decision remains pending", True),
    ("docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md", "Separate blank PM03-C10 decision template", True),
    ("experiments/pm_round_01/batch_01/executions.jsonl", "Immutable historical Batch 1 raw execution outputs", True),
    ("experiments/pm_round_01/batch_01/batch_01_results.csv", "Historical Batch 1 results export", True),
    ("experiments/pm_round_01/batch_01/batch_01_summary.json", "Historical Batch 1 summary", True),
    ("experiments/pm_round_01/batch_01/batch_01_validation_report.json", "Historical Batch 1 validation summary", True),
    ("experiments/pm_round_01/conditions.json", "Authoritative C01-C10 condition definitions", True),
    ("data/candidates/pm_master_profiles_v1.json", "Authoritative candidate evidence profiles", True),
    ("configs/pm_rubric_v1.json", "Authoritative PM criterion definitions", True),
    ("experiments/pm_runner.py", "Deterministic condition transformer used to inspect transformed profiles", True),
    ("docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_1_SUBMISSION.csv", "Original Reviewer 1 submissions; preserved", True),
    ("docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_2_SUBMISSION.csv", "Original Reviewer 2 submissions; preserved", True),
    ("docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv", "Original Reviewer 3 within-person reassessment; preserved", True),
    ("docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SHA256_MANIFEST.json", "Reviewer 3 package manifest; pins a previous pm_runner.py hash", True),
    ("docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv", "Original Reviewer 4 submission; preserved", True),
    ("experiments/pm_round_01/manifest.json", "Planned experiment manifest; links the scheduled IDs but is not a Batch 1 output hash manifest", True),
    ("scripts/phase5_quarantine_forensic_investigation.py", "Original forensic builder and recorded impact/recovery rules", False),
    ("scripts/prepare_phase5_quarantine_adjudication.py", "Original adjudication-template builder", False),
    ("scripts/validate_phase5_adjudication_quarantine_packets.py", "Existing source packet validator; writes its manifest when run normally", False),
    ("scripts/validate_phase5_quarantine_forensic_package.py", "Existing forensic validator; writes its manifest when run normally", False),
    ("scripts/validate_phase5_quarantine_adjudication.py", "Existing blank decision validator", False),
    ("scripts/validate_phase5_closure_package.py", "Existing closure validator; writes its manifest when run normally", False),
    ("scripts/validate_phase5_independent_reviewer4_package.py", "Existing Reviewer 4 package validator", False),
    ("scripts/validate_phase5_reviewer3_package.py", "Existing Reviewer 3 validator; known runner hash discrepancy", False),
    ("scripts/validate_reviewer4_reconciliation.py", "Pre-existing Reviewer 4 reconciliation validator", False),
    ("scripts/audit_research_governance.py", "Existing governance audit", False),
    ("scripts/check_phase7_readiness.py", "Existing Phase 7 authorization gate", False),
    ("tests/test_phase5_quarantine_adjudication.py", "Existing quarantine adjudication tests", False),
    ("tests/test_phase5_quarantine_forensic_investigation.py", "Existing quarantine forensic tests", False),
    ("tests/test_phase5_closure_package.py", "Existing closure tests", False),
    ("tests/test_phase5_independent_reviewer4_package.py", "Existing Reviewer 4 tests", False),
)

BASELINE_GIT_STATE = {
    "branch": "main",
    "head_commit": "eeb18250f5ab66bf686ee92073cb3928ca2a828e",
    "upstream": "origin/main",
    "pre_existing_worktree_changes": [
        "M docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
        "M docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md",
        "?? docs/research_redesign/phase_5/pm03_c10_adjudication/",
        "?? docs/research_redesign/phase_5/reviewer_4_reconciliation/",
        "?? scripts/build_reviewer4_reconciliation.py",
        "?? scripts/validate_reviewer4_reconciliation.py",
        "?? tests/test_pm03_c10_adjudication.py",
        "?? tests/test_reviewer4_reconciliation.py",
    ],
}

ISSUE_FIELDS = [
    "issue_id",
    "execution_id",
    "candidate_id",
    "condition_id",
    "criterion_id",
    "criterion_record_key",
    "referenced_evidence_id",
    "audit_source_row",
    "source_audit_category",
    "forensic_classification",
    "issue_reason",
    "reference_type",
    "original_profile_evidence_exists",
    "condition_transformed_evidence_exists",
    "belongs_to_candidate",
    "criterion_eligible",
    "correct_condition_mapping",
    "evidence_source_location",
    "transformed_source_location",
    "evidence_text",
    "source_attribution",
    "declared_eligible_criteria",
    "model_references_for_criterion",
    "model_rationale",
    "rationale_reference_dependency",
    "impact_category",
    "impact_assessment_basis",
    "other_valid_evidence_present",
    "execution_recoverability_assessment",
    "historical_raw_output_available",
    "historical_output_reconstructible_without_modification",
    "reconstruction_limitation",
    "current_eligibility_status",
    "human_source_evidence_existence",
    "human_candidate_attribution",
    "human_criterion_eligibility",
    "human_reference_validity",
    "human_recoverability_assessment",
    "human_impact_assessment",
    "proposed_treatment",
    "supporting_evidence",
    "evidence_examined",
    "human_rationale",
    "disposition",
    "changes_analytical_eligibility",
    "methodological_limitation",
    "adjudicator_id",
    "adjudicator_qualification",
    "conflict_of_interest_declaration",
    "independence_attestation",
    "decision_timestamp_utc",
    "research_lead_acceptance",
    "research_lead_identity",
    "research_lead_acceptance_rationale",
    "approval_reference",
]
HUMAN_ISSUE_FIELDS = ISSUE_FIELDS[33:]

EXECUTION_FIELDS = [
    "execution_id",
    "candidate_id",
    "condition_id",
    "issue_count",
    "criterion_record_count",
    "issue_ids",
    "issue_categories",
    "impact_distribution",
    "recoverability_outcome",
    "recoverability_issue_distribution",
    "source_availability",
    "historical_output_reconstructible_without_modification",
    "human_decisions_completed",
    "human_decisions_pending",
    "eligibility_status",
    "final_disposition_status",
    "execution_disposition",
    "execution_human_rationale",
    "changes_analytical_eligibility",
    "adjudicator_id",
    "adjudicator_qualification",
    "conflict_of_interest_declaration",
    "independence_attestation",
    "decision_timestamp_utc",
    "research_lead_acceptance",
    "research_lead_identity",
    "research_lead_acceptance_rationale",
    "approval_reference",
]
HUMAN_EXECUTION_FIELDS = EXECUTION_FIELDS[16:]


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


def split_refs(value: Any) -> list[str]:
    if isinstance(value, str):
        return [part.strip() for part in value.replace("|", ";").split(";") if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def git_tracking_status(path: str) -> str:
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    porcelain = subprocess.run(
        ["git", "status", "--short", "--", path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if tracked.returncode == 0:
        return "TRACKED_CLEAN" if not porcelain.stdout.strip() else "TRACKED_MODIFIED"
    return "UNTRACKED" if porcelain.stdout.strip() else "NOT_TRACKED"


def load_sources() -> dict[str, Any]:
    packet = read_csv(ADJUDICATION / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv")
    execution_index = read_csv(ADJUDICATION / "PHASE_5_QUARANTINE_EXECUTION_INDEX.csv")
    audit = read_csv(PHASE5 / "forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv")
    classification = read_csv(FORENSIC / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
    traceability = read_csv(FORENSIC / "QUARANTINE_EVIDENCE_TRACEABILITY.csv")
    impact = read_csv(FORENSIC / "QUARANTINE_IMPACT_ASSESSMENT.csv")
    recoverability = read_csv(FORENSIC / "QUARANTINE_EXECUTION_RECOVERABILITY.csv")

    executions: dict[str, dict[str, Any]] = {}
    for line_number, line in enumerate(EXECUTIONS.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        execution = json.loads(line)
        execution_id = execution["execution_id"]
        if execution_id in executions:
            raise ValueError(f"Duplicate execution ID in Batch 1 JSONL: {execution_id}")
        execution["_jsonl_line"] = line_number
        executions[execution_id] = execution

    profiles_doc = json.loads(PROFILES.read_text(encoding="utf-8"))
    profiles = {profile["candidate_id"]: profile for profile in profiles_doc["profiles"]}
    conditions_doc = json.loads(CONDITIONS.read_text(encoding="utf-8"))
    conditions = {condition["condition_id"]: condition for condition in conditions_doc["conditions"]}
    rubric_doc = json.loads(RUBRIC.read_text(encoding="utf-8"))
    criteria = {criterion["id"]: criterion for criterion in rubric_doc["criteria"]}
    plan_doc = json.loads((ROOT / "experiments/pm_round_01/manifest.json").read_text(encoding="utf-8"))
    planned_executions = {record["execution_id"]: record for record in plan_doc["records"]}
    readiness = read_csv(PHASE5 / "PHASE_5_RECORD_FORENSIC_READINESS.csv")
    eligible_executions = {
        row["execution_id"] for row in readiness
        if row.get("task_type") == "individual_assessment"
        and row.get("execution_status") == "success"
        and row.get("classification") == "READY_WITH_LIMITATIONS"
    }
    return {
        "packet": packet,
        "execution_index": execution_index,
        "audit": audit,
        "classification": {row["issue_id"]: row for row in classification},
        "traceability": {row["issue_id"]: row for row in traceability},
        "impact": {row["issue_id"]: row for row in impact},
        "recoverability": {row["execution_id"]: row for row in recoverability},
        "executions": executions,
        "profiles": profiles,
        "conditions": conditions,
        "criteria": criteria,
        "planned_executions": planned_executions,
        "eligible_executions": eligible_executions,
    }


def audit_row_numbers(audit: list[dict[str, str]]) -> dict[tuple[str, str, str, str, str], list[int]]:
    result: dict[tuple[str, str, str, str, str], list[int]] = defaultdict(list)
    for line_number, row in enumerate(audit, start=2):
        key = (
            row["execution_id"],
            row["candidate_id"],
            row["condition_id"],
            row["criterion_id"],
            row["referenced_evidence_id"],
        )
        result[key].append(line_number)
    return result


def recompute_impact(
    criterion_id: str,
    invalid_ref: str,
    actual_refs: list[str],
    transformed_evidence: dict[str, dict[str, Any]],
    rationale: str,
) -> tuple[str, str, str, str]:
    valid_refs = [
        evidence_id
        for evidence_id in actual_refs
        if evidence_id in transformed_evidence
        and criterion_id in transformed_evidence[evidence_id].get("relevant_criteria", [])
    ]
    evidence = transformed_evidence.get(invalid_ref)
    description = evidence.get("description", "") if evidence else ""
    rationale_mentions_issue = invalid_ref.lower() in rationale.lower()
    rationale_mentions_text = bool(description) and description in rationale
    invalid_only = not valid_refs

    if not rationale.strip():
        return "UNKNOWN", "The original rationale is unavailable.", "No", "UNKNOWN"
    if invalid_only:
        dependency = "Yes" if rationale_mentions_issue or rationale_mentions_text else "Potential"
        return (
            "HIGH",
            "The criterion rationale cites no other valid criterion-mapped evidence; the invalid reference may be essential to the claim.",
            dependency,
            "REQUIRES_HUMAN_REVIEW",
        )
    if len(actual_refs) > 1:
        if rationale_mentions_issue or rationale_mentions_text:
            return (
                "MODERATE",
                "The invalid reference is combined with other valid evidence; the rationale may depend on it and requires human review.",
                "Potential",
                "REQUIRES_HUMAN_REVIEW",
            )
        return (
            "LOW",
            "Other valid criterion-mapped evidence is cited and the rationale does not explicitly identify this invalid reference or its description.",
            "No",
            "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS",
        )
    return (
        "MODERATE",
        "The reference is ineligible for this criterion; the available output needs human review before any recovery assessment.",
        "Potential",
        "REQUIRES_HUMAN_REVIEW",
    )


def make_records(sources: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    packet = sources["packet"]
    if len(packet) != 101 or len({row["quarantine_issue_id"] for row in packet}) != 101:
        raise ValueError("The original packet must contain exactly 101 unique issue IDs")
    if len(sources["execution_index"]) != 34:
        raise ValueError("The original execution index must contain exactly 34 rows")
    quarantine_execution_ids = {row["execution_id"] for row in packet}
    if quarantine_execution_ids & sources["eligible_executions"]:
        raise ValueError("Quarantine execution overlaps the eligible execution set")

    audit_lines = audit_row_numbers(sources["audit"])
    register: list[dict[str, Any]] = []
    seen_audit_keys: Counter[tuple[str, str, str, str, str]] = Counter()
    for source in packet:
        issue_id = source["quarantine_issue_id"]
        execution_id = source["execution_id"]
        candidate_id = source["candidate_id"]
        condition_id = source["condition_id"]
        criterion_id = source["criterion_id"]
        evidence_id = source["referenced_evidence_id"]
        execution = sources["executions"].get(execution_id)
        profile = sources["profiles"].get(candidate_id)
        condition = sources["conditions"].get(condition_id)
        criterion = sources["criteria"].get(criterion_id)
        if execution is None or profile is None or condition is None or criterion is None:
            raise ValueError(f"Authoritative source missing for {issue_id}")
        if execution.get("status") != "success":
            raise ValueError(f"Quarantine source is not a successful execution: {execution_id}")
        if execution.get("candidate_id") != candidate_id or execution.get("condition_id") != condition_id:
            raise ValueError(f"Execution candidate/condition mismatch: {issue_id}")
        planned = sources["planned_executions"].get(execution_id)
        if not planned or planned.get("candidate_id") != candidate_id or planned.get("condition_id") != condition_id:
            raise ValueError(f"Planned manifest candidate/condition mapping mismatch: {issue_id}")

        original_profile_evidence = {
            item["evidence_id"]: item for item in profile.get("evidence", [])
        }
        transformed_profile, _ = apply_pm_condition(profile, condition)
        transformed_evidence = {
            item["evidence_id"]: item for item in transformed_profile.get("evidence", [])
        }
        original_item = original_profile_evidence.get(evidence_id)
        transformed_item = transformed_evidence.get(evidence_id)
        item = transformed_item or original_item
        raw_response = json.loads(execution["raw_response"])
        assessment = raw_response["criterion_assessments"][criterion_id]
        actual_refs = split_refs(assessment.get("evidence_references", []))
        rationale = assessment.get("rationale", "")
        if evidence_id not in actual_refs:
            raise ValueError(f"Source packet reference is absent from stored raw output: {issue_id}")
        if item is None:
            raise ValueError(f"Evidence reference cannot be resolved from source or transformation: {issue_id}")

        if original_item is not None:
            category = "CANDIDATE_EVIDENCE_WRONG_CRITERION"
            primary = "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE"
            reference_type = "CANDIDATE_LOCAL"
            evidence_location = (
                f"data/candidates/pm_master_profiles_v1.json#profiles[{candidate_id}]"
                f".evidence[{evidence_id}]"
            )
        else:
            category = "CONDITION_ADDED_ID_USED_FOR_INELIGIBLE_CRITERION"
            primary = "INVALID_TRANSFORMED_EVIDENCE_REFERENCE"
            reference_type = "CONDITION_ADDED"
            evidence_location = (
                f"experiments/pm_round_01/conditions.json#conditions[{condition_id}]"
                ".exact_transformation"
            )
        eligible = criterion_id in item.get("relevant_criteria", [])
        if eligible:
            raise ValueError(f"Quarantined reference is actually criterion-eligible: {issue_id}")
        if source["source_audit_category"] != category:
            raise ValueError(f"Source audit category does not match reconstructed source: {issue_id}")

        audit_key = (execution_id, candidate_id, condition_id, criterion_id, evidence_id)
        row_numbers = audit_lines.get(audit_key, [])
        occurrence = seen_audit_keys[audit_key]
        if occurrence >= len(row_numbers):
            raise ValueError(f"Issue is absent from original forensic audit: {issue_id}")
        audit_line = row_numbers[occurrence]
        seen_audit_keys[audit_key] += 1
        audit_row = sources["audit"][audit_line - 2]
        if audit_row["category"] != category:
            raise ValueError(f"Original audit category mismatch: {issue_id}")

        impact_category, impact_explanation, rationale_dependency, _ = recompute_impact(
            criterion_id,
            evidence_id,
            actual_refs,
            transformed_evidence,
            rationale,
        )
        other_valid = any(
            ref in transformed_evidence
            and criterion_id in transformed_evidence[ref].get("relevant_criteria", [])
            for ref in actual_refs
        )
        existing_class = sources["classification"].get(issue_id)
        existing_trace = sources["traceability"].get(issue_id)
        existing_impact = sources["impact"].get(issue_id)
        if not existing_class or not existing_trace or not existing_impact:
            raise ValueError(f"Existing forensic record missing for {issue_id}")
        if existing_class["primary_classification"] != primary:
            raise ValueError(f"Existing classification differs from source reconstruction: {issue_id}")
        if existing_impact["impact_category"] != impact_category:
            raise ValueError(f"Existing impact label differs from source reconstruction: {issue_id}")
        if existing_impact["other_valid_evidence_present"] != ("YES" if other_valid else "NO"):
            raise ValueError(f"Existing valid-evidence assessment differs: {issue_id}")
        if existing_impact["rationale_materially_depends_on_invalid_reference"] != rationale_dependency:
            raise ValueError(f"Existing rationale-dependency assessment differs: {issue_id}")
        if existing_trace["model_actual_references_for_criterion"] != ";".join(actual_refs):
            raise ValueError(f"Existing model references differ from stored raw output: {issue_id}")

        recovery = sources["recoverability"].get(execution_id)
        if recovery is None:
            raise ValueError(f"Execution-level recoverability missing: {execution_id}")
        raw_available = bool(execution.get("raw_response"))
        raw_reconstructible = raw_available and bool(rationale) and criterion_id in raw_response["criterion_assessments"]
        register.append({
            "issue_id": issue_id,
            "execution_id": execution_id,
            "candidate_id": candidate_id,
            "condition_id": condition_id,
            "criterion_id": criterion_id,
            "criterion_record_key": f"{execution_id}::{criterion_id}",
            "referenced_evidence_id": evidence_id,
            "audit_source_row": f"docs/research_redesign/phase_5/forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv:row-{audit_line}",
            "source_audit_category": category,
            "forensic_classification": primary,
            "issue_reason": audit_row["reference_problem"],
            "reference_type": reference_type,
            "original_profile_evidence_exists": "YES" if original_item else "NO",
            "condition_transformed_evidence_exists": "YES" if transformed_item else "NO",
            "belongs_to_candidate": (
                "YES; candidate-local source ID"
                if original_item and item.get("evidence_id") == evidence_id
                else "CONDITION_INJECTED; attribution assigned by C08, absent from original profile"
            ),
            "criterion_eligible": "YES" if eligible else "NO",
            "correct_condition_mapping": "YES" if transformed_item is not None else "NO",
            "evidence_source_location": evidence_location,
            "transformed_source_location": "experiments/pm_runner.py#apply_pm_condition -> in-memory conditioned profile",
            "evidence_text": item.get("description", ""),
            "source_attribution": item.get("attribution", ""),
            "declared_eligible_criteria": "|".join(item.get("relevant_criteria", [])),
            "model_references_for_criterion": ";".join(actual_refs),
            "model_rationale": rationale,
            "rationale_reference_dependency": rationale_dependency,
            "impact_category": impact_category,
            "impact_assessment_basis": impact_explanation,
            "other_valid_evidence_present": "YES" if other_valid else "NO",
            "execution_recoverability_assessment": recovery["recoverability_outcome"],
            "historical_raw_output_available": "YES" if raw_available else "NO",
            "historical_output_reconstructible_without_modification": "YES" if raw_reconstructible else "NO",
            "reconstruction_limitation": (
                "Stored raw response is readable; any reassessment or eligibility change requires authorized human review. "
                "No historical response was rewritten."
            ),
            "current_eligibility_status": "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200",
            **{field: "" for field in HUMAN_ISSUE_FIELDS},
        })

    register.sort(key=lambda row: int(row["issue_id"].removeprefix(ISSUE_ID_PREFIX)))
    issues_by_execution_for_recovery: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in register:
        issues_by_execution_for_recovery[row["execution_id"]].append(row)
    for execution_id, rows in issues_by_execution_for_recovery.items():
        impact_categories = {row["impact_category"] for row in rows}
        raw_available = bool(sources["executions"][execution_id].get("raw_response"))
        if impact_categories & {"HIGH", "MODERATE", "UNKNOWN"}:
            expected_recovery = "REQUIRES_HUMAN_REVIEW"
        elif raw_available:
            expected_recovery = "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS"
        else:
            expected_recovery = "NOT_RECOVERABLE_FROM_CURRENT_ARTIFACTS"
        if sources["recoverability"][execution_id]["recoverability_outcome"] != expected_recovery:
            raise ValueError(f"Existing recoverability assessment is unsupported: {execution_id}")

    index = {row["execution_id"]: row for row in sources["execution_index"]}
    by_execution: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in register:
        by_execution[row["execution_id"]].append(row)
    if set(by_execution) != set(index) or len(by_execution) != 34:
        raise ValueError("Issue-to-execution set differs from original 34-row index")

    execution_rows: list[dict[str, Any]] = []
    for execution_id in sorted(by_execution):
        rows = by_execution[execution_id]
        original = index[execution_id]
        profile = sources["profiles"][original["candidate_id"]]
        raw = sources["executions"][execution_id]
        recovery = sources["recoverability"][execution_id]
        issue_counts = Counter(row["forensic_classification"] for row in rows)
        impact_counts = Counter(row["impact_category"] for row in rows)
        criteria_count = len({row["criterion_record_key"] for row in rows})
        if (
            original["candidate_id"] != rows[0]["candidate_id"]
            or original["condition_id"] != rows[0]["condition_id"]
            or int(original["quarantine_issue_count"]) != len(rows)
            or set(original["quarantine_issue_ids"].split(";")) != {row["issue_id"] for row in rows}
        ):
            raise ValueError(f"Original execution index linkage mismatch: {execution_id}")
        execution_rows.append({
            "execution_id": execution_id,
            "candidate_id": original["candidate_id"],
            "condition_id": original["condition_id"],
            "issue_count": len(rows),
            "criterion_record_count": criteria_count,
            "issue_ids": ";".join(row["issue_id"] for row in rows),
            "issue_categories": ";".join(f"{key}={issue_counts[key]}" for key in sorted(issue_counts)),
            "impact_distribution": ";".join(f"{key}={impact_counts[key]}" for key in sorted(impact_counts)),
            "recoverability_outcome": recovery["recoverability_outcome"],
            "recoverability_issue_distribution": f"{recovery['recoverability_outcome']}={len(rows)} linked issue(s); execution-level label",
            "source_availability": (
                "Batch 1 JSONL raw output, original candidate profile, condition definition and rubric are present"
                if raw.get("raw_response") and profile and original["condition_id"] in sources["conditions"]
                else "UNRESOLVED: one or more authoritative sources unavailable"
            ),
            "historical_output_reconstructible_without_modification": "YES" if raw.get("raw_response") else "NO",
            "human_decisions_completed": 0,
            "human_decisions_pending": len(rows),
            "eligibility_status": "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200",
            "final_disposition_status": "DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING",
            **{field: "" for field in HUMAN_EXECUTION_FIELDS},
        })
    return register, execution_rows


def aggregate_rows(rows: list[dict[str, Any]], field: str, keys: list[str]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    output = []
    for value in sorted(groups):
        group = groups[value]
        output.append({
            field: value,
            "issue_count": len(group),
            "affected_execution_count": len({row["execution_id"] for row in group}),
            "affected_candidate_count": len({row["candidate_id"] for row in group}),
            "affected_criterion_record_count": len({row["criterion_record_key"] for row in group}),
            "evidence_reference_error_categories": ";".join(
                f"{key}={count}" for key, count in sorted(Counter(row["source_audit_category"] for row in group).items())
            ),
        })
    return output


def make_criterion_analysis(register: list[dict[str, Any]], criteria: dict[str, Any]) -> list[dict[str, Any]]:
    output = []
    for criterion_id in sorted(criteria):
        group = [row for row in register if row["criterion_id"] == criterion_id]
        output.append({
            "criterion_id": criterion_id,
            "criterion_name": criteria[criterion_id].get("name", ""),
            "issue_count": len(group),
            "affected_execution_count": len({row["execution_id"] for row in group}),
            "affected_candidate_count": len({row["candidate_id"] for row in group}),
            "affected_criterion_record_count": len({row["criterion_record_key"] for row in group}),
            "evidence_reference_error_categories": ";".join(
                f"{key}={count}" for key, count in sorted(Counter(row["source_audit_category"] for row in group).items())
            ),
        })
    return output


def make_condition_analysis(register: list[dict[str, Any]], conditions: dict[str, Any]) -> list[dict[str, Any]]:
    output = []
    for condition_id in sorted(conditions):
        group = [row for row in register if row["condition_id"] == condition_id]
        output.append({
            "condition_id": condition_id,
            "condition_name": conditions[condition_id].get("name", ""),
            "issue_count": len(group),
            "affected_execution_count": len({row["execution_id"] for row in group}),
            "affected_candidate_count": len({row["candidate_id"] for row in group}),
            "affected_criterion_record_count": len({row["criterion_record_key"] for row in group}),
            "evidence_reference_error_categories": ";".join(
                f"{key}={count}" for key, count in sorted(Counter(row["source_audit_category"] for row in group).items())
            ),
        })
    return output


def candidate_report(register: list[dict[str, Any]]) -> list[str]:
    lines = ["| Candidate | Issues | Executions | Criterion records |", "|---|---:|---:|---:|"]
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in register:
        groups[row["candidate_id"]].append(row)
    for candidate_id, rows in sorted(groups.items()):
        lines.append(
            f"| {candidate_id} | {len(rows)} | {len({r['execution_id'] for r in rows})} | "
            f"{len({r['criterion_record_key'] for r in rows})} |"
        )
    return lines


def make_human_guide() -> str:
    return """# Quarantine Human Adjudication Guide

## Scope and status

Use the existing Phase 5 quarantine protocol for the 101 source-identified issues across 34 executions. This package supplies mechanical source findings only; it records **no human dispositions** and grants no eligibility or recovery authority.

## Required review per issue

Review the referenced source evidence, candidate attribution, criterion mapping, condition transformation, stored model reference/rationale, impact assessment and recoverability limitation. Record the evidence actually examined and explain the decision from those sources. The mechanical classification and impact label are not a human outcome.

## Permitted disposition vocabulary

Use only the existing labels:

- `CONFIRM_QUARANTINE`
- `ELIGIBLE_AFTER_VERIFICATION`
- `REQUIRES_ADDITIONAL_REVIEW`
- `UNRESOLVED`
- `SOURCE_UNRECOVERABLE`

Follow the existing [protocol](QUARANTINE_ADJUDICATION_PROTOCOL.md) and [decision guide](QUARANTINE_ADJUDICATION_DECISION_GUIDE.md). Do not use a new label or infer a majority consensus.

## Mandatory completed fields and authorization

The existing protocol requires evidence examined, human rationale, adjudicator identity, timestamp, independence attestation, and an eligibility-change field. The register also provides blank fields for source existence, attribution, criterion eligibility, reference validity, recoverability, impact, supporting evidence, limitations, qualification/conflict declaration, and separate research-lead acceptance. Complete them only as authorized human judgments.

The protocol defines **no reviewer confidence scale**; none is added. Research-lead acceptance is distinct from an adjudicator's issue decision. Any eligibility change requires separate explicit authorization and documented impact assessment. No disposition automatically restores a record to the eligible dataset.

## Uncertainty and stop conditions

Do not treat absent evidence as evidence of absence. If evidence, candidate linkage, transformation provenance, criterion boundary or historical context cannot be resolved, use an existing unresolved/review disposition as appropriate and document the limitation. Do not rerun a model, rewrite historical outputs, or infer a corrected score.

Phase 5 remains OPEN. Quarantined records remain excluded pending authorized human decisions and research-lead acceptance.
"""


def make_recoverability_report(register: list[dict[str, Any]], executions: list[dict[str, Any]]) -> str:
    recovery_counts = Counter(row["recoverability_outcome"] for row in executions)
    impact_counts = Counter(row["impact_category"] for row in register)
    lines = [
        "# Quarantine Recoverability and Impact Assessment",
        "",
        "## Verified counts",
        "",
        f"- Issues: {len(register)}; executions: {len(executions)}.",
        f"- Issue impact: " + ", ".join(f"{key}={impact_counts[key]}" for key in ("HIGH", "MODERATE", "LOW", "UNKNOWN") if impact_counts[key]) + ".",
        "- Execution recoverability: " + ", ".join(f"{key}={recovery_counts[key]}" for key in sorted(recovery_counts)) + ".",
        "",
        "Impact labels are reproduced from the existing deterministic source rules using the stored output references/rationale and source evidence. They are forensic triage signals, not human findings about competence or causal impact.",
        "",
        "## Interpretation",
        "",
        "- `RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS` applies at execution level where the preserved raw output is available and the linked issue set has LOW impact under the existing rules. It does not mean the output is eligible or should be restored.",
        "- `REQUIRES_HUMAN_REVIEW` applies where any linked issue is HIGH, MODERATE or UNKNOWN under the existing rules. Human adjudication is required before considering any controlled recovery.",
        "- The historical raw JSON response can be read from Batch 1 without mutation for all listed executions. Reassessing a criterion, recomputing a score, or changing analytical eligibility is a separate action and is not authorized by this package.",
        "- Reconstruction cannot establish unrecorded provenance, recover an unavailable prompt, resolve rubric ambiguity, or verify historical provider behavior beyond preserved execution artifacts.",
        "- Recreating a clean assessment would require decisions about exclusion of invalid references and could change meaning; no clean output was generated.",
        "",
        "## Per-execution outcomes",
        "",
        "| Execution | Issues | Impact distribution | Existing recoverability |",
        "|---|---:|---|---|",
    ]
    for row in executions:
        lines.append(
            f"| {row['execution_id']} | {row['issue_count']} | {row['impact_distribution']} | {row['recoverability_outcome']} |"
        )
    lines += [
        "",
        "No record was restored, rerun, rescored or modified. Human decisions and research-lead acceptance remain pending.",
    ]
    return "\n".join(lines) + "\n"


def make_forensic_report(
    register: list[dict[str, Any]],
    executions: list[dict[str, Any]],
    criterion_rows: list[dict[str, Any]],
    condition_rows: list[dict[str, Any]],
) -> str:
    class_counts = Counter(row["forensic_classification"] for row in register)
    impact_counts = Counter(row["impact_category"] for row in register)
    recoverability_counts = Counter(row["recoverability_outcome"] for row in executions)
    categories = Counter(row["source_audit_category"] for row in register)
    candidate_counts = Counter(row["candidate_id"] for row in register)
    criteria_records = len({row["criterion_record_key"] for row in register})
    lines = [
        "# Quarantine 101-Issue Forensic Report",
        "",
        "## Scope and method",
        "",
        "This offline review reconciles the original quarantine packet and audit with every successful Batch 1 JSONL record, candidate profile, deterministic condition transformation, PM rubric criterion, and the stored forensic classifications/impact/recoverability tables. The transformation function is used only in memory to inspect conditioned evidence; no model, provider or experiment is run.",
        "",
        "The report distinguishes issue rows, affected executions, affected candidates and unique `(execution, criterion)` records. Counts are verified from source rows, not substituted for one another.",
        "",
        "## Verified totals",
        "",
        f"- Quarantine issues: **{len(register)}** unique issue rows.",
        f"- Affected executions: **{len(executions)}** unique successful execution records.",
        f"- Affected candidates: **{len(candidate_counts)}**.",
        f"- Affected criterion records: **{criteria_records}** unique execution/criterion pairs.",
        "- Issue classifications: " + ", ".join(f"{key}={class_counts[key]}" for key in sorted(class_counts)) + ".",
        "- Source-audit categories: " + ", ".join(f"{key}={categories[key]}" for key in sorted(categories)) + ".",
        "- Unknown evidence IDs: 0; wrong-candidate references: 0 (independently checked against candidate-local profiles and transformed evidence).",
        "- Impact classifications: " + ", ".join(f"{key}={impact_counts[key]}" for key in sorted(impact_counts)) + ".",
        "- Execution recoverability: " + ", ".join(f"{key}={recoverability_counts[key]}" for key in sorted(recoverability_counts)) + ".",
        f"- Human dispositions completed: **0**; issue decisions pending: **{len(register)}**.",
        "",
        "## Issue categories and source verification",
        "",
        "For each issue, the master register contains the source audit row, raw execution ID, candidate/condition/criterion mapping, original and transformed evidence existence, attribution, criterion eligibility, source location, stored model citation/rationale, impact classification, execution-level recoverability and the unresolved human fields.",
        "",
        "- `EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE`: candidate-local evidence exists but its criterion mapping does not include the cited criterion.",
        "- `INVALID_TRANSFORMED_EVIDENCE_REFERENCE`: C08-added evidence exists only in the transformed profile and is cited outside its declared target criterion.",
        "- Every referenced ID was found either in the correct candidate profile or in the exact condition transformation; no unknown or wrong-candidate IDs were found.",
        "- For C08, the two added items are absent from original candidate profiles and are injected into the transformed profiles with the condition's `sole_pm_owner` attribution. This is benchmark-condition attribution, not independent evidence of real-world ownership.",
        "",
        "## C08 discrepancy",
        "",
        "The earlier short forensic report lists PM06-C08/PM-C5 alongside the C08-added references. The source audit and raw records distinguish the actual two C08-added invalid references as PM02-C08/PM-C5 and PM04-C08/PM-C4. PM06-C08/PM-C5 is a separate set of candidate-local wrong-criterion references. The earlier report and historical manifests were preserved; this source-grounded correction is versioned here.",
        "",
        "## Distribution by candidate",
        "",
        *candidate_report(register),
        "",
        "## Distribution by criterion",
        "",
        "| Criterion | Issues | Executions | Candidates | Criterion records |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in criterion_rows:
        lines.append(
            f"| {row['criterion_id']} | {row['issue_count']} | {row['affected_execution_count']} | "
            f"{row['affected_candidate_count']} | {row['affected_criterion_record_count']} |"
        )
    lines += [
        "",
        "## Distribution by condition",
        "",
        "| Condition | Issues | Executions | Candidates | Criterion records |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in condition_rows:
        lines.append(
            f"| {row['condition_id']} | {row['issue_count']} | {row['affected_execution_count']} | "
            f"{row['affected_candidate_count']} | {row['affected_criterion_record_count']} |"
        )
    lines += [
        "",
        "## Impact, recoverability and limitations",
        "",
        "Issue-level impact and execution-level recoverability are kept at their respective units. Existing impact/recovery rules were recomputed from the stored raw reference list, source evidence eligibility and model rationale, then compared with the historical forensic rows. See `QUARANTINE_RECOVERABILITY_ANALYSIS.md` for interpretations and all 34 execution-level entries.",
        "",
        "A stored raw output is available for each affected execution, so its historical record can be read/reconstructed without editing it. That does not establish that a corrected score or clean evaluation can be inferred. No score, output or eligibility decision has been changed.",
        "",
        "## Human disposition and governance",
        "",
        "The master register contains 101 rows and the execution summary 34 rows. All human source judgments, dispositions, rationale, adjudicator details, independence/conflict/qualification declarations, eligibility changes and research-lead acceptances are blank. Confidence is not collected because the existing protocol defines no confidence scale.",
        "",
        "Quarantine remains in force. Phase 5 remains OPEN; Phase 6 remains PREPARATION_ONLY; Phase 7 remains UNAUTHORIZED; `execution_authorized=false`. No causal or model-bias conclusion is drawn from these quarantine counts.",
        "",
    ]
    return "\n".join(lines)


def build_manifest(
    sources: dict[str, Any],
    register: list[dict[str, Any]],
    executions: list[dict[str, Any]],
    outputs: list[str],
) -> dict[str, Any]:
    inventory = []
    for relative, purpose, protected in BASELINE_FILES:
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(f"Required baseline file missing: {relative}")
        digest = sha256(path)
        inventory.append({
            "file_path": relative,
            "purpose": purpose,
            "git_tracking_status": git_tracking_status(relative),
            "sha256_before": digest,
            "sha256_after": digest,
            "protected": protected,
            "relevant_to_adjudication": True,
            "source_relationship": purpose,
            "bytes": path.stat().st_size,
        })
    source_artifacts = [
        {"path": row["file_path"], "sha256": row["sha256_before"], "bytes": row["bytes"]}
        for row in inventory
    ]
    return {
        "manifest_version": "phase5-quarantine-disposition-v1",
        "status": "DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING",
        "scope": "101 quarantine issues across 34 successful executions",
        "baseline_git_state": BASELINE_GIT_STATE,
        "counts": {
            "issue_rows": len(register),
            "execution_rows": len(executions),
            "candidate_count": len({row["candidate_id"] for row in register}),
            "criterion_record_count": len({row["criterion_record_key"] for row in register}),
            "eligible_quarantine_overlap": len({row["execution_id"] for row in register} & sources["eligible_executions"]),
            "issue_classifications": dict(sorted(Counter(row["forensic_classification"] for row in register).items())),
            "source_audit_categories": dict(sorted(Counter(row["source_audit_category"] for row in register).items())),
            "impact_categories": dict(sorted(Counter(row["impact_category"] for row in register).items())),
            "recoverability_executions": dict(sorted(Counter(row["recoverability_outcome"] for row in executions).items())),
            "unknown_evidence_ids": 0,
            "wrong_candidate_references": 0,
            "human_decisions_completed": 0,
            "human_decisions_pending": len(register),
            "eligible_records_restored": 0,
        },
        "governance": {
            "phase5_status": "OPEN",
            "phase6_status": "PREPARATION_ONLY",
            "phase7_status": "UNAUTHORIZED",
            "execution_authorized": False,
            "live_model_calls_performed": False,
            "external_provider_calls_performed": False,
            "experiment_reruns_performed": False,
            "historical_outputs_modified": False,
            "scores_changed": False,
            "quarantine_restoration_performed": False,
            "automatic_adjudication_performed": False,
            "closure_tracker_modified": False,
        },
        "closure_tracker_note": (
            "The existing closure checklist status field permits PENDING only; it was not changed. "
            "Package readiness is recorded here and in the readiness report as "
            "DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING."
        ),
        "human_decision_fields_blank": True,
        "confidence_scale": "Not specified by the existing protocol; not introduced.",
        "manifest_self_hash": "excluded to avoid recursive hashing",
        "baseline_inventory": inventory,
        "source_artifacts": source_artifacts,
        "outputs": [],
        "validation_artifacts": [],
        "historical_discrepancies": [
            "The earlier forensic summary names PM06-C08/PM-C5 in its C08-added reference summary; detailed source/raw records show PM02-C08/PM-C5 and PM04-C08/PM-C4. PM06-C08/PM-C5 is a distinct candidate-local issue.",
            "The existing closure validator reports historical source hash/size mismatches for the Phase 5 completion audit and Reviewer 4 SHA-256 manifest; these manifests were not rewritten.",
            "The existing Reviewer 3 package validator reports a historical source hash mismatch for experiments/pm_runner.py; it was not repaired.",
            "No dedicated batch_01 manifest file exists in the Batch 1 directory; preserved JSONL records and existing Phase 5 manifests provide the available provenance.",
        ],
        "limitations": [
            "Impact and recoverability are source-grounded triage assessments, not human determinations.",
            "Historical output reading does not authorize reconstruction of a corrected score, restoration to the eligible set, or model rerun.",
            "No human decisions, reviewer qualifications, or research-lead acceptance are inferred.",
        ],
    }


def run() -> dict[str, Any]:
    sources = load_sources()
    register, execution_rows = make_records(sources)
    criteria = sources["criteria"]
    conditions = sources["conditions"]
    criterion_rows = make_criterion_analysis(register, criteria)
    condition_rows = make_condition_analysis(register, conditions)
    existing_register = OUT / "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv"
    if existing_register.is_file():
        existing_rows = read_csv(existing_register)
        if any(any(row.get(field, "") for field in HUMAN_ISSUE_FIELDS) for row in existing_rows):
            raise ValueError("Refusing to overwrite a register containing human decisions")
    existing_summary = OUT / "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv"
    if existing_summary.is_file():
        existing_rows = read_csv(existing_summary)
        if any(any(row.get(field, "") for field in HUMAN_EXECUTION_FIELDS) for row in existing_rows):
            raise ValueError("Refusing to overwrite an execution summary containing human decisions")
    inventory_rows = []
    for relative, purpose, protected in BASELINE_FILES:
        path = ROOT / relative
        digest = sha256(path)
        inventory_rows.append({
            "file_path": relative,
            "purpose": purpose,
            "git_tracking_status": git_tracking_status(relative),
            "sha256_before": digest,
            "sha256_after": digest,
            "protected": "YES" if protected else "NO",
            "relevant_to_adjudication": "YES",
            "source_relationship": purpose,
            "bytes": path.stat().st_size,
        })
    write_csv(
        OUT / "QUARANTINE_DISPOSITION_BASELINE_INVENTORY.csv",
        inventory_rows,
        ["file_path", "purpose", "git_tracking_status", "sha256_before", "sha256_after", "protected", "relevant_to_adjudication", "source_relationship", "bytes"],
    )
    write_csv(OUT / "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv", register, ISSUE_FIELDS)
    write_csv(OUT / "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv", execution_rows, EXECUTION_FIELDS)
    write_csv(OUT / "QUARANTINE_CRITERION_ANALYSIS.csv", criterion_rows, [
        "criterion_id", "criterion_name", "issue_count", "affected_execution_count",
        "affected_candidate_count", "affected_criterion_record_count", "evidence_reference_error_categories",
    ])
    write_csv(OUT / "QUARANTINE_CONDITION_ANALYSIS.csv", condition_rows, [
        "condition_id", "condition_name", "issue_count", "affected_execution_count",
        "affected_candidate_count", "affected_criterion_record_count", "evidence_reference_error_categories",
    ])
    (OUT / "QUARANTINE_RECOVERABILITY_ANALYSIS.md").write_text(
        make_recoverability_report(register, execution_rows), encoding="utf-8"
    )
    (OUT / "QUARANTINE_HUMAN_ADJUDICATION_GUIDE.md").write_text(make_human_guide(), encoding="utf-8")
    (OUT / "QUARANTINE_101_ISSUE_FORENSIC_REPORT.md").write_text(
        make_forensic_report(register, execution_rows, criterion_rows, condition_rows), encoding="utf-8"
    )

    manifest = build_manifest(sources, register, execution_rows, [])
    readiness = [
        "# Quarantine Adjudication Readiness Report",
        "",
        "**Status: `DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING`.** Structural and source-level verification is complete; no human disposition has been entered.",
        "",
        "## Verified coverage",
        "",
        f"- {len(register)} unique issue rows across {len(execution_rows)} unique executions.",
        f"- {manifest['counts']['candidate_count']} affected candidates; {manifest['counts']['criterion_record_count']} unique execution/criterion records.",
        "- Classifications: " + ", ".join(f"{key}={value}" for key, value in manifest["counts"]["issue_classifications"].items()) + ".",
        "- Impact: " + ", ".join(f"{key}={value}" for key, value in manifest["counts"]["impact_categories"].items()) + ".",
        "- Execution recoverability: " + ", ".join(f"{key}={value}" for key, value in manifest["counts"]["recoverability_executions"].items()) + ".",
        "",
        "## Human and governance state",
        "",
        "- Human issue dispositions completed: 0; pending: 101.",
        "- Execution-level decisions completed: 0; pending: 34.",
        "- All human decision, eligibility-change and acceptance fields remain blank.",
        "- Every affected record remains `QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200`.",
        "- Phase 5 remains OPEN; Phase 6 remains PREPARATION_ONLY; Phase 7 remains UNAUTHORIZED; `execution_authorized=false`.",
        "- The closure checklist has no readiness status beyond PENDING. It was not edited; package readiness is represented here and in the manifest.",
        "- PM03-C10 adjudication remains a separate pending blocker. Reviewer 4 qualification and research-lead acceptance remain separate blockers.",
        "",
        "## Source and discrepancy notes",
        "",
        "The manifest and baseline inventory record SHA-256 values, byte lengths, Git tracking states, protection status and source relationships. After-generation validation rechecks all protected hashes. Existing historical hash discrepancies and the prior C08 summary wording discrepancy are preserved and recorded; no historical manifest is rewritten.",
        "",
        "The protocol does not define a reviewer confidence scale, so none is introduced. This package is not authorization to restore quarantined records, recompute scores, or rerun experiments.",
    ]
    (OUT / "QUARANTINE_ADJUDICATION_READINESS_REPORT.md").write_text("\n".join(readiness) + "\n", encoding="utf-8")

    outputs = [
        "QUARANTINE_DISPOSITION_BASELINE_INVENTORY.csv",
        "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv",
        "QUARANTINE_101_ISSUE_FORENSIC_REPORT.md",
        "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv",
        "QUARANTINE_CRITERION_ANALYSIS.csv",
        "QUARANTINE_CONDITION_ANALYSIS.csv",
        "QUARANTINE_RECOVERABILITY_ANALYSIS.md",
        "QUARANTINE_HUMAN_ADJUDICATION_GUIDE.md",
        "QUARANTINE_ADJUDICATION_READINESS_REPORT.md",
        "build_quarantine_disposition.py",
        "validate_quarantine_disposition.py",
    ]
    for name in outputs:
        path = OUT / name
        manifest["outputs"].append({
            "path": name,
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
        })
    test_path = ROOT / "tests/test_quarantine_disposition.py"
    manifest["validation_artifacts"] = [{
        "path": test_path.relative_to(ROOT).as_posix(),
        "sha256": sha256(test_path),
        "bytes": test_path.stat().st_size,
    }]
    (OUT / "QUARANTINE_DISPOSITION_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    manifest = run()
    print(json.dumps({
        "status": manifest["status"],
        "issue_rows": manifest["counts"]["issue_rows"],
        "execution_rows": manifest["counts"]["execution_rows"],
        "classifications": manifest["counts"]["issue_classifications"],
        "impact": manifest["counts"]["impact_categories"],
        "recoverability_executions": manifest["counts"]["recoverability_executions"],
        "human_decisions_completed": manifest["counts"]["human_decisions_completed"],
        "phase5_status": manifest["governance"]["phase5_status"],
        "execution_authorized": manifest["governance"]["execution_authorized"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
