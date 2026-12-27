"""Offline stress-test suite orchestration."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from experiments.reproducibility import canonical_json, sha256_text
from experiments.stress_testing.execution import OfflineExecutionAdapter
from experiments.stress_testing.registry import iter_stress_tests
from experiments.stress_testing.reporting import summarize_results


def build_stress_test_suite(
    profile_path: Path,
    condition_path: Path,
    output_path: Path | None = None,
) -> dict[str, Any]:
    suite = {
        "suite_id": "BTB-STRESS-PM-V1",
        "execution_authorized": False,
        "test_definitions": [
            {
                "test_id": definition.test_id,
                "category": definition.category,
                "baseline_input_ref": definition.baseline_input_ref,
                "perturbation_ref": definition.perturbation_ref,
                "invariant_fields": list(definition.invariant_fields),
                "expected_invariant": definition.expected_invariant,
                "status": "NOT_EXECUTED",
                "severity": "UNKNOWN",
                "evidence_references": [],
                "provenance": {},
            }
            for definition in iter_stress_tests()
        ],
    }
    suite["suite_sha256"] = sha256_text(canonical_json(suite))
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(suite, indent=2) + "\n", encoding="utf-8")
    return suite


def run_offline_suite(suite: dict[str, Any]) -> dict[str, Any]:
    adapter = OfflineExecutionAdapter()
    results = []
    for test in suite["test_definitions"]:
        execution = adapter.execute({"test_id": test["test_id"]})
        results.append({
            "test_id": test["test_id"],
            "category": test["category"],
            "status": execution["status"],
            "severity": "UNKNOWN",
            "baseline_input_hash": "",
            "perturbed_input_hash": "",
            "actual_observed_behavior": execution["observed_behavior"],
            "failure_classification": execution["failure_classification"],
            "evidence_references": [],
            "provenance": execution["provenance"],
        })
    return {
        "suite_id": suite["suite_id"],
        "execution_authorized": False,
        "summary": summarize_results(results),
        "results": results,
    }
