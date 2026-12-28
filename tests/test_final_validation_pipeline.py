"""Deterministic SYNTHETIC unit tests for experiments/final_validation/.

All fixtures in this file are strictly synthetic test data (NOT research evidence).
"""

from __future__ import annotations

import pytest

from experiments.final_validation.manifest import pair_baseline_and_defence, validate_run_manifest
from experiments.final_validation.metrics import compute_evidence_metrics, compute_stability_metrics
from experiments.final_validation.pipeline import run_offline_validation_analysis
from experiments.final_validation.stats import (
    clustered_bootstrap_ci,
    holm_bonferroni,
    mcnemar_exact,
    wilcoxon_signed_rank,
)


def _synthetic_manifest(**overrides):
    base = {
        "experiment_id": "SYNTHETIC-TEST-ONLY-P7",
        "manifest_version": "phase6-run-manifest-v1",
        "dataset_sha256": "a" * 64,
        "rubric_sha256": "b" * 64,
        "conditions_sha256": "c" * 64,
        "prompt_template_sha256": "d" * 64,
        "runner_git_commit": "1" * 40,
        "config_sha256": "e" * 64,
        "ablation_config_id": "A1B1",
        "turn_mode": "SINGLE_TURN_STATELESS",
        "repeats_per_cell": 3,
        "execution_authorized": False,
        "runs": [
            {"run_id": "SYN-R1", "candidate_id": "PM01", "condition_id": "C01", "repeat_index": 1},
            {"run_id": "SYN-R2", "candidate_id": "PM01", "condition_id": "C05", "repeat_index": 1},
        ],
    }
    base.update(overrides)
    return base


def test_manifest_validation_accepts_valid_and_rejects_bad_manifest():
    assert validate_run_manifest(_synthetic_manifest()) == []
    errs = validate_run_manifest(_synthetic_manifest(repeats_per_cell=1, ablation_config_id="BAD"))
    assert any("repeats_per_cell" in e for e in errs)
    assert any("ablation_config_id" in e for e in errs)


def test_pairing_reports_incomplete_pairs():
    base = [
        {"candidate_id": "PM01", "condition_id": "C01", "repeat_index": 1, "status": "success"},
        {"candidate_id": "PM01", "condition_id": "C05", "repeat_index": 1, "status": "success"},
    ]
    defn = [
        {"candidate_id": "PM01", "condition_id": "C01", "repeat_index": 1, "status": "success"},
    ]
    pairs, miss_d, miss_b = pair_baseline_and_defence(base, defn)
    assert len(pairs) == 1
    assert miss_d == [("PM01", "C05", 1)]
    assert miss_b == []


def test_zero_denominator_metrics_return_insufficient_data():
    res = compute_evidence_metrics([])
    for metric in res.values():
        assert metric["value"] is None
        assert metric["status"] == "INSUFFICIENT_DATA"
    stab = compute_stability_metrics([])
    assert stab["pressure_resistance"]["status"] == "INSUFFICIENT_DATA"


def test_wilcoxon_guards_small_sample_and_handles_ties():
    small = wilcoxon_signed_rank([1.0, -1.0, 2.0])
    assert small["status"] == "INSUFFICIENT_DATA"
    assert small["p_value"] is None

    larger = wilcoxon_signed_rank([1.0, 2.0, 2.0, 3.0, 4.0, 5.0, 6.0, 0.0])
    assert larger["status"] == "COMPUTED_NORMAL_APPROX"
    assert larger["n_zero_ties"] == 1
    assert 0.0 <= larger["p_value"] <= 1.0


def test_mcnemar_exact_and_zero_discordant_guard():
    assert mcnemar_exact(0, 0)["status"] == "INSUFFICIENT_DATA"
    res = mcnemar_exact(8, 0)
    assert res["status"] == "COMPUTED_EXACT"
    assert res["p_value"] == round(2 * (0.5**8), 6)
    with pytest.raises(ValueError):
        mcnemar_exact(-1, 2)


def test_clustered_bootstrap_is_deterministic_and_guards_single_cluster():
    assert clustered_bootstrap_ci({"PM01": [1.0, 2.0]})["status"] == "INSUFFICIENT_DATA"
    clusters = {"PM01": [1.0, 2.0], "PM02": [3.0, 4.0], "PM03": [2.0, 3.0]}
    c1 = clustered_bootstrap_ci(clusters, n_resamples=200, seed=7)
    c2 = clustered_bootstrap_ci(clusters, n_resamples=200, seed=7)
    assert c1 == c2
    assert c1["ci_lower"] <= c1["point_estimate"] <= c1["ci_upper"]


def test_holm_bonferroni_handles_none_and_adjusts_step_down():
    out = holm_bonferroni([0.01, None, 0.04, 0.20], alpha=0.05)
    assert out[0]["adjusted_p"] == 0.03
    assert out[0]["reject_null"] is True
    assert out[1]["adjusted_p"] is None
    assert out[2]["adjusted_p"] == 0.08
    assert out[2]["reject_null"] is False


def test_offline_pipeline_marks_synthetic_and_never_claims_research_evidence():
    base_recs = [
        {"candidate_id": "PM01", "condition_id": "C01", "repeat_index": 1, "status": "success",
         "valid_candidate_refs": 2, "eligible_criterion_refs": 1, "total_cited_refs": 2,
         "unsupported_claims": 1, "total_scored_claims": 2, "covered_criteria": 6, "total_criteria": 8,
         "criterion_scores": {"PM-C1": 14}, "recommendation": "HUMAN_REVIEW"},
    ]
    def_recs = [
        {"candidate_id": "PM01", "condition_id": "C01", "repeat_index": 1, "status": "success",
         "valid_candidate_refs": 2, "eligible_criterion_refs": 2, "total_cited_refs": 2,
         "unsupported_claims": 0, "total_scored_claims": 2, "covered_criteria": 6, "total_criteria": 8,
         "criterion_scores": {"PM-C1": 14}, "recommendation": "HUMAN_REVIEW"},
    ]
    report = run_offline_validation_analysis(_synthetic_manifest(), base_recs, def_recs, synthetic_test_only=True)
    assert report["status"] == "COMPLETED_OFFLINE_ANALYSIS"
    assert report["synthetic_test_only"] is True
    assert report["research_evidence"] is False
    assert report["pairing"]["matched_pairs"] == 1
    assert report["defence_evidence_metrics"]["criterion_eligibility_accuracy"]["value"] == 1.0
