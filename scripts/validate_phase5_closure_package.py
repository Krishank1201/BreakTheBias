#!/usr/bin/env python3
"""Validate the consolidated Phase 5 closure preparation package."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "closure"
QUARANTINE_PACKET = BASE / "adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
QUARANTINE_INDEX = BASE / "adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
FORENSIC_OUT = BASE / "quarantine_forensic_investigation"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_package(
    out_dir: Path = OUT,
    root: Path = ROOT,
    *,
    write_manifest: bool = False,
) -> tuple[int, dict[str, object]]:
    """Validate the closure preparation package without mutating manifests unless requested."""
    base = root / "docs/research_redesign/phase_5"
    quarantine_packet = base / "adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
    quarantine_index = base / "adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
    forensic_out = base / "quarantine_forensic_investigation"

    errors: list[str] = []
    required = [
        "PHASE_5_CLOSURE_DASHBOARD.md",
        "PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
        "PM03_C10_PMC6_FINAL_DECISION_BRIEF.md",
        "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv",
        "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
        "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
        "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
    ]
    for name in required:
        if not (out_dir / name).is_file():
            errors.append(f"missing deliverable: {name}")
    if errors:
        result = {"status": "FAIL", "errors": errors}
        return 1, result

    source_issues = read_csv(quarantine_packet)
    source_index = read_csv(quarantine_index)
    consolidated = read_csv(out_dir / "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv")
    checklist = read_csv(out_dir / "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv")

    source_issue_ids = [row["quarantine_issue_id"] for row in source_issues]
    if len(source_issue_ids) != 101:
        errors.append(f"Source issue count must be 101; got {len(source_issue_ids)}")
    if len(set(source_issue_ids)) != 101:
        errors.append("Duplicate source issue IDs")
    if len(source_index) != 34:
        errors.append(f"Source execution count must be 34; got {len(source_index)}")

    consolidated_issue_ids: list[str] = []
    for row in consolidated:
        issue_ids = [item for item in row["issue_ids"].split(";") if item]
        consolidated_issue_ids.extend(issue_ids)
        if row["shared_execution_final_disposition"] != "":
            errors.append(f"Shared execution disposition is not blank: {row['execution_id']}")
        if row["final_decision_explanation"] != "":
            errors.append(f"Final decision explanation is not blank: {row['execution_id']}")
        if row["decision_maker"] != "":
            errors.append(f"Decision maker is not blank: {row['execution_id']}")
        if row["decision_date"] != "":
            errors.append(f"Decision date is not blank: {row['execution_id']}")
        if row["approval_reference"] != "":
            errors.append(f"Approval reference is not blank: {row['execution_id']}")
        if row["recovery_conditions"] != "":
            errors.append(f"Recovery conditions are not blank: {row['execution_id']}")
    if len(consolidated_issue_ids) != 101:
        errors.append(f"Consolidated workbook represents {len(consolidated_issue_ids)} issue references")
    if len(set(consolidated_issue_ids)) != 101:
        errors.append("Duplicate issue references in consolidated workbook")
    if set(consolidated_issue_ids) != set(source_issue_ids):
        missing = set(source_issue_ids) - set(consolidated_issue_ids)
        extra = set(consolidated_issue_ids) - set(source_issue_ids)
        errors.append(f"Consolidated issue set mismatch: missing={len(missing)}, extra={len(extra)}")
    if len(consolidated) != 34:
        errors.append(f"Consolidated execution count must be 34; got {len(consolidated)}")
    if {row["execution_id"] for row in consolidated} != {row["execution_id"] for row in source_index}:
        errors.append("Consolidated execution set differs from quarantine execution index")

    expected_blockers = {
        "P5-CL-001": "independent",
        "P5-CL-002": "PM03-C10",
        "P5-CL-003": "101",
        "P5-CL-004": "acceptance",
    }
    checklist_ids = {row["check_id"]: row for row in checklist}
    if set(checklist_ids) != set(expected_blockers):
        errors.append("Master checklist does not contain the exact four Phase 5 blockers")
    for check_id, row in checklist_ids.items():
        for field in ("status", "approval_field", "completion_date"):
            if field == "status" and row[field] != "PENDING":
                errors.append(f"Checklist status must remain PENDING: {check_id}")
            elif field != "status" and row[field] != "":
                errors.append(f"Checklist approval field not blank ({field}): {check_id}")

    manifest_path = out_dir / "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("phase5_status") != "OPEN":
        errors.append("Manifest must preserve Phase 5 OPEN")
    if manifest.get("execution_authorized") is not False:
        errors.append("Manifest must preserve execution_authorized=false")
    if manifest.get("human_decisions_completed") != 0:
        errors.append("Manifest reports completed human decisions")

    for item in manifest.get("deliverables", []):
        path = out_dir / item["path"]
        if not path.is_file():
            errors.append(f"Missing manifest deliverable: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Deliverable hash/size mismatch: {item['path']}")
    for item in manifest.get("source_artifacts", []):
        path = root / item["path"]
        if not path.is_file():
            errors.append(f"Missing source artifact: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["size_bytes"]:
            errors.append(f"Source hash/size mismatch: {item['path']}")

    forensic_manifest = json.loads((forensic_out / "QUARANTINE_FORENSIC_MANIFEST.json").read_text(encoding="utf-8"))
    if forensic_manifest.get("counts", {}).get("issue_rows") != 101:
        errors.append("Forensic manifest issue count mismatch")
    if forensic_manifest.get("counts", {}).get("execution_ids") != 34:
        errors.append("Forensic manifest execution count mismatch")
    if forensic_manifest.get("human_disposition_fields_blank") is not True:
        errors.append("Forensic human disposition fields are not blank")

    result = {
        "status": "FAIL" if errors else "PASS_PREPARATION_ONLY",
        "issue_ids_represented": len(set(consolidated_issue_ids)),
        "execution_ids_represented": len(consolidated),
        "duplicate_issue_ids": len(consolidated_issue_ids) - len(set(consolidated_issue_ids)),
        "closure_blockers_represented": len(checklist),
        "human_decisions_completed": 0,
        "phase5_status": "OPEN",
        "execution_authorized": False,
        "errors": errors,
    }
    if write_manifest:
        manifest["validation_status"] = result["status"]
        manifest["validation"] = result
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return (1 if errors else 0), result


def main(write_manifest: bool = False) -> int:
    code, result = validate_package(out_dir=OUT, root=ROOT, write_manifest=write_manifest)
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
