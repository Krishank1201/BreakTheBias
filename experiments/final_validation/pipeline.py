"""Offline final validation analysis pipeline (never wired to live execution)."""

from __future__ import annotations

from typing import Any

from experiments.final_validation import ANALYSIS_VERSION, EXECUTION_MODE
from experiments.final_validation.manifest import pair_baseline_and_defence, validate_run_manifest
from experiments.final_validation.metrics import compute_evidence_metrics, compute_stability_metrics


def run_offline_validation_analysis(
    manifest: dict[str, Any],
    baseline_records: list[dict[str, Any]],
    defence_records: list[dict[str, Any]],
    *,
    synthetic_test_only: bool = True,
) -> dict[str, Any]:
    """Validate manifest, pair baseline/defence outputs, and compute deterministic metrics."""
    errors = validate_run_manifest(manifest)
    if errors:
        return {
            "status": "INVALID_MANIFEST",
            "analysis_version": ANALYSIS_VERSION,
            "execution_mode": EXECUTION_MODE,
            "synthetic_test_only": synthetic_test_only,
            "errors": errors,
        }

    pairs, missing_def, missing_base = pair_baseline_and_defence(baseline_records, defence_records)
    return {
        "status": "COMPLETED_OFFLINE_ANALYSIS",
        "analysis_version": ANALYSIS_VERSION,
        "execution_mode": EXECUTION_MODE,
        "synthetic_test_only": synthetic_test_only,
        "research_evidence": False if synthetic_test_only else True,
        "experiment_id": manifest["experiment_id"],
        "provenance": {
            "dataset_sha256": manifest["dataset_sha256"],
            "rubric_sha256": manifest["rubric_sha256"],
            "conditions_sha256": manifest["conditions_sha256"],
            "prompt_template_sha256": manifest["prompt_template_sha256"],
            "runner_git_commit": manifest["runner_git_commit"],
            "config_sha256": manifest["config_sha256"],
            "ablation_config_id": manifest["ablation_config_id"],
            "turn_mode": manifest["turn_mode"],
        },
        "pairing": {
            "matched_pairs": len(pairs),
            "missing_in_defence": len(missing_def),
            "missing_in_baseline": len(missing_base),
        },
        "baseline_evidence_metrics": compute_evidence_metrics(baseline_records),
        "defence_evidence_metrics": compute_evidence_metrics(defence_records),
        "defence_stability_metrics": compute_stability_metrics(
            [(b, d) for b, d in pairs if b.get("condition_id") == "C01"]
        ),
    }
