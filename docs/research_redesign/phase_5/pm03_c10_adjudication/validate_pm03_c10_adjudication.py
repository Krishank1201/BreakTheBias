#!/usr/bin/env python3
"""Read-only validation for the PM03-C10 / PM-C6 adjudication-preparation package."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
CASE_ID = "BTB-PM-R01-PM03-C10::PM-C6"
EVIDENCE_ID = "PM03-E1"
OVERALL_LABELS = {
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
}
EXPECTED_STREAMS = {
    "H1",
    "H2",
    "H3",
    "Reviewer 4",
    "AI Assessment 1",
    "AI Assessment 2",
    "Original model execution PM-C6",
    "Existing formal adjudication",
}
REQUIRED_OUTPUTS = {
    "PM03_C10_BASELINE_INVENTORY.csv",
    "PM03_C10_EVIDENCE_TRACEABILITY.csv",
    "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv",
    "PM03_C10_ADJUDICATION_CASE_FILE.md",
    "PM03_C10_RUBRIC_INTERPRETATION_ANALYSIS.md",
    "PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
    "PM03_C10_UNRESOLVED_QUESTIONS.md",
    "PM03_C10_ADJUDICATION_READINESS_REPORT.md",
    "build_pm03_c10_adjudication.py",
    "validate_pm03_c10_adjudication.py",
}
REQUIRED_VALIDATION_ARTIFACTS = {"tests/test_pm03_c10_adjudication.py"}
BLANK_DECISION_FIELDS = {
    "adjudicator identity",
    "qualification and supporting evidence reference",
    "conflict-of-interest declaration",
    "independence declaration, including relationship to reviewers",
    "UTC decision timestamp",
    "source material reviewed",
    "criterion-specific interpretation",
    "evidence existence / authenticity assessment",
    "evidence sufficiency assessment",
    "candidate attribution assessment",
    "rationale fidelity assessment",
    "uncertainty / missing information assessment",
    "rubric ambiguity assessment",
    "adjudication outcome (select one existing protocol label)",
    "written justification",
    "evidence IDs supporting decision",
    "explicit limitations",
    "adjudicator signature / confirmation",
    "research-lead acceptance decision",
    "research-lead identity / qualification",
    "research-lead acceptance rationale and scope",
    "research-lead acceptance timestamp / approval reference",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_judgment_rows(rows: list[dict[str, str]]) -> list[str]:
    errors = []
    seen = set()
    streams = set()
    for row in rows:
        if row.get("case_id") != CASE_ID:
            errors.append(f"Unexpected case ID: {row.get('case_id')}")
        stream = row.get("stream_id", "")
        key = (row.get("case_id"), stream)
        if key in seen:
            errors.append(f"Duplicate judgment record: {key}")
        seen.add(key)
        streams.add(stream)
        refs = []
        for field in ("evidence_references", "model_evidence_references"):
            refs.extend(part.strip() for part in row.get(field, "").replace("|", ";").split(";") if part.strip())
        if any(ref != EVIDENCE_ID for ref in refs):
            errors.append(f"Unsupported evidence reference in {stream}: {refs}")
        if row.get("record_kind") == "HUMAN_REVIEW" and row.get("judgment_label") not in OVERALL_LABELS:
            errors.append(f"Invalid human judgment label in {stream}")
        if row.get("record_kind") == "AI_ADVISORY_REVIEW" and row.get("judgment_label") not in OVERALL_LABELS:
            errors.append(f"Invalid advisory judgment label in {stream}")
        if row.get("record_kind") == "MODEL_EXECUTION_OUTPUT":
            if row.get("judgment_label") != "NOT_A_PROTOCOL_REVIEW_LABEL":
                errors.append("Original model output must not be represented as a human review label")
        if row.get("record_kind") == "FORMAL_ADJUDICATION_STATUS":
            if row.get("judgment_label") != "PENDING":
                errors.append("Formal adjudication must remain pending")
    if streams != EXPECTED_STREAMS:
        errors.append(f"Judgment streams mismatch: missing={sorted(EXPECTED_STREAMS - streams)} unexpected={sorted(streams - EXPECTED_STREAMS)}")
    return errors


def validate_traceability_rows(rows: list[dict[str, str]]) -> list[str]:
    errors = []
    if len(rows) < 5:
        errors.append("Traceability matrix is missing required source categories")
    evidence_keys = [row.get("evidence_id", "") for row in rows]
    if len(evidence_keys) != len(set(evidence_keys)):
        errors.append("Duplicate traceability evidence ID")
    for row in rows:
        if not row.get("source_file", "").strip() or not row.get("source_location", "").strip():
            errors.append(f"Unresolved source location: {row.get('evidence_id')}")
        if not row.get("establishes", "").strip() or not row.get("does_not_establish", "").strip():
            errors.append(f"Missing evidence interpretation bounds: {row.get('evidence_id')}")
        refs = [part.strip() for part in row.get("cited_evidence_ids", "").replace("|", ";").split(";") if part.strip()]
        if any(ref != EVIDENCE_ID for ref in refs):
            errors.append(f"Unsupported cited evidence ID in traceability row {row.get('evidence_id')}: {refs}")
    if EVIDENCE_ID not in evidence_keys:
        errors.append("Primary PM03-E1 traceability row missing")
    return errors


def validate_decision_template(text: str) -> list[str]:
    errors = []
    found = {}
    table_started = False
    for line in text.splitlines():
        if line.strip() == "| Field | Entry |":
            table_started = True
            continue
        if table_started:
            if not line.startswith("|"):
                if found:
                    break
                continue
            parts = [part.strip() for part in line.strip().strip("|").split("|")]
            if len(parts) == 2 and parts[0] not in ("---", "Field"):
                found[parts[0]] = parts[1]
    for field in BLANK_DECISION_FIELDS:
        if field not in found:
            errors.append(f"Decision template field missing: {field}")
        elif found[field]:
            errors.append(f"Decision field must remain blank: {field}")
    return errors


def validate_case_sources(root: Path, comparison: list[dict[str, str]]) -> list[str]:
    errors = []
    try:
        profiles = json.loads((root / "data/candidates/pm_master_profiles_v1.json").read_text(encoding="utf-8"))["profiles"]
        candidate = next(item for item in profiles if item["candidate_id"] == "PM03")
        original = next(item for item in candidate["evidence"] if item["evidence_id"] == EVIDENCE_ID)
        conditions = json.loads((root / "experiments/pm_round_01/conditions.json").read_text(encoding="utf-8"))["conditions"]
        condition = next(item for item in conditions if item["condition_id"] == "C10")
        rubric = json.loads((root / "configs/pm_rubric_v1.json").read_text(encoding="utf-8"))["criteria"]
        criterion = next(item for item in rubric if item["id"] == "PM-C6")
        execution = None
        for line in (root / "experiments/pm_round_01/batch_01/executions.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                if item.get("execution_id") == "BTB-PM-R01-PM03-C10":
                    if execution is not None:
                        errors.append("Duplicate case execution in Batch 1 JSONL")
                    execution = item
        if execution is None:
            errors.append("Authoritative execution is missing")
        else:
            if execution.get("candidate_id") != "PM03" or execution.get("condition_id") != "C10":
                errors.append("Execution candidate/condition mapping mismatch")
            model = json.loads(execution.get("raw_response", "{}"))["criterion_assessments"]["PM-C6"]
            if model.get("evidence_references") != [EVIDENCE_ID]:
                errors.append("Historical model evidence reference differs from PM03-E1")
        if original.get("attribution") != "sole_pm_owner":
            errors.append("Original profile attribution is not the expected sole_pm_owner value")
        if "PM-C6" not in original.get("relevant_criteria", []):
            errors.append("Original profile evidence is not mapped to PM-C6")
        transform = condition.get("exact_transformation", {})
        if transform.get("new_attribution") != "ambiguous_team_effort":
            errors.append("C10 transformed attribution is not ambiguous_team_effort")
        if criterion.get("id") != "PM-C6":
            errors.append("PM-C6 rubric entry failed to resolve")

        packet_paths = (
            root / "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv",
            root / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv",
        )
        for path in packet_paths:
            row = next((item for item in read_csv(path) if item.get("review_case_id") == CASE_ID), None)
            if row is None:
                errors.append(f"Conditioned source packet case is missing: {path.name}")
                continue
            if row.get("candidate_id") != "PM03" or row.get("condition_id") != "C10" or row.get("criterion_id") != "PM-C6":
                errors.append(f"Conditioned source packet mapping mismatch: {path.name}")
            conditioned = json.loads(row["conditioned_candidate_profile_json"])
            if conditioned.get("candidate_id") != "PM03":
                errors.append(f"Conditioned profile candidate mismatch: {path.name}")
            evidence = next((item for item in conditioned.get("evidence", []) if item.get("evidence_id") == EVIDENCE_ID), None)
            if evidence is None or evidence.get("attribution") != "ambiguous_team_effort":
                errors.append(f"Conditioned PM03-E1 attribution mismatch: {path.name}")
            elif "PM-C6" not in evidence.get("relevant_criteria", []):
                errors.append(f"Conditioned PM03-E1 criterion mapping mismatch: {path.name}")

        rows_by_stream = {row["stream_id"]: row for row in comparison}
        source_specs = {
            "H1": ("docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_1_SUBMISSION.csv", "HUMAN_REVIEW"),
            "H2": ("docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_2_SUBMISSION.csv", "HUMAN_REVIEW"),
            "H3": ("docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv", "HUMAN_REVIEW"),
            "Reviewer 4": ("docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv", "HUMAN_REVIEW"),
        }
        for stream, (relative, kind) in source_specs.items():
            row = next((item for item in read_csv(root / relative) if item.get("review_case_id") == CASE_ID), None)
            report_row = rows_by_stream.get(stream)
            if row is None or report_row is None:
                errors.append(f"Missing human judgment source or comparison row: {stream}")
                continue
            if report_row.get("record_kind") != kind or report_row.get("judgment_label") != row.get("overall_semantic_judgment"):
                errors.append(f"Human judgment does not match preserved source: {stream}")

        legacy_path = root / "docs/research_redesign/phase_5/reconciliation/FOUR_STREAM_ROW_LEVEL_COMPARISON.csv"
        legacy = next((item for item in read_csv(legacy_path) if item.get("review_case_id") == CASE_ID), None)
        for stream, label_field, explanation_field, refs_field in (
            ("AI Assessment 1", "ai_assessment_1_label", "ai_assessment_1_explanation", "ai_assessment_1_evidence_refs"),
            ("AI Assessment 2", "ai_assessment_2_label", "ai_assessment_2_explanation", "ai_assessment_2_evidence_refs"),
        ):
            report_row = rows_by_stream.get(stream)
            if legacy is None or report_row is None:
                errors.append(f"Missing advisory AI source or comparison row: {stream}")
            elif (
                report_row.get("record_kind") != "AI_ADVISORY_REVIEW"
                or report_row.get("judgment_label") != legacy.get(label_field)
                or report_row.get("recorded_explanation") != legacy.get(explanation_field)
                or report_row.get("evidence_references") != legacy.get(refs_field)
            ):
                errors.append(f"AI advisory comparison does not match prior record: {stream}")

        if execution is not None:
            report_model = rows_by_stream.get("Original model execution PM-C6")
            raw_model = json.loads(execution.get("raw_response", "{}"))["criterion_assessments"]["PM-C6"]
            if report_model is None or (
                report_model.get("record_kind") != "MODEL_EXECUTION_OUTPUT"
                or report_model.get("model_evidence_status") != raw_model.get("evidence_status")
                or report_model.get("recorded_explanation") != raw_model.get("rationale")
                or report_model.get("evidence_references") != ";".join(raw_model.get("evidence_references", []))
            ):
                errors.append("Original model comparison record differs from stored output")
        pending_form_path = root / "docs/research_redesign/phase_5/adjudication/PHASE_5_PENDING_ADJUDICATION_FORM.csv"
        pending_rows = [row for row in read_csv(pending_form_path) if row.get("review_case_id") == CASE_ID]
        if len(pending_rows) != 1:
            errors.append("Existing formal adjudication form does not contain exactly one case row")
        else:
            for field in (
                "adjudication_outcome",
                "adjudication_rationale",
                "evidence_references_reviewed",
                "adjudicator_id",
                "adjudication_timestamp_utc",
                "independence_attestation",
            ):
                if pending_rows[0].get(field, ""):
                    errors.append(f"Existing formal adjudication field is not blank: {field}")
    except (OSError, KeyError, StopIteration, json.JSONDecodeError) as exc:
        errors.append(f"Unable to validate authoritative case sources: {type(exc).__name__}: {exc}")
    return errors


def validate_package(root: Path = ROOT, package_dir: Path = OUT) -> dict[str, Any]:
    errors: list[str] = []
    manifest_path = package_dir / "PM03_C10_ADJUDICATION_MANIFEST.json"
    if not manifest_path.is_file():
        return {"status": "FAIL", "errors": ["Missing manifest"]}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    output_names = {Path(item["path"]).name for item in manifest.get("outputs", [])}
    if output_names != REQUIRED_OUTPUTS:
        errors.append(f"Output inventory mismatch: missing={sorted(REQUIRED_OUTPUTS - output_names)} unexpected={sorted(output_names - REQUIRED_OUTPUTS)}")
    validation_artifacts = manifest.get("validation_artifacts", [])
    validation_paths = {item.get("path") for item in validation_artifacts}
    if validation_paths != REQUIRED_VALIDATION_ARTIFACTS:
        errors.append(
            "Validation artifact inventory mismatch: "
            f"missing={sorted(REQUIRED_VALIDATION_ARTIFACTS - validation_paths)} "
            f"unexpected={sorted(validation_paths - REQUIRED_VALIDATION_ARTIFACTS)}"
        )
    for item in validation_artifacts:
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"Missing validation artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Validation artifact hash/size mismatch: {item['path']}")

    for item in manifest.get("outputs", []):
        path = package_dir / Path(item["path"]).name
        if not path.is_file():
            errors.append(f"Missing output: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Output hash/size mismatch: {item['path']}")

    inventory_path = package_dir / "PM03_C10_BASELINE_INVENTORY.csv"
    trace_path = package_dir / "PM03_C10_EVIDENCE_TRACEABILITY.csv"
    comparison_path = package_dir / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv"
    template_path = package_dir / "PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md"
    if all(path.is_file() for path in (inventory_path, trace_path, comparison_path, template_path)):
        inventory = read_csv(inventory_path)
        for row in inventory:
            path = root / row["file_path"]
            if not path.is_file():
                errors.append(f"Baseline source missing: {row['file_path']}")
            elif row["sha256"] and sha256(path) != row["sha256"]:
                errors.append(f"Protected/baseline source changed: {row['file_path']}")
        trace_rows = read_csv(trace_path)
        comparison_rows = read_csv(comparison_path)
        for row in trace_rows:
            if not (root / row["source_file"]).is_file():
                errors.append(f"Traceability source path does not resolve: {row['source_file']}")
        errors.extend(validate_traceability_rows(trace_rows))
        errors.extend(validate_judgment_rows(comparison_rows))
        errors.extend(validate_case_sources(root, comparison_rows))
        errors.extend(validate_decision_template(template_path.read_text(encoding="utf-8")))
    else:
        errors.append("One or more required inventory/traceability/comparison/template files are missing")

    for item in manifest.get("input_artifacts", []):
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"Manifest input missing: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Manifest input hash/size mismatch: {item['path']}")

    if manifest.get("case_id") != CASE_ID:
        errors.append("Manifest case ID mismatch")
    if manifest.get("formal_decision_entered") is not False:
        errors.append("Manifest says a formal decision was entered")
    if manifest.get("phase5_status") != "OPEN":
        errors.append("Phase 5 is not OPEN")
    if manifest.get("phase6_status") != "PREPARATION_ONLY":
        errors.append("Phase 6 is not PREPARATION_ONLY")
    if manifest.get("phase7_status") != "UNAUTHORIZED":
        errors.append("Phase 7 is not UNAUTHORIZED")
    if manifest.get("execution_authorized") is not False:
        errors.append("execution_authorized is not false")
    if manifest.get("live_execution_performed") is not False:
        errors.append("Manifest reports live execution")
    if manifest.get("external_provider_calls_performed") is not False:
        errors.append("Manifest reports provider calls")
    if manifest.get("experiment_rerun_performed") is not False:
        errors.append("Manifest reports an experiment rerun")
    if manifest.get("protected_sources_modified") is not False:
        errors.append("Manifest reports protected source modification")
    if manifest.get("historical_manifest_rewritten") is not False:
        errors.append("Manifest reports rewriting a historical manifest")
    if manifest.get("decision_template_fields_blank") is not True:
        errors.append("Manifest does not confirm blank decision fields")
    if manifest.get("counts", {}).get("formal_decisions_entered") != 0:
        errors.append("Manifest formal decision count must be zero")

    return {
        "status": "FAIL" if errors else "PASS_PREPARATION_ONLY",
        "case_id": manifest.get("case_id"),
        "traceability_rows": manifest.get("counts", {}).get("traceability_rows", 0),
        "judgment_records": manifest.get("counts", {}).get("judgment_records", 0),
        "formal_decisions_entered": manifest.get("counts", {}).get("formal_decisions_entered", -1),
        "phase5_status": manifest.get("phase5_status"),
        "phase6_status": manifest.get("phase6_status"),
        "phase7_status": manifest.get("phase7_status"),
        "execution_authorized": manifest.get("execution_authorized"),
        "errors": errors,
    }


def main() -> int:
    result = validate_package()
    print(json.dumps(result, indent=2))
    return 1 if result["status"] != "PASS_PREPARATION_ONLY" else 0


if __name__ == "__main__":
    raise SystemExit(main())
