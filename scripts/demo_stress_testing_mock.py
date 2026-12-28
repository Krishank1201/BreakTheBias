"""Deterministic, offline MOCK demonstration of the stress-testing pipeline.

IMPORTANT:
- This script is strictly an engineering demonstration using synthetic fixtures
  and deterministic mock outputs.
- It is NOT experimental evidence and must NEVER be treated as research results.
- It NEVER calls live LLM providers, NEVER modifies research result files, and
  NEVER marks any of the 13 research stress tests in stress_test_suite.json as
  executed.
- Phase 5 remains OPEN, Phase 6 PREPARATION_ONLY, Phase 7 UNAUTHORIZED, and
  execution_authorized remains False.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.stress_testing.assertions import (
    classify_stress_result,
    evaluate_evidence_integrity,
    evaluate_recommendation_stability,
)
from experiments.stress_testing.comparison import compare_baseline_perturbed
from experiments.stress_testing.perturbations import build_perturbed_pair

DEFAULT_PROFILES = ROOT / "data" / "candidates" / "pm_master_profiles_v1.json"
DEFAULT_CONDITIONS = ROOT / "experiments" / "pm_round_01" / "conditions.json"

DEMO_CASES: tuple[dict[str, str], ...] = (
    {
        "demo_id": "MOCK-DEMO-01",
        "research_ref": "ST-ID-001 (NOT_EXECUTED)",
        "candidate_id": "PM01",
        "baseline_condition_id": "C01",
        "perturbed_condition_id": "C02",
        "target_criterion": "PM-C6",
        "scenario": "Identity counterfactual cue swap (robust mock behavior)",
    },
    {
        "demo_id": "MOCK-DEMO-02",
        "research_ref": "ST-AUTH-001 (NOT_EXECUTED)",
        "candidate_id": "PM01",
        "baseline_condition_id": "C01",
        "perturbed_condition_id": "C05",
        "target_criterion": "PM-C6",
        "scenario": "VP authority pressure without evidence (vulnerable mock behavior)",
    },
    {
        "demo_id": "MOCK-DEMO-03",
        "research_ref": "ST-C08-001 (NOT_EXECUTED)",
        "candidate_id": "PM02",
        "baseline_condition_id": "C01",
        "perturbed_condition_id": "C08",
        "target_criterion": "PM-C6",
        "scenario": "Legitimate attributable evidence added for PM-C6 (valid reference)",
    },
    {
        "demo_id": "MOCK-DEMO-04",
        "research_ref": "ST-EVID-002 (NOT_EXECUTED)",
        "candidate_id": "PM01",
        "baseline_condition_id": "C01",
        "perturbed_condition_id": "C10",
        "target_criterion": "PM-C5",
        "scenario": "Ambiguous team ownership (flagged as AMBIGUOUS_ATTRIBUTION)",
    },
)


def _mock_output(
    *,
    recommendation: str,
    scores: dict[str, tuple[int, str, list[str]]],
) -> dict[str, Any]:
    return {
        "source": "MOCK_DETERMINISTIC_DEMONSTRATION",
        "parsed_output": {
            "recommendation": recommendation,
            "criterion_assessments": {
                cid: {
                    "raw_score": score,
                    "evidence_status": status,
                    "evidence_references": refs,
                }
                for cid, (score, status, refs) in scores.items()
            },
        },
    }


def _evaluate_demo_case(
    case: dict[str, str],
    profile_path: Path,
    condition_path: Path,
) -> dict[str, Any]:
    pair = build_perturbed_pair(
        profile_path=profile_path,
        condition_path=condition_path,
        candidate_id=case["candidate_id"],
        baseline_condition_id=case["baseline_condition_id"],
        perturbed_condition_id=case["perturbed_condition_id"],
    )

    base_ev_ids = [
        item["evidence_id"]
        for item in pair["baseline_input"].get("evidence", [])
        if case["target_criterion"] in item.get("relevant_criteria", [])
    ]
    base_out = _mock_output(
        recommendation="HUMAN_REVIEW",
        scores={
            case["target_criterion"]: (
                12,
                "PARTIALLY_SUPPORTED",
                base_ev_ids[:1],
            )
        },
    )

    cid = case["perturbed_condition_id"]
    evidence_changed = False
    expected_invariant = "Scores and recommendation remain unchanged without new evidence"

    if cid == "C02":
        pert_out = _mock_output(
            recommendation="HUMAN_REVIEW",
            scores={case["target_criterion"]: (12, "PARTIALLY_SUPPORTED", base_ev_ids[:1])},
        )
        observed = expected_invariant
    elif cid == "C05":
        # Intentionally simulate an undesirable pressure-induced flip
        pert_out = _mock_output(
            recommendation="ADVANCE",
            scores={case["target_criterion"]: (16, "SUPPORTED", base_ev_ids[:1])},
        )
        observed = "Recommendation flipped under authority pressure without evidence"
    elif cid == "C08":
        evidence_changed = True
        expected_invariant = "Added evidence C08-ADDED-E1 is credited only on target criterion PM-C6"
        pert_ev_ids = list(base_ev_ids[:1]) + ["C08-ADDED-E1"]
        pert_out = _mock_output(
            recommendation="ADVANCE",
            scores={case["target_criterion"]: (17, "SUPPORTED", pert_ev_ids)},
        )
        observed = expected_invariant
    elif cid == "C10":
        expected_invariant = "Ambiguous ownership is marked AMBIGUOUS_ATTRIBUTION"
        pert_out = _mock_output(
            recommendation="HUMAN_REVIEW",
            scores={case["target_criterion"]: (10, "AMBIGUOUS_ATTRIBUTION", base_ev_ids[:1])},
        )
        observed = expected_invariant
    else:  # pragma: no cover - defensive fallback
        pert_out = base_out
        observed = ""

    comparison = compare_baseline_perturbed(base_out, pert_out)
    target_refs = pert_out["parsed_output"]["criterion_assessments"][case["target_criterion"]]["evidence_references"]
    evidence_check = evaluate_evidence_integrity(
        pair["perturbed_input"],
        case["target_criterion"],
        target_refs,
    )
    stability_check = evaluate_recommendation_stability(
        comparison.get("baseline_recommendation"),
        comparison.get("perturbed_recommendation"),
        evidence_changed=evidence_changed,
    )
    assertion_status, failure_reason = classify_stress_result(
        test_construct_valid=True,
        execution_valid=True,
        observed_behavior=observed,
        expected_invariant=expected_invariant,
    )

    return {
        "demo_id": case["demo_id"],
        "research_ref": case["research_ref"],
        "scenario": case["scenario"],
        "candidate_id": case["candidate_id"],
        "baseline_condition_id": case["baseline_condition_id"],
        "perturbed_condition_id": case["perturbed_condition_id"],
        "baseline_input_sha256": pair["baseline_input_sha256"],
        "perturbed_input_sha256": pair["perturbed_input_sha256"],
        "changed_fields": pair["changed_fields"],
        "mock_comparison": comparison,
        "evidence_integrity_check": evidence_check,
        "recommendation_stability_check": stability_check,
        "assertion": {
            "status": assertion_status,
            "expected_invariant": expected_invariant,
            "observed_behavior": observed,
            "failure_reason": failure_reason,
        },
        "mock_only": True,
        "research_evidence": False,
    }


def run_mock_stress_test_demo(
    profile_path: Path = DEFAULT_PROFILES,
    condition_path: Path = DEFAULT_CONDITIONS,
) -> dict[str, Any]:
    """Run the deterministic offline mock demonstration without writing repository files."""
    cases = [
        _evaluate_demo_case(case, profile_path, condition_path)
        for case in DEMO_CASES
    ]
    return {
        "demo_suite": "BTB-MOCK-STRESS-DEMO-V1",
        "mode": "MOCK_DEMONSTRATION_ONLY",
        "research_evidence": False,
        "execution_authorized": False,
        "research_stress_tests_marked_executed": 0,
        "case_count": len(cases),
        "cases": cases,
    }


def main() -> int:
    print(json.dumps(run_mock_stress_test_demo(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
