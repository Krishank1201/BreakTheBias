#!/usr/bin/env python3
"""Read-only validation of the Phase 5 quarantine disposition preparation package."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
PACKAGE_DIR = OUT
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))

import build_quarantine_disposition as builder
from experiments.pm_runner import apply_pm_condition


MANIFEST_NAME = "QUARANTINE_DISPOSITION_MANIFEST.json"
EXPECTED_OUTPUTS = {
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
}
EXPECTED_VALIDATION_ARTIFACTS = {"tests/test_quarantine_disposition.py"}
DISPOSITIONS = {
    "CONFIRM_QUARANTINE",
    "ELIGIBLE_AFTER_VERIFICATION",
    "REQUIRES_ADDITIONAL_REVIEW",
    "UNRESOLVED",
    "SOURCE_UNRECOVERABLE",
}
FORENSIC_CLASSIFICATIONS = {
    "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE",
    "INVALID_TRANSFORMED_EVIDENCE_REFERENCE",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_refs(value: Any) -> list[str]:
    if isinstance(value, str):
        return [part.strip() for part in value.replace("|", ";").split(";") if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def recalculate_impact(
    criterion_id: str,
    issue_ref: str,
    refs: list[str],
    transformed_evidence: dict[str, dict[str, Any]],
    rationale: str,
) -> tuple[str, str, str]:
    valid = [
        ref for ref in refs
        if ref in transformed_evidence
        and criterion_id in transformed_evidence[ref].get("relevant_criteria", [])
    ]
    evidence = transformed_evidence.get(issue_ref)
    description = evidence.get("description", "") if evidence else ""
    mentions = issue_ref.lower() in rationale.lower() or (bool(description) and description in rationale)
    if not rationale.strip():
        return "UNKNOWN", "No", "UNKNOWN"
    if not valid:
        return "HIGH", "Yes" if mentions else "Potential", "REQUIRES_HUMAN_REVIEW"
    if len(refs) > 1:
        if mentions:
            return "MODERATE", "Potential", "REQUIRES_HUMAN_REVIEW"
        return "LOW", "No", "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS"
    return "MODERATE", "Potential", "REQUIRES_HUMAN_REVIEW"


def validate_register_rows(
    rows: list[dict[str, str]],
    sources: dict[str, Any] | None = None,
) -> list[str]:
    errors: list[str] = []
    sources = sources or builder.load_sources()
    packet = sources["packet"]
    expected_by_id = {row["quarantine_issue_id"]: row for row in packet}
    ids = [row.get("issue_id", "") for row in rows]
    if len(rows) != 101:
        errors.append(f"Master register must contain exactly 101 rows; found {len(rows)}")
    if len(set(ids)) != len(ids):
        errors.append("Duplicate issue IDs in master register")
    if set(ids) != set(expected_by_id):
        errors.append(
            "Master register issue IDs differ from original packet: "
            f"missing={len(set(expected_by_id) - set(ids))}, extra={len(set(ids) - set(expected_by_id))}"
        )
    quarantined_execs = {row.get("execution_id", "") for row in rows}
    if quarantined_execs & sources["eligible_executions"]:
        errors.append("Quarantine execution overlaps the eligible execution set")

    audit_rows_by_key: dict[tuple[str, str, str, str, str], list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for line_number, audit_row in enumerate(sources["audit"], start=2):
        key = (
            audit_row["execution_id"],
            audit_row["candidate_id"],
            audit_row["condition_id"],
            audit_row["criterion_id"],
            audit_row["referenced_evidence_id"],
        )
        audit_rows_by_key[key].append((line_number, audit_row))
    audit_occurrences: Counter[tuple[str, str, str, str, str]] = Counter()

    for row in rows:
        issue_id = row.get("issue_id", "")
        source = expected_by_id.get(issue_id)
        if source is None:
            continue
        for field in ("execution_id", "candidate_id", "condition_id", "criterion_id", "referenced_evidence_id"):
            source_field = "quarantine_issue_id" if field == "issue_id" else field
            if row.get(field) != source.get(source_field):
                errors.append(f"Source mapping mismatch ({field}) for {issue_id}")
        execution = sources["executions"].get(source["execution_id"])
        profile = sources["profiles"].get(source["candidate_id"])
        condition = sources["conditions"].get(source["condition_id"])
        criterion = sources["criteria"].get(source["criterion_id"])
        if execution is None or profile is None or condition is None or criterion is None:
            errors.append(f"Authoritative mapping source missing for {issue_id}")
            continue
        if (
            execution.get("candidate_id") != source["candidate_id"]
            or execution.get("condition_id") != source["condition_id"]
            or execution.get("status") != "success"
        ):
            errors.append(f"Invalid execution/candidate/condition attribution for {issue_id}")
        planned = sources["planned_executions"].get(source["execution_id"])
        if (
            planned is None
            or planned.get("candidate_id") != source["candidate_id"]
            or planned.get("condition_id") != source["condition_id"]
        ):
            errors.append(f"Planned-manifest candidate/condition mapping mismatch: {issue_id}")

        original = {item["evidence_id"]: item for item in profile.get("evidence", [])}
        transformed_profile, _ = apply_pm_condition(profile, condition)
        transformed = {item["evidence_id"]: item for item in transformed_profile.get("evidence", [])}
        issue_ref = source["referenced_evidence_id"]
        original_item = original.get(issue_ref)
        transformed_item = transformed.get(issue_ref)
        evidence = transformed_item or original_item
        if evidence is None:
            errors.append(f"Fabricated or unresolved evidence reference: {issue_id}/{issue_ref}")
            continue
        if evidence.get("evidence_id") != issue_ref or profile.get("candidate_id") != source["candidate_id"]:
            errors.append(f"Wrong-candidate evidence attribution: {issue_id}/{issue_ref}")
        if source["criterion_id"] not in evidence.get("relevant_criteria", []):
            eligible = "NO"
        else:
            eligible = "YES"
            errors.append(f"Reference is criterion-eligible and does not support quarantine classification: {issue_id}")

        if original_item:
            category = "CANDIDATE_EVIDENCE_WRONG_CRITERION"
            classification = "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE"
            ref_type = "CANDIDATE_LOCAL"
        else:
            category = "CONDITION_ADDED_ID_USED_FOR_INELIGIBLE_CRITERION"
            classification = "INVALID_TRANSFORMED_EVIDENCE_REFERENCE"
            ref_type = "CONDITION_ADDED"
        if source["source_audit_category"] != category:
            errors.append(f"Original audit category mismatch: {issue_id}")
        audit_key = (
            source["execution_id"],
            source["candidate_id"],
            source["condition_id"],
            source["criterion_id"],
            issue_ref,
        )
        audit_occurrence = audit_occurrences[audit_key]
        audit_occurrences[audit_key] += 1
        matching_audit = audit_rows_by_key.get(audit_key, [])
        if audit_occurrence >= len(matching_audit):
            errors.append(f"Issue is absent from original audit rows: {issue_id}")
            audit_row_number = None
            audit_row = None
        else:
            audit_row_number, audit_row = matching_audit[audit_occurrence]
            expected_audit_location = (
                "docs/research_redesign/phase_5/forensic_analysis/"
                f"BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv:row-{audit_row_number}"
            )
            if row.get("audit_source_row") != expected_audit_location:
                errors.append(f"Original audit row locator mismatch: {issue_id}")
            if row.get("issue_reason") != audit_row["reference_problem"]:
                errors.append(f"Original audit explanation mismatch: {issue_id}")

        raw_response = json.loads(execution["raw_response"])
        assessment = raw_response.get("criterion_assessments", {}).get(source["criterion_id"])
        if assessment is None:
            errors.append(f"Raw historical criterion assessment missing: {issue_id}")
            continue
        refs = parse_refs(assessment.get("evidence_references", []))
        rationale = assessment.get("rationale", "")
        if issue_ref not in refs:
            errors.append(f"Evidence reference is absent from stored raw output: {issue_id}")
        impact, dependency, recovery = recalculate_impact(
            source["criterion_id"], issue_ref, refs, transformed, rationale
        )
        valid_refs = [
            ref for ref in refs
            if ref in transformed and source["criterion_id"] in transformed[ref].get("relevant_criteria", [])
        ]
        existing_class = sources["classification"].get(issue_id)
        existing_trace = sources["traceability"].get(issue_id)
        existing_impact = sources["impact"].get(issue_id)
        if not existing_class or not existing_trace or not existing_impact:
            errors.append(f"Existing forensic source row missing: {issue_id}")
            continue
        if existing_class["primary_classification"] != classification:
            errors.append(f"Historical classification unsupported by source mapping: {issue_id}")
        if existing_impact["impact_category"] != impact:
            errors.append(f"Historical impact classification unsupported by source evidence: {issue_id}")
        if existing_impact["rationale_materially_depends_on_invalid_reference"] != dependency:
            errors.append(f"Historical rationale-dependency assessment mismatch: {issue_id}")
        if existing_impact["other_valid_evidence_present"] != ("YES" if valid_refs else "NO"):
            errors.append(f"Historical other-valid-evidence assessment mismatch: {issue_id}")

        expected = {
            "criterion_record_key": f"{source['execution_id']}::{source['criterion_id']}",
            "forensic_classification": classification,
            "source_audit_category": category,
            "issue_reason": audit_row["reference_problem"] if audit_row else "",
            "reference_type": ref_type,
            "original_profile_evidence_exists": "YES" if original_item else "NO",
            "condition_transformed_evidence_exists": "YES" if transformed_item else "NO",
            "belongs_to_candidate": (
                "YES; candidate-local source ID"
                if original_item
                else "CONDITION_INJECTED; attribution assigned by C08, absent from original profile"
            ),
            "criterion_eligible": eligible,
            "correct_condition_mapping": "YES" if transformed_item else "NO",
            "declared_eligible_criteria": "|".join(evidence.get("relevant_criteria", [])),
            "source_attribution": evidence.get("attribution", ""),
            "evidence_text": evidence.get("description", ""),
            "model_references_for_criterion": ";".join(refs),
            "model_rationale": rationale,
            "rationale_reference_dependency": dependency,
            "impact_category": impact,
            "other_valid_evidence_present": "YES" if valid_refs else "NO",
            "execution_recoverability_assessment": sources["recoverability"][source["execution_id"]]["recoverability_outcome"],
            "historical_raw_output_available": "YES",
            "historical_output_reconstructible_without_modification": "YES",
            "current_eligibility_status": "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200",
            "evidence_source_location": (
                f"data/candidates/pm_master_profiles_v1.json#profiles[{source['candidate_id']}]"
                f".evidence[{issue_ref}]"
                if original_item else
                f"experiments/pm_round_01/conditions.json#conditions[{source['condition_id']}].exact_transformation"
            ),
            "transformed_source_location": (
                "experiments/pm_runner.py#apply_pm_condition -> in-memory conditioned profile"
            ),
        }
        for field, value in expected.items():
            if row.get(field) != value:
                errors.append(f"Register source-derived field mismatch ({field}) for {issue_id}")
        if row.get("impact_assessment_basis", "").strip() == "":
            errors.append(f"Missing impact basis for {issue_id}")
        for field in builder.HUMAN_ISSUE_FIELDS:
            if row.get(field, "") != "":
                errors.append(f"Human decision field is populated ({field}) for {issue_id}")
        if row.get("disposition", "") and row["disposition"] not in DISPOSITIONS:
            errors.append(f"Invalid disposition label for {issue_id}")
    return errors


def validate_execution_rows(
    rows: list[dict[str, str]],
    register: list[dict[str, str]],
    sources: dict[str, Any] | None = None,
) -> list[str]:
    errors: list[str] = []
    sources = sources or builder.load_sources()
    source_index = {row["execution_id"]: row for row in sources["execution_index"]}
    row_ids = [row.get("execution_id", "") for row in rows]
    if len(rows) != 34:
        errors.append(f"Execution summary must contain exactly 34 rows; found {len(rows)}")
    if len(set(row_ids)) != len(row_ids):
        errors.append("Duplicate execution IDs in summary")
    if set(row_ids) != set(source_index):
        errors.append("Execution summary IDs differ from original 34-row index")

    issues_by_execution: dict[str, list[dict[str, str]]] = defaultdict(list)
    for issue in register:
        issues_by_execution[issue["execution_id"]].append(issue)
    for row in rows:
        execution_id = row.get("execution_id", "")
        expected_index = source_index.get(execution_id)
        issues = issues_by_execution.get(execution_id, [])
        if expected_index is None:
            continue
        if not issues:
            errors.append(f"Execution has no quarantine issue rows: {execution_id}")
            continue
        if row.get("candidate_id") != expected_index["candidate_id"] or row.get("condition_id") != expected_index["condition_id"]:
            errors.append(f"Candidate/condition attribution mismatch: {execution_id}")
        expected_ids = {issue["issue_id"] for issue in issues}
        if (
            row.get("issue_count") != str(len(issues))
            or set(row.get("issue_ids", "").split(";")) != expected_ids
            or row.get("issue_ids", "").split(";") != sorted(expected_ids, key=lambda value: int(value[3:]))
        ):
            errors.append(f"Issue-to-execution linkage mismatch: {execution_id}")
        criterion_records = len({issue["criterion_record_key"] for issue in issues})
        if row.get("criterion_record_count") != str(criterion_records):
            errors.append(f"Criterion record count mismatch: {execution_id}")
        category_counts = Counter(issue["forensic_classification"] for issue in issues)
        impact_counts = Counter(issue["impact_category"] for issue in issues)
        if row.get("issue_categories") != ";".join(f"{key}={category_counts[key]}" for key in sorted(category_counts)):
            errors.append(f"Issue category distribution mismatch: {execution_id}")
        if row.get("impact_distribution") != ";".join(f"{key}={impact_counts[key]}" for key in sorted(impact_counts)):
            errors.append(f"Impact distribution mismatch: {execution_id}")
        recovery = sources["recoverability"].get(execution_id, {}).get("recoverability_outcome", "")
        if row.get("recoverability_outcome") != recovery:
            errors.append(f"Recoverability label mismatch: {execution_id}")
        source_execution = sources["executions"].get(execution_id, {})
        linked_impacts = {issue["impact_category"] for issue in issues}
        if linked_impacts & {"HIGH", "MODERATE", "UNKNOWN"}:
            expected_recovery = "REQUIRES_HUMAN_REVIEW"
        elif source_execution.get("raw_response"):
            expected_recovery = "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS"
        else:
            expected_recovery = "NOT_RECOVERABLE_FROM_CURRENT_ARTIFACTS"
        if recovery != expected_recovery:
            errors.append(f"Recoverability claim unsupported by issue impact/source availability: {execution_id}")
        expected_source_availability = (
            "Batch 1 JSONL raw output, original candidate profile, condition definition and rubric are present"
            if source_execution.get("raw_response")
            and expected_index["candidate_id"] in sources["profiles"]
            and expected_index["condition_id"] in sources["conditions"]
            else "UNRESOLVED: one or more authoritative sources unavailable"
        )
        if row.get("source_availability") != expected_source_availability:
            errors.append(f"Source availability claim mismatch: {execution_id}")
        if row.get("historical_output_reconstructible_without_modification") != (
            "YES" if source_execution.get("raw_response") else "NO"
        ):
            errors.append(f"Historical-output reconstruction status mismatch: {execution_id}")
        if row.get("human_decisions_completed") != "0" or row.get("human_decisions_pending") != str(len(issues)):
            errors.append(f"Human decision counts mismatch: {execution_id}")
        if row.get("eligibility_status") != "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200":
            errors.append(f"Quarantine eligibility status changed: {execution_id}")
        if row.get("final_disposition_status") != "DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING":
            errors.append(f"Workflow status mismatch: {execution_id}")
        for field in builder.HUMAN_EXECUTION_FIELDS:
            if row.get(field, "") != "":
                errors.append(f"Execution human decision field populated ({field}): {execution_id}")
    return errors


def validate_source_artifacts(root: Path, source_artifacts: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for item in source_artifacts:
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"Protected/source artifact missing: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Protected/source artifact changed: {item['path']}")
    return errors


def validate_analytics(
    register: list[dict[str, str]],
    criterion_rows: list[dict[str, str]],
    condition_rows: list[dict[str, str]],
    sources: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    for dimension, rows, valid_values, source_map in (
        ("criterion_id", criterion_rows, set(sources["criteria"]), sources["criteria"]),
        ("condition_id", condition_rows, set(sources["conditions"]), sources["conditions"]),
    ):
        keys = [row.get(dimension, "") for row in rows]
        if set(keys) != valid_values or len(keys) != len(valid_values):
            errors.append(f"{dimension} analysis must include each source value exactly once")
        for row in rows:
            value = row.get(dimension, "")
            group = [issue for issue in register if issue[dimension] == value]
            expected = {
                "issue_count": len(group),
                "affected_execution_count": len({issue["execution_id"] for issue in group}),
                "affected_candidate_count": len({issue["candidate_id"] for issue in group}),
                "affected_criterion_record_count": len({issue["criterion_record_key"] for issue in group}),
            }
            for field, number in expected.items():
                if row.get(field) != str(number):
                    errors.append(f"{dimension} analysis {field} mismatch for {value}")
            category_counts = Counter(issue["source_audit_category"] for issue in group)
            expected_categories = ";".join(
                f"{key}={category_counts[key]}" for key in sorted(category_counts)
            )
            if row.get("evidence_reference_error_categories") != expected_categories:
                errors.append(f"{dimension} analysis error-category distribution mismatch for {value}")
            if row.get("condition_name" if dimension == "condition_id" else "criterion_name") != source_map[value].get("name", ""):
                errors.append(f"{dimension} display name mismatch for {value}")
    return errors


def validate_package(root: Path = ROOT, package_dir: Path = OUT) -> dict[str, Any]:
    errors: list[str] = []
    manifest_path = package_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        return {"status": "FAIL", "errors": ["Missing disposition manifest"]}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    output_entries = manifest.get("outputs", [])
    output_names = {Path(item.get("path", "")).name for item in output_entries}
    if output_names != EXPECTED_OUTPUTS or len(output_entries) != len(EXPECTED_OUTPUTS):
        errors.append("Manifest output inventory does not exactly match required package artifacts")
    for item in output_entries:
        path = package_dir / Path(item["path"]).name
        if not path.is_file():
            errors.append(f"Missing package output: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Package output hash/size mismatch: {item['path']}")

    validation_entries = manifest.get("validation_artifacts", [])
    validation_paths = {item.get("path") for item in validation_entries}
    if validation_paths != EXPECTED_VALIDATION_ARTIFACTS:
        errors.append("Manifest validation-artifact inventory mismatch")
    for item in validation_entries:
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"Missing validation artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Validation artifact hash/size mismatch: {item['path']}")

    required = {
        "QUARANTINE_DISPOSITION_BASELINE_INVENTORY.csv",
        "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv",
        "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv",
        "QUARANTINE_CRITERION_ANALYSIS.csv",
        "QUARANTINE_CONDITION_ANALYSIS.csv",
    }
    if not all((package_dir / name).is_file() for name in required):
        errors.append("One or more required disposition tables are missing")
        return {"status": "FAIL", "errors": errors}
    register = read_csv(package_dir / "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv")
    execution_rows = read_csv(package_dir / "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv")
    sources = builder.load_sources()
    errors.extend(validate_register_rows(register, sources))
    errors.extend(validate_execution_rows(execution_rows, register, sources))
    errors.extend(validate_analytics(
        register,
        read_csv(package_dir / "QUARANTINE_CRITERION_ANALYSIS.csv"),
        read_csv(package_dir / "QUARANTINE_CONDITION_ANALYSIS.csv"),
        sources,
    ))

    inventory = read_csv(package_dir / "QUARANTINE_DISPOSITION_BASELINE_INVENTORY.csv")
    inventory_by_path = {row["file_path"]: row for row in inventory}
    source_paths = {item["path"] for item in manifest.get("source_artifacts", [])}
    if source_paths != set(inventory_by_path) or len(inventory) != len(inventory_by_path):
        errors.append("Baseline inventory and manifest source-artifact path sets differ")
    for row in inventory:
        path = root / row["file_path"]
        if not path.is_file():
            errors.append(f"Baseline inventory source missing: {row['file_path']}")
            continue
        digest = sha256(path)
        if row["sha256_before"] != row["sha256_after"] or digest != row["sha256_after"]:
            errors.append(f"Baseline source changed after package creation: {row['file_path']}")
        if row["protected"] not in {"YES", "NO"} or row["relevant_to_adjudication"] != "YES":
            errors.append(f"Invalid baseline inventory flags: {row['file_path']}")
    errors.extend(validate_source_artifacts(root, manifest.get("source_artifacts", [])))

    counts = manifest.get("counts", {})
    issue_counts = dict(sorted(Counter(row["forensic_classification"] for row in register).items()))
    source_counts = dict(sorted(Counter(row["source_audit_category"] for row in register).items()))
    impact_counts = dict(sorted(Counter(row["impact_category"] for row in register).items()))
    recovery_counts = dict(sorted(Counter(row["recoverability_outcome"] for row in execution_rows).items()))
    expected_counts = {
        "issue_rows": 101,
        "execution_rows": 34,
        "candidate_count": len({row["candidate_id"] for row in register}),
        "criterion_record_count": len({row["criterion_record_key"] for row in register}),
        "eligible_quarantine_overlap": 0,
        "issue_classifications": issue_counts,
        "source_audit_categories": source_counts,
        "impact_categories": impact_counts,
        "recoverability_executions": recovery_counts,
        "unknown_evidence_ids": 0,
        "wrong_candidate_references": 0,
        "human_decisions_completed": 0,
        "human_decisions_pending": 101,
        "eligible_records_restored": 0,
    }
    for key, value in expected_counts.items():
        if counts.get(key) != value:
            errors.append(f"Manifest count mismatch ({key}): expected {value}, got {counts.get(key)}")
    governance = manifest.get("governance", {})
    expected_governance = {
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
    }
    for key, value in expected_governance.items():
        if governance.get(key) is not value and governance.get(key) != value:
            errors.append(f"Governance status mismatch ({key})")
    if manifest.get("status") != "DISPOSITION_PACKAGE_READY_HUMAN_DECISIONS_PENDING":
        errors.append("Package readiness status mismatch")
    if manifest.get("human_decision_fields_blank") is not True:
        errors.append("Manifest does not preserve blank human decision fields")

    return {
        "status": "PASS_PREPARATION_ONLY" if not errors else "FAIL",
        "issue_rows": len(register),
        "unique_issue_ids": len({row["issue_id"] for row in register}),
        "execution_rows": len(execution_rows),
        "unique_execution_ids": len({row["execution_id"] for row in execution_rows}),
        "candidate_count": len({row["candidate_id"] for row in register}),
        "criterion_record_count": len({row["criterion_record_key"] for row in register}),
        "eligible_quarantine_overlap": counts.get("eligible_quarantine_overlap"),
        "issue_classifications": issue_counts,
        "impact_categories": impact_counts,
        "recoverability_executions": recovery_counts,
        "human_decisions_completed": counts.get("human_decisions_completed"),
        "human_decisions_pending": counts.get("human_decisions_pending"),
        "eligible_records_restored": counts.get("eligible_records_restored"),
        "phase5_status": governance.get("phase5_status"),
        "phase6_status": governance.get("phase6_status"),
        "phase7_status": governance.get("phase7_status"),
        "execution_authorized": governance.get("execution_authorized"),
        "errors": errors,
    }


def main() -> int:
    result = validate_package()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS_PREPARATION_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
