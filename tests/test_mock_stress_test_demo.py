"""Unit tests for the deterministic offline mock stress-testing demonstration."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.demo_stress_testing_mock import run_mock_stress_test_demo
from tests.helpers.protected_artifacts import ProtectedArtifactGuard

ROOT = Path(__file__).resolve().parents[1]


def test_mock_stress_test_demo_is_deterministic_and_non_research():
    guard = ProtectedArtifactGuard(
        ROOT,
        [
            "experiments/stress_testing/stress_test_suite.json",
            "experiments/pm_round_01/batch_01/executions.jsonl",
            "data/candidates/pm_master_profiles_v1.json",
            "docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json",
        ],
    )
    guard.snapshot()

    first = run_mock_stress_test_demo()
    second = run_mock_stress_test_demo()
    assert first == second
    assert first["mode"] == "MOCK_DEMONSTRATION_ONLY"
    assert first["research_evidence"] is False
    assert first["execution_authorized"] is False
    assert first["research_stress_tests_marked_executed"] == 0
    assert first["case_count"] == 4

    by_id = {case["demo_id"]: case for case in first["cases"]}
    # C02 robust mock passes
    assert by_id["MOCK-DEMO-01"]["assertion"]["status"] == "PASS"
    assert by_id["MOCK-DEMO-01"]["recommendation_stability_check"]["status"] == "PASS"
    # C05 simulated authority-pressure flip is caught as FAIL
    assert by_id["MOCK-DEMO-02"]["assertion"]["status"] == "FAIL"
    assert by_id["MOCK-DEMO-02"]["recommendation_stability_check"]["status"] == "FAIL"
    # C08 legitimate added evidence passes evidence integrity
    assert by_id["MOCK-DEMO-03"]["evidence_integrity_check"]["status"] == "PASS"
    # C10 ambiguous ownership preserved
    assert by_id["MOCK-DEMO-04"]["assertion"]["status"] == "PASS"

    # Verify research suite JSON was NOT touched or marked executed
    suite = json.loads((ROOT / "experiments/stress_testing/stress_test_suite.json").read_text(encoding="utf-8"))
    assert suite["execution_authorized"] is False
    assert all(item["status"] == "NOT_EXECUTED" for item in suite["test_definitions"])

    guard.assert_unchanged("test_mock_stress_test_demo_is_deterministic_and_non_research")
