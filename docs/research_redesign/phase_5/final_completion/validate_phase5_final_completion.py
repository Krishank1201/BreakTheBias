#!/usr/bin/env python3
"""Read-only validation and decision-intake checks for the Phase 5 control center."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[4]
PACKAGE = ROOT / "docs" / "research_redesign" / "phase_5" / "final_completion"

PM03_LABELS = {
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
}
QUARANTINE_LABELS = {
    "CONFIRM_QUARANTINE",
    "ELIGIBLE_AFTER_VERIFICATION",
    "REQUIRES_ADDITIONAL_REVIEW",
    "UNRESOLVED",
    "SOURCE_UNRECOVERABLE",
}
LEAD_LABELS = {"ACCEPT", "ACCEPT_WITH_LIMITATIONS", "REJECT", "DEFER"}
REVIEWER_CHECK_LABELS = {"VERIFIED", "NOT_VERIFIED"}
REQUIRED_TEMPLATE_COLUMNS = (
    "decision_id",
    "stage",
    "candidate_id",
    "condition_id",
    "criterion_id",
    "decision_label",
    "actor_id",
    "qualification_reference",
    "conflict_of_interest_declaration",
    "independence_declaration",
    "decision_timestamp_utc",
    "source_material_reviewed",
    "supporting_evidence_ids",
    "rationale",
    "limitations",
    "accepted_artifact_sha256",
    "authorization_reference",
)
REQUIRED_SUBMISSION_FIELDS = (
    "decision_label",
    "actor_id",
    "qualification_reference",
    "conflict_of_interest_declaration",
    "independence_declaration",
    "decision_timestamp_utc",
    "source_material_reviewed",
    "rationale",
    "limitations",
)
REQUIRED_OUTPUTS = (
    "PHASE_5_REQUIREMENTS_REGISTER.csv",
    "PHASE_5_BLOCKER_REGISTER.csv",
    "HUMAN_DECISION_MASTER_REGISTER.csv",
    "SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv",
    "PROVENANCE_EXCEPTION_REGISTER.csv",
    "PHASE_5_FINAL_COMPLETION_PLAYBOOK.md",
    "HUMAN_DECISION_INTAKE_GUIDE.md",
    "HUMAN_DECISION_INTAKE_TEMPLATE.csv",
    "RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md",
    "PHASE_5_FINAL_COMPLETION_READINESS_REPORT.md",
    "PHASE_5_FINAL_COMPLETION_STATUS.json",
)


class ValidationError(ValueError):
    """Raised when source data, an intake row, or a generated package is invalid."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, fieldnames: Iterable[str], rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fieldnames), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in writer.fieldnames})


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValidationError(f"Expected a JSON object: {path}")
    return value


def load_decision_register(root: Path = ROOT) -> dict[str, dict[str, str]]:
    path = root / "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_MASTER_REGISTER.csv"
    records = read_csv(path)
    result: dict[str, dict[str, str]] = {}
    for row in records:
        decision_id = row.get("decision_id", "")
        if not decision_id or decision_id in result:
            raise ValidationError(f"Missing or duplicate decision ID in master register: {decision_id!r}")
        result[decision_id] = row
    return result


def expected_label_set(record: dict[str, str], stage: str) -> set[str]:
    kind = record["decision_type"]
    if stage == "RESEARCH_LEAD_VERIFICATION":
        return REVIEWER_CHECK_LABELS
    if stage == "RESEARCH_LEAD_ACCEPTANCE":
        return LEAD_LABELS
    if kind == "PM03_ADJUDICATION":
        return PM03_LABELS
    if kind in {"QUARANTINE_ISSUE_DISPOSITION", "QUARANTINE_EXECUTION_DISPOSITION"}:
        return QUARANTINE_LABELS
    raise ValidationError(f"No approved decision vocabulary for {kind}/{stage}")


