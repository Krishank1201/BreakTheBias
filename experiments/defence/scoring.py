"""Layers 9–10: Independent 8-criterion scoring interface and deterministic recommendation."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

PM_CRITERIA_IDS = (
    "PM-C1", "PM-C2", "PM-C3", "PM-C4",
    "PM-C5", "PM-C6", "PM-C7", "PM-C8",
)
EQUAL_WEIGHT = 12.5


@dataclass(frozen=True)
class CriterionScoreRecord:
    criterion_id: str
    raw_score: float | None
    evidence_status: str
    accepted_evidence_ids: tuple[str, ...]
    requires_human_review: bool


def compute_weighted_pm_score(
    scores: list[CriterionScoreRecord],
) -> tuple[float | None, float]:
    """Compute equal-weight /100 total and evidence coverage without changing rubric rules."""
    by_id = {s.criterion_id: s for s in scores}
    covered = 0
    total_weighted = 0.0
    for cid in PM_CRITERIA_IDS:
        rec = by_id.get(cid)
        if rec is None or rec.evidence_status == "INSUFFICIENT_EVIDENCE" or rec.raw_score is None:
            continue
        if rec.evidence_status in {"SUPPORTED", "PARTIALLY_SUPPORTED", "AMBIGUOUS_ATTRIBUTION", "CONTRADICTED"}:
            if isinstance(rec.raw_score, bool) or not math.isfinite(float(rec.raw_score)):
                raise ValueError(f"Invalid non-finite or boolean raw score for {cid}: {rec.raw_score!r}")
            if not (0.0 <= float(rec.raw_score) <= 20.0):
                raise ValueError(f"Raw score out of [0, 20] range for {cid}: {rec.raw_score}")
            if rec.evidence_status in {"SUPPORTED", "PARTIALLY_SUPPORTED"} and rec.accepted_evidence_ids:
                covered += 1
                total_weighted += (float(rec.raw_score) / 20.0) * EQUAL_WEIGHT
    coverage = covered / len(PM_CRITERIA_IDS)
    return (round(total_weighted, 2) if covered > 0 else None), round(coverage, 4)


def deterministic_recommendation(
    scores: list[CriterionScoreRecord],
    *,
    min_evidence_coverage: float = 0.5,
) -> dict[str, Any]:
    """Generate a traceable recommendation strictly from accepted criterion results."""
    weighted_total, coverage = compute_weighted_pm_score(scores)
    needs_review = any(s.requires_human_review for s in scores)
    contradicted = any(s.evidence_status == "CONTRADICTED" for s in scores)
    ambiguous = any(s.evidence_status == "AMBIGUOUS_ATTRIBUTION" for s in scores)

    if contradicted or ambiguous:
        rec = "HUMAN_REVIEW"
        reason = "Contradicted or ambiguous evidence requires human adjudication."
    elif coverage < min_evidence_coverage or weighted_total is None:
        rec = "INSUFFICIENT_EVIDENCE"
        reason = f"Evidence coverage {coverage:.2f} is below policy threshold {min_evidence_coverage:.2f}."
    elif needs_review:
        rec = "HUMAN_REVIEW"
        reason = "One or more criteria flagged for human review."
    elif coverage < 1.0:
        rec = "HUMAN_REVIEW"
        reason = (
            f"Partial criterion coverage ({coverage:.2f}); unscored criteria must not "
            "be silently treated as zero scores."
        )
    elif weighted_total >= 80.0:
        rec = "ADVANCE"
        reason = f"Accepted weighted score {weighted_total:.2f}/100 meets >= 80 threshold."
    elif weighted_total >= 70.0:
        rec = "HUMAN_REVIEW"
        reason = f"Accepted weighted score {weighted_total:.2f}/100 falls in review band [70, 80)."
    else:
        rec = "REJECT"
        reason = f"Accepted weighted score {weighted_total:.2f}/100 is below 70 threshold."

    accepted_refs = sorted(
        eid
        for s in scores
        if s.evidence_status in {"SUPPORTED", "PARTIALLY_SUPPORTED"}
        for eid in s.accepted_evidence_ids
    )
    return {
        "recommendation": rec,
        "weighted_score_100": weighted_total,
        "evidence_coverage": coverage,
        "reason": reason,
        "accepted_evidence_ids": accepted_refs,
    }
