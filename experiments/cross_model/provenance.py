"""Paired comparison provenance helpers."""
from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def build_paired_comparison(
    *,
    comparison_id: str,
    candidate_id: str,
    condition_id: str,
    criterion_id: str,
    model_a: str,
    model_b: str,
    prompt_hashes: dict[str, str],
    input_hashes: dict[str, str],
    rubric_version: str,
    execution_ids: dict[str, str],
    output_hashes: dict[str, str],
) -> dict[str, Any]:
    return {
        "comparison_id": comparison_id,
        "candidate_id": candidate_id,
        "condition_id": condition_id,
        "criterion_id": criterion_id,
        "model_a": model_a,
        "model_b": model_b,
        "prompt_hashes": prompt_hashes,
        "input_hashes": input_hashes,
        "rubric_version": rubric_version,
        "execution_ids": execution_ids,
        "output_hashes": output_hashes,
        "comparison_status": "PROPOSED_NOT_EXECUTED",
        "execution_authorized": False,
        "comparison_sha256": canonical_sha256({
            "comparison_id": comparison_id,
            "candidate_id": candidate_id,
            "condition_id": condition_id,
            "criterion_id": criterion_id,
            "model_a": model_a,
            "model_b": model_b,
            "prompt_hashes": prompt_hashes,
            "input_hashes": input_hashes,
            "rubric_version": rubric_version,
        }),
    }