def parse_utc_timestamp(value: str, decision_id: str) -> None:
    if not value:
        raise ValidationError(f"{decision_id}: decision_timestamp_utc is required")
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise ValidationError(f"{decision_id}: invalid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0:
        raise ValidationError(f"{decision_id}: timestamp must explicitly use UTC")


def validate_submission_rows(
    rows: list[dict[str, str]],
    register: dict[str, dict[str, str]],
    existing_keys: set[tuple[str, str]] | None = None,
) -> list[dict[str, str]]:
    """Validate human-entered rows without making or inferring any decision."""
    existing = set(existing_keys or set())
    seen: set[tuple[str, str]] = set()
    validated: list[dict[str, str]] = []
    for row_number, raw in enumerate(rows, start=2):
        row = {key: (value or "").strip() for key, value in raw.items()}
        decision_id = row.get("decision_id", "")
        stage = row.get("stage", "")
        if not decision_id or decision_id not in register:
            raise ValidationError(f"Row {row_number}: unknown or blank decision_id {decision_id!r}")
        record = register[decision_id]
        required_stages = set(filter(None, record["required_stages"].split(";")))
        if stage not in required_stages:
            raise ValidationError(f"Row {row_number}: stage {stage!r} is not required for {decision_id}")
        key = (decision_id, stage)
        if key in seen or key in existing:
            raise ValidationError(f"Duplicate decision submission: {decision_id}/{stage}")
        seen.add(key)
        for field in ("candidate_id", "condition_id", "criterion_id"):
            if row.get(field, "") != record.get(field, ""):
                raise ValidationError(
                    f"Row {row_number}: {field} does not match the source register for {decision_id}"
                )
        for field in REQUIRED_SUBMISSION_FIELDS:
            if not row.get(field, ""):
                raise ValidationError(f"Row {row_number}: {field} is required")
        allowed_sources = set(filter(None, record.get("source_files", "").split(";")))
        if not any(source in row["source_material_reviewed"] for source in allowed_sources):
            raise ValidationError(
                f"Row {row_number}: source_material_reviewed must identify at least one registered source"
            )
        label = row["decision_label"]
        if label not in expected_label_set(record, stage):
            raise ValidationError(f"Row {row_number}: disallowed label {label!r} for {decision_id}/{stage}")
        if stage == "RESEARCH_LEAD_ACCEPTANCE":
            if not row.get("accepted_artifact_sha256", ""):
                raise ValidationError(f"Row {row_number}: acceptance must bind an artifact snapshot SHA-256")
            if not re.fullmatch(r"[0-9a-f]{64}", row["accepted_artifact_sha256"]):
                raise ValidationError(f"Row {row_number}: accepted_artifact_sha256 must be lowercase SHA-256")
        if label == "ELIGIBLE_AFTER_VERIFICATION" and not row.get("authorization_reference", ""):
            raise ValidationError(
                f"Row {row_number}: eligibility-changing disposition requires separate authorization evidence"
            )
        allowed_evidence = set(filter(None, record.get("valid_evidence_ids", "").split(";")))
        submitted_evidence = set(filter(None, re.split(r"[;|,\\s]+", row["supporting_evidence_ids"])))
        invalid_evidence = submitted_evidence - allowed_evidence
        if invalid_evidence:
            raise ValidationError(
                f"Row {row_number}: unsupported evidence ID(s) for {decision_id}: {sorted(invalid_evidence)}"
            )
        if not submitted_evidence and allowed_evidence:
            raise ValidationError(f"Row {row_number}: at least one registered evidence ID is required")
        if not row.get("source_material_reviewed", ""):
            raise ValidationError(f"Row {row_number}: source_material_reviewed is required")
        parse_utc_timestamp(row["decision_timestamp_utc"], decision_id)
        validated.append(row)
    return validated


def read_submission_bundles(package: Path = PACKAGE) -> tuple[list[dict[str, str]], set[tuple[str, str]], list[str]]:
    folder = package / "submissions"
    if not folder.exists():
        return [], set(), []
    all_rows: list[dict[str, str]] = []
    keys: set[tuple[str, str]] = set()
    errors: list[str] = []
    for path in sorted(folder.glob("*.json")):
        try:
            bundle = load_json(path)
            claimed = bundle.pop("sha256", "")
            actual = sha256_bytes(canonical_json(bundle))
            if claimed != actual or path.stem != f"sha256-{actual}":
                raise ValidationError(f"submission bundle hash/name mismatch: {path.name}")
            if not isinstance(bundle.get("records"), list):
                raise ValidationError(f"submission bundle has no records array: {path.name}")
            for record in bundle["records"]:
                key = (record.get("decision_id", ""), record.get("stage", ""))
                if key in keys:
                    raise ValidationError(f"duplicate immutable submission: {key[0]}/{key[1]}")
                keys.add(key)
                all_rows.append(record)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors.append(str(exc))
    return all_rows, keys, errors


def verify_hash_entries(root: Path, entries: Iterable[dict[str, str]], label: str) -> list[str]:
    errors: list[str] = []
    for entry in entries:
        path = root / entry["path"]
        if not path.is_file() or sha256_file(path) != entry["sha256"]:
            errors.append(f"{label} hash mismatch or missing file: {entry['path']}")
    return errors


def validate_final_acceptance_binding(
    rows: list[dict[str, str]],
    computed_status: str,
    acceptance_snapshot_sha256: str,
    *,
    require_ready: bool = True,
) -> None:
    final_rows = [
        row
        for row in rows
        if row.get("decision_id") == "PHASE5-LEAD::FINAL"
        and row.get("stage") == "RESEARCH_LEAD_ACCEPTANCE"
    ]
    if not final_rows:
        return
    if require_ready and computed_status != "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE":
        raise ValidationError("final research-lead decision cannot be submitted while prerequisites remain")
    if any(row.get("accepted_artifact_sha256") != acceptance_snapshot_sha256 for row in final_rows):
        raise ValidationError("final acceptance hash must exactly match the current acceptance snapshot")


def validate_snapshot_inputs(
    root: Path,
    manifest: dict[str, Any],
    submissions: list[dict[str, str]],
    decision_count: int,
) -> list[str]:
    errors: list[str] = []
    snapshot = manifest.get("acceptance_snapshot_inputs")
    if not isinstance(snapshot, dict):
        return ["acceptance snapshot inputs are missing"]
    if sha256_bytes(canonical_json(snapshot)) != manifest.get("acceptance_snapshot_sha256"):
        errors.append("acceptance snapshot SHA-256 does not match its canonical inputs")
    expected_safety = {
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
    }
    if any(snapshot.get(key) != value for key, value in expected_safety.items()):
        errors.append("acceptance snapshot safety state is invalid")
    source_files = snapshot.get("source_files", [])
    for entry in source_files:
        path = root / entry["path"]
        if not path.is_file() or sha256_file(path) != entry["sha256"]:
            errors.append(f"acceptance snapshot source changed: {entry['path']}")
    manifest_sources = {
        row["path"]: row["current_sha256"] for row in manifest.get("source_artifacts", [])
    }
    if {row["path"]: row["sha256"] for row in source_files} != manifest_sources:
        errors.append("acceptance snapshot source list differs from the source register")
    stable_files = snapshot.get("stable_package_files", [])
    for entry in stable_files:
        path = root / entry["path"]
        if not path.is_file() or sha256_file(path) != entry["sha256"]:
            errors.append(f"acceptance snapshot package artifact changed: {entry['path']}")
    expected_submissions = [
        {
            "decision_id": row["decision_id"],
            "stage": row["stage"],
            "sha256": sha256_bytes(canonical_json(row)),
        }
        for row in submissions
        if row.get("decision_id") != "PHASE5-LEAD::FINAL"
    ]
    expected_submissions.sort(key=lambda row: (row["decision_id"], row["stage"]))
    if snapshot.get("decision_submissions") != expected_submissions:
        errors.append("acceptance snapshot human-decision submissions differ from immutable intake")
    if snapshot.get("decision_units") != decision_count:
        errors.append("acceptance snapshot decision-unit count differs from the master register")
    return errors


def validate_decision_source_mappings(root: Path, decisions: list[dict[str, str]]) -> list[str]:
    errors: list[str] = []
    issue_path = root / "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv"
    execution_path = root / "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv"
    onboarding_path = root / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"
    profile_path = root / "data/candidates/pm_master_profiles_v1.json"
    try:
        source_issues = read_csv(issue_path)
        source_executions = read_csv(execution_path)
        source_checks = read_csv(onboarding_path)
        profiles = load_json(profile_path).get("profiles", [])
        profile_ids = {
            entry["candidate_id"]: {
                evidence["evidence_id"]
                for evidence in entry.get("evidence", [])
                if isinstance(evidence, dict) and isinstance(evidence.get("evidence_id"), str)
            }
            for entry in profiles
        }
    except (OSError, KeyError, TypeError, ValueError) as exc:
        return [f"cannot load source mappings: {exc}"]
    by_id = {row["decision_id"]: row for row in decisions}
    pm03 = by_id.get("PM03-C10::PM-C6")
    if not pm03 or (
        pm03["candidate_id"],
        pm03["condition_id"],
        pm03["criterion_id"],
    ) != ("PM03", "C10", "PM-C6"):
        errors.append("PM03 decision attribution does not match PM03-C10 / PM-C6")
    elif set(filter(None, pm03["valid_evidence_ids"].split(";"))) != {"PM03-E1"}:
        errors.append("PM03 decision evidence mapping differs from the source traceability record")
    expected_issue_ids = {row["issue_id"] for row in source_issues}
    actual_issue_rows = {
        row["source_record_id"]: row
        for row in decisions
        if row["decision_type"] == "QUARANTINE_ISSUE_DISPOSITION"
    }
    if set(actual_issue_rows) != expected_issue_ids:
        errors.append("quarantine issue decision IDs do not exactly match the source register")
    issues_by_execution: dict[str, list[dict[str, str]]] = {}
    for source in source_issues:
        decision = actual_issue_rows.get(source["issue_id"])
        if not decision:
            continue
        for field in ("candidate_id", "condition_id", "criterion_id"):
            if decision[field] != source[field]:
                errors.append(f"{source['issue_id']}: {field} differs from source record")
        exists = source.get("original_profile_evidence_exists", "").upper() in {"YES", "TRUE"}
        expected_evidence = {source["referenced_evidence_id"]} if exists else set()
        actual_evidence = set(filter(None, decision["valid_evidence_ids"].split(";")))
        if actual_evidence != expected_evidence:
            errors.append(f"{source['issue_id']}: evidence-ID mapping differs from verified source")
        if expected_evidence and not expected_evidence.issubset(profile_ids.get(source["candidate_id"], set())):
            errors.append(f"{source['issue_id']}: evidence ID is absent from the original candidate profile")
        if source["criterion_id"] not in {f"PM-C{i}" for i in range(1, 9)}:
            errors.append(f"{source['issue_id']}: invalid criterion mapping")
        issues_by_execution.setdefault(source["execution_id"], []).append(source)
    expected_execution_ids = {row["execution_id"] for row in source_executions}
    actual_execution_rows = {
        row["source_record_id"]: row
        for row in decisions
        if row["decision_type"] == "QUARANTINE_EXECUTION_DISPOSITION"
    }
    if set(actual_execution_rows) != expected_execution_ids:
        errors.append("execution decision IDs do not exactly match the source summary")
    for source in source_executions:
        decision = actual_execution_rows.get(source["execution_id"])
        if not decision:
            continue
        for field in ("candidate_id", "condition_id"):
            if decision[field] != source[field]:
                errors.append(f"{source['execution_id']}: {field} differs from source summary")
        related = issues_by_execution.get(source["execution_id"], [])
        expected_evidence = {
            row["referenced_evidence_id"]
            for row in related
            if row.get("original_profile_evidence_exists", "").upper() in {"YES", "TRUE"}
        }
        actual_evidence = set(filter(None, decision["valid_evidence_ids"].split(";")))
        if actual_evidence != expected_evidence:
            errors.append(f"{source['execution_id']}: evidence-ID set differs from linked issue sources")
        if source.get("issue_count") and int(source["issue_count"]) != len(related):
            errors.append(f"{source['execution_id']}: issue count differs from linked issue rows")
    expected_check_ids = {row["check_id"] for row in source_checks}
    actual_check_ids = {
        row["source_record_id"]
        for row in decisions
        if row["decision_type"] == "REVIEWER4_VERIFICATION"
    }
    if actual_check_ids != expected_check_ids:
        errors.append("Reviewer 4 verification decision IDs differ from onboarding checklist")
    for decision in decisions:
        for source_file in filter(None, decision["source_files"].split(";")):
            if not (root / source_file).is_file():
                errors.append(f"{decision['decision_id']}: source reference does not resolve: {source_file}")
        candidate = decision["candidate_id"]
        evidence = set(filter(None, decision["valid_evidence_ids"].split(";")))
        if candidate and not evidence.issubset(profile_ids.get(candidate, set())):
            errors.append(f"{decision['decision_id']}: evidence attribution is not candidate-local")
    return errors


def derive_status(
    *,
    integrity_ok: bool,
    human_decisions_pending: bool,
    provenance_exceptions_pending: bool,
    final_acceptance_recorded: bool = False,
) -> str:
    if not integrity_ok or final_acceptance_recorded:
        return "PHASE_5_INDETERMINATE"
    if human_decisions_pending and provenance_exceptions_pending:
        return "PHASE_5_NOT_READY_MULTIPLE_BLOCKERS"
    if provenance_exceptions_pending:
        return "PHASE_5_NOT_READY_PROVENANCE_EXCEPTIONS"
    if human_decisions_pending:
        return "PHASE_5_NOT_READY_HUMAN_DECISIONS_PENDING"
    return "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE"


def validate_generated_package(root: Path = ROOT) -> list[str]:
    package = root / "docs/research_redesign/phase_5/final_completion"
    errors: list[str] = []
    for name in REQUIRED_OUTPUTS:
        if not (package / name).is_file():
            errors.append(f"required output missing: {name}")
    manifest_path = package / "PHASE_5_FINAL_COMPLETION_MANIFEST.json"
    if not manifest_path.is_file():
        return errors
    try:
        manifest = load_json(manifest_path)
    except (OSError, ValueError, TypeError) as exc:
        return errors + [f"invalid manifest: {exc}"]
    errors.extend(verify_hash_entries(root, manifest.get("package_files", []), "package file"))
    errors.extend(verify_hash_entries(root, manifest.get("protected_source_files", []), "protected source"))
    source_register = package / "SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv"
    if source_register.is_file():
        for row in read_csv(source_register):
            path = root / row["path"]
            if not path.is_file():
                errors.append(f"source reference does not resolve: {row['path']}")
            elif sha256_file(path) != row["current_sha256"]:
                errors.append(f"source hash changed after package build: {row['path']}")
    try:
        decisions = read_csv(package / "HUMAN_DECISION_MASTER_REGISTER.csv")
        ids = [row["decision_id"] for row in decisions]
        if len(ids) != len(set(ids)):
            errors.append("duplicate decision IDs in master register")
        q_issue = [r for r in decisions if r["decision_type"] == "QUARANTINE_ISSUE_DISPOSITION"]
        q_exec = [r for r in decisions if r["decision_type"] == "QUARANTINE_EXECUTION_DISPOSITION"]
        if len(q_issue) != 101:
            errors.append(f"expected 101 quarantine issue decisions, found {len(q_issue)}")
        if len(q_exec) != 34:
            errors.append(f"expected 34 execution decisions, found {len(q_exec)}")
        for row in decisions:
            if row["decision_type"] in {"QUARANTINE_ISSUE_DISPOSITION", "QUARANTINE_EXECUTION_DISPOSITION"}:
                evidence = set(filter(None, row["valid_evidence_ids"].split(";")))
                if any(not item.startswith(row["candidate_id"] + "-E") for item in evidence):
                    errors.append(f"candidate-local evidence mapping invalid for {row['decision_id']}")
        errors.extend(validate_decision_source_mappings(root, decisions))
    except (OSError, KeyError, ValueError) as exc:
        errors.append(f"decision register validation failed: {exc}")
    try:
        template = read_csv(package / "HUMAN_DECISION_INTAKE_TEMPLATE.csv")
        required = set(REQUIRED_TEMPLATE_COLUMNS)
        with (package / "HUMAN_DECISION_INTAKE_TEMPLATE.csv").open("r", encoding="utf-8-sig", newline="") as stream:
            headers = set(next(csv.reader(stream), []))
        if headers != required:
            errors.append("human decision intake template columns do not match the declared schema")
        blank_fields = required - {"decision_id", "stage", "candidate_id", "condition_id", "criterion_id"}
        for row in template:
            if any(row.get(field, "") for field in blank_fields):
                errors.append("human decision intake template contains a populated human-decision field")
                break
    except (OSError, KeyError, ValueError, StopIteration) as exc:
        errors.append(f"intake template validation failed: {exc}")
    status: dict[str, Any] = {}
    try:
        status = load_json(package / "PHASE_5_FINAL_COMPLETION_STATUS.json")
        allowed = {
            "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE",
            "PHASE_5_NOT_READY_HUMAN_DECISIONS_PENDING",
            "PHASE_5_NOT_READY_PROVENANCE_EXCEPTIONS",
            "PHASE_5_NOT_READY_MULTIPLE_BLOCKERS",
            "PHASE_5_INDETERMINATE",
        }
        if status.get("computed_status") not in allowed:
            errors.append("status is outside the approved five-value vocabulary")
        if status.get("phase5_status") != "OPEN":
            errors.append("Phase 5 is not OPEN")
        if status.get("phase6_status") != "PREPARATION_ONLY":
            errors.append("Phase 6 is not PREPARATION_ONLY")
        if status.get("phase7_status") != "UNAUTHORIZED":
            errors.append("Phase 7 is not UNAUTHORIZED")
        if status.get("execution_authorized") is not False:
            errors.append("execution_authorized is not false")
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f"status validation failed: {exc}")
    bundles, _, submission_errors = read_submission_bundles(package)
    errors.extend(submission_errors)
    if not submission_errors:
        try:
            register = load_decision_register(root)
            validate_submission_rows(bundles, register)
            validate_final_acceptance_binding(
                bundles,
                status.get("computed_status", ""),
                manifest.get("acceptance_snapshot_sha256", ""),
                require_ready=False,
            )
        except (OSError, ValueError, KeyError) as exc:
            errors.append(f"human submission validation failed: {exc}")
    try:
        decision_count = len(read_csv(package / "HUMAN_DECISION_MASTER_REGISTER.csv"))
        errors.extend(validate_snapshot_inputs(root, manifest, bundles, decision_count))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        errors.append(f"acceptance snapshot validation failed: {exc}")
    try:
        current_decisions = read_csv(package / "HUMAN_DECISION_MASTER_REGISTER.csv")
        human_pending = any(
            row["current_status"] != "COMPLETE" and row["decision_id"] != "PHASE5-LEAD::FINAL"
            for row in current_decisions
        )
        provenance_pending = any(
            row["decision_type"] == "PROVENANCE_EXCEPTION_REVIEW" and row["current_status"] != "COMPLETE"
            for row in current_decisions
        )
        final_acceptance_recorded = (
            any(
                row.get("decision_id") == "PHASE5-LEAD::FINAL"
                and row.get("stage") == "RESEARCH_LEAD_ACCEPTANCE"
                for row in bundles
            )
            if not submission_errors
            else False
        )
        expected_status = derive_status(
            integrity_ok=not errors,
            human_decisions_pending=human_pending,
            provenance_exceptions_pending=provenance_pending,
            final_acceptance_recorded=final_acceptance_recorded,
        )
        if status.get("computed_status") != expected_status:
            errors.append(f"computed status mismatch: expected {expected_status}")
    except (OSError, KeyError, ValueError) as exc:
        errors.append(f"status derivation check failed: {exc}")
    return errors


def main() -> int:
    errors = validate_generated_package()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"VALIDATION_FAILED errors={len(errors)}")
        return 1
    print("VALIDATION_PASSED; no adjudication, acceptance, restoration, or closure was inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
