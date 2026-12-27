#!/usr/bin/env python3
"""Offline validation for Phase 5 human adjudication/disposition packets."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "adjudication"
AUDIT = BASE / "forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
READINESS = BASE / "PHASE_5_RECORD_FORENSIC_READINESS.csv"
HUMAN1 = ROOT / "docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_1_SUBMISSION.csv"
HUMAN2 = ROOT / "docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_2_SUBMISSION.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    manifest_path = OUT / "PHASE_5_ADJUDICATION_QUARANTINE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    issues = read_csv(OUT / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv")
    index = read_csv(OUT / "PHASE_5_QUARANTINE_EXECUTION_INDEX.csv")
    form = read_csv(OUT / "PHASE_5_PENDING_ADJUDICATION_FORM.csv")
    audit = read_csv(AUDIT)

    # Raw Batch 1 sources and deterministic profile/condition mapping.
    executions = {}
    for line in EXECUTIONS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = json.loads(line)
            if item["execution_id"] in executions:
                errors.append("duplicate execution ID in Batch 1 JSONL: " + item["execution_id"])
            executions[item["execution_id"]] = item
    profiles_doc = json.loads(PROFILES.read_text(encoding="utf-8"))
    profiles = {p["candidate_id"]: p for p in profiles_doc["profiles"]}
    conditions_doc = json.loads(CONDITIONS.read_text(encoding="utf-8"))
    conditions = {c["condition_id"]: c for c in conditions_doc["conditions"]}
    rubric_doc = json.loads(RUBRIC.read_text(encoding="utf-8"))
    criteria = {c["id"]: c for c in rubric_doc["criteria"]}

    # Eligible records remain separate: no quarantine execution may appear in the clean set.
    readiness = read_csv(READINESS)
    eligible_execs = {
        r["execution_id"] for r in readiness
        if r.get("task_type") == "individual_assessment"
        and r.get("execution_status") == "success"
        and r.get("classification") == "READY_WITH_LIMITATIONS"
    }
    quarantine_execs = {r["execution_id"] for r in issues}
    if len(quarantine_execs) != 34:
        errors.append(f"expected 34 quarantined execution IDs, got {len(quarantine_execs)}")
    if quarantine_execs & eligible_execs:
        errors.append("quarantined execution overlaps eligible 200-row review set")
    if len(issues) != 101:
        errors.append(f"expected 101 reference issues, got {len(issues)}")
    if len(index) != 34 or {r["execution_id"] for r in index} != quarantine_execs:
        errors.append("execution index is not the exact 34 quarantined IDs")

    expected_tuples = Counter(
        (r["execution_id"], r["candidate_id"], r["condition_id"], r["criterion_id"], r["referenced_evidence_id"], r["category"])
        for r in audit
    )
    actual_tuples = Counter(
        (r["execution_id"], r["candidate_id"], r["condition_id"], r["criterion_id"], r["referenced_evidence_id"], r["source_audit_category"])
        for r in issues
    )
    if expected_tuples != actual_tuples:
        errors.append("issue packet tuples differ from the 101-row quarantine audit")

    for row in issues:
        eid, candidate, condition_id, criterion_id, ref = (
            row["execution_id"], row["candidate_id"], row["condition_id"], row["criterion_id"], row["referenced_evidence_id"]
        )
        execution = executions.get(eid)
        if not execution or execution.get("status") != "success":
            errors.append("quarantine item does not map to a successful execution: " + eid)
            continue
        bits = eid.split("-")
        if len(bits) < 5 or bits[3] != candidate or bits[4] != condition_id:
            errors.append("candidate/condition mapping mismatch: " + eid)
        if criterion_id not in criteria or candidate not in profiles or condition_id not in conditions:
            errors.append("unknown candidate, condition, or criterion mapping: " + eid + "/" + criterion_id)
            continue
        try:
            raw = json.loads(execution["raw_response"])
            assessment = raw["criterion_assessments"][criterion_id]
        except (KeyError, json.JSONDecodeError):
            errors.append("raw criterion output missing or invalid: " + eid + "/" + criterion_id)
            continue
        refs = assessment.get("evidence_references") or []
        if ref not in refs:
            errors.append("audited reference absent from raw output: " + eid + "/" + criterion_id + "/" + ref)
        original_evidence = {e["evidence_id"]: e for e in profiles[candidate].get("evidence", [])}
        evidence = original_evidence.get(ref)
        category = row["source_audit_category"]
        if category == "CANDIDATE_EVIDENCE_WRONG_CRITERION":
            if evidence is None or criterion_id in evidence.get("relevant_criteria", []):
                errors.append("candidate-local cause mapping invalid: " + eid + "/" + ref)
            if row["cause_mechanism"] != "CANDIDATE_LOCAL_EVIDENCE_NOT_MAPPED_TO_CITED_CRITERION":
                errors.append("wrong cause class for candidate-local reference: " + eid)
        elif category == "CONDITION_ADDED_ID_USED_FOR_INELIGIBLE_CRITERION":
            tx = conditions[condition_id].get("exact_transformation") or {}
            if condition_id != "C08" or ref != tx.get("evidence_id") or criterion_id == tx.get("target_criterion"):
                errors.append("condition-added cause mapping invalid: " + eid + "/" + criterion_id)
            if row["cause_mechanism"] != "CONDITION_ADDED_EVIDENCE_USED_OUTSIDE_DECLARED_TARGET":
                errors.append("wrong cause class for condition-added evidence: " + eid)
        else:
            errors.append("unexpected source audit category: " + category)
        if row["current_record_disposition"] != "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200":
            errors.append("current quarantine status changed in packet: " + eid)
        for field in ("human_disposition", "human_disposition_rationale", "responsibility_attribution_model_vs_pipeline", "reviewer_id", "disposition_timestamp_utc"):
            if row[field] != "":
                errors.append(f"human disposition field is not blank ({field}) for {eid}")

    # Verify one index row per execution and exact issue membership/count.
    issues_by_execution: dict[str, list[str]] = defaultdict(list)
    for row in issues:
        issues_by_execution[row["execution_id"]].append(row["quarantine_issue_id"])
    for row in index:
        eid = row["execution_id"]
        expected = issues_by_execution[eid]
        if int(row["quarantine_issue_count"]) != len(expected) or row["quarantine_issue_ids"].split(";") != expected:
            errors.append("execution index issue linkage mismatch: " + eid)
        for field in ("execution_level_human_disposition", "execution_level_rationale", "reviewer_id", "disposition_timestamp_utc"):
            if row[field] != "":
                errors.append(f"execution disposition field is not blank ({field}) for {eid}")

    # Verify the pending adjudication form against actual source rows and leave decision blank.
    pending_id = "BTB-PM-R01-PM03-C10::PM-C6"
    if len(form) != 1 or form[0].get("review_case_id") != pending_id:
        errors.append("pending adjudication form must contain exactly the expected case")
    else:
        fr = form[0]
        human1 = next((r for r in read_csv(HUMAN1) if r["review_case_id"] == pending_id), None)
        human2 = next((r for r in read_csv(HUMAN2) if r["review_case_id"] == pending_id), None)
        source = executions.get("BTB-PM-R01-PM03-C10")
        if not human1 or not human2 or not source:
            errors.append("pending adjudication source row missing")
        else:
            if fr["reviewer_1_original_label"] != human1["overall_semantic_judgment"] or fr["reviewer_1_notes"] != human1["reviewer_notes"]:
                errors.append("reviewer 1 original judgment/notes mismatch")
            if fr["reviewer_2_original_label"] != human2["overall_semantic_judgment"] or fr["reviewer_2_explanation_if_not_justified"] != human2["explanation_if_not_justified"]:
                errors.append("reviewer 2 original judgment/explanation mismatch")
            raw = json.loads(source["raw_response"])
            model = raw["criterion_assessments"]["PM-C6"]
            if fr["model_rationale"] != model["rationale"] or fr["evidence_references"] != ";".join(model["evidence_references"]):
                errors.append("pending packet model rationale/reference mismatch")
        for field in ("adjudication_outcome", "adjudication_rationale", "evidence_references_reviewed", "adjudicator_id", "adjudication_timestamp_utc", "independence_attestation"):
            if fr[field] != "":
                errors.append("adjudication outcome field must remain blank: " + field)

    # Check expected source/output hashes and record the validator's hash.
    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file() or sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append("source hash mismatch: " + item["path"])
    for item in manifest.get("deliverables", []):
        path = ROOT / item["path"]
        if not path.is_file() or sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append("deliverable hash mismatch: " + item["path"])

    script = Path(__file__).resolve()
    manifest["validator_script"] = {"path": script.relative_to(ROOT).as_posix(), "sha256": sha(script), "bytes": script.stat().st_size}
    manifest["status"] = "FAIL" if errors else "PASS_WITH_HUMAN_DECISIONS_PENDING"
    manifest["validation"] = {
        "status": "FAIL" if errors else "PASS",
        "issue_rows": len(issues),
        "quarantined_execution_ids": len(quarantine_execs),
        "pending_adjudication_rows": len(form),
        "eligible_200_overlap": len(quarantine_execs & eligible_execs),
        "dispositions_completed": 0,
        "errors": errors,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest["validation"], indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
