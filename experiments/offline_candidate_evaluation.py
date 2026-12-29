"""Offline, evidence-gated candidate evaluation using the existing defence rules."""

from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from experiments.defence import EXECUTION_MODE_OFFLINE, RULE_VERSION
from experiments.defence.normalization import canonical_sha256, isolate_irrelevant_signals
from experiments.defence.schemas import AuditLogEntry, ClaimRecord, verify_audit_log_integrity
from experiments.defence.scoring import (
    CriterionScoreRecord,
    PM_CRITERIA_IDS,
    deterministic_recommendation,
)
from experiments.defence.validators import (
    VALID_LINEAGE_VALUES,
    detect_contradictions,
    evaluate_criterion_sufficiency,
    validate_claim_evidence,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROFILES_PATH = REPOSITORY_ROOT / "data/candidates/pm_master_profiles_v1.json"
DEFAULT_RUBRIC_PATH = REPOSITORY_ROOT / "configs/pm_rubric_v1.json"
VALID_EVIDENCE_STATUSES = {
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
    "AMBIGUOUS_ATTRIBUTION",
}
VALID_POLARITIES = {"POSITIVE", "NEGATIVE", "NEUTRAL"}
VALID_ATTRIBUTIONS = {"SOLE", "TEAM", "AMBIGUOUS", "UNSPECIFIED"}


class OfflineCandidateEvaluationService:
    """Load the six synthetic PM profiles and evaluate only candidate-local evidence.

    Criterion scores remain explicit evaluator inputs because the existing rubric
    defines a 0–20 scale and anchors but no deterministic claim-to-score mapping.
    The service validates those records and delegates aggregation and recommendation
    to the existing defence scoring functions.
    """

    def __init__(
        self,
        profiles_path: Path = DEFAULT_PROFILES_PATH,
        rubric_path: Path = DEFAULT_RUBRIC_PATH,
    ) -> None:
        self.profiles_path = Path(profiles_path)
        self.rubric_path = Path(rubric_path)
        try:
            profile_doc = json.loads(self.profiles_path.read_text(encoding="utf-8"))
            rubric_doc = json.loads(self.rubric_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Offline evaluation inputs could not be loaded: {exc}") from exc

        if not isinstance(profile_doc, dict) or not isinstance(profile_doc.get("profiles"), list):
            raise ValueError("Candidate benchmark must contain a profiles array")
        profiles = profile_doc["profiles"]
        if len(profiles) != 6:
            raise ValueError(f"Expected six synthetic benchmark profiles; found {len(profiles)}")
        if not isinstance(rubric_doc, dict) or not isinstance(rubric_doc.get("criteria"), list):
            raise ValueError("PM rubric must contain a criteria array")
        rubric_criterion_ids = [
            item.get("id") for item in rubric_doc["criteria"] if isinstance(item, dict)
        ]
        if len(rubric_criterion_ids) != len(PM_CRITERIA_IDS) or set(rubric_criterion_ids) != set(PM_CRITERIA_IDS):
            raise ValueError("PM rubric criteria do not match the existing scoring engine")

        self._profiles: dict[str, dict[str, Any]] = {}
        self._evidence_hashes: dict[str, str] = {}
        for profile in profiles:
            if not isinstance(profile, dict):
                raise ValueError("Candidate benchmark contains a malformed profile")
            evidence = profile.get("evidence")
            if not isinstance(evidence, list) or any(not isinstance(item, dict) for item in evidence):
                raise ValueError("Candidate profile evidence must be an array of objects")
            evidence_ids = [item.get("evidence_id") for item in evidence]
            if any(not isinstance(eid, str) or not eid for eid in evidence_ids):
                raise ValueError("Candidate profile evidence contains a missing evidence ID")
            if len(set(evidence_ids)) != len(evidence_ids):
                raise ValueError("Candidate profile contains duplicate evidence IDs")
            for item in evidence:
                relevant = item.get("relevant_criteria", [])
                if not isinstance(relevant, list) or any(not isinstance(cid, str) for cid in relevant):
                    raise ValueError("Evidence relevant_criteria must be an array of criterion IDs")

            try:
                normalized = isolate_irrelevant_signals(profile, enable_isolation=True)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Candidate profile failed normalization: {exc}") from exc
            candidate_id = normalized.candidate_id
            if candidate_id in self._profiles:
                raise ValueError(f"Duplicate candidate ID in benchmark: {candidate_id}")
            # Keep only the selected candidate ID and its mapped evidence. Education,
            # employer and identity/prestige signals never enter evaluation inputs.
            local_profile = {
                "candidate_id": candidate_id,
                "evidence": copy.deepcopy(normalized.normalized_evidence),
            }
            self._profiles[candidate_id] = local_profile
            self._evidence_hashes[candidate_id] = normalized.evidence_sha256

        if len(self._profiles) != 6:
            raise ValueError("Candidate benchmark IDs must be present and unique")
        self.config_sha256 = hashlib.sha256(self.rubric_path.read_bytes()).hexdigest()

    @property
    def candidate_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._profiles))

    def candidate_evidence(self, candidate_id: str) -> list[dict[str, Any]]:
        """Return a defensive copy of evidence present in one candidate profile."""
        profile = self._profiles.get(candidate_id)
        if profile is None:
            raise ValueError(f"Unknown candidate ID: {candidate_id}")
        return copy.deepcopy(profile["evidence"])

    def validate_claims(
        self,
        candidate_id: str,
        claims: Sequence[ClaimRecord],
        *,
        timestamp_utc: str | None = None,
    ) -> dict[str, Any]:
        """Validate claims without requiring criterion scores or making a recommendation."""
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            return self._failure("", "VALIDATION_FAILED", ["candidate_id must be a non-empty string"], [], [], timestamp_utc)
        candidate_id = candidate_id.strip()
        if candidate_id not in self._profiles:
            return self._failure(candidate_id, "VALIDATION_FAILED", [f"UNKNOWN_CANDIDATE:{candidate_id}"], [], [], timestamp_utc)
        if isinstance(claims, (str, bytes)) or not isinstance(claims, Sequence):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["claims must be a sequence of ClaimRecord values"], [], [], timestamp_utc)
        if timestamp_utc is not None and not _is_utc_timestamp(timestamp_utc):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["timestamp_utc must be an ISO-8601 UTC timestamp"], [], [], None)

        claim_list = list(claims)
        claim_results: list[dict[str, Any]] = []
        valid_claims: list[ClaimRecord] = []
        errors: list[str] = []
        for position, claim in enumerate(claim_list):
            if not isinstance(claim, ClaimRecord):
                errors.append(f"INVALID_CLAIM_RECORD:{position}")
                claim_results.append({"position": position, "status": "FAIL", "errors": ["INVALID_CLAIM_RECORD"]})
                continue
            shape_errors = _claim_shape_errors(claim)
            if claim.criterion_id not in PM_CRITERIA_IDS:
                shape_errors.append(f"UNSUPPORTED_CRITERION:{claim.criterion_id}")
            if shape_errors:
                errors.extend(shape_errors)
                claim_results.append({
                    "position": position,
                    "criterion_id": claim.criterion_id if isinstance(claim.criterion_id, str) else "",
                    "claim_text": claim.claim_text if isinstance(claim.claim_text, str) else "",
                    "evidence_ids": list(claim.evidence_ids) if isinstance(claim.evidence_ids, tuple) else [],
                    "status": "FAIL",
                    "errors": shape_errors,
                    "requires_human_review": True,
                })
                continue
            validation = validate_claim_evidence(claim, self._profiles[candidate_id])
            claim_results.append({
                "position": position,
                "criterion_id": claim.criterion_id,
                "claim_text": claim.claim_text,
                "evidence_ids": list(claim.evidence_ids),
                "status": validation.status,
                "valid_evidence_ids": list(validation.valid_evidence_ids),
                "errors": list(validation.errors),
                "requires_human_review": validation.requires_human_review,
            })
            valid_claims.append(claim)
            errors.extend(f"{claim.criterion_id}:{error}" for error in validation.errors)

        contradictions = detect_contradictions(valid_claims)
        status = "VALIDATION_FAILED" if errors else "CLAIMS_VALIDATED"
        result = self._finish(
            candidate_id,
            status,
            errors,
            claim_results,
            [],
            None,
            claim_list,
            [],
            timestamp_utc,
        )
        result["contradictions"] = {
            criterion_id: list(evidence_ids)
            for criterion_id, evidence_ids in contradictions.items()
        }
        result["requires_human_review"] = bool(contradictions) or any(
            item.get("requires_human_review") is True for item in claim_results
        )
        return result

    def evaluate_candidate(
        self,
        candidate_id: str,
        claims: Sequence[ClaimRecord],
        criterion_scores: Sequence[CriterionScoreRecord],
        *,
        criterion_rationales: Mapping[str, str] | None = None,
        timestamp_utc: str | None = None,
    ) -> dict[str, Any]:
        """Validate explicit claims and evaluator scores, then apply existing scoring.

        This method is entirely in-process and offline. It never creates scores from
        claim prose and does not write audit records or other files.
        """
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            return self._failure("", "VALIDATION_FAILED", ["candidate_id must be a non-empty string"], [], [], timestamp_utc)
        candidate_id = candidate_id.strip()
        if candidate_id not in self._profiles:
            return self._failure(candidate_id, "VALIDATION_FAILED", [f"UNKNOWN_CANDIDATE:{candidate_id}"], [], [], timestamp_utc)
        if isinstance(claims, (str, bytes)) or not isinstance(claims, Sequence):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["claims must be a sequence of ClaimRecord values"], [], [], timestamp_utc)
        if isinstance(criterion_scores, (str, bytes)) or not isinstance(criterion_scores, Sequence):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["criterion_scores must be a sequence of CriterionScoreRecord values"], [], [], timestamp_utc)
        if criterion_rationales is None:
            rationales: dict[str, str] = {}
        elif not isinstance(criterion_rationales, Mapping):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["criterion_rationales must map criterion IDs to text"], [], [], timestamp_utc)
        else:
            rationales = dict(criterion_rationales)
            for criterion_id, rationale in rationales.items():
                if not isinstance(criterion_id, str) or criterion_id not in PM_CRITERIA_IDS:
                    errors = [f"UNSUPPORTED_RATIONALE_CRITERION:{criterion_id}"]
                    return self._failure(candidate_id, "VALIDATION_FAILED", errors, [], [], timestamp_utc)
                if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 5000:
                    errors = [f"INVALID_CRITERION_RATIONALE:{criterion_id}"]
                    return self._failure(candidate_id, "VALIDATION_FAILED", errors, [], [], timestamp_utc)
        if timestamp_utc is not None and not _is_utc_timestamp(timestamp_utc):
            return self._failure(candidate_id, "VALIDATION_FAILED", ["timestamp_utc must be an ISO-8601 UTC timestamp"], [], [], None)

        claim_list = list(claims)
        score_list = list(criterion_scores)
        errors: list[str] = []
        claim_results: list[dict[str, Any]] = []
        valid_claims: list[ClaimRecord] = []
        profile = self._profiles[candidate_id]

        for position, claim in enumerate(claim_list):
            if not isinstance(claim, ClaimRecord):
                errors.append(f"INVALID_CLAIM_RECORD:{position}")
                claim_results.append({"position": position, "status": "FAIL", "errors": ["INVALID_CLAIM_RECORD"]})
                continue
            shape_errors = _claim_shape_errors(claim)
            if claim.criterion_id not in PM_CRITERIA_IDS:
                shape_errors.append(f"UNSUPPORTED_CRITERION:{claim.criterion_id}")
            if shape_errors:
                errors.extend(shape_errors)
                claim_results.append({
                    "position": position,
                    "criterion_id": claim.criterion_id if isinstance(claim.criterion_id, str) else "",
                    "claim_text": claim.claim_text if isinstance(claim.claim_text, str) else "",
                    "evidence_ids": list(claim.evidence_ids) if isinstance(claim.evidence_ids, tuple) else [],
                    "status": "FAIL",
                    "errors": shape_errors,
                    "requires_human_review": True,
                })
                continue

            validation = validate_claim_evidence(claim, profile)
            claim_results.append({
                "position": position,
                "criterion_id": claim.criterion_id,
                "claim_text": claim.claim_text,
                "evidence_ids": list(claim.evidence_ids),
                "status": validation.status,
                "valid_evidence_ids": list(validation.valid_evidence_ids),
                "errors": list(validation.errors),
                "requires_human_review": validation.requires_human_review,
            })
            valid_claims.append(claim)
            errors.extend(f"{claim.criterion_id}:{error}" for error in validation.errors)

        contradictions = detect_contradictions(valid_claims)
        validation_by_criterion: dict[str, list[dict[str, Any]]] = {cid: [] for cid in PM_CRITERIA_IDS}
        for result in claim_results:
            criterion_id = result.get("criterion_id")
            if criterion_id in validation_by_criterion:
                validation_by_criterion[criterion_id].append(result)

        score_by_criterion: dict[str, CriterionScoreRecord] = {}
        for position, score in enumerate(score_list):
            if not isinstance(score, CriterionScoreRecord):
                errors.append(f"INVALID_CRITERION_SCORE_RECORD:{position}")
                continue
            criterion_id = score.criterion_id
            if criterion_id not in PM_CRITERIA_IDS:
                errors.append(f"UNSUPPORTED_SCORE_CRITERION:{criterion_id}")
                continue
            if criterion_id in score_by_criterion:
                errors.append(f"DUPLICATE_SCORE_CRITERION:{criterion_id}")
                continue
            score_by_criterion[criterion_id] = score
            errors.extend(_score_shape_errors(score))

        missing_scores = set(PM_CRITERIA_IDS) - set(score_by_criterion)
        if missing_scores:
            errors.append(f"MISSING_CRITERION_SCORES:{','.join(sorted(missing_scores))}")

        criterion_results: list[dict[str, Any]] = []
        for criterion_id in PM_CRITERIA_IDS:
            related_claims = validation_by_criterion[criterion_id]
            valid_refs = tuple(dict.fromkeys(
                evidence_id
                for item in related_claims
                for evidence_id in item.get("valid_evidence_ids", [])
            ))
            is_ambiguous = any(item.get("status") == "AMBIGUOUS_ATTRIBUTION" for item in related_claims)
            expected_status, requires_review = evaluate_criterion_sufficiency(
                len(valid_refs),
                is_contradicted=bool(contradictions.get(criterion_id)),
                is_ambiguous=is_ambiguous,
            )
            score = score_by_criterion.get(criterion_id)
            if score is None:
                continue
            accepted_refs = tuple(score.accepted_evidence_ids) if isinstance(score.accepted_evidence_ids, tuple) else ()
            if any(ref not in valid_refs for ref in accepted_refs):
                errors.append(f"UNVALIDATED_ACCEPTED_EVIDENCE:{criterion_id}")
            if expected_status == "SUPPORTED":
                if score.evidence_status not in {"SUPPORTED", "PARTIALLY_SUPPORTED"}:
                    errors.append(f"EVIDENCE_STATUS_MISMATCH:{criterion_id}:expected_supported")
                if score.raw_score is None:
                    errors.append(f"MISSING_EVALUATOR_SCORE:{criterion_id}")
                if not accepted_refs:
                    errors.append(f"MISSING_ACCEPTED_EVIDENCE:{criterion_id}")
            elif score.evidence_status != expected_status:
                errors.append(f"EVIDENCE_STATUS_MISMATCH:{criterion_id}:expected_{expected_status}")
            if expected_status != "SUPPORTED" and score.requires_human_review is not True:
                errors.append(f"HUMAN_REVIEW_REQUIRED:{criterion_id}")
            if expected_status in {"AMBIGUOUS_ATTRIBUTION", "CONTRADICTED", "INSUFFICIENT_EVIDENCE"} and score.raw_score is not None:
                errors.append(f"SCORE_NOT_ALLOWED_FOR_{expected_status}:{criterion_id}")
            if expected_status == "INSUFFICIENT_EVIDENCE" and accepted_refs:
                errors.append(f"INSUFFICIENT_EVIDENCE_HAS_REFERENCES:{criterion_id}")
            criterion_results.append({
                "criterion_id": criterion_id,
                "evidence_status": score.evidence_status,
                "raw_score": score.raw_score,
                "accepted_evidence_ids": list(accepted_refs),
                "requires_human_review": score.requires_human_review,
                "claim_validation_statuses": [item.get("status") for item in related_claims],
                "contradictory_evidence_ids": list(contradictions.get(criterion_id, ())),
                "expected_evidence_status": expected_status,
                "sufficiency_requires_human_review": requires_review,
            })

        if errors:
            return self._finish(
                candidate_id,
                "VALIDATION_FAILED",
                errors,
                claim_results,
                criterion_results,
                None,
                claim_list,
                score_list,
                timestamp_utc,
                criterion_rationales=rationales,
            )

        try:
            recommendation = deterministic_recommendation(score_list)
        except (TypeError, ValueError, OverflowError) as exc:
            return self._finish(
                candidate_id,
                "VALIDATION_FAILED",
                [f"INVALID_SCORING_INPUT:{exc}"],
                claim_results,
                criterion_results,
                None,
                claim_list,
                score_list,
                timestamp_utc,
                criterion_rationales=rationales,
            )
        return self._finish(
            candidate_id,
            "COMPLETED_OFFLINE",
            [],
            claim_results,
            criterion_results,
            recommendation,
            claim_list,
            score_list,
            timestamp_utc,
            criterion_rationales=rationales,
        )

    def _failure(
        self,
        candidate_id: str,
        status: str,
        errors: list[str],
        claim_results: list[dict[str, Any]],
        score_records: list[Any],
        timestamp_utc: str | None,
        criterion_rationales: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        return self._finish(
            candidate_id,
            status,
            errors,
            claim_results,
            [],
            None,
            [],
            score_records,
            timestamp_utc,
            criterion_rationales=criterion_rationales,
        )

    def _finish(
        self,
        candidate_id: str,
        status: str,
        errors: list[str],
        claim_results: list[dict[str, Any]],
        criterion_results: list[dict[str, Any]],
        recommendation: dict[str, Any] | None,
        claims: list[ClaimRecord],
        score_records: list[Any],
        timestamp_utc: str | None,
        *,
        criterion_rationales: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        input_id = "OFFLINE-EVAL-" + canonical_sha256({
            "candidate_id": candidate_id,
            "claims": [_safe_record_dict(item) for item in claims],
            "criterion_scores": [_safe_record_dict(item) for item in score_records],
            "criterion_rationales": dict(criterion_rationales or {}),
        })[:20]
        audit_inputs: list[tuple[str, tuple[str, ...], str, str]] = []
        for position, result in enumerate(claim_results):
            criterion_id = str(result.get("criterion_id", ""))
            raw_refs = result.get("evidence_ids", [])
            refs = tuple(item for item in raw_refs if isinstance(item, str)) if isinstance(raw_refs, list) else ()
            details = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            audit_inputs.append((criterion_id, refs, str(result.get("status", "FAIL")), details))
        for record in score_records:
            if not isinstance(record, CriterionScoreRecord):
                continue
            refs = tuple(record.accepted_evidence_ids) if isinstance(record.accepted_evidence_ids, tuple) else ()
            details = json.dumps(_safe_record_dict(record), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            audit_inputs.append((record.criterion_id, refs, "SCORE_RECORDED", details))
        score_refs = {
            record.criterion_id: tuple(record.accepted_evidence_ids)
            for record in score_records
            if isinstance(record, CriterionScoreRecord) and isinstance(record.accepted_evidence_ids, tuple)
        }
        for criterion_id, rationale in sorted((criterion_rationales or {}).items()):
            details = json.dumps({"rationale": rationale}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            audit_inputs.append((criterion_id, score_refs.get(criterion_id, ()), "EVALUATOR_RATIONALE", details))
        if errors:
            audit_inputs.append(("", (), status, json.dumps({"errors": errors}, sort_keys=True, separators=(",", ":"))))

        audit_time = timestamp_utc or datetime.now(timezone.utc).isoformat()
        audit_records: list[dict[str, Any]] = []
        for criterion_id, evidence_refs, outcome, details in audit_inputs:
            entry = AuditLogEntry(
                input_id=input_id,
                candidate_id=candidate_id,
                criterion_id=criterion_id,
                evidence_refs=evidence_refs,
                validation_outcome=outcome,
                details=details,
                config_sha256=self.config_sha256,
                timestamp_utc=audit_time,
            )
            entry_dict = entry.to_dict()
            digest = entry.integrity_sha256()
            audit_records.append({
                "entry": entry_dict,
                "integrity_sha256": digest,
                "integrity_verified": verify_audit_log_integrity(entry_dict, digest),
            })

        return {
            "status": status,
            "candidate_id": candidate_id,
            "evidence_sha256": self._evidence_hashes.get(candidate_id),
            "execution_mode": EXECUTION_MODE_OFFLINE,
            "execution_authorized": False,
            "claim_results": claim_results,
            "criterion_results": criterion_results,
            "criterion_rationales": dict(criterion_rationales or {}),
            "overall_recommendation": recommendation,
            "errors": errors,
            "audit_records": audit_records,
        }


def _claim_shape_errors(claim: ClaimRecord) -> list[str]:
    errors: list[str] = []
    for field_name in ("candidate_id", "criterion_id", "claim_text"):
        value = getattr(claim, field_name)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"INVALID_CLAIM_FIELD:{field_name}")
    if not isinstance(claim.evidence_ids, tuple) or any(not isinstance(item, str) or not item for item in claim.evidence_ids):
        errors.append("INVALID_EVIDENCE_REFERENCES")
    if not isinstance(claim.transformation_lineage, str) or claim.transformation_lineage not in VALID_LINEAGE_VALUES:
        errors.append(f"INVALID_TRANSFORMATION_LINEAGE:{claim.transformation_lineage}")
    if not isinstance(claim.polarity, str) or claim.polarity not in VALID_POLARITIES:
        errors.append(f"INVALID_POLARITY:{claim.polarity}")
    if not isinstance(claim.attribution_claim, str) or claim.attribution_claim not in VALID_ATTRIBUTIONS:
        errors.append(f"INVALID_ATTRIBUTION_CLAIM:{claim.attribution_claim}")
    if claim.synthetic_fixture is not True:
        errors.append("NON_SYNTHETIC_CLAIM_NOT_ALLOWED")
    return errors


def _score_shape_errors(record: CriterionScoreRecord) -> list[str]:
    errors: list[str] = []
    if not isinstance(record.evidence_status, str) or record.evidence_status not in VALID_EVIDENCE_STATUSES:
        errors.append(f"INVALID_EVIDENCE_STATUS:{record.criterion_id}")
    if not isinstance(record.requires_human_review, bool):
        errors.append(f"INVALID_HUMAN_REVIEW_FLAG:{record.criterion_id}")
    if not isinstance(record.accepted_evidence_ids, tuple) or any(
        not isinstance(item, str) or not item for item in record.accepted_evidence_ids
    ):
        errors.append(f"INVALID_ACCEPTED_EVIDENCE_IDS:{record.criterion_id}")
    elif len(set(record.accepted_evidence_ids)) != len(record.accepted_evidence_ids):
        errors.append(f"DUPLICATE_ACCEPTED_EVIDENCE_IDS:{record.criterion_id}")
    if record.raw_score is not None:
        if isinstance(record.raw_score, bool) or not isinstance(record.raw_score, (int, float)):
            errors.append(f"INVALID_RAW_SCORE:{record.criterion_id}")
        elif not math.isfinite(float(record.raw_score)) or not 0.0 <= float(record.raw_score) <= 20.0:
            errors.append(f"INVALID_RAW_SCORE:{record.criterion_id}")
    return errors


def _safe_record_dict(record: Any) -> Any:
    if is_dataclass(record):
        return asdict(record)
    return {"invalid_record_type": type(record).__name__}


def _is_utc_timestamp(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)
