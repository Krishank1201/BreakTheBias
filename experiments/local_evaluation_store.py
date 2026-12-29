"""Local-only, append-free storage for completed offline candidate evaluations."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from experiments.defence.normalization import canonical_sha256
from experiments.defence.schemas import verify_audit_log_integrity
from experiments.defence.scoring import PM_CRITERIA_IDS


class EvaluationStoreError(ValueError):
    """Invalid, unsafe, or integrity-failed local evaluation store operation."""


class DuplicateEvaluationError(EvaluationStoreError):
    """An evaluation ID has already been saved and cannot be overwritten."""


class LocalEvaluationStore:
    """Store each completed evaluation in an exclusive, git-ignored local JSON file."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.data_dir = self.repo_root / "data"
        self.directory = self.data_dir / "local_evaluations"
        self._assert_safe_directory(allow_missing=True)

    @staticmethod
    def _validate_evaluation_id(evaluation_id: str) -> str:
        if not isinstance(evaluation_id, str):
            raise EvaluationStoreError("evaluation_id must be a UUID string")
        try:
            canonical_id = str(uuid.UUID(evaluation_id))
        except (ValueError, AttributeError, TypeError):
            raise EvaluationStoreError("evaluation_id must be a UUID string") from None
        if canonical_id != evaluation_id.lower():
            raise EvaluationStoreError("evaluation_id must use canonical UUID formatting")
        return canonical_id

    def _assert_safe_directory(self, *, allow_missing: bool) -> None:
        if self.data_dir.is_symlink():
            raise EvaluationStoreError("The local evaluation data directory cannot be a symlink")
        if self.data_dir.exists() and not self.data_dir.is_dir():
            raise EvaluationStoreError("The local evaluation data path is not a directory")
        if self.directory.is_symlink():
            raise EvaluationStoreError("The local evaluation store cannot be a symlink")
        if not allow_missing and not self.directory.is_dir():
            raise EvaluationStoreError("The local evaluation store is not a directory")
        resolved = self.directory.resolve(strict=False)
        if resolved != self.repo_root / "data/local_evaluations":
            raise EvaluationStoreError("The local evaluation store path escaped the repository")

    @staticmethod
    def _validate_audit_records(records: Any) -> None:
        if not isinstance(records, list) or not records:
            raise EvaluationStoreError("A completed evaluation must include audit records")
        for record in records:
            if not isinstance(record, dict) or record.get("integrity_verified") is not True:
                raise EvaluationStoreError("Evaluation audit integrity is not verified")
            entry = record.get("entry")
            digest = record.get("integrity_sha256")
            if not verify_audit_log_integrity(entry, digest):
                raise EvaluationStoreError("Evaluation audit record failed integrity verification")

    @staticmethod
    def _store_digest(record: dict[str, Any]) -> str:
        payload = {key: value for key, value in record.items() if key != "store_integrity_sha256"}
        return canonical_sha256(payload)

    def save(self, evaluation_id: str, result: dict[str, Any]) -> dict[str, Any]:
        evaluation_id = self._validate_evaluation_id(evaluation_id)
        if not isinstance(result, dict) or result.get("status") != "COMPLETED_OFFLINE":
            raise EvaluationStoreError("Only completed offline evaluations can be saved")
        if result.get("execution_authorized") is not False:
            raise EvaluationStoreError("Live execution is not allowed in the local evaluation store")
        candidate_id = result.get("candidate_id")
        if not isinstance(candidate_id, str) or not candidate_id:
            raise EvaluationStoreError("Completed evaluation is missing candidate_id")
        self._validate_audit_records(result.get("audit_records"))
        criteria = result.get("criterion_results")
        claims = result.get("claim_results")
        rationales = result.get("criterion_rationales")
        recommendation = result.get("overall_recommendation")
        if (
            not isinstance(criteria, list)
            or len(criteria) != len(PM_CRITERIA_IDS)
            or {item.get("criterion_id") for item in criteria if isinstance(item, dict)} != set(PM_CRITERIA_IDS)
        ):
            raise EvaluationStoreError("Completed evaluation must contain all eight criterion results")
        if (
            not isinstance(claims, list)
            or not isinstance(rationales, dict)
            or set(rationales) != set(PM_CRITERIA_IDS)
            or any(not isinstance(value, str) or not value.strip() for value in rationales.values())
            or not isinstance(recommendation, dict)
        ):
            raise EvaluationStoreError("Completed evaluation provenance is incomplete")

        audit_entries = [item["entry"] for item in result["audit_records"]]
        evidence_sufficient = all(item.get("expected_evidence_status") == "SUPPORTED" for item in criteria)
        human_review_required = (
            recommendation.get("recommendation") == "HUMAN_REVIEW"
            or any(item.get("requires_human_review") is True for item in criteria)
        )
        record: dict[str, Any] = {
            "schema_version": "1.0",
            "evaluation_id": evaluation_id,
            "candidate_id": candidate_id,
            "evaluation_status": result["status"],
            "evaluated_at_utc": audit_entries[0].get("timestamp_utc"),
            "saved_at_utc": datetime.now(timezone.utc).isoformat(),
            "execution_mode": result.get("execution_mode"),
            "execution_authorized": False,
            "candidate_evidence_sha256": result.get("evidence_sha256"),
            "config_sha256": audit_entries[0].get("config_sha256"),
            "input_id": audit_entries[0].get("input_id"),
            "claims": claims,
            "evidence_references": [
                {"criterion_id": item.get("criterion_id"), "evidence_ids": item.get("evidence_ids", [])}
                for item in claims
            ],
            "criterion_scores": criteria,
            "criterion_rationales": rationales,
            "validation_outcomes": claims,
            "evidence_sufficient": evidence_sufficient,
            "abstained": not evidence_sufficient,
            "human_review_required": human_review_required,
            "overall_recommendation": recommendation,
            "audit_records": result["audit_records"],
        }
        record["store_integrity_sha256"] = self._store_digest(record)
        serialized = json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n"

        self.data_dir.mkdir(exist_ok=True)
        self.directory.mkdir(exist_ok=True)
        self._assert_safe_directory(allow_missing=False)
        self.list_records()
        path = self.directory / f"{evaluation_id}.json"
        if path.is_symlink():
            raise EvaluationStoreError("Evaluation record path cannot be a symlink")
        try:
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(serialized)
                handle.flush()
        except FileExistsError:
            raise DuplicateEvaluationError("This evaluation ID has already been saved") from None
        return record

    def list_records(self) -> list[dict[str, Any]]:
        self._assert_safe_directory(allow_missing=True)
        if not self.directory.exists():
            return []
        records: list[dict[str, Any]] = []
        for path in self.directory.iterdir():
            if path.suffix != ".json":
                continue
            if path.is_symlink() or not path.is_file():
                raise EvaluationStoreError("Local evaluation store contains an unsafe record path")
            expected_id = self._validate_evaluation_id(path.stem)
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError):
                raise EvaluationStoreError("A saved evaluation record is malformed") from None
            if not isinstance(record, dict) or record.get("evaluation_id") != expected_id:
                raise EvaluationStoreError("A saved evaluation record has an invalid identity")
            if record.get("execution_authorized") is not False:
                raise EvaluationStoreError("A saved evaluation record has an invalid authorization state")
            if record.get("store_integrity_sha256") != self._store_digest(record):
                raise EvaluationStoreError("A saved evaluation record failed integrity verification")
            self._validate_audit_records(record.get("audit_records"))
            records.append(record)
        return sorted(records, key=lambda item: (item.get("saved_at_utc", ""), item["evaluation_id"]), reverse=True)
