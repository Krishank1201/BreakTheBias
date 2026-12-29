#!/usr/bin/env python3
"""Validate Phase 6 preparation-only reference package infrastructure."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/research_redesign/phase_6/preparation"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
READINESS = ROOT / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXPECTED_DELIVERABLES = frozenset({
    "PHASE_6_READINESS_AND_GAP_REPORT.md",
    "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv",
    "PHASE_6_REVIEWER_ONBOARDING_CHECKLIST.csv",
    "PHASE_6_REVIEWER_1_HANDOFF_INSTRUCTIONS.md",
    "PHASE_6_REVIEWER_2_HANDOFF_INSTRUCTIONS.md",
    "PHASE_6_ADJUDICATION_WORKFLOW.md",
    "PHASE_6_STATISTICAL_ANALYSIS_PLAN.md",
    "PHASE_6_APPROVAL_GATE.csv",
    "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv",
    "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv",
    "PHASE_6_ADJUDICATION_TEMPLATE.csv",
    "PHASE_6_PREPARATION_MANIFEST.json",
})
EXPECTED_COUNTS = {
    "candidates": 6,
    "criteria": 8,
    "source_evidence_cells": 48,
    "reviewer_template_cells": 48,
    "adjudication_template_cells": 48,
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_sha256(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{64}", value) is not None


def is_safe_relative_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    posix_path = PurePosixPath(value)
    windows_path = PureWindowsPath(value)
    return not (
        posix_path.is_absolute()
        or windows_path.is_absolute()
        or bool(windows_path.root)
        or bool(windows_path.drive)
        or ".." in posix_path.parts
        or ".." in windows_path.parts
    )


def validate_manifest(package_dir: Path, errors: list[str]) -> None:
    manifest_path = package_dir / "PHASE_6_PREPARATION_MANIFEST.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors.append(f"Manifest JSON could not be read: {exc}")
        return

    if not isinstance(manifest, dict):
        errors.append("Manifest must be a JSON object")
        return

    required_fields = {
        "manifest_type",
        "status",
        "phase6_status",
        "execution_authorized",
        "counts",
        "source_artifacts",
        "deliverables",
        "manifest_self_hash",
    }
    missing_fields = required_fields - manifest.keys()
    if missing_fields:
        errors.append(f"Manifest is missing required fields: {sorted(missing_fields)}")

    if manifest.get("manifest_type") != "PHASE_6_PREPARATION_PACKAGE":
        errors.append("Manifest type mismatch")
    if manifest.get("status") != "PREPARATION_ONLY":
        errors.append("Manifest status must remain PREPARATION_ONLY")
    if manifest.get("phase6_status") != "PREPARATION_ONLY":
        errors.append("Manifest phase6_status must remain PREPARATION_ONLY")
    if manifest.get("execution_authorized") is not False:
        errors.append("Manifest execution authorization must remain false")
    if manifest.get("manifest_self_hash") != "excluded to avoid recursive hashing":
        errors.append("Manifest self-hash policy is missing or invalid")

    counts = manifest.get("counts")
    if not isinstance(counts, dict):
        errors.append("Manifest counts must be an object")
    else:
        if any(type(counts.get(key)) is not int for key in EXPECTED_COUNTS):
            errors.append("Manifest counts contain missing or invalid integer values")
        if counts != EXPECTED_COUNTS:
            errors.append("Manifest population counts mismatch")

    source_artifacts = manifest.get("source_artifacts")
    if not isinstance(source_artifacts, list):
        errors.append("Manifest source_artifacts must be an array")
    else:
        for position, item in enumerate(source_artifacts):
            if not isinstance(item, dict):
                errors.append(f"Manifest source_artifacts[{position}] must be an object")
                continue
            if not is_safe_relative_path(item.get("path")):
                errors.append(f"Manifest source_artifacts[{position}] has an unsafe path")
            if not is_sha256(item.get("sha256")):
                errors.append(f"Manifest source_artifacts[{position}] has an invalid SHA-256")
            if type(item.get("bytes")) is not int or item["bytes"] < 0:
                errors.append(f"Manifest source_artifacts[{position}] has an invalid byte size")

    deliverables = manifest.get("deliverables")
    if not isinstance(deliverables, list):
        errors.append("Manifest deliverables must be an array")
        return

    seen_keys: set[str] = set()
    listed_paths: set[str] = set()
    parsed_items: list[tuple[str, dict[str, object]]] = []
    for position, item in enumerate(deliverables):
        if not isinstance(item, dict):
            errors.append(f"Manifest deliverables[{position}] must be an object")
            continue

        missing_item_fields = {"path", "sha256", "bytes"} - item.keys()
        if missing_item_fields:
            errors.append(
                f"Manifest deliverables[{position}] is missing fields: {sorted(missing_item_fields)}"
            )
        raw_path = item.get("path")
        if not isinstance(raw_path, str):
            errors.append(f"Manifest deliverables[{position}] path must be a string")
            continue
        listed_paths.add(raw_path)
        if not is_safe_relative_path(raw_path):
            errors.append(f"Manifest deliverables[{position}] has an absolute or traversing path: {raw_path!r}")
            continue

        path_key = raw_path.replace("\\", "/").casefold()
        if path_key in seen_keys:
            errors.append(f"Duplicate manifest deliverable path: {raw_path}")
        seen_keys.add(path_key)
        parsed_items.append((raw_path, item))

        item_hash = item.get("sha256")
        if raw_path == "PHASE_6_PREPARATION_MANIFEST.json":
            if item_hash != "excluded" and not is_sha256(item_hash):
                errors.append("Manifest self SHA-256 must be excluded or a valid SHA-256")
        elif not is_sha256(item_hash):
            errors.append(f"Manifest deliverable has an invalid SHA-256: {raw_path}")
        if type(item.get("bytes")) is not int or item["bytes"] < 0:
            errors.append(f"Manifest deliverable has an invalid byte size: {raw_path}")

        candidate = package_dir / raw_path
        if any(part.is_symlink() for part in (candidate, *candidate.parents)):
            errors.append(f"Manifest deliverable path uses a symbolic link: {raw_path}")
        try:
            candidate.resolve(strict=False).relative_to(package_dir.resolve())
        except (OSError, ValueError):
            errors.append(f"Manifest deliverable path escapes the package: {raw_path}")

    missing_paths = EXPECTED_DELIVERABLES - listed_paths
    unexpected_paths = listed_paths - EXPECTED_DELIVERABLES
    if missing_paths:
        errors.append(f"Manifest is missing deliverables: {sorted(missing_paths)}")
    if unexpected_paths:
        errors.append(f"Manifest has unexpected deliverables: {sorted(unexpected_paths)}")

    for relative_path, item in parsed_items:
        if relative_path not in EXPECTED_DELIVERABLES:
            continue
        path = package_dir / relative_path
        if path.is_symlink():
            errors.append(f"Deliverable must not be a symbolic link: {relative_path}")
            continue
        if not path.is_file():
            errors.append(f"Manifest deliverable file is missing: {relative_path}")
            continue
        recorded_size = item.get("bytes")
        if type(recorded_size) is not int or recorded_size < 0:
            continue
        try:
            actual_size = path.stat().st_size
            actual_hash = sha256(path)
        except OSError as exc:
            errors.append(f"Manifest deliverable could not be read: {relative_path}: {exc}")
            continue
        if recorded_size != actual_size:
            errors.append(f"Deliverable byte-size mismatch: {relative_path}")
        expected_hash = item.get("sha256")
        if expected_hash != "excluded" and is_sha256(expected_hash) and actual_hash != expected_hash:
            errors.append(f"Deliverable SHA-256 mismatch: {relative_path}")


def main() -> int:
    errors: list[str] = []
    if any(part.is_symlink() for part in (OUT, *OUT.parents)):
        print(json.dumps({"status": "FAIL", "errors": ["Phase 6 package path must not traverse symbolic links"]}, indent=2))
        return 1
    for name in EXPECTED_DELIVERABLES:
        path = OUT / name
        if path.is_symlink():
            errors.append(f"package deliverable must not be a symbolic link: {name}")
        elif not path.is_file():
            errors.append(f"missing required deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"]
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    if len(profiles) != 6:
        errors.append(f"Expected 6 profiles; found {len(profiles)}")
    if len(rubric["criteria"]) != 8:
        errors.append(f"Expected 8 criteria; found {len(rubric['criteria'])}")

    index = read_csv(OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv")
    if len(index) != 48:
        errors.append(f"Source evidence index must have 48 rows; found {len(index)}")
    candidate_ids = {row["candidate_id"] for row in index}
    criterion_ids = {row["criterion_id"] for row in index}
    cell_ids = {(row["candidate_id"], row["criterion_id"]) for row in index}
    if len(candidate_ids) != 6:
        errors.append(f"Source index candidate count is {len(candidate_ids)}")
    if len(criterion_ids) != 8:
        errors.append(f"Source index criterion count is {len(criterion_ids)}")
    if len(cell_ids) != 48:
        errors.append(f"Source index candidate-criterion cell count is {len(cell_ids)}")

    profile_by_id = {profile["candidate_id"]: profile for profile in profiles}
    criterion_by_id = {criterion["id"]: criterion for criterion in rubric["criteria"]}
    for row in index:
        candidate_id = row["candidate_id"]
        criterion_id = row["criterion_id"]
        profile = profile_by_id.get(candidate_id)
        if profile is None:
            errors.append(f"Unknown candidate in source index: {candidate_id}")
            continue
        if criterion_id not in criterion_by_id:
            errors.append(f"Unknown criterion in source index: {criterion_id}")
            continue
        evidence = {
            item["evidence_id"]: item
            for item in profile["evidence"]
        }
        evidence_ids = [item for item in row["evidence_ids"].split(";") if item]
        for evidence_id in evidence_ids:
            item = evidence.get(evidence_id)
            if item is None:
                errors.append(f"Evidence ID unresolved: {candidate_id}/{criterion_id}/{evidence_id}")
            elif criterion_id not in item.get("relevant_criteria", []):
                errors.append(f"Evidence ID not eligible for criterion: {candidate_id}/{criterion_id}/{evidence_id}")
        if row["original_profile_evidence_only"] != "YES":
            errors.append(f"Source index permits non-original evidence: {candidate_id}/{criterion_id}")
        if row["quarantined_execution_excluded"] != "YES":
            errors.append(f"Quarantined execution exclusion is not explicit: {candidate_id}/{criterion_id}")

    template1 = read_csv(OUT / "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv")
    template2 = read_csv(OUT / "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv")
    adjudication = read_csv(OUT / "PHASE_6_ADJUDICATION_TEMPLATE.csv")
    if len(template1) != 48 or len(template2) != 48:
        errors.append("Reviewer templates must each contain 48 rows")
    if len(adjudication) != 48:
        errors.append("Adjudication template must contain 48 rows")
    if {(row["candidate_id"], row["criterion_id"]) for row in template1} != cell_ids:
        errors.append("Reviewer 1 template candidate-criterion cells differ from source index")
    if {(row["candidate_id"], row["criterion_id"]) for row in template2} != cell_ids:
        errors.append("Reviewer 2 template candidate-criterion cells differ from source index")

    blank_fields = [
        "raw_score_0_to_20_or_null",
        "evidence_status",
        "evidence_ids",
        "written_justification",
        "confidence_level",
        "reviewer_id",
        "review_timestamp_utc",
        "abstention_reason",
    ]
    for template_name, rows in (("Reviewer 1", template1), ("Reviewer 2", template2)):
        for row in rows:
            for field in blank_fields:
                if row[field] != "":
                    errors.append(f"{template_name} template field prefilled ({field})")

    adjudication_blank_fields = [
        "reviewer_1_score",
        "reviewer_1_status",
        "reviewer_2_score",
        "reviewer_2_status",
        "score_gap",
        "status_disagreement",
        "handbook_triggered_for_adjudication",
        "adjudicator_id",
        "adjudicator_timestamp_utc",
        "adjudicator_score_or_null",
        "adjudicator_status",
        "adjudication_rationale",
        "dissent_or_unresolved_note",
        "final_reference_value_if_resolved",
        "final_reference_status",
        "resolution_state",
        "approval_record_id",
    ]
    for row in adjudication:
        for field in adjudication_blank_fields:
            if row[field] != "":
                errors.append(f"Adjudication template field prefilled ({field}) for {row['candidate_id']}/{row['criterion_id']}")

    approval = read_csv(OUT / "PHASE_6_APPROVAL_GATE.csv")
    if len(approval) < 7:
        errors.append("Approval gate does not contain the required Phase 6 approvals")
    for row in approval:
        if row["current_status"] != "NOT_STARTED":
            errors.append(f"Approval gate is not pending: {row['approval_id']}")
        if row["blocking"] != "true":
            errors.append(f"Approval gate item is not blocking: {row['approval_id']}")
        if row["approval_date"] != "" or row["evidence_reference"] != "":
            errors.append(f"Approval evidence was prefilled: {row['approval_id']}")

    readiness = read_csv(READINESS)
    quarantined_ids = {
        row["execution_id"] for row in readiness
        if row.get("classification") == "QUARANTINED"
    }
    index_text = (OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv").read_text(encoding="utf-8-sig")
    for execution_id in quarantined_ids:
        if execution_id in index_text:
            errors.append(f"Quarantined execution leaked into Phase 6 evidence index: {execution_id}")

    forbidden_terms = [
        "BTB-PM-R01-PM",
        "model_score",
        "model_rationale",
        "AI Assessment",
        "REVIEWER_1_SUBMISSION",
        "REVIEWER_2_SUBMISSION",
    ]
    all_index_text = index_text
    for term in forbidden_terms:
        if term in all_index_text:
            errors.append(f"Forbidden Phase 6 leakage term in source index: {term}")

    validate_manifest(OUT, errors)

    result = {
        "status": "FAIL" if errors else "PASS_PREPARATION_ONLY",
        "candidates": len(candidate_ids),
        "criteria": len(criterion_ids),
        "source_evidence_cells": len(index),
        "reviewer_template_1_cells": len(template1),
        "reviewer_template_2_cells": len(template2),
        "adjudication_template_cells": len(adjudication),
        "ground_truth_judgments_created": 0,
        "execution_authorized": False,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0
