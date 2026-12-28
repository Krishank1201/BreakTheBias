#!/usr/bin/env python3
"""Read-only validator for the Phase 5 governance reconciliation package."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path

from build_governance_reconciliation import (
    MANIFEST_NAME,
    PACKAGE_OUTPUTS,
    QUALIFICATION_STATUSES,
    ROOT,
    SOURCE_PURPOSES,
    calculate_agreement,
    collect_inputs,
    git_ref_exists,
    read_csv,
)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_rows(path: Path) -> list[dict[str, str]]:
    return read_csv(path)


def validate_source_snapshot(root: Path, records: list[dict[str, object]]) -> list[str]:
    errors: list[str] = []
    for record in records:
        relative = str(record.get("path", ""))
        path = root / relative
        if not path.is_file():
            errors.append(f"Protected source missing: {relative}")
            continue
        if file_hash(path) != record.get("sha256"):
            errors.append(f"Protected source hash changed: {relative}")
        if path.stat().st_size != record.get("bytes"):
            errors.append(f"Protected source size changed: {relative}")
    return errors


def validate_git_references(root: Path, manifest: dict[str, object]) -> list[str]:
    errors = []
    refs = manifest.get("repository", {})
    head = refs.get("head") if isinstance(refs, dict) else None
    if not head or not git_ref_exists(root, str(head)):
        errors.append("Recorded HEAD commit is missing from the Git object database")
    required_commits = (
        "b481e38a55c4079945299cb15fb61f7d1781bb94",
        "8bae0a6ea2df5e034e504b5c053af6bc9e01a896",
        "175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa",
        "5e6c4622f79e08dd9865a6ad8adb8bbd83100455",
    )
    for commit in required_commits:
        if not git_ref_exists(root, commit):
            errors.append(f"Required historical commit is missing: {commit}")
    return errors


def validate_package(root: Path = ROOT, output_dir: Path | None = None) -> list[str]:
    output_dir = output_dir or root / "docs/research_redesign/phase_5/governance_reconciliation"
    errors: list[str] = []
    manifest_path = output_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        return [f"Required manifest missing: {manifest_path}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Manifest cannot be read: {exc}"]

    if manifest.get("manifest_type") != "PHASE5_GOVERNANCE_RECONCILIATION":
        errors.append("Unexpected manifest type")
    if manifest.get("manifest_version") != "1.0.0":
        errors.append("Unexpected manifest version")
    expected_status = {
        "phase5": "OPEN",
        "phase6": "PREPARATION_ONLY",
        "phase7": "UNAUTHORIZED",
        "execution_authorized": False,
    }
    if manifest.get("research_status") != expected_status:
        errors.append("Governance status differs from the required open/preparation/unauthorized state")
    decisions = manifest.get("human_decisions", {})
    for key in (
        "reviewer4_identity_and_qualification",
        "reviewer4_independence",
        "research_lead_acceptance",
        "pm03_c10_adjudication",
        "quarantine_101_issue_dispositions",
        "phase5_closure",
    ):
        if decisions.get(key) != "PENDING":
            errors.append(f"Human decision must remain pending: {key}")
    reviewer = manifest.get("reviewer4_validation", {})
    for field in ("identity_verified", "qualification_verified", "independence_verified", "human_judgment_made_by_this_package"):
        if reviewer.get(field) is not False:
            errors.append(f"Unsupported reviewer/decision claim in manifest: {field}")
    external = manifest.get("external_activity", {})
    for field in ("live_model_calls", "external_provider_calls", "experiment_runs", "reruns", "score_changes"):
        if external.get(field) != 0:
            errors.append(f"Unexpected external or execution activity recorded: {field}")

    artifacts = manifest.get("package_artifacts", [])
    artifact_names = {item.get("path") for item in artifacts if isinstance(item, dict)}
    if artifact_names != set(PACKAGE_OUTPUTS):
        errors.append("Manifest package artifact list is incomplete or contains unexpected paths")
    for item in artifacts:
        path = output_dir / str(item.get("path", ""))
        if not path.is_file():
            errors.append(f"Manifest artifact missing: {item.get('path')}")
        elif file_hash(path) != item.get("sha256") or path.stat().st_size != item.get("bytes"):
            errors.append(f"Manifest artifact hash/size mismatch: {item.get('path')}")

    source_records = manifest.get("protected_source_files", [])
    source_names = {item.get("path") for item in source_records if isinstance(item, dict)}
    if source_names != set(SOURCE_PURPOSES):
        errors.append("Protected source inventory does not include the expected source set")
    errors.extend(validate_source_snapshot(root, source_records))
    errors.extend(validate_git_references(root, manifest))

    stream_rows, source_errors, current_hashes = collect_inputs(root)
    errors.extend(source_errors)
    if not source_errors:
        expected_hashes = {item["path"]: item["sha256"] for item in source_records}
        if current_hashes != expected_hashes:
            errors.append("Current protected input hashes differ from the manifest snapshot")
        expected_agreement, expected_transitions, expected_disagreements = calculate_agreement(stream_rows)
        comparisons = (
            ("REVIEWER_4_AGREEMENT_RECALCULATION.csv", expected_agreement),
            ("REVIEWER_4_JUDGMENT_TRANSITIONS.csv", expected_transitions),
            ("REVIEWER_4_DISAGREEMENT_SUMMARY.csv", expected_disagreements),
        )
        for name, expected in comparisons:
            path = output_dir / name
            if path.is_file() and csv_rows(path) != [
                {key: str(value) for key, value in row.items()}
                for row in expected
            ]:
                errors.append(f"Source-recalculated statistics differ from {name}")

    qualification_path = output_dir / "REVIEWER_4_IDENTITY_QUALIFICATION_MATRIX.csv"
    if qualification_path.is_file():
        qualification = csv_rows(qualification_path)
        if not qualification:
            errors.append("Reviewer identity/qualification matrix is empty")
        if any(row.get("status") not in QUALIFICATION_STATUSES for row in qualification):
            errors.append("Qualification matrix contains an unsupported status")
        if any(row.get("status") == "PASS_STRUCTURALLY_VALID" and "structural" not in row.get("requirement", "").lower() for row in qualification):
            errors.append("Structural status is used to imply reviewer qualification or independence")

    history_path = output_dir / "HISTORICAL_HASH_RECONCILIATION.csv"
    if history_path.is_file():
        history = csv_rows(history_path)
        required_history = {
            "Reviewer 4 manifest in current worktree",
            "Phase 5 completion audit expected by closure manifest",
        }
        if not required_history.issubset({row.get("artifact") for row in history}):
            errors.append("Historical hash reconciliation is missing a required discrepancy")
    report_path = output_dir / "GOVERNANCE_RECONCILIATION_READINESS_REPORT.md"
    if report_path.is_file():
        report = report_path.read_text(encoding="utf-8")
        for required in ("**Phase 5:** `OPEN`", "**Phase 6:** `PREPARATION_ONLY`", "**Phase 7:** `UNAUTHORIZED`", "**execution_authorized:** `false`", "Human review still required"):
            if required not in report:
                errors.append(f"Readiness report missing governance statement: {required}")
    return errors


def main() -> int:
    errors = validate_package()
    result = {
        "status": "FAIL" if errors else "PASS",
        "package": "Phase 5 governance reconciliation",
        "manifest": MANIFEST_NAME,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
