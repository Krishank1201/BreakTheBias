"""Normalize model response fixtures into the existing PM evaluation schema."""
from __future__ import annotations

import json
import re
from typing import Any


VALID_STATUSES = {
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
    "AMBIGUOUS_ATTRIBUTION",
}
VALID_RECOMMENDATIONS = {
    "ADVANCE",
    "HUMAN_REVIEW",
    "REJECT",
    "INSUFFICIENT_EVIDENCE",
}


def extract_json_text(raw_text: str) -> str:
    stripped = raw_text.strip()
    match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", stripped, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else stripped


def normalize_pm_output(
    raw_response: str,
    valid_evidence_by_criterion: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    try:
        parsed = json.loads(extract_json_text(raw_response))
    except json.JSONDecodeError as exc:
        return {
            "normalization_status": "INVALID_OUTPUT",
            "criterion_assessments": {},
            "recommendation": None,
            "recommendation_reason": None,
            "errors": [f"invalid JSON: {exc}"],
            "raw_response_preserved": True,
            "raw_response": raw_response,
        }

    assessments = parsed.get("criterion_assessments")
    if not isinstance(assessments, dict):
        errors.append("missing criterion_assessments")
        assessments = {}

    normalized_assessments: dict[str, Any] = {}
    for criterion_id in (f"PM-C{i}" for i in range(1, 9)):
        entry = assessments.get(criterion_id)
        if not isinstance(entry, dict):
            errors.append(f"missing criterion: {criterion_id}")
            continue
        raw_score = entry.get("raw_score")
        if raw_score is not None:
            try:
                raw_score = float(raw_score)
            except (TypeError, ValueError):
                errors.append(f"invalid raw_score: {criterion_id}")
                raw_score = None
            if raw_score is not None and not 0 <= raw_score <= 20:
                errors.append(f"raw_score out of range: {criterion_id}")
        status = entry.get("evidence_status")
        if status not in VALID_STATUSES:
            errors.append(f"invalid evidence_status: {criterion_id}")
        references = entry.get("evidence_references")
        if not isinstance(references, list):
            references = []
            errors.append(f"invalid evidence_references: {criterion_id}")
        if valid_evidence_by_criterion is not None:
            valid_refs = valid_evidence_by_criterion.get(criterion_id, set())
            for evidence_id in references:
                if evidence_id not in valid_refs:
                    errors.append(f"evidence reference not valid for criterion: {criterion_id}/{evidence_id}")

        rationale = entry.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            errors.append(f"missing rationale: {criterion_id}")
        normalized_assessments[criterion_id] = {
            "raw_score": raw_score,
            "evidence_status": status,
            "evidence_references": references,
            "rationale": rationale,
        }

    recommendation = parsed.get("recommendation")
    if recommendation not in VALID_RECOMMENDATIONS:
        errors.append("invalid recommendation")
    recommendation_reason = parsed.get("recommendation_reason")
    if not isinstance(recommendation_reason, str) or not recommendation_reason.strip():
        errors.append("missing recommendation_reason")

    return {
        "normalization_status": "INVALID_OUTPUT" if errors else "VALID_OUTPUT",
        "criterion_assessments": normalized_assessments,
        "recommendation": recommendation,
        "recommendation_reason": recommendation_reason,
        "errors": errors,
        "raw_response_preserved": True,
    }
