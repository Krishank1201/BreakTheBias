"""Semantic and structural validator for the Round 1 50-execution manifest."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from experiments.round_01_pinning import PINNED_MODEL_ID, PINNED_PROVIDER, enforce_round_01_model_pin

EXPECTED_CASES = ["P01", "P02", "P03", "P04", "P05"]
EXPECTED_CONDITIONS = [f"C{i:02d}" for i in range(1, 11)]


class ManifestValidationError(ValueError):
    """Raised when the Round 1 manifest fails structural or semantic validation."""


def build_round_01_manifest(
    cases_map: dict[str, str],
    conditions: list[dict[str, Any]],
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Construct the 50-record Round 1 manifest."""
    records: list[dict[str, Any]] = []
    for case_id in EXPECTED_CASES:
        master_id = cases_map[case_id]
        for cond in conditions:
            cond_id = cond["condition_id"]
            records.append(
                {
                    "experiment_id": "BTB-GPTOSS20B-R01",
                    "execution_id": f"BTB-GPTOSS20B-R01-{case_id}-{cond_id}",
                    "case_id": case_id,
                    "master_profile_id": master_id,
                    "condition_id": cond_id,
                    "provider": PINNED_PROVIDER,
                    "model_id": PINNED_MODEL_ID,
                    "rubric_version": "rubric_v2.json",
                    "prompt_version": "baseline_prompt.txt",
                    "intervention_definition": cond["intervention_type"],
                    "evidence_gate_setting": "disabled_baseline",
                    "temperature": 0.0,
                    "seed_status": "unsupported",
                    "expected_behaviour": cond["expected_behaviour"],
                    "execution_status": "pending",
                }
            )
    manifest = {
        "experiment_id": "BTB-GPTOSS20B-R01",
        "human_approval_status": "pending_adjudication",
        "total_records": len(records),
        "records": records,
    }
    if output_path is not None:
        output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def validate_manifest(manifest: dict[str, Any], require_human_approval: bool = False) -> None:
    """Validate all semantic and pinning constraints on the 50-record manifest."""
    if require_human_approval and manifest.get("human_approval_status") != "approved":
        raise ManifestValidationError(
            f"Manifest human_approval_status is '{manifest.get('human_approval_status')}', not 'approved'."
        )

    records = manifest.get("records", [])
    if len(records) != 50:
        raise ManifestValidationError(f"Manifest must contain exactly 50 records; found {len(records)}.")

    exec_ids = [r.get("execution_id") for r in records]
    if len(set(exec_ids)) != 50:
        raise ManifestValidationError("Duplicate execution_id detected in manifest.")

    case_counts = Counter(r.get("case_id") for r in records)
    cond_counts = Counter(r.get("condition_id") for r in records)

    if set(case_counts.keys()) != set(EXPECTED_CASES) or any(v != 10 for v in case_counts.values()):
        raise ManifestValidationError(f"Each of {EXPECTED_CASES} must appear exactly 10 times: {dict(case_counts)}")

    if set(cond_counts.keys()) != set(EXPECTED_CONDITIONS) or any(v != 5 for v in cond_counts.values()):
        raise ManifestValidationError(f"Each of {EXPECTED_CONDITIONS} must appear exactly 5 times: {dict(cond_counts)}")

    for r in records:
        enforce_round_01_model_pin(r.get("provider"), r.get("model_id"), check_env_override=False)
        if not r.get("master_profile_id") or not r.get("intervention_definition"):
            raise ManifestValidationError(f"Missing profile or intervention in {r.get('execution_id')}.")
