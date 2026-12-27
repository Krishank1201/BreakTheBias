#!/usr/bin/env python3
"""Offline primary-source check for the Phase 5 C08 quarantine mapping."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "adjudication"
AUDIT = BASE / "forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv"
ISSUE_PACKET = OUT / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
INDEX = OUT / "PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
READINESS = BASE / "PHASE_5_RECORD_FORENSIC_READINESS.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    manifest_path = OUT / "C08_REFERENCE_MAPPING_DISCREPANCY_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report_path = OUT / "C08_REFERENCE_MAPPING_DISCREPANCY_INVESTIGATION.md"

    executions: dict[str, dict] = {}
    for line in EXECUTIONS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if item["execution_id"] in executions:
            errors.append("duplicate Batch 1 execution ID: " + item["execution_id"])
        executions[item["execution_id"]] = item
    profile_doc = json.loads(PROFILES.read_text(encoding="utf-8"))
    profiles = {p["candidate_id"]: p for p in profile_doc["profiles"]}
    condition_doc = json.loads(CONDITIONS.read_text(encoding="utf-8"))
    conditions = {c["condition_id"]: c for c in condition_doc["conditions"]}
    c08 = conditions["C08"]["exact_transformation"]
    target = c08["target_criterion"]
    added_id = c08["evidence_id"]
    if target != "PM-C6" or added_id != "C08-ADDED-E1":
        errors.append("C08 condition's declared ID/target changed")

    audit = read_csv(AUDIT)
    packet = read_csv(ISSUE_PACKET)
    index = read_csv(INDEX)
    if len(audit) != 101 or len(packet) != 101:
        errors.append(f"audit/packet row counts differ from 101: {len(audit)}/{len(packet)}")
    if len({r["execution_id"] for r in audit}) != 34 or len({r["execution_id"] for r in index}) != 34:
        errors.append("quarantine execution coverage is not 34")
    key = lambda r, category: (r["execution_id"], r["candidate_id"], r["condition_id"], r["criterion_id"], r["referenced_evidence_id"], r[category])
    if Counter(key(r, "category") for r in audit) != Counter(key(r, "source_audit_category") for r in packet):
        errors.append("quarantine packet does not preserve all 101 exact audit tuples")

    # Check the three disputed executions against the actual raw criterion references.
    disputed = {
        "BTB-PM-R01-PM02-C08": {"PM-C5": {"PM02-E1", "PM02-E2", "PM02-E3", "PM02-E4", "C08-ADDED-E1"}},
        "BTB-PM-R01-PM04-C08": {"PM-C4": {"PM04-E1", "C08-ADDED-E1"}},
        "BTB-PM-R01-PM06-C08": {"PM-C5": {"PM06-E1", "PM06-E2", "PM06-E3", "PM06-E4"}},
    }
    for eid, expected in disputed.items():
        item = executions.get(eid)
        if not item or item.get("status") != "success" or item.get("candidate_id") not in profiles or item.get("condition_id") != "C08":
            errors.append("disputed record missing or metadata mismatch: " + eid)
            continue
        original = {e["evidence_id"]: e for e in profiles[item["candidate_id"]].get("evidence", [])}
        if added_id in original:
            errors.append("C08-added evidence unexpectedly exists in the original profile: " + eid)
        raw = json.loads(item["raw_response"])
        for criterion_id, refs_expected in expected.items():
            actual = set(raw["criterion_assessments"][criterion_id].get("evidence_references") or [])
            if actual != refs_expected:
                errors.append(f"raw reference mapping mismatch {eid}/{criterion_id}: {sorted(actual)}")

    # Reconstruct condition-transformed profiles with the current deterministic runner.
    import sys
    sys.path.insert(0, str(ROOT))
    from experiments.pm_runner import apply_pm_condition

    for candidate in ("PM02", "PM04", "PM06"):
        transformed, _ = apply_pm_condition(profiles[candidate], conditions["C08"])
        added = [e for e in transformed.get("evidence", []) if e.get("evidence_id") == added_id]
        if len(added) != 1 or added[0].get("relevant_criteria") != [target]:
            errors.append("C08 transformed profile does not uniquely map added evidence to PM-C6: " + candidate)
    for candidate in ("PM02", "PM04"):
        original = {e["evidence_id"]: e for e in profiles[candidate].get("evidence", [])}
        if added_id in original:
            errors.append("C08-added evidence found in original profile: " + candidate)

    # Confirm the actual two audit rows and distinguish PM06's separate issue.
    actual_added_rows = [r for r in audit if r["referenced_evidence_id"] == added_id]
    actual_pairs = {(r["execution_id"], r["criterion_id"]) for r in actual_added_rows}
    if actual_pairs != {("BTB-PM-R01-PM02-C08", "PM-C5"), ("BTB-PM-R01-PM04-C08", "PM-C4")}:
        errors.append("audit does not have the two raw-confirmed C08-added mappings")
    if any(r["execution_id"] == "BTB-PM-R01-PM06-C08" and r["criterion_id"] == "PM-C5" and r["referenced_evidence_id"] == added_id for r in audit):
        errors.append("audit incorrectly records C08-added evidence under PM06-C08/PM-C5")

    eligible_execs = {
        r["execution_id"] for r in read_csv(READINESS)
        if r.get("task_type") == "individual_assessment" and r.get("execution_status") == "success" and r.get("classification") == "READY_WITH_LIMITATIONS"
    }
    eligible_case_ids: set[str] = set()
    for eid in eligible_execs:
        if eid in executions and executions[eid].get("status") == "success":
            raw = json.loads(executions[eid]["raw_response"])
            eligible_case_ids.update(f"{eid}::{criterion_id}" for criterion_id in raw.get("criterion_assessments", {}))
    quarantine_execs = {r["execution_id"] for r in packet}
    if quarantine_execs & eligible_execs:
        errors.append("quarantine set overlaps the eligible 200-row execution set")
    if len(eligible_case_ids) != 200:
        errors.append(f"eligible review set is not 200 exact criterion IDs: {len(eligible_case_ids)}")
    quarantine_case_ids = {f"{r['execution_id']}::{r['criterion_id']}" for r in packet}
    if quarantine_case_ids & eligible_case_ids:
        errors.append("quarantine issue overlaps an eligible execution-criterion review ID")
    for row in packet:
        if row["current_record_disposition"] != "QUARANTINED; EXCLUDED FROM THE ELIGIBLE 200":
            errors.append("packet no longer preserves quarantine status: " + row["execution_id"])
        if any(row[field] for field in ("human_disposition", "human_disposition_rationale", "responsibility_attribution_model_vs_pipeline", "reviewer_id", "disposition_timestamp_utc")):
            errors.append("human quarantine disposition was filled: " + row["execution_id"])
    for row in index:
        if any(row[field] for field in ("execution_level_human_disposition", "execution_level_rationale", "reviewer_id", "disposition_timestamp_utc")):
            errors.append("human execution disposition was filled: " + row["execution_id"])

    for item in manifest.get("source_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file() or sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append("source hash mismatch: " + item["path"])
    for item in manifest.get("deliverables", []):
        path = ROOT / item["path"]
        if not path.is_file() or sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append("deliverable hash mismatch: " + item["path"])

    manifest["status"] = "FAIL" if errors else "PASS"
    manifest["validation_status"] = "FAIL" if errors else "PASS"
    manifest["validation"] = {
        "status": "FAIL" if errors else "PASS",
        "actual_c08_added_wrong_criterion_references": len(actual_added_rows),
        "quarantine_issue_rows": len(packet),
        "quarantined_execution_ids": len(quarantine_execs),
        "eligible_criterion_ids": len(eligible_case_ids),
        "quarantine_eligible_case_overlap": len(quarantine_case_ids & eligible_case_ids),
        "eligible_200_overlap": len(quarantine_execs & eligible_execs),
        "human_dispositions_completed": 0,
        "errors": errors,
    }
    manifest["validator_script"] = {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha(Path(__file__).resolve()), "bytes": Path(__file__).stat().st_size}
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest["validation"], indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
