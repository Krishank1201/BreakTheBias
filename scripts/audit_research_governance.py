#!/usr/bin/env python3
"""Deterministic audit and fail-closed execution gate validation."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = ROOT / "docs/research_redesign/governance"
APPROVALS = GOVERNANCE / "MASTER_APPROVAL_REGISTER.csv"
ARTIFACTS = GOVERNANCE / "ARTIFACT_PROVENANCE_REGISTER.csv"
DISCREPANCIES = GOVERNANCE / "RESEARCH_STATUS_DISCREPANCY_REGISTER.csv"
GATE = GOVERNANCE / "EXPERIMENT_EXECUTION_GATE.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_governance() -> dict[str, object]:
    errors: list[str] = []

    required_deliverables = [
        "RESEARCH_READINESS_AND_GOVERNANCE_REPORT.md",
        "PHASE_DEPENDENCY_MAP.md",
        "MASTER_APPROVAL_REGISTER.csv",
        "ARTIFACT_PROVENANCE_REGISTER.csv",
        "RESEARCH_STATUS_DISCREPANCY_REGISTER.csv",
        "EXPERIMENT_EXECUTION_GATE_POLICY.md",
        "EXPERIMENT_EXECUTION_GATE.json",
    ]
    for name in required_deliverables:
        if not (GOVERNANCE / name).is_file():
            errors.append(f"missing governance deliverable: {name}")
    if errors:
        raise ValueError("\n".join(errors))

    approvals = read_csv(APPROVALS)
    approval_ids = {row["approval_id"] for row in approvals}
    if len(approval_ids) != len(approvals):
        errors.append("approval IDs are duplicated")

    required_approval_prefixes = {
        "APR-P5-", "APR-P6-", "APR-C4-", "APR-C8-", "APR-EXP-", "APR-P7-",
    }
    if not all(any(row["approval_id"].startswith(prefix) for prefix in required_approval_prefixes) for row in approvals):
        errors.append("approval ID falls outside the required governance scopes")

    for row in approvals:
        if row["blocking"].lower() != "true":
            errors.append(f"{row['approval_id']} is not marked blocking")
        if row["current_status"] not in {"NOT_STARTED", "IN_PROGRESS", "AWAITING_REVIEW", "APPROVED", "REJECTED", "BLOCKED", "NOT_APPLICABLE"}:
            errors.append(f"{row['approval_id']} has invalid status {row['current_status']}")
        for dependency in [item.strip() for item in row["dependency"].split(";") if item.strip() and item.strip().upper() != "NONE"]:
            if dependency not in approval_ids:
                errors.append(f"{row['approval_id']} dependency does not resolve: {dependency}")

    artifact_rows = read_csv(ARTIFACTS)
    resolved_artifacts = 0
    artifact_errors: list[str] = []
    for row in artifact_rows:
        path = ROOT / row["artifact_path"]
        if not path.is_file():
            artifact_errors.append(f"missing artifact: {row['artifact_path']}")
            continue
        resolved_artifacts += 1
        actual = sha256(path)
        if row["sha256"].startswith("NOT_VERIFIED"):
            artifact_errors.append(f"unverified provenance hash: {row['artifact_path']}")
        elif row["sha256"].lower() != actual:
            artifact_errors.append(f"hash mismatch: {row['artifact_path']}")
    if artifact_errors:
        errors.extend(artifact_errors)

    gate = json.loads(GATE.read_text(encoding="utf-8"))
    if gate.get("status") != "FAIL_CLOSED":
        errors.append("execution gate status must be FAIL_CLOSED")
    if gate.get("execution_authorized") is not False:
        errors.append("execution_authorized must remain false")
    if gate.get("allow_engineering_tests_to_authorize") is not False:
        errors.append("engineering tests must not authorize execution")
    for requirement in gate.get("requirements", []):
        if requirement.get("blocking") is not True:
            errors.append(f"{requirement.get('gate_id')} must be blocking")
        if requirement.get("status") == "APPROVED":
            errors.append(f"{requirement.get('gate_id')} is currently approved but no approval evidence record is supplied")
    gate_ids = {requirement["gate_id"] for requirement in gate.get("requirements", [])}
    if not gate_ids.issubset(approval_ids):
        errors.append("execution gate contains approval IDs absent from the master approval register")

    discrepancies = read_csv(DISCREPANCIES)
    if not discrepancies:
        errors.append("status discrepancy register is empty")

    if errors:
        raise ValueError("research governance audit failed:\n" + "\n".join(errors))

    manifest = {
        "manifest_type": "RESEARCH_GOVERNANCE_AUDIT",
        "status": "PASS",
        "current_phase_status": {
            "phase5": "OPEN",
            "phase6": "PREPARATION_ONLY",
            "rubric_clarification": "PROPOSED_NOT_APPROVED",
            "phase7": "ENGINEERING_READY_RESEARCH_UNAUTHORIZED",
        },
        "execution_authorized": False,
        "gate_status": "FAIL_CLOSED",
        "counts": {
            "approval_items": len(approvals),
            "artifacts_registered": len(artifact_rows),
            "artifacts_resolved": resolved_artifacts,
            "discrepancies_registered": len(discrepancies),
        },
        "approval_statuses": {
            status: sum(row["current_status"] == status for row in approvals)
            for status in ("NOT_STARTED", "IN_PROGRESS", "AWAITING_REVIEW", "APPROVED", "REJECTED", "BLOCKED", "NOT_APPLICABLE")
        },
        "outputs": [
            {"path": name, "sha256": sha256(GOVERNANCE / name)}
            for name in required_deliverables
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    return manifest


def run(output_dir: Path = GOVERNANCE) -> dict[str, object]:
    manifest = validate_governance()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RESEARCH_GOVERNANCE_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit research governance and execution authorization")
    parser.add_argument("--output-dir", type=Path, default=GOVERNANCE)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({
        "status": manifest["status"],
        "execution_authorized": manifest["execution_authorized"],
        "counts": manifest["counts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
