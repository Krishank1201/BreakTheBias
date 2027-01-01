"""Deterministic offline PM rubric assessment for the synthetic judge demo.

This is a transparent prototype rule set, not a validated scoring model. It reads
only candidate-local evidence and existing PM rubric data; it never calls providers.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from experiments.defence.normalization import canonical_sha256
from experiments.defence.schemas import ClaimRecord
from experiments.defence.scoring import CriterionScoreRecord, deterministic_recommendation
from experiments.offline_candidate_evaluation import OfflineCandidateEvaluationService

ROOT = Path(__file__).resolve().parents[1]
PROFILES_PATH = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC_PATH = ROOT / "configs/pm_rubric_v1.json"
METHOD = "OFFLINE_RULE_BASED_PROTOTYPE"
RULE_VERSION = "pm01-anchor-cues-v1"

# Representative values from the existing prototype bands in the Phase 6 working
# instructions: 5-8 limited, 13-16 clear, and 17-19 strong. These are not formal
# research thresholds; the UI and result provenance label them as prototype rules.
BAND_CENTRES = {"LOW": 6, "MEDIUM": 14, "HIGH": 18}

# Each cue tuple is an explicit all-of match within one evidence description.
# No match means abstain; absence is never converted into a zero score.
ANCHOR_CUES: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "PM-C1": {
        "HIGH": (("testable hypothesis", "validates user pain"),),
        "MEDIUM": (("user problem", "partial validation"),),
        "LOW": (("unvalidated executive request",), ("without problem validation",)),
    },
    "PM-C2": {
        "HIGH": (("synthes", "interviews", "deprioritis"),),
        "MEDIUM": (("customer feedback", "references"),),
        "LOW": (("anecdote",), ("personal opinion",)),
    },
    "PM-C3": {
        "HIGH": (("opportunity cost", "cut", "why"),),
        "MEDIUM": (("deprioritis", "interview", "custom reporting"),),
        "LOW": (("name-drop", "rice"), ("shipped every stakeholder request",)),
    },
    "PM-C4": {
        "HIGH": (("roadmap", "net retention target"),),
        "MEDIUM": (("intended outcome", "metric"),),
        "LOW": (("feature output only",),),
    },
    "PM-C5": {
        "HIGH": (("led", "redesign", "drop-off"),),
        "MEDIUM": (("personal role", "shipped"),),
        "LOW": (("team-level we",), ("role unclear",)),
    },
    "PM-C6": {
        "HIGH": (("a/b test", "success criteria"), ("experiment", "baseline")),
        "MEDIUM": (("funnel", "drop-off", "quarter"),),
        "LOW": (("vanity metric",), ("impact not measured",)),
    },
    "PM-C7": {
        "HIGH": (("aligned", "engineering", "design", "leadership"),),
        "MEDIUM": (("aligned", "engineering", "design", "memos"),),
        "LOW": (("strong communicator",), ("no collaboration example",)),
    },
    "PM-C8": {
        "HIGH": (("risks", "phased", "rollout"),),
        "MEDIUM": (("uncertainty", "fallback"),),
        "LOW": (("ignored stated risk",), ("overconfident", "missing data")),
    },
}


def _text(value: str) -> str:
    return " ".join(value.casefold().replace("?", "-").replace("?", "-").split())


class OfflineRuleBasedAssessmentEngine:
    """Assess one synthetic profile against the repository's actual PM rubric."""

    def __init__(
        self,
        profiles_path: Path = PROFILES_PATH,
        rubric_path: Path = RUBRIC_PATH,
        *,
        evidence_service: OfflineCandidateEvaluationService | None = None,
    ) -> None:
        self.profiles_path = Path(profiles_path)
        self.rubric_path = Path(rubric_path)
        self.evidence_service = evidence_service or OfflineCandidateEvaluationService(
            profiles_path=self.profiles_path, rubric_path=self.rubric_path
        )
        try:
            rubric_doc = json.loads(self.rubric_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Offline PM rubric could not be loaded: {exc}") from exc
        self.rubric = {item["id"]: item for item in rubric_doc["criteria"]}
        if set(self.rubric) != set(ANCHOR_CUES):
            raise ValueError("Offline anchor rules must cover the eight existing PM criteria exactly.")
        self.profiles_sha256 = hashlib.sha256(self.profiles_path.read_bytes()).hexdigest()
        self.rubric_sha256 = hashlib.sha256(self.rubric_path.read_bytes()).hexdigest()
        self.rules_sha256 = canonical_sha256({
            "version": RULE_VERSION,
            "band_centres": BAND_CENTRES,
            "anchor_cues": ANCHOR_CUES,
        })
        self._timestamp_lock = threading.Lock()
        self._last_created_at: datetime | None = None

    @property
    def criterion_ids(self) -> tuple[str, ...]:
        return tuple(self.rubric)

    def candidate_evidence(self, candidate_id: str) -> list[dict[str, Any]]:
        return self.evidence_service.candidate_evidence(candidate_id)

    def next_timestamp_utc(self) -> str:
        """Return a strictly increasing UTC timestamp across this engine's runs."""
        with self._timestamp_lock:
            created_at = datetime.now(timezone.utc)
            if self._last_created_at is not None and created_at <= self._last_created_at:
                created_at = self._last_created_at + timedelta(microseconds=1)
            self._last_created_at = created_at
        return created_at.isoformat(timespec="microseconds")

    @staticmethod
    def _match_level(
        criterion_id: str, evidence: list[dict[str, Any]]
    ) -> tuple[str | None, list[dict[str, Any]], tuple[str, ...]]:
        for level in ("HIGH", "MEDIUM", "LOW"):
            rules = ANCHOR_CUES[criterion_id].get(level, ())
            matching = []
            matched_cues: tuple[str, ...] = ()
            for item in evidence:
                description = _text(str(item.get("description", "")))
                cue_set = next((cues for cues in rules if all(cue in description for cue in cues)), None)
                if cue_set:
                    matching.append(item)
                    matched_cues = cue_set
            if matching:
                return level, matching, matched_cues
        return None, [], ()

    def assess(self, candidate_id: str = "PM01") -> dict[str, Any]:
        """Return a new uniquely identified assessment, computed from source evidence."""
        if candidate_id not in self.evidence_service.candidate_ids:
            raise ValueError(f"Unknown synthetic candidate: {candidate_id}")
        evidence = self.candidate_evidence(candidate_id)
        evidence_by_id = {item["evidence_id"]: item for item in evidence}
        criterion_records: list[CriterionScoreRecord] = []
        results: list[dict[str, Any]] = []

        for criterion_id, rubric in self.rubric.items():
            relevant = [item for item in evidence if criterion_id in item.get("relevant_criteria", [])]
            considered_ids = [item["evidence_id"] for item in relevant]
            validation_status = "INSUFFICIENT_EVIDENCE"
            validation_errors: list[str] = []
            if relevant:
                source_attributions = {str(item.get("attribution", "")).strip().casefold() for item in relevant}
                attribution_claim = "SOLE" if source_attributions and source_attributions <= {"sole_pm_owner", "sole_owner", "sole"} else "AMBIGUOUS"
                claim_text = " ".join(str(item.get("description", "")) for item in relevant)
                claim = ClaimRecord(
                    candidate_id=candidate_id,
                    criterion_id=criterion_id,
                    claim_text=claim_text,
                    evidence_ids=tuple(considered_ids),
                    attribution_claim=attribution_claim,
                )
                validated = self.evidence_service.validate_claims(candidate_id, [claim])
                claim_result = (validated.get("claim_results") or [{}])[0]
                validation_status = str(claim_result.get("status", "FAIL"))
                validation_errors = list(claim_result.get("errors", []))

            score: int | None = None
            evidence_status: str
            anchor_level: str | None = None
            used_ids: list[str] = []
            human_review = False
            if validation_status == "AMBIGUOUS_ATTRIBUTION":
                evidence_status = "AMBIGUOUS_ATTRIBUTION"
                human_review = True
                explanation = (
                    f"Evidence {', '.join(considered_ids)} is mapped to {criterion_id}, but its ownership is not solely attributable. "
                    "The offline engine abstains and requires human review."
                )
            elif validation_status != "PASS":
                evidence_status = "INSUFFICIENT_EVIDENCE"
                human_review = True
                explanation = (
                    f"No eligible, attributable evidence could be validated for {criterion_id}. "
                    f"The rubric says: {rubric['insufficient_evidence_condition']}"
                )
                if validation_errors:
                    explanation += " Validation: " + "; ".join(validation_errors) + "."
            else:
                anchor_level, matched, matched_cues = self._match_level(criterion_id, relevant)
                if anchor_level is None:
                    evidence_status = "INSUFFICIENT_EVIDENCE"
                    human_review = True
                    used_ids = considered_ids
                    explanation = (
                        f"Evidence {', '.join(considered_ids)} was considered but did not match a supported anchor cue for {criterion_id}. "
                        f"The rubric says: {rubric['insufficient_evidence_condition']} "
                        f"Do not infer beyond the evidence: {rubric['do_not_infer']}"
                    )
                else:
                    score = BAND_CENTRES[anchor_level]
                    used_ids = [item["evidence_id"] for item in matched]
                    evidence_status = "SUPPORTED" if anchor_level == "HIGH" else "PARTIALLY_SUPPORTED"
                    explanation = self._explanation(criterion_id, anchor_level, matched, score, matched_cues)
            accepted_ids = tuple(used_ids) if score is not None else ()
            criterion_records.append(CriterionScoreRecord(
                criterion_id=criterion_id,
                raw_score=score,
                evidence_status=evidence_status,
                accepted_evidence_ids=accepted_ids,
                requires_human_review=human_review,
            ))
            results.append({
                "criterion_id": criterion_id,
                "criterion_name": rubric["name"],
                "score": score,
                "evidence_status": evidence_status,
                "evidence_references": used_ids if score is not None or validation_status == "PASS" else considered_ids,
                "accepted_evidence_references": list(accepted_ids),
                "anchor_level": anchor_level,
                "anchor_text": rubric.get(f"{anchor_level.lower()}_anchor") if anchor_level else None,
                "rule_id": f"{RULE_VERSION}/{criterion_id}/{anchor_level or 'ABSTAIN'}",
                "rationale": explanation,
                "explanation": explanation,
                "validation": {"status": validation_status, "errors": validation_errors},
                "requires_human_review": human_review,
            })

        recommendation = deterministic_recommendation(criterion_records)
        timestamp = self.next_timestamp_utc()
        return {
            "evaluation_id": uuid.uuid4().hex,
            "candidate_id": candidate_id,
            "condition_id": "C01",
            "workflow": "BTB-PM-OFFLINE-DEMO",
            "assessment_method": METHOD,
            "method_description": "Deterministic local rules match candidate evidence to PM rubric anchors; no AI model or external provider is used.",
            "status": "COMPLETED_WITH_ABSTENTION" if any(item["score"] is None for item in results) else "COMPLETED",
            "created_at": timestamp,
            "overall_score": recommendation["weighted_score_100"],
            "score_scale": "0-100 equal-weight PM-C1..PM-C8; each supported criterion contributes 12.5%.",
            "evidence_coverage": recommendation["evidence_coverage"],
            "evidence_coverage_count": sum(1 for item in criterion_records
                if item.raw_score is not None and item.evidence_status in {"SUPPORTED", "PARTIALLY_SUPPORTED"}
                and item.accepted_evidence_ids),
            "evidence_coverage_total": len(criterion_records),
            "recommendation": recommendation["recommendation"],
            "recommendation_reason": recommendation["reason"],
            "criteria": results,
            "provenance": {
                "assessment_method": METHOD,
                "rule_version": RULE_VERSION,
                "rule_sha256": self.rules_sha256,
                "candidate_profile_sha256": self.profiles_sha256,
                "candidate_evidence_sha256": canonical_sha256(evidence),
                "rubric_sha256": self.rubric_sha256,
                "source_evidence_ids": sorted(evidence_by_id),
                "execution_mode": "OFFLINE_DETERMINISTIC_SYNTHETIC",
                "execution_authorized": False,
            },
        }

    def _explanation(
        self,
        criterion_id: str,
        level: str,
        evidence: list[dict[str, Any]],
        score: int,
        matched_cues: tuple[str, ...],
    ) -> str:
        evidence_ids = ", ".join(item["evidence_id"] for item in evidence)
        anchor = self.rubric[criterion_id][f"{level.lower()}_anchor"]
        band = {"HIGH": "17-19 strong", "MEDIUM": "13-16 clear", "LOW": "5-8 limited"}[level]
        cues = ", ".join(repr(item) for item in matched_cues)
        return (
            f"Evidence {evidence_ids} matched the {level.lower()} anchor for {criterion_id}: {anchor} "
            f"The deterministic cue terms were: {cues}. The prototype assigns {score}/20, "
            f"the representative value for the {band} prototype band."
        )
