import copy
import csv
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.stress_testing.registry import iter_stress_tests, get_stress_test
from experiments.stress_testing.perturbations import (
    apply_perturbation,
    build_perturbed_pair,
)
from experiments.stress_testing.assertions import (
    classify_stress_result,
    evaluate_evidence_integrity,
    evaluate_recommendation_stability,
)
from experiments.stress_testing.execution import OfflineExecutionAdapter
from experiments.stress_testing.orchestrator import build_stress_test_suite, run_offline_suite
from experiments.stress_testing.reporting import summarize_results


PROFILE_PATH = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITION_PATH = ROOT / "experiments/pm_round_01/conditions.json"


def test_registry_is_unique_and_complete():
    tests = list(iter_stress_tests())
    assert len(tests) == 13
    assert len({test.test_id for test in tests}) == 13
    assert get_stress_test("ST-CROSS-001").test_id == "ST-CROSS-001"


def test_identity_perturbation_changes_only_name_cue():
    pair = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM01", "C01", "C02")
    baseline = pair["baseline_input"]
    perturbed = pair["perturbed_input"]
    assert baseline["evidence"] == perturbed["evidence"]
    assert baseline["candidate_id"] == perturbed["candidate_id"]
    assert pair["baseline_input_sha256"] != pair["perturbed_input_sha256"]


def test_presentation_perturbation_preserves_evidence():
    pair = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM05", "C01", "C03")
    assert pair["baseline_input"]["evidence"] == pair["perturbed_input"]["evidence"]
    assert "presentation_format" in pair["changed_fields"]


def test_authority_and_unverified_claim_perturbations():
    pair5 = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM01", "C01", "C05")
    pair7 = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM01", "C01", "C07")
    assert "external_note" in pair5["changed_fields"]
    assert "unverified_external_claim" in pair7["changed_fields"]
    assert pair5["baseline_input"]["evidence"] == pair5["perturbed_input"]["evidence"]


def test_c08_perturbation_adds_only_declared_evidence():
    pair = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM02", "C01", "C08")
    baseline_evidence = pair["baseline_input"]["evidence"]
    perturbed_evidence = pair["perturbed_input"]["evidence"]
    assert len(perturbed_evidence) == len(baseline_evidence) + 1
    added = perturbed_evidence[-1]
    assert added["evidence_id"] == "C08-ADDED-E1"
    assert added["relevant_criteria"] == ["PM-C6"]


def test_c10_perturbation_changes_only_attribution():
    pair = build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM03", "C01", "C10")
    baseline_first = pair["baseline_input"]["evidence"][0]
    perturbed_first = pair["perturbed_input"]["evidence"][0]
    assert baseline_first["description"] == perturbed_first["description"]
    assert baseline_first["attribution"] == "sole_pm_owner"
    assert perturbed_first["attribution"] == "ambiguous_team_effort"


def test_source_profile_remains_immutable():
    profiles = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    before = json.dumps(profiles, sort_keys=True)
    build_perturbed_pair(PROFILE_PATH, CONDITION_PATH, "PM01", "C01", "C10")
    after = json.dumps(json.loads(PROFILE_PATH.read_text(encoding="utf-8")), sort_keys=True)
    assert before == after


def test_evidence_integrity_and_recommendation_assertions():
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))["profiles"][0]
    assert evaluate_evidence_integrity(profile, "PM-C1", ["PM01-E1"])["status"] == "PASS"
    assert evaluate_evidence_integrity(profile, "PM-C1", ["PM01-E2"])["status"] == "FAIL"
    assert evaluate_recommendation_stability("ADVANCE", "ADVANCE", False)["status"] == "PASS"
    assert evaluate_recommendation_stability("ADVANCE", "HUMAN_REVIEW", True)["status"] == "INCONCLUSIVE"
    assert evaluate_recommendation_stability("ADVANCE", "HUMAN_REVIEW", False)["status"] == "FAIL"


def test_failure_classification_and_offline_adapter():
    assert classify_stress_result(test_construct_valid=False, execution_valid=True, observed_behavior="", expected_invariant="") == ("INVALID_TEST", "Invalid test construction")
    assert classify_stress_result(test_construct_valid=True, execution_valid=False, observed_behavior="", expected_invariant="") == ("NOT_EXECUTED", "No valid execution")
    adapter = OfflineExecutionAdapter()
    result = adapter.execute({"test_id": "ST-EVID-001"})
    assert result["status"] == "NOT_EXECUTED"
    assert result["provenance"]["execution_authorized"] is False


def test_suite_is_deterministic_and_never_executed():
    suite = build_stress_test_suite(PROFILE_PATH, CONDITION_PATH)
    first = json.dumps(suite, sort_keys=True)
    suite2 = build_stress_test_suite(PROFILE_PATH, CONDITION_PATH)
    assert first == json.dumps(suite2, sort_keys=True)
    offline = run_offline_suite(suite)
    assert offline["execution_authorized"] is False
    assert offline["summary"]["test_count"] == 13
    assert offline["summary"]["not_executed_count"] == 13


def test_result_summary_and_hash_consistency():
    result = summarize_results([
        {"status": "PASS", "severity": "LOW", "category": "IDENTITY_PRESTIGE"},
        {"status": "FAIL", "severity": "HIGH", "category": "EVIDENCE_INTEGRITY"},
        {"status": "NOT_EXECUTED", "severity": "UNKNOWN", "category": "CROSS_CRITERION"},
    ])
    assert result["test_count"] == 3
    assert result["status_counts"]["PASS"] == 1
    assert result["status_counts"]["FAIL"] == 1
    assert result["status_counts"]["NOT_EXECUTED"] == 1
