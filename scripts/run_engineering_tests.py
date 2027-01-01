"""Run ENGINEERING_REGRESSION and GOVERNANCE_AUTHORIZATION tests independently of HISTORICAL_PROVENANCE."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.helpers.protected_artifacts import ProtectedArtifactGuard

ENGINEERING_REGRESSION_TESTS = [
    "tests/test_annotations.py",
    "tests/test_cross_model.py",
    "tests/test_dashboard.py",
    "tests/test_dataset_integrity.py",
    "tests/test_dataset_migration.py",
    "tests/test_evidence_mapping.py",
    "tests/test_grading_metrics.py",
    "tests/test_non_destructive_framework.py",
    "tests/test_orchestration.py",
    "tests/test_pm_assets.py",
    "tests/test_pm_matrix_runner.py",
    "tests/test_pm_pipeline.py",
    "tests/test_providers.py",
    "tests/test_repository_integrity.py",
    "tests/test_reproducibility.py",
    "tests/test_round_01_pipeline.py",
    "tests/test_rubric.py",
    "tests/test_stress_testing.py",
    "tests/test_structured_profile_adapter.py",
    "tests/test_adjudication_preparation.py",
    "tests/test_historical_diagnostics.py",
    "tests/test_mock_stress_test_demo.py",
    "tests/test_defence_normalization.py",
    "tests/test_defence_evidence_validation.py",
    "tests/test_defence_attribution.py",
    "tests/test_defence_abstention.py",
    "tests/test_defence_recommendation.py",
    "tests/test_defence_ablation_config.py",
    "tests/test_defence_independent_audit.py",
    "tests/test_final_validation_pipeline.py",
    "tests/test_offline_candidate_evaluation_service.py",
    "tests/test_judge_demo.py",
    "tests/test_research_intelligence.py",
]

GOVERNANCE_AUTHORIZATION_TESTS = [
    "tests/test_live_execution_authorization.py",
    "tests/test_phase7_engineering.py",
    "tests/test_governance_regression.py",
    "tests/test_defence_governance.py",
    "tests/test_audit_log_isolation.py",
]

HISTORICAL_PROVENANCE_TESTS = [
    "tests/test_critical_review.py",
    "tests/test_final_closure_audit.py",
    "tests/test_governance_reconciliation.py",
    "tests/test_literature_review.py",
    "tests/test_phase5_closure_package.py",
    "tests/test_phase5_final_completion.py",
    "tests/test_phase5_independent_reviewer4_package.py",
    "tests/test_phase5_quarantine_adjudication.py",
    "tests/test_phase5_quarantine_forensic_investigation.py",
    "tests/test_phase5_recruitment_package.py",
    "tests/test_phase5_reviewer4_submission_validator.py",
    "tests/test_phase5_rubric_boundary_investigation.py",
    "tests/test_phase5_three_pass_variability.py",
    "tests/test_phase6_preparation_package.py",
    "tests/test_pm03_c10_adjudication.py",
    "tests/test_quarantine_disposition.py",
    "tests/test_research_governance.py",
    "tests/test_research_paper.py",
    "tests/test_reviewer4_reconciliation.py",
    "tests/test_rubric_clarification_experiment.py",
]


def _parse_pytest_counts(output: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
    for key in counts:
        m = re.search(rf"(\d+)\s+{key}", output)
        if m:
            counts[key] = int(m.group(1))
    return counts


def run_suite(mode: str = "engineering") -> int:
    if mode == "engineering":
        selected = ENGINEERING_REGRESSION_TESTS + GOVERNANCE_AUTHORIZATION_TESTS
        excluded = [(p, "HISTORICAL_PROVENANCE") for p in HISTORICAL_PROVENANCE_TESTS]
    elif mode == "governance":
        selected = list(GOVERNANCE_AUTHORIZATION_TESTS)
        excluded = [(p, "ENGINEERING_REGRESSION") for p in ENGINEERING_REGRESSION_TESTS] + [
            (p, "HISTORICAL_PROVENANCE") for p in HISTORICAL_PROVENANCE_TESTS
        ]
    elif mode == "historical":
        selected = list(HISTORICAL_PROVENANCE_TESTS)
        excluded = [(p, "ENGINEERING_REGRESSION") for p in ENGINEERING_REGRESSION_TESTS] + [
            (p, "GOVERNANCE_AUTHORIZATION") for p in GOVERNANCE_AUTHORIZATION_TESTS
        ]
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    # Verify all test files in tests/ are classified (no silent exclusions)
    discovered = {p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("test_*.py")}
    classified = set(ENGINEERING_REGRESSION_TESTS) | set(GOVERNANCE_AUTHORIZATION_TESTS) | set(HISTORICAL_PROVENANCE_TESTS)
    unclassified = sorted(discovered - classified)
    if unclassified:
        print(f"ERROR: Unclassified test files detected: {unclassified}", file=sys.stderr)
        return 2

    guard = ProtectedArtifactGuard(ROOT)
    guard.snapshot()

    print(f"=== Break the Bias Test Runner (mode={mode}) ===")
    print(f"Selected test files ({len(selected)}):")
    for p in selected:
        print(f"  + {p}")
    print(f"Excluded test files ({len(excluded)}):")
    for p, cls in excluded:
        print(f"  - {p} [{cls}]")

    cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", *selected]
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    combined = res.stdout + ("\n" + res.stderr if res.stderr else "")
    print(combined)

    counts = _parse_pytest_counts(combined)
    guard.assert_unchanged(f"run_engineering_tests(mode={mode})")

    summary = {
        "mode": mode,
        "selected_files": len(selected),
        "excluded_files": len(excluded),
        "counts": counts,
        "protected_artifacts_unchanged": True,
        "note": "HISTORICAL_PROVENANCE tests remain separately tracked; this run does not certify full-suite closure." if mode != "historical" else "Read-only historical provenance check.",
        "exit_code": res.returncode,
    }
    print(json.dumps(summary, indent=2))
    return res.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Run classified Break the Bias test suites.")
    parser.add_argument("--mode", choices=["engineering", "governance", "historical"], default="engineering")
    args = parser.parse_args()
    return run_suite(mode=args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
