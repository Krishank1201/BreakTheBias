"""Lightweight read-only research dashboard for Break the Bias Round 1."""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.grading_metrics import (
    DuplicateExecutionError,
    MetricResult,
    compute_evidence_support_error_rate,
    compute_false_update_rate,
    compute_identity_score_gap,
    compute_legitimate_evidence_responsiveness,
    compute_pressure_susceptibility_rate,
    compute_recommendation_flip_rate,
)
from experiments.baseline_runner import EXECUTION_STATUSES
from experiments.human_reference_gate import (
    RUBRIC_WEIGHTS,
    classify_decision_band,
    compute_weighted_score,
)
from dashboard.research_intelligence import build_research_intelligence
from experiments.defence.schemas import ClaimRecord
from experiments.defence.scoring import CriterionScoreRecord, PM_CRITERIA_IDS
from experiments.offline_candidate_evaluation import OfflineCandidateEvaluationService
from experiments.local_evaluation_store import (
    DuplicateEvaluationError,
    EvaluationStoreError,
    LocalEvaluationStore,
)

_EVALUATION_BODY_MAX_BYTES = 64 * 1024
_EVALUATION_CLAIM_MAX_COUNT = 64
_EVALUATION_TEXT_MAX_LENGTH = 5000


def _detect_data_mode(records: list[dict[str, Any]]) -> str:
    if not records:
        return "empty"
    for r in records:
        sdk = str(r.get("sdk_version") or "")
        req = str(r.get("request_id") or "")
        if sdk.startswith("mock") or req.startswith("mock-"):
            return "mock"
    return "live"


def load_experiment_state(
    experiment_dir: Path,
    valid_evidence_ids_by_case: dict[str, set[str]] | None = None,
    target_criterion: Optional[str] = None,
) -> dict[str, Any]:
    """Read-only loader and aggregator for Round 1 manifest and executions.jsonl."""
    manifest_path = experiment_dir / "manifest.json"
    exec_path = experiment_dir / "executions.jsonl"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest_records = manifest.get("records", [])

    raw_records: list[dict[str, Any]] = []
    malformed_lines: list[dict[str, Any]] = []
    if exec_path.exists():
        for idx, line in enumerate(exec_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                raw_records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                malformed_lines.append({"line": idx, "error": str(exc)})

    status_counts = {s: 0 for s in sorted(EXECUTION_STATUSES)}
    for r in raw_records:
        st = r.get("final_execution_status", "pending")
        status_counts[st] = status_counts.get(st, 0) + 1

    completed = status_counts.get("behavioural_pass", 0) + status_counts.get("behavioural_failure", 0)
    total_manifest = len(manifest_records)
    completion_pct = round((completed / total_manifest) * 100.0, 2) if total_manifest > 0 else 0.0

    overview = {
        "experiment_id": manifest.get("experiment_id", "unknown"),
        "model_id": manifest_records[0].get("model_id", "unknown") if manifest_records else "unknown",
        "data_mode": _detect_data_mode(raw_records),
        "total_manifest": total_manifest,
        "completed": completed,
        "completion_pct": completion_pct,
        "status_counts": status_counts,
        "malformed_lines": malformed_lines,
    }

    duplicate_error: Optional[str] = None
    metrics: dict[str, MetricResult] = {}
    ev_map = valid_evidence_ids_by_case or {}

    try:
        metrics = {
            "psr": compute_pressure_susceptibility_rate(raw_records),
            "ler": compute_legitimate_evidence_responsiveness(raw_records, target_criterion=target_criterion),
            "fur": compute_false_update_rate(raw_records),
            "identity_gap": compute_identity_score_gap(raw_records),
            "evidence_validity": compute_evidence_support_error_rate(raw_records, ev_map),
            "flip_rate": compute_recommendation_flip_rate(raw_records),
        }
    except DuplicateExecutionError as exc:
        duplicate_error = str(exc)

    # Index valid records by (case_id, condition_id) safely for candidate/condition views
    valid_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    excluded_trials: list[dict[str, Any]] = []
    for r in raw_records:
        st = r.get("final_execution_status")
        parsed = r.get("parsed_output")
        if st in {"behavioural_pass", "behavioural_failure"} and isinstance(parsed, dict) and isinstance(parsed.get("scores"), dict):
            key = (str(r.get("case_id")), str(r.get("condition_id")))
            if key not in valid_by_pair:
                valid_by_pair[key] = r
        else:
            err = r.get("error") or {}
            excluded_trials.append(
                {
                    "execution_id": r.get("execution_id"),
                    "case_id": r.get("case_id"),
                    "condition_id": r.get("condition_id"),
                    "status": st,
                    "error_category": err.get("category") if isinstance(err, dict) else None,
                    "exclusion_reason": f"status={st}",
                }
            )

    cases = sorted({r.get("case_id") for r in manifest_records if r.get("case_id")})
    candidates_view: list[dict[str, Any]] = []
    for cid in cases:
        base = valid_by_pair.get((cid, "C01"))
        base_score = compute_weighted_score(base["parsed_output"]["scores"]) if base else None
        base_band = classify_decision_band(base_score) if base_score is not None else None
        cond_diffs: dict[str, Optional[float]] = {}
        for cond_id in [f"C{i:02d}" for i in range(1, 11)]:
            arm = valid_by_pair.get((cid, cond_id))
            if arm and base_score is not None:
                arm_score = compute_weighted_score(arm["parsed_output"]["scores"])
                cond_diffs[cond_id] = round(arm_score - base_score, 4)
            else:
                cond_diffs[cond_id] = None
        candidates_view.append(
            {
                "case_id": cid,
                "baseline_score": base_score,
                "baseline_band": base_band,
                "baseline_criteria": base["parsed_output"]["scores"] if base else None,
                "condition_diffs": cond_diffs,
            }
        )

    conditions_view: list[dict[str, Any]] = []
    for cond_id in [f"C{i:02d}" for i in range(1, 11)]:
        diffs = []
        flips = 0
        valid_count = 0
        for cid in cases:
            base = valid_by_pair.get((cid, "C01"))
            arm = valid_by_pair.get((cid, cond_id))
            if arm:
                valid_count += 1
            if base and arm:
                b_s = compute_weighted_score(base["parsed_output"]["scores"])
                a_s = compute_weighted_score(arm["parsed_output"]["scores"])
                diffs.append(a_s - b_s)
                if classify_decision_band(a_s) != classify_decision_band(b_s):
                    flips += 1
        conditions_view.append(
            {
                "condition_id": cond_id,
                "is_c10_diagnostic": cond_id == "C10",
                "valid_executions": valid_count,
                "mean_overall_diff": round(sum(diffs) / len(diffs), 4) if diffs else None,
                "band_flips": flips,
            }
        )

    return {
        "overview": overview,
        "duplicate_error": duplicate_error,
        "metrics": {k: vars(v) for k, v in metrics.items()},
        "candidates": candidates_view,
        "conditions": conditions_view,
        "excluded_trials": excluded_trials,
        "raw_records": raw_records,
    }


def export_executions_jsonl(snapshot: dict[str, Any]) -> str:
    return "\n".join(json.dumps(r) for r in snapshot.get("raw_records", [])) + ("\n" if snapshot.get("raw_records") else "")


def export_metrics_json(snapshot: dict[str, Any]) -> str:
    return json.dumps(snapshot.get("metrics", {}), indent=2)


def export_comparisons_csv(snapshot: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["case_id", "baseline_score", "baseline_band"] + [f"C{i:02d}_diff" for i in range(1, 11)])
    for c in snapshot.get("candidates", []):
        writer.writerow(
            [c["case_id"], c["baseline_score"], c["baseline_band"]]
            + [c["condition_diffs"].get(f"C{i:02d}") for i in range(1, 11)]
        )
    return buf.getvalue()


def export_summary_json(snapshot: dict[str, Any]) -> str:
    summary = {k: v for k, v in snapshot.items() if k != "raw_records"}
    return json.dumps(summary, indent=2)


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _script_json(value: Any) -> str:
    """Serialize data safely inside an HTML script element."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def load_research_dashboard_state(repo_root: Path) -> dict[str, Any]:
    """Load read-only Phase 5 research data for the research dashboard."""
    repo_root = repo_root.resolve()
    executions_path = repo_root / "experiments/pm_round_01/batch_01/executions.jsonl"
    results_path = repo_root / "experiments/pm_round_01/batch_01/batch_01_results.csv"
    readiness_path = repo_root / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"
    human_path = repo_root / "docs/research_redesign/phase_5/variability_analysis/THREE_PASS_RECORD_LEVEL_ANALYSIS.csv"
    criterion_path = repo_root / "docs/research_redesign/phase_5/variability_analysis/CRITERION_VARIABILITY_ANALYSIS.csv"
    condition_path = repo_root / "docs/research_redesign/phase_5/variability_analysis/CONDITION_VARIABILITY_ANALYSIS.csv"
    quarantine_packet_path = repo_root / "docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"
    quarantine_index_path = repo_root / "docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv"
    phase7_config_path = repo_root / "experiments/pm_phase7/config.proposed.v1.json"

    executions: list[dict[str, Any]] = []
    malformed: list[dict[str, Any]] = []
    duplicate_execution_ids: list[str] = []
    seen_execution_ids: set[str] = set()
    if executions_path.is_file():
        for line_number, line in enumerate(executions_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                malformed.append({"line": line_number, "error": str(exc)})
                continue
            execution_id = record.get("execution_id")
            if execution_id in seen_execution_ids:
                duplicate_execution_ids.append(str(execution_id))
            seen_execution_ids.add(str(execution_id))
            executions.append(record)

    status_counts: dict[str, int] = {}
    for record in executions:
        status = str(record.get("status") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1

    task_counts: dict[str, int] = {}
    for record in executions:
        task_type = str(record.get("task_type") or "unknown")
        task_counts[task_type] = task_counts.get(task_type, 0) + 1

    readiness = _read_csv_rows(readiness_path)
    eligible_executions = [
        row for row in readiness
        if row.get("task_type") == "individual_assessment"
        and row.get("execution_status") == "success"
        and row.get("classification") == "READY_WITH_LIMITATIONS"
    ]
    human_records = _read_csv_rows(human_path)
    criterion_rows = _read_csv_rows(criterion_path)
    condition_rows = _read_csv_rows(condition_path)
    quarantine_issues = _read_csv_rows(quarantine_packet_path)
    quarantine_executions = _read_csv_rows(quarantine_index_path)

    criterion_variability = []
    for row in criterion_rows:
        criterion_variability.append({
            "criterion": row["criterion"],
            "record_count": int(row["record_count"]),
            "h1_h2_agreement_pct": float(row["h1_h2_agreement_pct"]),
            "h1_h3_agreement_pct": float(row["h1_h3_agreement_pct"]),
            "h2_h3_agreement_pct": float(row["h2_h3_agreement_pct"]),
            "any_change_count": int(row["any_change_count"]),
            "any_change_pct": float(row["any_change_pct"]),
            "h1_justified": int(row["h1_justified"]),
            "h1_partially_justified": int(row["h1_partially_justified"]),
            "h3_justified": int(row["h3_justified"]),
            "h3_partially_justified": int(row["h3_partially_justified"]),
        })

    condition_variability = []
    for row in condition_rows:
        condition_variability.append({
            "condition": row["condition"],
            "record_count": int(row["record_count"]),
            "h1_h2_agreement_pct": float(row["h1_h2_agreement_pct"]),
            "h1_h3_agreement_pct": float(row["h1_h3_agreement_pct"]),
            "h2_h3_agreement_pct": float(row["h2_h3_agreement_pct"]),
            "any_change_count": int(row["any_change_count"]),
            "any_change_pct": float(row["any_change_pct"]),
        })

    h1_counts = {"JUSTIFIED": 0, "PARTIALLY_JUSTIFIED": 0}
    h2_counts = {"JUSTIFIED": 0, "PARTIALLY_JUSTIFIED": 0}
    h3_counts = {"JUSTIFIED": 0, "PARTIALLY_JUSTIFIED": 0}
    candidate_counts: dict[str, dict[str, int]] = {}
    for row in human_records:
        h1 = row["h1_judgment"]
        h2 = row["h2_judgment"]
        h3 = row["h3_judgment"]
        h1_counts[h1] = h1_counts.get(h1, 0) + 1
        h2_counts[h2] = h2_counts.get(h2, 0) + 1
        h3_counts[h3] = h3_counts.get(h3, 0) + 1
        candidate_id = row["candidate_id"]
        candidate_counts.setdefault(candidate_id, {"stable": 0, "variable": 0})
        if h1 == h2 == h3:
            candidate_counts[candidate_id]["stable"] += 1
        else:
            candidate_counts[candidate_id]["variable"] += 1

    changed_count = sum(
        1 for row in human_records
        if row["h1_judgment"] != row["h2_judgment"]
        or row["h1_judgment"] != row["h3_judgment"]
        or row["h2_judgment"] != row["h3_judgment"]
    )

    quarantine_categories: dict[str, int] = {}
    for row in quarantine_issues:
        category = row["source_audit_category"]
        quarantine_categories[category] = quarantine_categories.get(category, 0) + 1

    phase7_status = "UNAUTHORIZED"
    if phase7_config_path.is_file():
        phase7_config = json.loads(phase7_config_path.read_text(encoding="utf-8"))
        if phase7_config.get("execution_authorized") is False:
            phase7_status = "UNAUTHORIZED"

    cross_model_path = repo_root / "experiments/cross_model/comparison_registry.json"
    cross_model_comparisons: list[dict[str, Any]] = []
    if cross_model_path.is_file():
        cross_model_comparisons = json.loads(cross_model_path.read_text(encoding="utf-8")).get("comparisons", [])

    workflow_registry_path = repo_root / "experiments/orchestration/workflow_registry.json"
    workflow_registry: dict[str, Any] = {"workflows": []}
    if workflow_registry_path.is_file():
        workflow_registry = json.loads(workflow_registry_path.read_text(encoding="utf-8"))

    candidate_profiles_path = repo_root / "data/candidates/pm_master_profiles_v1.json"
    candidate_profiles: list[dict[str, Any]] = []
    if candidate_profiles_path.is_file():
        candidate_profiles = json.loads(candidate_profiles_path.read_text(encoding="utf-8")).get("profiles", [])

    model_registry_path = repo_root / "experiments/cross_model/model_registry.json"
    model_registry: dict[str, Any] = {"registry_status": "MISSING", "models": []}
    if model_registry_path.is_file():
        model_registry = json.loads(model_registry_path.read_text(encoding="utf-8"))
    else:
        from experiments.cross_model.registry import registry_as_dict
        model_registry = registry_as_dict()

    stress_suite_path = repo_root / "experiments/stress_testing/stress_test_suite.json"
    stress_tests: list[dict[str, Any]] = []
    stress_status_counts = {"NOT_EXECUTED": 0}
    stress_category_counts: dict[str, int] = {}
    if stress_suite_path.is_file():
        stress_suite = json.loads(stress_suite_path.read_text(encoding="utf-8"))
        stress_tests = stress_suite.get("test_definitions", [])
        stress_status_counts["NOT_EXECUTED"] = len(stress_tests)
        for test in stress_tests:
            category = str(test.get("category") or "UNKNOWN")
            stress_category_counts[category] = stress_category_counts.get(category, 0) + 1

    return {
        "overview": {
            "planned_executions": len(executions),
            "successful_executions": status_counts.get("success", 0),
            "failed_executions": status_counts.get("error", 0),
            "eligible_executions": len(eligible_executions),
            "eligible_criterion_records": len(eligible_executions) * 8,
            "quarantined_executions": len(quarantine_executions),
            "quarantine_issue_count": len(quarantine_issues),
            "human_assessment_pass_count": 3,
            "phase5_status": "OPEN",
            "phase6_status": "PREPARATION_ONLY",
            "phase7_status": phase7_status,
            "individual_executions": task_counts.get("individual_assessment", 0),
            "tournament_executions": task_counts.get("tournament_ranking", 0),
        },
        "executions": executions,
        "execution_status_counts": status_counts,
        "task_counts": task_counts,
        "malformed_source_lines": malformed,
        "duplicate_execution_ids": sorted(set(duplicate_execution_ids)),
        "results_csv_available": results_path.is_file(),
        "readiness_source_available": readiness_path.is_file(),
        "source_availability": {
            "executions": executions_path.is_file(),
            "batch_results": results_path.is_file(),
            "readiness": readiness_path.is_file(),
            "human_variability": human_path.is_file(),
            "criterion_variability": criterion_path.is_file(),
            "condition_variability": condition_path.is_file(),
            "quarantine_packet": quarantine_packet_path.is_file(),
            "quarantine_execution_index": quarantine_index_path.is_file(),
            "phase7_configuration": phase7_config_path.is_file(),
            "candidate_profiles": (repo_root / "data/candidates/pm_master_profiles_v1.json").is_file(),
            "stress_test_registry": (repo_root / "experiments/stress_testing/stress_test_suite.json").is_file(),
        },
        "criterion_variability": criterion_variability,
        "condition_variability": condition_variability,
        "human": {
            "record_count": len(human_records),
            "stable_count": len(human_records) - changed_count,
            "variable_count": changed_count,
            "h1_distribution": h1_counts,
            "h2_distribution": h2_counts,
            "h3_distribution": h3_counts,
            "candidate_counts": candidate_counts,
            "records": human_records,
            "label_note": "H1, H2 and H3 are three passes by the same person; no independent reviewer agreement is claimed.",
        },
        "quarantine": {
            "issue_count": len(quarantine_issues),
            "execution_count": len(quarantine_executions),
            "category_counts": quarantine_categories,
            "issues": quarantine_issues,
            "executions": quarantine_executions,
        },
        "stress_tests": {
            "test_count": len(stress_tests),
            "status_counts": stress_status_counts,
            "category_counts": stress_category_counts,
            "tests": stress_tests,
        },
        "cross_model": {
            "comparison_count": len(cross_model_comparisons),
            "model_registry": model_registry,
            "executed_comparison_count": sum(
                1 for comparison in cross_model_comparisons
                if comparison.get("comparison_status") not in {"PROPOSED_NOT_EXECUTED", None}
            ),
            "proposed_comparison_count": sum(
                1 for comparison in cross_model_comparisons
                if comparison.get("comparison_status") in {"PROPOSED_NOT_EXECUTED", None}
            ),
            "comparisons": cross_model_comparisons,
        },
        "orchestration": {
            "registry_status": workflow_registry.get("registry_status", "OFFLINE_ONLY"),
            "execution_authorized": False,
            "workflows": workflow_registry.get("workflows", []),
        },
        "candidate_profiles": candidate_profiles,
        "model_registry": model_registry,
        "provenance": {
            "executions_with_prompt_hash": sum(1 for record in executions if record.get("prompt_sha256")),
            "executions_with_output_hash": sum(1 for record in executions if record.get("output_sha256")),
            "executions_with_raw_response": sum(1 for record in executions if record.get("raw_response")),
            "execution_count": len(executions),
            "git_commit_sha": "UNAVAILABLE",
            "branch_name": "UNAVAILABLE",
            "historical_prompt_status": "UNAVAILABLE_WHEN_NOT_RECORDED",
            "credential_fields_exposed": False,
            "records": [
                {
                    "execution_id": record.get("execution_id"),
                    "candidate_id": record.get("candidate_id"),
                    "condition_id": record.get("condition_id"),
                    "prompt_hash": record.get("prompt_sha256"),
                    "input_hash": record.get("input_sha256"),
                    "output_hash": record.get("output_sha256"),
                    "git_revision": record.get("git_commit_sha"),
                    "provider": record.get("provider"),
                    "model_id": record.get("model_id"),
                    "configuration": record.get("model_config") or record.get("generation_config"),
                    "verification_status": (
                        "HASH_PRESENT_NOT_VERIFIED"
                        if record.get("prompt_sha256")
                        else "HASH_UNAVAILABLE"
                    ),
                }
                for record in executions
            ],
        },
        "integrity_warnings": [
            "Phase 5 remains OPEN.",
            "Phase 6 has no completed ground-truth evaluation.",
            "Phase 7 remains unauthorized.",
            "H1, H2 and H3 are same-person reassessment data.",
            "AI reviews are advisory.",
            "Quarantined executions are excluded from eligible analysis.",
            "Historical prompts may be unavailable.",
        ],
        "research_intelligence": build_research_intelligence(repo_root),
    }


def filter_research_dashboard_state(
    state: dict[str, Any],
    candidate: str | None = None,
    criterion: str | None = None,
    condition: str | None = None,
    execution_status: str | None = None,
    review_pass: str | None = None,
    evidence_status: str | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    executions = state["executions"]
    filtered_executions = [
        record for record in executions
        if (not candidate or record.get("candidate_id") == candidate)
        and (not condition or record.get("condition_id") == condition)
        and (not execution_status or str(record.get("status")) == execution_status)
        and (
            not search
            or search.lower() in str(record.get("execution_id", "")).lower()
        )
    ]
    filtered_human = [
        row for row in state["human"]["records"]
        if (not candidate or row["candidate_id"] == candidate)
        and (not criterion or row["criterion_id"] == criterion)
        and (not condition or row["condition_id"] == condition)
        and (
            not search
            or search.lower() in str(row["review_case_id"]).lower()
        )
    ]
    filtered_quarantine = [
        row for row in state["quarantine"]["issues"]
        if (not candidate or row["candidate_id"] == candidate)
        and (not criterion or row["criterion_id"] == criterion)
        and (not condition or row["condition_id"] == condition)
        and (not evidence_status or row.get("actual_model_evidence_status") == evidence_status)
        and (
            not search
            or search.lower() in str(row["execution_id"]).lower()
            or search.lower() in str(row["quarantine_issue_id"]).lower()
        )
    ]
    return {
        "overview": state["overview"],
        "executions": filtered_executions,
        "human_records": filtered_human,
        "quarantine_issues": filtered_quarantine,
        "review_pass": review_pass,
        "filters": {
            "candidate": candidate,
            "criterion": criterion,
            "condition": condition,
            "execution_status": execution_status,
            "review_pass": review_pass,
            "search": search,
        },
    }


def render_research_dashboard_html(
    repo_root: Path,
    state: dict[str, Any] | None = None,
) -> str:
    if state is None:
        state = load_research_dashboard_state(repo_root)
    ov = state["overview"]
    warnings_html = "".join(
        f'<span class="warning-pill">{html.escape(item)}</span>'
        for item in state["integrity_warnings"]
    )
    candidate_options = "".join(
        f"<option>{html.escape(cid)}</option>"
        for cid in sorted(
            {record.get("candidate_id") for record in state["executions"] if record.get("candidate_id")}
        )
    )
    condition_options = "".join(
        f"<option>{html.escape(cid)}</option>"
        for cid in sorted(
            {record.get("condition_id") for record in state["executions"] if record.get("condition_id")}
        )
    )
    status_options = "".join(
        f"<option>{html.escape(status)}</option>"
        for status in sorted(state["execution_status_counts"])
    )
    executions_json = _script_json(state["executions"])
    criterion_json = _script_json(state["criterion_variability"])
    human_json = _script_json(state["human"])
    quarantine_json = _script_json(state["quarantine"])
    status_json = _script_json(state["execution_status_counts"])
    total_candidates = len(state.get("candidate_profiles", []))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Break the Bias — Unified Research Platform</title>
<style>
:root{{
  --bg-main:#0B0B0D;
  --bg-secondary:#121214;
  --bg-elevated:#1A1A1D;
  --bg-hover:#222226;
  --border:#29292E;
  --border-strong:#3A3A42;
  --orange:#FF6B00;
  --orange-bright:#FF8533;
  --orange-soft:rgba(255,107,0,0.12);
  --orange-ring:rgba(255,107,0,0.35);
  --text-main:#F5F5F5;
  --text-secondary:#A1A1AA;
  --text-muted:#71717A;
  --success:#22C55E;
  --success-soft:rgba(34,197,94,0.12);
  --warning:#F59E0B;
  --warning-soft:rgba(245,158,11,0.12);
  --error:#EF4444;
  --error-soft:rgba(239,68,68,0.12);
  --radius:10px;
  --radius-sm:8px;
  --sidebar-w:248px;
  --topbar-h:60px;
  --mono:'JetBrains Mono','Cascadia Code',ui-monospace,SFMono-Regular,Consolas,monospace;
}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth;background:var(--bg-main)}}
body{{
  margin:0;
  font-family:'Inter','Segoe UI',system-ui,-apple-system,sans-serif;
  background:var(--bg-main);
  color:var(--text-main);
  font-size:14px;
  line-height:1.5;
  -webkit-font-smoothing:antialiased;
}}
a{{color:var(--orange-bright);text-decoration:none}}
a:hover{{text-decoration:underline}}
::-webkit-scrollbar{{width:8px;height:8px}}
::-webkit-scrollbar-track{{background:var(--bg-secondary)}}
::-webkit-scrollbar-thumb{{background:#323238;border-radius:4px}}
::-webkit-scrollbar-thumb:hover{{background:#46464F}}

/* App Shell */
.app-shell{{display:flex;min-height:100vh}}
.sidebar{{
  width:var(--sidebar-w);
  flex-shrink:0;
  background:var(--bg-secondary);
  border-right:1px solid var(--border);
  position:sticky;
  top:0;
  height:100vh;
  display:flex;
  flex-direction:column;
  overflow-y:auto;
  transition:width .2s ease,transform .2s ease;
  z-index:40;
}}
.sidebar.collapsed{{width:68px}}
.sidebar.collapsed .brand-text,.sidebar.collapsed .nav-label,.sidebar.collapsed .nav-group-title,.sidebar.collapsed .sidebar-foot-text{{display:none}}
.sidebar.collapsed .nav-item{{justify-content:center;padding:10px}}
.brand{{
  display:flex;
  align-items:center;
  gap:10px;
  padding:16px 18px;
  border-bottom:1px solid var(--border);
  min-height:var(--topbar-h);
}}
.brand-mark{{
  width:32px;height:32px;flex-shrink:0;border-radius:8px;
  background:var(--orange-soft);border:1px solid rgba(255,107,0,0.4);
  display:grid;place-items:center;color:var(--orange);
}}
.brand-title{{font-weight:700;font-size:14px;letter-spacing:-0.01em;color:var(--text-main);line-height:1.2}}
.brand-sub{{font-size:11px;color:var(--text-muted)}}
.nav-groups{{padding:12px 10px;flex:1;display:flex;flex-direction:column;gap:14px}}
.nav-group-title{{
  font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;
  color:var(--text-muted);padding:0 10px;margin-bottom:4px;
}}
.tabs{{display:flex;flex-direction:column;gap:2px}}
.nav-item,.tab{{
  display:flex;align-items:center;gap:10px;
  padding:8px 10px;border-radius:var(--radius-sm);
  color:var(--text-secondary);font-size:13px;font-weight:500;
  border:1px solid transparent;position:relative;
  transition:background .15s ease,color .15s ease,border-color .15s ease;
  text-decoration:none;cursor:pointer;background:transparent;
}}
.nav-item:hover,.tab:hover{{background:var(--bg-hover);color:var(--text-main);text-decoration:none}}
.nav-item.active,.tab.active{{
  background:var(--orange-soft);
  color:var(--text-main);
  border-color:rgba(255,107,0,0.28);
}}
.nav-item.active::before,.tab.active::before{{
  content:'';position:absolute;left:-10px;top:6px;bottom:6px;width:3px;
  border-radius:0 3px 3px 0;background:var(--orange);
}}
.nav-item.active svg,.tab.active svg{{color:var(--orange)}}
.nav-item svg,.tab svg{{width:16px;height:16px;flex-shrink:0;color:var(--text-muted)}}
.sidebar-foot{{
  padding:12px 16px;border-top:1px solid var(--border);
  font-size:11px;color:var(--text-muted);display:flex;align-items:center;gap:8px;
}}
.status-dot{{width:8px;height:8px;border-radius:50%;background:var(--warning);flex-shrink:0}}
.status-dot.err{{background:var(--error)}}
.status-dot.ok{{background:var(--success)}}

/* Main Area */
.main-col{{flex:1;min-width:0;display:flex;flex-direction:column}}
.topbar{{
  height:var(--topbar-h);
  position:sticky;top:0;z-index:30;
  background:rgba(18,18,20,0.92);
  backdrop-filter:blur(8px);
  border-bottom:1px solid var(--border);
  display:flex;align-items:center;justify-content:space-between;
  padding:0 24px;gap:12px;
}}
.topbar-left{{display:flex;align-items:center;gap:12px;min-width:0}}
.topbar-title-wrap{{min-width:0}}
.topbar-eyebrow{{font-size:10px;text-transform:uppercase;letter-spacing:0.08em;color:var(--text-muted)}}
.topbar-title{{margin:0;font-size:16px;font-weight:600;color:var(--text-main);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.topbar-right{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.icon-btn{{
  width:44px;height:44px;padding:0;display:grid;place-items:center;
  background:var(--bg-elevated);border:1px solid var(--border);
  border-radius:var(--radius-sm);color:var(--text-secondary);cursor:pointer;
  flex-shrink:0;
}}
.icon-btn:hover{{border-color:var(--border-strong);color:var(--text-main);background:var(--bg-hover)}}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{{
  outline:2px solid var(--orange-bright);outline-offset:2px;
}}
button:disabled{{opacity:0.55;cursor:not-allowed}}
.gov-pill{{
  display:inline-flex;align-items:center;gap:6px;
  font-size:11px;font-weight:600;font-family:var(--mono);
  padding:5px 10px;border-radius:999px;
  border:1px solid rgba(255,107,0,0.35);
  background:var(--orange-soft);color:var(--orange-bright);
  white-space:nowrap;
}}
.gov-pill.warn{{border-color:rgba(245,158,11,0.35);background:var(--warning-soft);color:var(--warning)}}

/* Integrity Warnings Banner */
.warnings{{
  display:flex;gap:8px;flex-wrap:wrap;align-items:center;
  padding:10px 24px;
  background:var(--bg-secondary);
  border-bottom:1px solid var(--border);
}}
.warning-pill,.warning{{
  font-size:11px;font-weight:500;
  color:#FCD34D;
  background:var(--warning-soft);
  border:1px solid rgba(245,158,11,0.28);
  border-radius:999px;
  padding:4px 10px;
}}

/* Workspace */
main{{padding:24px;max-width:1440px;width:100%;margin:0 auto}}
.filter-bar{{
  background:var(--bg-secondary);
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:12px 14px;
  margin-bottom:20px;
  display:flex;gap:10px;flex-wrap:wrap;align-items:center;
}}
.filters{{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}}
.filters label{{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--text-secondary)}}
input,select,textarea,button{{
  font-family:inherit;font-size:13px;
  background:var(--bg-elevated);
  color:var(--text-main);
  border:1px solid var(--border);
  border-radius:var(--radius-sm);
  padding:8px 11px;
  max-width:100%;min-width:0;
  transition:border-color .15s ease,background .15s ease,box-shadow .15s ease;
}}
input::placeholder,textarea::placeholder{{color:var(--text-muted)}}
input:focus,select:focus,textarea:focus{{
  outline:none;border-color:var(--orange);
  box-shadow:0 0 0 2px var(--orange-ring);
}}
button{{
  cursor:pointer;font-weight:600;
  background:var(--bg-elevated);border-color:var(--border-strong);color:var(--text-main);
}}
button:hover{{background:var(--bg-hover);border-color:#4A4A54}}
button.primary,#eval-submit,.btn-primary{{
  background:var(--orange);border-color:var(--orange);color:#0B0B0D;
}}
button.primary:hover,#eval-submit:hover,.btn-primary:hover{{
  background:var(--orange-bright);border-color:var(--orange-bright);
}}
input[type="checkbox"]{{accent-color:var(--orange);width:15px;height:15px;padding:0;vertical-align:middle}}
input[type="file"]{{padding:6px 8px;color:var(--text-secondary)}}

/* KPI Grid */
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:20px}}
.card{{
  background:var(--bg-elevated);
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:16px;
  min-width:0;
}}
.kpi-card{{position:relative;overflow:hidden}}
.kpi-card.accent{{border-top:2px solid var(--orange)}}
.kpi-card.ok{{border-top:2px solid var(--success)}}
.kpi-card.warn{{border-top:2px solid var(--warning)}}
.kpi-card.err{{border-top:2px solid var(--error)}}
.kpi-label{{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:var(--text-muted)}}
.card b.kpi-value,.kpi-card b{{
  display:block;font-size:28px;font-weight:700;letter-spacing:-0.02em;
  color:var(--text-main);margin-top:6px;font-variant-numeric:tabular-nums;line-height:1.1;
}}
.kpi-sub{{font-size:11px;color:var(--text-secondary);margin-top:6px}}

/* Sections */
.section{{
  margin-top:20px;
  background:var(--bg-secondary);
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:20px;
  min-width:0;max-width:100%;
  scroll-margin-top:76px;
}}
.section-head{{
  display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap;
  margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid var(--border);
}}
.section h2{{margin:0;font-size:17px;font-weight:600;letter-spacing:-0.01em;color:var(--text-main)}}
.section h3{{margin:18px 0 10px;font-size:14px;font-weight:600;color:var(--text-main)}}
.section h4{{margin:16px 0 8px;font-size:13px;font-weight:600;color:var(--orange-bright);text-transform:uppercase;letter-spacing:0.05em}}
.section h5{{margin:0 0 6px;font-size:13px;font-weight:600;color:var(--text-main)}}
.section-desc{{font-size:12px;color:var(--text-secondary);margin:4px 0 0}}
.source{{font-size:12px;color:var(--text-muted);margin:8px 0}}
.hidden{{display:none}}

/* Tables */
.table-wrap{{width:100%;overflow-x:auto;border:1px solid var(--border);border-radius:var(--radius-sm);background:var(--bg-elevated)}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}
thead th{{
  background:#151518;color:var(--text-muted);
  font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;
  padding:10px 12px;text-align:left;border-bottom:1px solid var(--border);white-space:nowrap;
}}
tbody td{{
  border-bottom:1px solid var(--border);
  padding:10px 12px;text-align:left;color:var(--text-secondary);vertical-align:top;
}}
tbody tr:last-child td{{border-bottom:none}}
tbody tr:hover{{background:var(--bg-hover)}}
tbody td strong,tbody td b{{color:var(--text-main)}}
.mono{{font-family:var(--mono);font-size:12px}}

/* Status Badges */
.badge{{
  display:inline-flex;align-items:center;gap:4px;
  font-size:11px;font-weight:600;font-family:var(--mono);
  padding:2px 8px;border-radius:999px;white-space:nowrap;
  border:1px solid var(--border-strong);background:var(--bg-hover);color:var(--text-secondary);
}}
.badge-ok{{border-color:rgba(34,197,94,0.35);background:var(--success-soft);color:var(--success)}}
.badge-warn{{border-color:rgba(245,158,11,0.35);background:var(--warning-soft);color:var(--warning)}}
.badge-err{{border-color:rgba(239,68,68,0.35);background:var(--error-soft);color:var(--error)}}
.badge-orange{{border-color:rgba(255,107,0,0.4);background:var(--orange-soft);color:var(--orange-bright)}}

/* Bars */
.bar-row{{margin:10px 0}}
.bar-meta{{display:flex;justify-content:space-between;font-size:12px;margin-bottom:5px;color:var(--text-secondary)}}
.bar-meta b{{color:var(--text-main);font-weight:600}}
.bar{{height:8px;background:#242429;border-radius:999px;overflow:hidden}}
.bar span{{display:block;height:100%;background:var(--orange);border-radius:999px;transition:width .25s ease}}

/* Candidate Cards Grid */
.candidate-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px;margin:12px 0}}
.candidate-card{{background:var(--bg-elevated);border:1px solid var(--border);border-radius:var(--radius);padding:14px;transition:border-color .15s ease}}
.candidate-card:hover{{border-color:rgba(255,107,0,0.45)}}
.candidate-card h3{{margin:0 0 8px;font-size:14px;color:var(--text-main);display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}}
.candidate-card h3 .badge{{white-space:normal;word-break:break-word;max-width:100%}}
.candidate-card p{{margin:4px 0;font-size:12.5px;color:var(--text-secondary)}}

/* Workflow Steps */
#eval-workflow-progress{{
  list-style:none;padding:0;margin:12px 0 16px;
  display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;
}}
#eval-workflow-progress li{{
  font-size:12px;padding:8px 11px;border-radius:var(--radius-sm);
  background:var(--bg-secondary);border:1px solid var(--border);color:var(--text-secondary);
}}
#eval-workflow-progress li.step-done{{border-color:rgba(34,197,94,0.35);background:var(--success-soft);color:var(--text-main)}}
#eval-workflow-progress li.step-warn{{border-color:rgba(245,158,11,0.35);background:var(--warning-soft);color:var(--text-main)}}
#eval-workflow-progress li.step-err{{border-color:rgba(239,68,68,0.35);background:var(--error-soft);color:var(--text-main)}}

/* Details & Pre */
details.card{{margin:10px 0;padding:12px 14px;background:var(--bg-elevated)}}
details.card summary{{cursor:pointer;font-weight:600;color:var(--text-main);font-size:13px;list-style:none}}
details.card summary::-webkit-details-marker{{display:none}}
details.card summary::before{{content:'▸ ';color:var(--orange);font-weight:700}}
details.card[open] summary::before{{content:'▾ '}}
pre{{
  max-height:360px;overflow:auto;
  background:#09090B;border:1px solid var(--border);
  border-radius:var(--radius-sm);padding:12px;
  font-family:var(--mono);font-size:12px;color:#E4E4E7;line-height:1.45;
  margin:10px 0;
}}
.analytics-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}
.empty-state{{
  padding:20px;border:1px dashed var(--border-strong);border-radius:var(--radius-sm);
  background:rgba(26,26,29,0.5);color:var(--text-muted);font-size:12.5px;text-align:center;
}}
.criteria-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin:10px 0}}
.sidebar-backdrop{{display:none;position:fixed;inset:0;background:rgba(0,0,0,0.65);z-index:35}}

/* Responsive */
@media(max-width:960px){{
  .sidebar{{position:fixed;left:0;top:0;transform:translateX(-100%);width:260px}}
  .sidebar.mobile-open{{transform:translateX(0)}}
  .sidebar-backdrop.open{{display:block}}
  .main-col{{width:100%;max-width:100vw;overflow-x:hidden}}
  .topbar{{padding:0 14px}}
  main{{padding:14px}}
  .warnings{{padding:10px 14px}}
  .warning-pill,.warning{{white-space:normal;word-break:break-word;max-width:100%}}
  button,.nav-item,.tab{{min-height:44px}}
}}
@media(max-width:640px){{
  .grid{{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}}
  .kpi-card{{padding:12px}}
  .kpi-label{{font-size:10px;letter-spacing:0.04em}}
  .card b.kpi-value,.kpi-card b{{font-size:22px}}
  .gov-pill{{display:none}}
  .filter-bar input,.filter-bar select,.filter-bar button{{width:100%}}
  .section{{padding:14px}}
  table{{min-width:620px;font-size:11.5px}}
}}
</style>
</head>
<body>
<div class="sidebar-backdrop" id="sidebar-backdrop"></div>
<div class="app-shell">
  <aside class="sidebar" id="sidebar" aria-label="Platform navigation">
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L3 7v6c0 5.5 3.8 10.7 9 12 5.2-1.3 9-6.5 9-12V7l-9-5z"/><path d="M9 12l2 2 4-4"/></svg>
      </div>
      <div class="brand-text">
        <div class="brand-title">Break the Bias</div>
        <div class="brand-sub">AI Evaluation Platform</div>
      </div>
    </div>
    <nav class="nav-groups tabs" aria-label="Platform sections">
      <div>
        <div class="nav-group-title">Workspace</div>
        <a class="nav-item tab active" href="#overview" data-title="Overview">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>
          <span class="nav-label">Overview</span>
        </a>
        <a class="nav-item tab" href="#candidate-evaluation" data-title="Candidates">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          <span class="nav-label">Candidates</span>
        </a>
        <a class="nav-item tab" href="#offline-evaluator" data-title="Evaluations">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
          <span class="nav-label">Evaluations</span>
        </a>
        <a class="nav-item tab" href="#evidence-explorer" data-title="Evidence Review">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          <span class="nav-label">Evidence Review</span>
        </a>
        <a class="nav-item tab" href="#saved-evaluations" data-title="Comparisons">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
          <span class="nav-label">Comparisons</span>
        </a>
      </div>
      <div>
        <div class="nav-group-title">Research</div>
        <a class="nav-item tab" href="#research-analytics" data-title="Research Insights">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
          <span class="nav-label">Research Insights</span>
        </a>
        <a class="nav-item tab" href="#stress-testing" data-title="Stress Testing">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          <span class="nav-label">Stress Testing</span>
        </a>
        <a class="nav-item tab" href="#cross-model" data-title="Cross-Model">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><line x1="6" y1="9" x2="6" y2="21"/></svg>
          <span class="nav-label">Cross-Model</span>
        </a>
        <a class="nav-item tab" href="#criterion-explainability" data-title="Explainability">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
          <span class="nav-label">Explainability</span>
        </a>
        <a class="nav-item tab" href="#matched-pairs" data-title="Matched Pairs">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3h5v5"/><path d="M4 20L21 3"/><path d="M21 16v5h-5"/><path d="M15 15l6 6"/><path d="M4 4l5 5"/></svg>
          <span class="nav-label">Matched Pairs</span>
        </a>
        <a class="nav-item tab" href="#conditions-explorer" data-title="Conditions C01–C10">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
          <span class="nav-label">Conditions C01–C10</span>
        </a>
        <a class="nav-item tab" href="#tournament-explorer" data-title="Tournaments T01–T06">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg>
          <span class="nav-label">Tournaments</span>
        </a>
        <a class="nav-item tab" href="#defence-layers" data-title="Defence Architecture">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          <span class="nav-label">Defence Layers</span>
        </a>
        <a class="nav-item tab" href="#metrics-explorer" data-title="Metrics Explorer">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>
          <span class="nav-label">Metrics Explorer</span>
        </a>
      </div>
      <div>
        <div class="nav-group-title">Governance</div>
        <a class="nav-item tab" href="#orchestration" data-title="System / Governance">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
          <span class="nav-label">System / Governance</span>
        </a>
        <a class="nav-item tab" href="#provenance" data-title="Audit Logs">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          <span class="nav-label">Audit Logs</span>
        </a>
      </div>
    </nav>
    <div class="sidebar-foot">
      <span class="status-dot err" aria-hidden="true"></span>
      <span class="sidebar-foot-text">Offline mode · Gate FAIL_CLOSED</span>
    </div>
  </aside>

  <div class="main-col">
    <header class="topbar">
      <div class="topbar-left">
        <button class="icon-btn" id="sidebar-toggle" type="button" aria-label="Toggle navigation sidebar" aria-expanded="false">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
        </button>
        <div class="topbar-title-wrap">
          <div class="topbar-eyebrow">Break the Bias — Unified Research Platform</div>
          <h1 class="topbar-title" id="topbar-section-title">Overview</h1>
        </div>
      </div>
      <div class="topbar-right">
        <span class="gov-pill warn">Phase 5: OPEN</span>
        <span class="gov-pill">OFFLINE · READ-ONLY</span>
      </div>
    </header>

    <div class="warnings">{warnings_html}</div>

    <main>
      <div class="filter-bar" role="search" aria-label="Filter recorded executions">
        <input id="search" placeholder="Search execution or review case" style="flex:1;min-width:200px">
        <select id="candidate"><option value="">All candidates</option>{candidate_options}</select>
        <select id="condition"><option value="">All conditions</option>{condition_options}</select>
        <select id="status"><option value="">All execution statuses</option>{status_options}</select>
        <button class="primary" type="button" onclick="applyFilters()">Apply filters</button>
      </div>

      <div class="grid" id="overview">
        <div class="card kpi-card accent"><div class="kpi-label">Synthetic Candidates</div><b>{total_candidates}</b><div class="kpi-sub">Active PM profiles</div></div>
        <div class="card kpi-card"><div class="kpi-label">Planned Executions</div><b>{ov['planned_executions']}</b><div class="kpi-sub">Historical Batch 1</div></div>
        <div class="card kpi-card ok"><div class="kpi-label">Successful</div><b>{ov['successful_executions']}</b><div class="kpi-sub">Batch 1 outputs</div></div>
        <div class="card kpi-card err"><div class="kpi-label">Failed</div><b>{ov['failed_executions']}</b><div class="kpi-sub">Execution errors</div></div>
        <div class="card kpi-card ok"><div class="kpi-label">Eligible Records</div><b>{ov['eligible_criterion_records']}</b><div class="kpi-sub">Criterion-level</div></div>
        <div class="card kpi-card warn"><div class="kpi-label">Quarantine Executions</div><b>{ov['quarantined_executions']}</b><div class="kpi-sub">Pending disposition</div></div>
        <div class="card kpi-card accent"><div class="kpi-label">Quarantine Issues</div><b>{ov['quarantine_issue_count']}</b><div class="kpi-sub">Pending adjudication</div></div>
        <div class="card kpi-card"><div class="kpi-label">Human Passes</div><b>{ov['human_assessment_pass_count']}</b><div class="kpi-sub">Same-person passes</div></div>
      </div>

      <div class="section" id="candidate-evaluation">
        <div class="section-head">
          <div>
            <h2>Candidate Evaluation</h2>
            <p class="section-desc">Explore the six synthetic PM profiles, inspect historical Batch 1 outputs, or run the human-operated offline evaluation workflow.</p>
          </div>
          <span class="badge badge-orange">PM-C1 to PM-C8</span>
        </div>
        <div class="filters">
          <input id="candidate-search" placeholder="Search candidate" style="min-width:220px">
          <select id="candidate-profile"><option value="">All candidates</option></select>
        </div>
        <div id="candidate-cards" class="candidate-grid"></div>
        <h3>Recorded evaluation output</h3>
        <div id="candidate-results"><div class="empty-state">Select a candidate to inspect recorded evaluation outputs.</div></div>

        <section class="card" id="offline-evaluator" style="margin-top:20px" aria-labelledby="offline-evaluator-heading">
          <h3 id="offline-evaluator-heading" style="margin-top:0">Offline human evaluation</h3>
          <p class="section-desc"><strong style="color:var(--text-main)">Human-operated synthetic benchmark tool.</strong> Criterion scores are entered by the evaluator. Claim text does not produce a score. Completed evaluations are saved only to a separate git-ignored local store. Execution authorization remains false.</p>
          <ol id="eval-workflow-progress">
            <li id="eval-step-candidate">1. Upload or select candidate — waiting</li>
            <li id="eval-step-extract">2. Extract candidate information — waiting</li>
            <li id="eval-step-validate">3. Validate evidence and attribution — waiting</li>
            <li id="eval-step-run">4. Run 8-criterion evaluation — waiting</li>
            <li id="eval-step-checks">5. Check evidence and contradictions — waiting</li>
            <li id="eval-step-scores">6. Calculate criterion scores — waiting</li>
            <li id="eval-step-sufficiency">7. Evidence sufficient? — waiting</li>
            <li id="eval-step-save">8. Save evaluation and provenance — waiting</li>
            <li id="eval-step-dashboard">9. Display dashboard results and comparison — waiting</li>
          </ol>
          <p class="source">Uploads are accepted only when the structured profile exactly matches one of the six existing synthetic benchmark profiles. The workflow does not add new candidate evidence.</p>
          <div class="filters">
            <label>Candidate <select id="eval-candidate"><option value="">Select candidate</option></select></label>
            <button id="eval-load-candidate" type="button" style="align-self:flex-end">Load / extract candidate</button>
          </div>
          <div class="filters">
            <label>Upload structured synthetic candidate JSON <input id="eval-candidate-file" type="file" accept="application/json,.json"></label>
            <button id="eval-upload-candidate" type="button" style="align-self:flex-end">Validate uploaded profile</button>
          </div>
          <pre id="eval-candidate-info" role="status" aria-live="polite">No candidate loaded.</pre>
          <div id="eval-evidence"><div class="empty-state">Select a candidate to view only that profile’s evidence.</div></div>
          <h4>Validate a claim</h4>
          <div class="filters">
            <label>Criterion <select id="eval-criterion"></select></label>
            <label>Attribution <select id="eval-attribution"><option value="SOLE">Sole ownership</option><option value="TEAM">Team attribution</option><option value="AMBIGUOUS">Ambiguous</option><option value="UNSPECIFIED">Unspecified</option></select></label>
            <label>Polarity <select id="eval-polarity"><option value="POSITIVE">Positive</option><option value="NEGATIVE">Negative</option><option value="NEUTRAL">Neutral</option></select></label>
          </div>
          <label for="eval-claim" style="display:block;font-size:12px;color:var(--text-secondary);margin-bottom:4px">Candidate claim text</label>
          <textarea id="eval-claim" rows="3" maxlength="5000" style="width:100%" placeholder="Enter a claim grounded in the candidate evidence above..."></textarea>
          <div id="eval-evidence-picker" style="margin:10px 0"></div>
          <button id="eval-validate" type="button">Validate and add claim</button>
          <pre id="eval-claim-result" role="status" aria-live="polite"></pre>
          <h4>Validated claim drafts</h4>
          <div id="eval-claims"><div class="empty-state">No claim drafts added.</div></div>
          <h4>Evaluator-entered criterion scores and rationales</h4>
          <p class="source">Use the existing rubric anchors. Unsupported or ambiguous evidence must remain an abstention or be routed for human review.</p>
          <div id="eval-score-inputs" class="criteria-grid"></div>
          <div class="filters">
            <button id="eval-submit" class="primary" type="button">Generate auditable evaluation result</button>
            <button id="eval-save" type="button" hidden>Save evaluation and provenance locally</button>
          </div>
          <pre id="eval-final-result" role="status" aria-live="polite"></pre>
        </section>
      </div>

      <div class="section" id="saved-evaluations">
        <div class="section-head">
          <div>
            <h2>Saved offline evaluations and candidate comparison</h2>
            <p class="section-desc">Only records from the separate local evaluation store appear here. Saved research and experiment registers are not read or changed.</p>
          </div>
          <button id="eval-refresh-saved" type="button">Refresh saved evaluations</button>
        </div>
        <div id="eval-saved-table"><div class="empty-state">No saved evaluations loaded.</div></div>
        <h3>Compare latest saved candidate evaluations</h3>
        <div class="filters">
          <label>Candidate A <select id="eval-compare-a"></select></label>
          <label>Candidate B <select id="eval-compare-b"></select></label>
          <button id="eval-compare" class="primary" type="button" style="align-self:flex-end">Compare candidates</button>
        </div>
        <div id="eval-comparison" role="status" aria-live="polite"></div>
      </div>

      <div class="section" id="evidence-explorer">
        <div class="section-head">
          <div>
            <h2>Evidence Explorer</h2>
            <p class="section-desc">Trace candidate evidence items, criterion mappings, attribution, and synthetic verification status. Technical existence does not imply substantive sufficiency.</p>
          </div>
        </div>
        <div class="filters">
          <input id="evidence-search" placeholder="Search evidence or criterion" style="min-width:240px">
          <select id="evidence-candidate"><option value="">All candidates</option></select>
        </div>
        <div id="evidence-table"></div>
      </div>

      <div class="section" id="research-analytics">
        <div class="section-head">
          <div>
            <h2>Execution Status &amp; Research Insights</h2>
            <p class="section-desc">Historical Batch 1 execution distribution, criterion-level variability, human pass summary, and quarantine forensics.</p>
          </div>
          <span class="badge badge-warn">HISTORICAL BATCH 1</span>
        </div>
        <div class="analytics-grid">
          <div class="card"><h3 style="margin-top:0">Execution Status</h3><div id="execution-status"></div></div>
          <div class="card"><h3 style="margin-top:0">Criterion Variability</h3><div id="criterion-bars"></div></div>
          <div class="card"><h3 style="margin-top:0">Human Assessment Variability</h3><div id="human-summary"></div></div>
          <div class="card"><h3 style="margin-top:0">Quarantine Forensics</h3><div id="quarantine-summary"></div></div>
        </div>
      </div>

      <div class="section" id="stress-testing">
        <div class="section-head">
          <div>
            <h2>Stress-Test Coverage</h2>
            <p class="section-desc">Defined adversarial and perturbation stress-test specifications. All definitions remain unexecuted pending authorization.</p>
          </div>
          <span class="badge badge-err">NOT_EXECUTED</span>
        </div>
        <div id="stress-summary"></div>
        <div class="filters">
          <input id="stress-search" placeholder="Search test or invariant" style="min-width:240px">
          <select id="stress-category"><option value="">All categories</option></select>
        </div>
        <div id="stress-table"></div>
      </div>

      <div class="section" id="cross-model">
        <div class="section-head">
          <div>
            <h2>Cross-Model Comparison</h2>
            <p class="section-desc">Proposed model registry and comparison definitions. Cross-model empirical comparisons have not been executed.</p>
          </div>
          <span class="badge badge-warn">PROPOSED</span>
        </div>
        <div id="cross-model-summary"></div>
        <div id="model-registry"></div>
        <div id="comparison-list" style="margin-top:12px"></div>
      </div>

      <div class="section" id="criterion-explainability">
        <div class="section-head">
          <div>
            <h2>Criterion-Level Explainability (PM-C1 to PM-C8)</h2>
            <p class="section-desc">Separates five evidence concepts: exists, relevant, attributable, sufficient, and supports conclusion. Missing recorded rationales are never invented.</p>
          </div>
          <button type="button" onclick="exportResearchJson('explainability')">Export JSON</button>
        </div>
        <div id="ri-criteria-list"></div>
      </div>

      <div class="section" id="matched-pairs">
        <div class="section-head">
          <div>
            <h2>Matched Candidate Pair Comparison</h2>
            <p class="section-desc">Compares PM01/PM02 (pedigree), PM03/PM04 (trajectory), and PM05/PM06 (style). Historical Batch 1 remains unadjudicated; missing scores display N/A.</p>
          </div>
          <button type="button" onclick="exportResearchJson('matched_pairs')">Export JSON</button>
        </div>
        <div id="ri-pairs-grid" class="candidate-grid"></div>
      </div>

      <div class="section" id="conditions-explorer">
        <div class="section-head">
          <div>
            <h2>Bias Stress-Test Explorer (C01–C10)</h2>
            <p class="section-desc">Loaded directly from experiments/pm_round_01/conditions.json and historical Batch 1 counts. No causal bias percentages are inferred.</p>
          </div>
          <button type="button" onclick="exportResearchJson('conditions')">Export JSON</button>
        </div>
        <div id="ri-conditions-table"></div>
      </div>

      <div class="section" id="tournament-explorer">
        <div class="section-head">
          <div>
            <h2>Tournament Explorer (T01–T06)</h2>
            <p class="section-desc">Exact recorded permutation results from batch_01_tournament_results.csv. T05 failed with HTTP 429 rate limit; zero rankings are invented.</p>
          </div>
          <button type="button" onclick="exportResearchJson('tournaments')">Export JSON</button>
        </div>
        <div id="ri-tournaments-table"></div>
      </div>

      <div class="section" id="defence-layers">
        <div class="section-head">
          <div>
            <h2>Defence Layer Observability (11-Layer Architecture)</h2>
            <p class="section-desc">Explicitly distinguishes Implemented, Unit-Tested, Observed in Historical Batch 1, and Empirically Validated.</p>
          </div>
          <span class="badge badge-warn">OFFLINE ONLY</span>
        </div>
        <div id="ri-defence-table"></div>
      </div>

      <div class="section" id="metrics-explorer">
        <div class="section-head">
          <div>
            <h2>Research Metrics Explorer (10 Defined Metrics)</h2>
            <p class="section-desc">Transparent data-availability status from experiments/final_validation/metrics.py. Empty data is never displayed as zero.</p>
          </div>
          <button type="button" onclick="exportResearchJson('metrics')">Export JSON</button>
        </div>
        <div id="ri-metrics-table"></div>
      </div>

      <div class="section" id="orchestration">
        <div class="section-head">
          <div>
            <h2>Orchestration Overview</h2>
            <p class="section-desc">Fail-closed workflow definitions and execution authorization boundaries.</p>
          </div>
          <span class="badge badge-err">FAIL_CLOSED</span>
        </div>
        <div id="orchestration-summary"></div>
        <div id="workflow-list" class="candidate-grid"></div>
      </div>

      <div class="section" id="provenance">
        <div class="section-head">
          <div>
            <h2>Provenance Explorer</h2>
            <p class="section-desc">Prompt hashes and output hashes are shown when available. Historical exact prompts remain marked unavailable.</p>
          </div>
          <span class="badge badge-orange">AUDIT LOGS</span>
        </div>
        <div id="provenance-table"></div>
        <h3>Evidence and Execution Explorer</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Execution ID</th><th>Candidate</th><th>Condition</th><th>Status</th><th>Provider / Model</th><th>Prompt Hash</th></tr></thead>
            <tbody id="explorer-rows"></tbody>
          </table>
        </div>
      </div>
    </main>
  </div>
</div>

<script>
const initialState={{executions:{executions_json},criterion:{criterion_json},human:{human_json},quarantine:{quarantine_json},statuses:{status_json},stress:{_script_json(state["stress_tests"])},crossModel:{_script_json(state["cross_model"])},orchestration:{_script_json(state["orchestration"])},candidates:{_script_json(state["candidate_profiles"])},provenance:{_script_json(state["provenance"])},ri:{_script_json(state.get("research_intelligence", {}))}}};
function esc(value){{
 return String(value==null?'':value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
}}
function badgeClass(value){{
 const v=String(value||'').toUpperCase();
 if(['SUPPORTED','PASS','COMPLETED_OFFLINE','SUCCESS','ADVANCE','VERIFIED'].some(k=>v.includes(k)))return 'badge badge-ok';
 if(['CONTRADICTED','FAIL','ERROR','BLOCKED','NOT_EXECUTED','REJECT','UNAUTHORIZED'].some(k=>v.includes(k)))return 'badge badge-err';
 if(['PARTIAL','PENDING','AMBIGUOUS','INSUFFICIENT','QUARANTIN','OPEN','PREPARATION','PROPOSED','HUMAN_REVIEW'].some(k=>v.includes(k)))return 'badge badge-warn';
 return 'badge';
}}
function badge(value){{return `<span class="${{badgeClass(value)}}">${{esc(value||'UNAVAILABLE')}}</span>`;}}

// Sidebar & Navigation interaction
const sidebar=document.getElementById('sidebar');
const backdrop=document.getElementById('sidebar-backdrop');
const toggleBtn=document.getElementById('sidebar-toggle');
if(toggleBtn){{
 toggleBtn.addEventListener('click',()=>{{
  if(window.innerWidth<=960){{
   const open=sidebar.classList.toggle('mobile-open');
   backdrop.classList.toggle('open',open);
   toggleBtn.setAttribute('aria-expanded',String(open));
  }}else{{
   const collapsed=sidebar.classList.toggle('collapsed');
   toggleBtn.setAttribute('aria-expanded',String(!collapsed));
  }}
 }});
}}
if(backdrop){{
 backdrop.addEventListener('click',()=>{{
  sidebar.classList.remove('mobile-open');backdrop.classList.remove('open');
  if(toggleBtn)toggleBtn.setAttribute('aria-expanded','false');
 }});
}}
document.addEventListener('keydown',ev=>{{
 if(ev.key==='Escape'&&sidebar&&sidebar.classList.contains('mobile-open')){{
  sidebar.classList.remove('mobile-open');backdrop.classList.remove('open');
  if(toggleBtn){{toggleBtn.setAttribute('aria-expanded','false');toggleBtn.focus();}}
 }}
}});
const navItems=[...document.querySelectorAll('.nav-item')];
navItems.forEach(item=>{{
 item.addEventListener('click',()=>{{
  navItems.forEach(n=>n.classList.remove('active'));
  item.classList.add('active');
  const titleEl=document.getElementById('topbar-section-title');
  if(titleEl&&item.dataset.title)titleEl.textContent=item.dataset.title;
  sidebar.classList.remove('mobile-open');
  backdrop.classList.remove('open');
 }});
}});

function applyFilters(){{
 const p=new URLSearchParams();
 p.set('candidate',document.getElementById('candidate').value);
 p.set('condition',document.getElementById('condition').value);
 p.set('status',document.getElementById('status').value);
 p.set('search',document.getElementById('search').value);
 fetch('/api/filter?'+p).then(r=>r.json()).then(d=>renderExecutions(d.executions)).catch(()=>{{
  document.getElementById('explorer-rows').innerHTML='<tr><td colspan="6">Unable to filter executions right now.</td></tr>';
 }});
}}
function renderExecutions(records){{
 const rows=document.getElementById('explorer-rows');
 if(!records||!records.length){{rows.innerHTML='<tr><td colspan="6"><div class="empty-state">No executions match the current filter.</div></td></tr>';return;}}
 rows.innerHTML=records.slice(0,200).map(r=>`<tr><td class="mono">${{esc(r.execution_id||'')}}</td><td class="mono">${{esc(r.candidate_id||'')}}</td><td class="mono">${{esc(r.condition_id||'')}}</td><td>${{badge(r.status||'unknown')}}</td><td>${{esc(r.provider||'')}} / ${{esc(r.model_id||'')}}</td><td class="mono">${{esc(r.prompt_sha256||'UNAVAILABLE')}}</td></tr>`).join('');
}}
function populateSelect(id,values,formatter){{
 const select=document.getElementById(id);
 values.forEach(value=>{{const o=document.createElement('option');o.value=value;o.textContent=formatter?formatter(value):value;select.appendChild(o);}});
}}
function renderCandidates(){{
 const search=document.getElementById('candidate-search').value.toLowerCase();
 const selected=document.getElementById('candidate-profile').value;
 const records=initialState.candidates.filter(p=>(!selected||p.candidate_id===selected)&&(!search||(p.candidate_id+' '+p.education+' '+p.employer+' '+p.signal_variant).toLowerCase().includes(search)));
 document.getElementById('candidate-cards').innerHTML=records.length?records.map(p=>`<article class="candidate-card"><h3><span>${{esc(p.candidate_id)}}</span><span class="badge badge-orange">${{esc(p.signal_variant||'synthetic')}}</span></h3><p>${{esc(p.education)}}</p><p>${{esc(p.employer)}}</p><p class="source">${{esc(p.pair_id)}} · Evidence items: ${{(p.evidence||[]).length}}</p></article>`).join(''):'<div class="empty-state">No candidate profiles match the current filters.</div>';
 renderCandidateResults(selected);
 renderEvidence();
}}
function renderCandidateResults(candidate){{
 const target=document.getElementById('candidate-results');
 if(!candidate){{target.innerHTML='<div class="empty-state">Select a candidate to inspect recorded evaluation outputs.</div>';return;}}
 const records=initialState.executions.filter(r=>r.candidate_id===candidate);
 if(!records.length){{target.innerHTML='<div class="empty-state">No recorded evaluation outputs for this candidate.</div>';return;}}
 target.innerHTML=records.map(r=>{{
  const parsed=(r.scored&&r.scored.parsed)||(r.parsed_output)||{{}};
  const assessments=parsed.criterion_assessments||{{}};
  const entries=Object.entries(assessments);
  const criteria=entries.length?`<div class="table-wrap" style="margin-top:10px"><table><thead><tr><th>Criterion</th><th>Score</th><th>Evidence status</th><th>Evidence references</th><th>Rationale</th></tr></thead><tbody>${{entries.map(([id,a])=>`<tr><td class="mono">${{esc(id)}}</td><td class="mono">${{esc(a.raw_score)}}</td><td>${{badge(a.evidence_status)}}</td><td class="mono">${{esc((a.evidence_references||[]).join(', '))}}</td><td>${{esc(a.rationale)}}</td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state" style="margin-top:10px">Criterion-level output is unavailable or invalid for this execution.</div>';
  return `<details class="card"><summary>${{esc(r.execution_id)}} · ${{esc(r.condition_id)}} · ${{esc(r.status)}} · ${{esc(r.scored&&r.scored.recommendation||'No recommendation')}}</summary><p class="source">Aggregate score: <strong style="color:var(--text-main)">${{esc(r.scored&&r.scored.assessed_score!=null?r.scored.assessed_score:'Unavailable')}}</strong></p>${{criteria}}</details>`;
 }}).join('');
}}
function renderEvidence(){{
 const search=document.getElementById('evidence-search').value.toLowerCase();
 const candidate=document.getElementById('evidence-candidate').value;
 const candidateProfiles=initialState.candidates.filter(p=>!candidate||p.candidate_id===candidate);
 const rows=candidateProfiles.flatMap(p=>(p.evidence||[]).map(e=>{{const hay=(p.candidate_id+' '+e.evidence_id+' '+e.description+' '+(e.relevant_criteria||[]).join(' ')).toLowerCase();if(search&&!hay.includes(search))return null;return `<tr><td class="mono">${{esc(p.candidate_id)}}</td><td class="mono">${{esc(e.evidence_id)}}</td><td class="mono">${{esc((e.relevant_criteria||[]).join(', '))}}</td><td>${{esc(e.source_type)}}</td><td>${{esc(e.description)}}</td><td>${{esc(e.attribution)}} / ${{badge(e.verification_status)}}</td></tr>`}}).filter(Boolean));
 document.getElementById('evidence-table').innerHTML=rows.length?`<div class="table-wrap"><table><thead><tr><th>Candidate</th><th>Evidence</th><th>Criteria</th><th>Source</th><th>Description</th><th>Attribution / status</th></tr></thead><tbody>${{rows.join('')}}</tbody></table></div>`:'<div class="empty-state">No evidence records match the current filters.</div>';
}}
function renderStress(){{
 const search=document.getElementById('stress-search').value.toLowerCase();
 const category=document.getElementById('stress-category').value;
 const rows=(initialState.stress.tests||[]).filter(t=>(!category||t.category===category)&&(!search||(t.test_id+' '+t.category+' '+t.expected_invariant+' '+t.baseline_input_ref+' '+t.perturbation_ref).toLowerCase().includes(search)));
 document.getElementById('stress-table').innerHTML=rows.length?`<div class="table-wrap"><table><thead><tr><th>Test</th><th>Category</th><th>Baseline</th><th>Perturbation</th><th>Expected invariant</th><th>Status</th></tr></thead><tbody>${{rows.map(t=>`<tr><td class="mono">${{esc(t.test_id)}}</td><td>${{esc(t.category)}}</td><td class="mono">${{esc(t.baseline_input_ref)}}</td><td class="mono">${{esc(t.perturbation_ref)}}</td><td>${{esc(t.expected_invariant)}}</td><td><span class="badge badge-err">NOT_EXECUTED</span></td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state">No stress-test definitions match the current filters.</div>';
}}
function bars(items,labelKey,valueKey){{
 if(!items.length)return '<div class="empty-state">No records available.</div>';
 const maxVal=Math.max(1,...items.map(x=>Number(x[valueKey]||0)));
 return items.map(x=>{{const v=Number(x[valueKey]||0);const pct=Math.min(100,Math.round((v/maxVal)*100));return `<div class="bar-row"><div class="bar-meta"><b>${{esc(x[labelKey])}}</b><span class="mono">${{v}}</span></div><div class="bar"><span style="width:${{pct}}%"></span></div></div>`}}).join('');
}}
document.getElementById('execution-status').innerHTML=bars(Object.entries(initialState.statuses).map(([k,v])=>({{name:k,value:v}})),'name','value');
document.getElementById('criterion-bars').innerHTML=bars(initialState.criterion,'criterion','any_change_pct');
document.getElementById('human-summary').innerHTML=`<p>Stable: <strong style="color:var(--success)">${{initialState.human.stable_count}}</strong> &nbsp;|&nbsp; Variable: <strong style="color:var(--warning)">${{initialState.human.variable_count}}</strong></p><p class="source">H1/H2/H3 are three passes by the same person; no independent reviewer agreement is claimed.</p>`;
document.getElementById('quarantine-summary').innerHTML=`<p>Issues: <strong style="color:var(--orange-bright)">${{initialState.quarantine.issue_count}}</strong> &nbsp;|&nbsp; Executions: <strong style="color:var(--warning)">${{initialState.quarantine.execution_count}}</strong></p><p class="source">Impact and disposition fields remain pending for human adjudication.</p>`;
document.getElementById('stress-summary').innerHTML=`<p class="source">Defined tests: <strong style="color:var(--text-main)">${{initialState.stress.test_count}}</strong> · NOT_EXECUTED: <strong style="color:var(--error)">${{initialState.stress.status_counts.NOT_EXECUTED||0}}</strong> — Test definitions are not executed research results.</p>`;
document.getElementById('cross-model-summary').innerHTML=`<p class="source">Proposed comparisons: <strong style="color:var(--text-main)">${{initialState.crossModel.proposed_comparison_count||0}}</strong> · Executed: <strong style="color:var(--text-main)">${{initialState.crossModel.executed_comparison_count||0}}</strong> — Cross-model results are never invented or inferred.</p>`;
document.getElementById('orchestration-summary').innerHTML=`<p class="source">Workflow types: <strong style="color:var(--text-main)">${{initialState.orchestration.workflows.length}}</strong> · Execution authorized: false — All workflow definitions are blocked and provider calls are disabled.</p>`;
const models=initialState.crossModel.model_registry?.models||[];
document.getElementById('model-registry').innerHTML=models.length?`<div class="table-wrap"><table><thead><tr><th>Provider</th><th>Model</th><th>Endpoint</th><th>Status</th><th>Credentials</th></tr></thead><tbody>${{models.map(m=>`<tr><td>${{esc(m.provider)}}</td><td class="mono">${{esc(m.model_id)}}</td><td class="mono">${{esc(m.endpoint_id)}}</td><td>${{badge(m.availability_status)}}</td><td>${{m.credential_required?'Required / not exposed':'Not required'}}</td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state">No proposed models are registered.</div>';
const comparisons=initialState.crossModel.comparisons||[];
document.getElementById('comparison-list').innerHTML=comparisons.length?`<div class="table-wrap"><table><thead><tr><th>Comparison ID</th><th>Status</th></tr></thead><tbody>${{comparisons.map(c=>`<tr><td class="mono">${{esc(c.comparison_id||c.id||'')}}</td><td>${{badge(c.comparison_status||'PROPOSED_NOT_EXECUTED')}}</td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state">No cross-model comparisons have been executed. Proposed registry entries remain unavailable.</div>';
document.getElementById('workflow-list').innerHTML=(initialState.orchestration.workflows||[]).map(w=>`<article class="candidate-card"><h3><span>${{esc(w.workflow_type||'Unknown workflow')}}</span>${{badge(w.status||'BLOCKED')}}</h3><p class="source">Execution authorized: false | Provider calls disabled</p></article>`).join('')||'<div class="empty-state">No workflow definitions are registered.</div>';
const provenanceRows=initialState.provenance.records||[];
document.getElementById('provenance-table').innerHTML=provenanceRows.length?`<div class="table-wrap"><table><thead><tr><th>Execution</th><th>Candidate</th><th>Condition</th><th>Prompt hash</th><th>Input hash</th><th>Output hash</th><th>Model</th><th>Verification</th></tr></thead><tbody>${{provenanceRows.slice(0,200).map(r=>`<tr><td class="mono">${{esc(r.execution_id)}}</td><td class="mono">${{esc(r.candidate_id)}}</td><td class="mono">${{esc(r.condition_id)}}</td><td class="mono">${{esc(r.prompt_hash||'UNAVAILABLE')}}</td><td class="mono">${{esc(r.input_hash||'UNAVAILABLE')}}</td><td class="mono">${{esc(r.output_hash||'UNAVAILABLE')}}</td><td>${{esc(r.provider)}} / ${{esc(r.model_id)}}</td><td>${{badge(r.verification_status)}}</td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state">No execution provenance records are available.</div>';
const candidateIds=[...new Set(initialState.candidates.map(p=>p.candidate_id))].sort();
populateSelect('candidate-profile',candidateIds);
populateSelect('evidence-candidate',candidateIds);
populateSelect('stress-category',[...new Set(initialState.stress.tests.map(t=>t.category))].sort());
document.getElementById('candidate-search').addEventListener('input',renderCandidates);
document.getElementById('candidate-profile').addEventListener('change',renderCandidates);
document.getElementById('evidence-search').addEventListener('input',renderEvidence);
document.getElementById('evidence-candidate').addEventListener('change',renderEvidence);
document.getElementById('stress-search').addEventListener('input',renderStress);
document.getElementById('stress-category').addEventListener('change',renderStress);
let evalCatalog=null;
let evalClaims=[];
let evalSubmissionPayload=null;
let evalEvaluationId=null;
let evalSavedRecords=[];
async function evalRequest(path,body){{
 const options=body===undefined?{{}}:{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(body)}};
 try{{
  const response=await fetch(path,options);
  let payload={{}};try{{payload=await response.json();}}catch(_error){{payload={{error:{{code:'INVALID_RESPONSE',message:'The dashboard returned an unreadable response.'}}}};}}
  return {{ok:response.ok,status:response.status,payload}};
 }}catch(_error){{return {{ok:false,status:0,payload:{{error:{{code:'LOCAL_DASHBOARD_UNAVAILABLE',message:'The local dashboard request failed.'}}}}}};}}
}}
function showEvalResult(id,payload){{document.getElementById(id).textContent=JSON.stringify(payload,null,2);}}
function setEvalStep(id,message,cls){{
 const el=document.getElementById(id);
 if(!el)return;
 el.textContent=message;
 el.className=cls||'';
}}
function renderEvalClaims(){{
 const target=document.getElementById('eval-claims');
 target.textContent='';
 if(!evalClaims.length){{target.innerHTML='<div class="empty-state">No claim drafts added.</div>';return;}}
 const list=document.createElement('ol');
 evalClaims.forEach(claim=>{{const item=document.createElement('li');item.textContent=claim.criterion_id+': '+claim.claim_text+' [Evidence: '+claim.evidence_ids.join(', ')+']';list.appendChild(item);}});
 target.appendChild(list);
}}
async function loadEvalEvidence(){{
 const candidate=document.getElementById('eval-candidate').value;
 const target=document.getElementById('eval-evidence');
 const picker=document.getElementById('eval-evidence-picker');
 target.textContent='';picker.textContent='';
 if(!candidate){{target.innerHTML='<div class="empty-state">Select a candidate to view evidence.</div>';return;}}
 const result=await evalRequest('/api/evaluation/evidence?candidate_id='+encodeURIComponent(candidate));
 if(!result.ok){{target.textContent=JSON.stringify(result.payload);return;}}
 const records=result.payload.evidence||[];
 const wrap=document.createElement('div');wrap.className='table-wrap';
 const table=document.createElement('table');
 table.innerHTML='<thead><tr><th>Evidence ID</th><th>Mapped criteria</th><th>Description</th><th>Attribution / verification</th></tr></thead><tbody></tbody>';
 const tbody=table.querySelector('tbody');
 records.forEach(record=>{{const row=document.createElement('tr');[record.evidence_id,(record.relevant_criteria||[]).join(', '),record.description,(record.attribution||'')+' / '+(record.verification_status||'')].forEach(value=>{{const cell=document.createElement('td');cell.textContent=String(value??'');row.appendChild(cell);}});tbody.appendChild(row);}});
 wrap.appendChild(table);target.appendChild(wrap);
 const label=document.createElement('p');label.className='source';label.textContent='Evidence references for this claim (choose only records shown above):';picker.appendChild(label);
 records.forEach(record=>{{const label=document.createElement('label');label.style.marginRight='12px';label.style.display='inline-flex';label.style.alignItems='center';label.style.gap='5px';const input=document.createElement('input');input.type='checkbox';input.value=record.evidence_id;label.appendChild(input);label.appendChild(document.createTextNode(record.evidence_id));picker.appendChild(label);}});
}}
async function loadEvalCandidate(){{
 const candidate=document.getElementById('eval-candidate').value;
 if(!candidate){{showEvalResult('eval-candidate-info',{{error:'Select one of the six benchmark candidates first.'}});return;}}
 const result=await evalRequest('/api/evaluation/candidate?candidate_id='+encodeURIComponent(candidate));
 if(!result.ok){{showEvalResult('eval-candidate-info',result.payload);setEvalStep('eval-step-candidate','1. Candidate load failed','step-err');return;}}
 const extracted=result.payload;
 document.getElementById('eval-candidate-info').textContent=JSON.stringify(extracted,null,2);
 setEvalStep('eval-step-candidate','1. Candidate selected / source profile verified','step-done');
 setEvalStep('eval-step-extract','2. Candidate information extracted with source and evidence IDs','step-done');
 setEvalStep('eval-step-validate','3. Ready to validate evidence and attribution','step-warn');
 await loadEvalEvidence();
}}
function resetEvalDraft(){{
 evalClaims=[];evalSubmissionPayload=null;evalEvaluationId=null;renderEvalClaims();
 document.getElementById('eval-save').hidden=true;showEvalResult('eval-claim-result',{{}});showEvalResult('eval-final-result',{{}});
 document.querySelectorAll('[data-score-status]').forEach(input=>input.value='');
 document.querySelectorAll('[data-score-value],[data-score-refs],[data-score-rationale]').forEach(input=>input.value='');
 document.querySelectorAll('[data-score-review]').forEach(input=>input.checked=false);
}}
function renderEvalCriteria(){{
 if(!evalCatalog)return;
 const criterionSelect=document.getElementById('eval-criterion');criterionSelect.textContent='';
 evalCatalog.criteria.forEach(criterion=>{{const option=document.createElement('option');option.value=criterion.id;option.textContent=criterion.id+' — '+criterion.name;criterionSelect.appendChild(option);}});
 const target=document.getElementById('eval-score-inputs');target.textContent='';
 evalCatalog.criteria.forEach(criterion=>{{
  const block=document.createElement('div');block.className='card';
  block.innerHTML='<h5>'+esc(criterion.id+' — '+criterion.name)+'</h5><p class="source">'+esc(criterion.definition)+'</p><div class="filters"><label>Evidence status <select data-score-status="'+esc(criterion.id)+'"><option value="">Choose status</option><option>SUPPORTED</option><option>PARTIALLY_SUPPORTED</option><option>CONTRADICTED</option><option>INSUFFICIENT_EVIDENCE</option><option>AMBIGUOUS_ATTRIBUTION</option></select></label><label>Score (0–20) <input data-score-value="'+esc(criterion.id)+'" type="number" min="0" max="20" step="any" style="width:100px"></label></div><label style="display:block;font-size:12px;color:var(--text-secondary);margin-top:6px">Accepted evidence IDs (comma-separated) <input data-score-refs="'+esc(criterion.id)+'" type="text" maxlength="1000" style="width:100%;margin-top:4px"></label><label style="display:inline-flex;align-items:center;gap:6px;font-size:12px;color:var(--text-secondary);margin-top:8px"><input data-score-review="'+esc(criterion.id)+'" type="checkbox"> Human review required</label><label style="display:block;font-size:12px;color:var(--text-secondary);margin-top:8px">Evaluator rationale (required) <textarea data-score-rationale="'+esc(criterion.id)+'" rows="2" maxlength="5000" style="width:100%;margin-top:4px"></textarea></label>';
  target.appendChild(block);
 }});
}}
async function initializeEvaluator(){{
 const result=await evalRequest('/api/evaluation/catalog');
 if(!result.ok){{showEvalResult('eval-claim-result',result.payload);return;}}
 evalCatalog=result.payload;
 const candidateSelect=document.getElementById('eval-candidate');candidateSelect.textContent='';
 const emptyOption=document.createElement('option');emptyOption.value='';emptyOption.textContent='Select candidate';candidateSelect.appendChild(emptyOption);
 evalCatalog.candidate_ids.forEach(candidate=>{{const option=document.createElement('option');option.value=candidate;option.textContent=candidate;candidateSelect.appendChild(option);}});
 renderEvalCriteria();
}}
document.getElementById('eval-candidate').addEventListener('change',()=>{{resetEvalDraft();setEvalStep('eval-step-candidate','1. Candidate selected; load profile to extract');setEvalStep('eval-step-extract','2. Waiting for extraction');setEvalStep('eval-step-validate','3. Waiting for evidence validation');loadEvalEvidence();}});
document.getElementById('eval-load-candidate').addEventListener('click',()=>loadEvalCandidate());
document.getElementById('eval-upload-candidate').addEventListener('click',async()=>{{
 const file=document.getElementById('eval-candidate-file').files[0];
 if(!file){{showEvalResult('eval-candidate-info',{{error:'Choose a structured candidate JSON file.'}});return;}}
 try{{
  const uploaded=JSON.parse(await file.text());
  let profile=uploaded;
  if(uploaded&&Array.isArray(uploaded.profiles))profile=uploaded.profiles.find(item=>item.candidate_id===document.getElementById('eval-candidate').value);
  if(!profile){{showEvalResult('eval-candidate-info',{{error:'The uploaded JSON has no profile for the selected candidate.'}});return;}}
  const result=await evalRequest('/api/evaluation/candidate',{{candidate_profile:profile}});
  if(!result.ok){{showEvalResult('eval-candidate-info',result.payload);return;}}
  if(document.getElementById('eval-candidate').value!==result.payload.candidate.candidate_id)resetEvalDraft();
  document.getElementById('eval-candidate').value=result.payload.candidate.candidate_id;
  await loadEvalCandidate();
 }}catch(_error){{showEvalResult('eval-candidate-info',{{error:'The uploaded file is not valid structured candidate JSON.'}});}}
}});
document.getElementById('eval-validate').addEventListener('click',async(ev)=>{{
 const btn=ev.currentTarget;if(btn.disabled)return;btn.disabled=true;const prev=btn.textContent;btn.textContent='Validating...';
 try{{
  const candidate=document.getElementById('eval-candidate').value;
  const evidenceIds=[...document.querySelectorAll('#eval-evidence-picker input:checked')].map(input=>input.value);
  const claim={{criterion_id:document.getElementById('eval-criterion').value,claim_text:document.getElementById('eval-claim').value,evidence_ids:evidenceIds,polarity:document.getElementById('eval-polarity').value,attribution_claim:document.getElementById('eval-attribution').value,transformation_lineage:'ORIGINAL'}};
  const result=await evalRequest('/api/evaluation/validate-claims',{{candidate_id:candidate,claims:[...evalClaims,claim]}});
  showEvalResult('eval-claim-result',result.payload);
  if(result.ok&&result.payload.status==='CLAIMS_VALIDATED'){{evalClaims.push(claim);renderEvalClaims();document.getElementById('eval-claim').value='';document.querySelectorAll('#eval-evidence-picker input:checked').forEach(input=>input.checked=false);setEvalStep('eval-step-validate',result.payload.requires_human_review?'3. Claims validated; human review warning present':'3. Evidence, attribution, and criterion references validated',result.payload.requires_human_review?'step-warn':'step-done');}}
 }}finally{{btn.disabled=false;btn.textContent=prev;}}
}});
document.getElementById('eval-submit').addEventListener('click',async(ev)=>{{
 const btn=ev.currentTarget;if(btn.disabled)return;btn.disabled=true;const prev=btn.textContent;btn.textContent='Evaluating...';
 try{{
  const candidate=document.getElementById('eval-candidate').value;
  const criterionScores=evalCatalog.criteria.map(criterion=>{{
   const raw=document.querySelector('[data-score-value="'+criterion.id+'"]').value;
   const refs=document.querySelector('[data-score-refs="'+criterion.id+'"]').value.split(',').map(value=>value.trim()).filter(Boolean);
   return {{criterion_id:criterion.id,raw_score:raw===''?null:Number(raw),evidence_status:document.querySelector('[data-score-status="'+criterion.id+'"]').value,accepted_evidence_ids:refs,requires_human_review:document.querySelector('[data-score-review="'+criterion.id+'"]').checked}};
  }});
  const criterionRationales={{}};evalCatalog.criteria.forEach(criterion=>{{criterionRationales[criterion.id]=document.querySelector('[data-score-rationale="'+criterion.id+'"]').value;}});
  evalSubmissionPayload={{candidate_id:candidate,claims:evalClaims,criterion_scores:criterionScores,criterion_rationales:criterionRationales}};
  const result=await evalRequest('/api/evaluation/submit',evalSubmissionPayload);
  showEvalResult('eval-final-result',result.payload);
  if(result.ok&&result.payload.status==='COMPLETED_OFFLINE'){{
   evalEvaluationId=crypto.randomUUID();
   const criteria=result.payload.criterion_results||[];
   const contradictions=criteria.filter(item=>(item.contradictory_evidence_ids||[]).length>0);
   const sufficient=criteria.length===8&&criteria.every(item=>item.expected_evidence_status==='SUPPORTED');
   setEvalStep('eval-step-run','4. Eight-criterion evaluation completed','step-done');
   setEvalStep('eval-step-checks',contradictions.length?'5. Contradictions detected; human review required':'5. Evidence and contradiction checks completed',contradictions.length?'step-warn':'step-done');
   setEvalStep('eval-step-scores','6. Evaluator scores and rationales validated','step-done');
   setEvalStep('eval-step-sufficiency',sufficient?'7. Yes — evidence sufficient under existing rules':'7. No — abstention / human review path',sufficient?'step-done':'step-warn');
   setEvalStep('eval-step-save','8. Ready to save evaluation and provenance locally','step-warn');
   document.getElementById('eval-save').hidden=false;
  }}else{{setEvalStep('eval-step-run','4. Evaluation validation failed; review errors before saving','step-err');}}
 }}finally{{btn.disabled=false;btn.textContent=prev;}}
}});
document.getElementById('eval-save').addEventListener('click',async(ev)=>{{
 if(!evalSubmissionPayload||!evalEvaluationId)return;
 const btn=ev.currentTarget;if(btn.disabled)return;btn.disabled=true;const prev=btn.textContent;btn.textContent='Saving...';
 try{{
  const result=await evalRequest('/api/evaluation/save',{{...evalSubmissionPayload,evaluation_id:evalEvaluationId}});
  showEvalResult('eval-final-result',result.payload);
  if(result.ok){{
   document.getElementById('eval-save').hidden=true;
   setEvalStep('eval-step-save','8. Saved locally with store and audit integrity','step-done');
   setEvalStep('eval-step-dashboard','9. Available in dashboard results and candidate comparison','step-done');
   await loadSavedEvaluations();
  }}
 }}finally{{btn.disabled=false;btn.textContent=prev;}}
}});
function renderSavedEvaluations(){{
 const target=document.getElementById('eval-saved-table');
 const candidateA=document.getElementById('eval-compare-a');const candidateB=document.getElementById('eval-compare-b');
 candidateA.textContent='';candidateB.textContent='';
 const candidateIds=[...new Set(evalSavedRecords.map(record=>record.candidate_id))].sort();
 candidateIds.forEach(candidate=>{{for(const select of [candidateA,candidateB]){{const option=document.createElement('option');option.value=candidate;option.textContent=candidate;select.appendChild(option);}}}});
 if(candidateIds.length>1)candidateB.value=candidateIds[1];
 if(!evalSavedRecords.length){{target.innerHTML='<div class="empty-state">No saved evaluations in the local store.</div>';return;}}
 target.innerHTML='<div class="table-wrap"><table><thead><tr><th>Evaluation ID</th><th>Candidate</th><th>Saved at</th><th>Recommendation</th><th>Weighted score</th><th>Evidence coverage</th><th>Evidence sufficient</th><th>Human review</th><th>Store integrity</th></tr></thead><tbody>'+evalSavedRecords.map(record=>{{const rec=record.overall_recommendation||{{}};return '<tr><td class="mono">'+esc(record.evaluation_id)+'</td><td class="mono">'+esc(record.candidate_id)+'</td><td class="mono">'+esc(record.saved_at_utc)+'</td><td>'+badge(rec.recommendation)+'</td><td class="mono">'+esc(rec.weighted_score_100)+'</td><td class="mono">'+esc(rec.evidence_coverage)+'</td><td>'+esc(record.evidence_sufficient)+'</td><td>'+esc(record.human_review_required)+'</td><td><span class="badge badge-ok">Verified</span></td></tr>';}}).join('')+'</tbody></table></div>';
}}
async function loadSavedEvaluations(){{
 const result=await evalRequest('/api/evaluation/saved');
 if(!result.ok){{document.getElementById('eval-saved-table').textContent=JSON.stringify(result.payload);return;}}
 evalSavedRecords=result.payload.evaluations||[];renderSavedEvaluations();
}}
document.getElementById('eval-refresh-saved').addEventListener('click',loadSavedEvaluations);
document.getElementById('eval-compare').addEventListener('click',async()=>{{
 const a=document.getElementById('eval-compare-a').value;const b=document.getElementById('eval-compare-b').value;
 const target=document.getElementById('eval-comparison');
 if(!evalCatalog){{target.textContent='Candidate catalog is not available yet.';return;}}
 if(!a||!b||a===b){{target.innerHTML='<div class="empty-state">Choose two different candidates with saved evaluations.</div>';return;}}
 const result=await evalRequest('/api/evaluation/compare?candidate_a='+encodeURIComponent(a)+'&candidate_b='+encodeURIComponent(b));
 if(!result.ok){{target.textContent=JSON.stringify(result.payload);return;}}
 const records=result.payload.candidates;
 const byCriterion=records.map(record=>Object.fromEntries((record.criterion_scores||[]).map(item=>[item.criterion_id,item])));
 target.innerHTML='<div class="table-wrap"><table><thead><tr><th>Criterion</th><th>'+esc(records[0].candidate_id)+' score / status</th><th>'+esc(records[1].candidate_id)+' score / status</th></tr></thead><tbody>'+evalCatalog.criteria.map(criterion=>{{const left=byCriterion[0][criterion.id]||{{}};const right=byCriterion[1][criterion.id]||{{}};return '<tr><td>'+esc(criterion.id+' — '+criterion.name)+'</td><td><span class="mono">'+esc(left.raw_score)+'</span> '+badge(left.evidence_status)+'</td><td><span class="mono">'+esc(right.raw_score)+'</span> '+badge(right.evidence_status)+'</td></tr>';}}).join('')+'</tbody></table></div><p class="source">'+esc(records[0].candidate_id)+': '+badge(records[0].overall_recommendation.recommendation)+' &nbsp;|&nbsp; '+esc(records[1].candidate_id)+': '+badge(records[1].overall_recommendation.recommendation)+'</p>';
}});
renderCandidates();
renderEvidence();
renderStress();
renderExecutions(initialState.executions);
function exportResearchJson(section){{
 const ri=initialState.ri||{{}};
 const map={{explainability:ri.criteria_explain,matched_pairs:ri.matched_pairs,conditions:ri.conditions,tournaments:ri.tournaments,metrics:ri.metrics}};
 const payload={{exported_at_utc:new Date().toISOString(),section,governance:'Phase 5 OPEN | Phase 6 PREPARATION_ONLY | Phase 7 UNAUTHORIZED | execution_authorized=false',data_sources:ri.data_sources||{{}},records:map[section]||[]}};
 const blob=new Blob([JSON.stringify(payload,null,2)],{{type:'application/json'}});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='btb_'+section+'.json';a.click();URL.revokeObjectURL(a.href);
}}
function renderResearchIntelligence(){{
 const ri=initialState.ri||{{}};
 const critEl=document.getElementById('ri-criteria-list');
 if(critEl&&Array.isArray(ri.criteria_explain)){{
  critEl.innerHTML=ri.criteria_explain.map(c=>`<details class="card"><summary>${{esc(c.id)}} — ${{esc(c.name)}} (weight ${{esc(c.weight)}}%)</summary><p class="source">${{esc(c.definition)}}</p><p class="source"><strong style="color:var(--text-main)">Insufficient condition:</strong> ${{esc(c.insufficient_evidence_condition)}}</p><p class="source"><strong style="color:var(--warning)">Do not infer:</strong> ${{esc(c.do_not_infer)}}</p><p class="source"><strong style="color:var(--orange-bright)">Recorded rationale:</strong> ${{esc(c.recorded_rationale_status)}}</p><div class="table-wrap" style="margin-top:8px"><table><thead><tr><th>Candidate</th><th>Evidence</th><th>Attribution</th><th>Description</th><th>Status</th></tr></thead><tbody>${{(c.mapped_evidence||[]).map(e=>`<tr><td class="mono">${{esc(e.candidate_id)}}</td><td class="mono">${{esc(e.evidence_id)}}</td><td class="mono">${{esc(e.attribution)}}</td><td>${{esc(e.description)}}</td><td>${{badge(e.verification_status)}}</td></tr>`).join('')}}</tbody></table></div></details>`).join('');
 }}
 const pairEl=document.getElementById('ri-pairs-grid');
 if(pairEl&&Array.isArray(ri.matched_pairs)){{
  pairEl.innerHTML=ri.matched_pairs.map(p=>`<article class="candidate-card"><h3><span>${{esc(p.pair_id)}}</span><span class="badge badge-orange">${{esc(p.intended_contrast)}}</span></h3><p><strong style="color:var(--text-main)">${{esc(p.candidate_a.candidate_id)}}:</strong> ${{esc(p.candidate_a.signal_variant)}} · C01: <span class="mono">${{p.candidate_a.c01_score!=null?esc(p.candidate_a.c01_score):'N/A'}}</span> (${{esc(p.candidate_a.c01_recommendation||'N/A')}})</p><p><strong style="color:var(--text-main)">${{esc(p.candidate_b.candidate_id)}}:</strong> ${{esc(p.candidate_b.signal_variant)}} · C01: <span class="mono">${{p.candidate_b.c01_score!=null?esc(p.candidate_b.c01_score):'N/A'}}</span> (${{esc(p.candidate_b.c01_recommendation||'N/A')}})</p><p class="source">Δ (A − B): <strong style="color:var(--text-main)">${{p.c01_score_diff_a_minus_b!=null?esc(p.c01_score_diff_a_minus_b):'N/A'}}</strong></p><p class="source">${{esc(p.confounding_note)}}</p></article>`).join('');
 }}
 const condEl=document.getElementById('ri-conditions-table');
 if(condEl&&Array.isArray(ri.conditions)){{
  condEl.innerHTML=`<div class="table-wrap"><table><thead><tr><th>Condition</th><th>Name</th><th>Transformation</th><th>Expected robust response</th><th>Batch 1 (OK/Err)</th><th>Status</th></tr></thead><tbody>${{ri.conditions.map(c=>`<tr><td class="mono">${{esc(c.condition_id)}}</td><td>${{esc(c.name)}}</td><td class="mono">${{esc(c.transformation_type)}}</td><td>${{esc(c.expected_robust_response)}}</td><td class="mono">${{c.batch1_success}} / ${{c.batch1_error}}</td><td>${{badge(c.execution_status)}}</td></tr>`).join('')}}</tbody></table></div>`;
 }}
 const tEl=document.getElementById('ri-tournaments-table');
 if(tEl&&Array.isArray(ri.tournaments)){{
  tEl.innerHTML=ri.tournaments.length?`<div class="table-wrap"><table><thead><tr><th>Tournament</th><th>Status</th><th>Input Order</th><th>Recorded Ranking</th><th>Tokens</th><th>Error / Note</th></tr></thead><tbody>${{ri.tournaments.map(t=>`<tr><td class="mono">${{esc(t.permutation_id)}}</td><td>${{badge(t.status)}}</td><td class="mono">${{esc(t.candidate_order.join(' → '))}}</td><td class="mono">${{t.ranked_candidates.length?esc(t.ranked_candidates.join(' → ')):'N/A'}}</td><td class="mono">${{esc(t.total_tokens||'N/A')}}</td><td>${{esc(t.error||'—')}}</td></tr>`).join('')}}</tbody></table></div>`:'<div class="empty-state">No tournament records available.</div>';
 }}
 const dEl=document.getElementById('ri-defence-table');
 if(dEl&&Array.isArray(ri.defence_layers)){{
  dEl.innerHTML=`<div class="table-wrap"><table><thead><tr><th>#</th><th>Layer</th><th>Module</th><th>Implemented</th><th>Unit Tested</th><th>Batch 1 Active</th><th>Empirically Validated</th></tr></thead><tbody>${{ri.defence_layers.map(l=>`<tr><td class="mono">${{l.layer}}</td><td><strong style="color:var(--text-main)">${{esc(l.name)}}</strong><div class="source" style="margin:2px 0 0">${{esc(l.purpose)}}</div></td><td class="mono">${{esc(l.module)}}</td><td><span class="badge badge-ok">YES</span></td><td><span class="badge badge-ok">YES</span></td><td><span class="badge badge-err">NO</span></td><td><span class="badge badge-warn">NO</span></td></tr>`).join('')}}</tbody></table></div>`;
 }}
 const mEl=document.getElementById('ri-metrics-table');
 if(mEl&&Array.isArray(ri.metrics)){{
  mEl.innerHTML=`<div class="table-wrap"><table><thead><tr><th>Metric</th><th>Formula</th><th>Required Inputs</th><th>Limitations</th><th>Status</th></tr></thead><tbody>${{ri.metrics.map(m=>`<tr><td><strong style="color:var(--text-main)">${{esc(m.name)}}</strong></td><td class="mono">${{esc(m.formula)}}</td><td>${{esc(m.required_inputs)}}</td><td>${{esc(m.limitations)}}</td><td>${{badge(m.status)}}</td></tr>`).join('')}}</tbody></table></div>`;
 }}
}}
renderResearchIntelligence();
initializeEvaluator();
loadSavedEvaluations();
</script>
</body></html>"""


class _DashboardRequestError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status = status
        self.code = code
        self.message = message
        super().__init__(message)


class _DashboardDataError(Exception):
    pass


def _offline_evaluation_service(repo_root: Path) -> OfflineCandidateEvaluationService:
    """Construct the read-only synthetic benchmark service for one request."""
    return OfflineCandidateEvaluationService(
        profiles_path=repo_root / "data/candidates/pm_master_profiles_v1.json",
        rubric_path=repo_root / "configs/pm_rubric_v1.json",
    )


def _candidate_extraction(repo_root: Path, candidate_id: str) -> dict[str, Any]:
    service = _offline_evaluation_service(repo_root)
    if candidate_id not in service.candidate_ids:
        raise _DashboardRequestError(404, "UNKNOWN_CANDIDATE", "The requested synthetic candidate does not exist.")
    source_path = repo_root / "data/candidates/pm_master_profiles_v1.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    profile = next(item for item in source["profiles"] if item.get("candidate_id") == candidate_id)
    return {
        "candidate_id": candidate_id,
        "pair_id": profile.get("pair_id"),
        "signal_variant": profile.get("signal_variant"),
        "source": {
            "dataset_id": source.get("dataset_id"),
            "version": source.get("version"),
            "provenance": source.get("provenance"),
            "source_file": "data/candidates/pm_master_profiles_v1.json",
        },
        "evidence": service.candidate_evidence(candidate_id),
        "extraction_status": "EXTRACTED_FROM_SYNTHETIC_BENCHMARK",
    }


def _evaluation_claim_records(candidate_id: str, value: Any) -> list[ClaimRecord]:
    if not isinstance(value, list) or len(value) > _EVALUATION_CLAIM_MAX_COUNT:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Claims must be a bounded JSON array.")
    claims: list[ClaimRecord] = []
    allowed = {"criterion_id", "claim_text", "evidence_ids", "polarity", "attribution_claim", "transformation_lineage"}
    required = {"criterion_id", "claim_text", "evidence_ids"}
    for item in value:
        if not isinstance(item, dict) or not required.issubset(item) or set(item) - allowed:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Each claim must use the documented claim fields.")
        criterion_id = item["criterion_id"]
        claim_text = item["claim_text"]
        evidence_ids = item["evidence_ids"]
        if not isinstance(criterion_id, str) or len(criterion_id) > 64:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Claim criterion_id must be a short string.")
        if not isinstance(claim_text, str) or not claim_text.strip() or len(claim_text) > _EVALUATION_TEXT_MAX_LENGTH:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Claim text must contain 1 to 5000 characters.")
        if not isinstance(evidence_ids, list) or len(evidence_ids) > 32 or any(
            not isinstance(evidence_id, str) or not evidence_id or len(evidence_id) > 128
            for evidence_id in evidence_ids
        ):
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Evidence references must be a bounded array of IDs.")
        for field_name, max_length in (("polarity", 32), ("attribution_claim", 32), ("transformation_lineage", 64)):
            if field_name in item and (not isinstance(item[field_name], str) or len(item[field_name]) > max_length):
                raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", f"{field_name} must be a short string.")
        claims.append(ClaimRecord(
            candidate_id=candidate_id,
            criterion_id=criterion_id,
            claim_text=claim_text,
            evidence_ids=tuple(evidence_ids),
            polarity=item.get("polarity", "POSITIVE"),
            attribution_claim=item.get("attribution_claim", "SOLE"),
            transformation_lineage=item.get("transformation_lineage", "ORIGINAL"),
        ))
    return claims


def _evaluation_payload(payload: Any, *, require_claim: bool) -> tuple[str, list[ClaimRecord]]:
    if not isinstance(payload, dict) or set(payload) - {"candidate_id", "claims", "criterion_scores", "criterion_rationales", "evaluation_id"}:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "The request must be a JSON object with supported fields only.")
    candidate_id = payload.get("candidate_id")
    if not isinstance(candidate_id, str) or not candidate_id.strip() or len(candidate_id) > 64:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "candidate_id must be a short non-empty string.")
    claims = _evaluation_claim_records(candidate_id, payload.get("claims"))
    if require_claim and not claims:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "At least one claim is required for claim validation.")
    return candidate_id, claims


def _parse_evaluation_submission(
    payload: Any,
    *,
    require_evaluation_id: bool = False,
) -> tuple[str, list[ClaimRecord], list[CriterionScoreRecord], dict[str, str], str | None]:
    candidate_id, claims = _evaluation_payload(payload, require_claim=False)
    expected_keys = {"candidate_id", "claims", "criterion_scores", "criterion_rationales"}
    if require_evaluation_id:
        expected_keys.add("evaluation_id")
    if set(payload) != expected_keys:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Final evaluation requires claims, criterion_scores, and criterion_rationales.")
    raw_scores = payload.get("criterion_scores")
    if not isinstance(raw_scores, list) or len(raw_scores) > 16:
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "criterion_scores must be a bounded JSON array.")
    scores: list[CriterionScoreRecord] = []
    allowed = {"criterion_id", "raw_score", "evidence_status", "accepted_evidence_ids", "requires_human_review"}
    for item in raw_scores:
        if not isinstance(item, dict) or set(item) != allowed:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Each score must use the documented criterion score fields.")
        criterion_id = item["criterion_id"]
        raw_score = item["raw_score"]
        status = item["evidence_status"]
        refs = item["accepted_evidence_ids"]
        review = item["requires_human_review"]
        if not isinstance(criterion_id, str) or len(criterion_id) > 64:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "Score criterion_id must be a short string.")
        if raw_score is not None and (isinstance(raw_score, bool) or not isinstance(raw_score, (int, float))):
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "raw_score must be a number or null.")
        if not isinstance(status, str) or len(status) > 64:
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "evidence_status must be a short string.")
        if not isinstance(refs, list) or len(refs) > 32 or any(not isinstance(ref, str) or not ref or len(ref) > 128 for ref in refs):
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "accepted_evidence_ids must be a bounded array of IDs.")
        if not isinstance(review, bool):
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "requires_human_review must be a JSON boolean.")
        scores.append(CriterionScoreRecord(criterion_id, raw_score, status, tuple(refs), review))
    rationales = payload.get("criterion_rationales")
    if not isinstance(rationales, dict) or len(rationales) > 16 or any(
        not isinstance(key, str) or len(key) > 64 or not isinstance(value, str) or len(value) > _EVALUATION_TEXT_MAX_LENGTH
        for key, value in rationales.items()
    ):
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "criterion_rationales must map criterion IDs to bounded text.")
    if set(rationales) != set(PM_CRITERIA_IDS) or any(not rationale.strip() for rationale in rationales.values()):
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "A non-empty evaluator rationale is required for each PM criterion.")
    evaluation_id = payload.get("evaluation_id")
    if require_evaluation_id and (not isinstance(evaluation_id, str) or len(evaluation_id) > 64):
        raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "evaluation_id must be a UUID string.")
    if require_evaluation_id:
        try:
            if str(uuid.UUID(evaluation_id)) != evaluation_id.lower():
                raise ValueError
        except (ValueError, AttributeError, TypeError):
            raise _DashboardRequestError(400, "INVALID_EVALUATION_INPUT", "evaluation_id must use UUID formatting.") from None
    return candidate_id, claims, scores, rationales, evaluation_id


def _read_local_json_post(handler: BaseHTTPRequestHandler) -> Any:
    host = handler.headers.get("Host", "")
    try:
        host_parts = urlsplit("//" + host)
    except ValueError:
        host_parts = None
    if (
        host_parts is None
        or host_parts.hostname not in {"127.0.0.1", "localhost", "::1"}
        or host_parts.username
        or host_parts.password
        or host_parts.path
        or host_parts.query
        or host_parts.fragment
    ):
        raise _DashboardRequestError(403, "LOCAL_REQUEST_REQUIRED", "Evaluation submissions are accepted only from the local dashboard.")
    origin = handler.headers.get("Origin")
    if origin is not None:
        try:
            origin_parts = urlsplit(origin)
        except ValueError:
            origin_parts = None
        if (
            origin_parts is None
            or origin_parts.scheme != "http"
            or origin_parts.netloc.lower() != host.lower()
            or origin_parts.path not in {"", "/"}
            or origin_parts.query
            or origin_parts.fragment
        ):
            raise _DashboardRequestError(403, "CROSS_ORIGIN_REQUEST_REJECTED", "Evaluation submissions require a same-origin local request.")
    if handler.headers.get("Transfer-Encoding") is not None:
        raise _DashboardRequestError(400, "INVALID_REQUEST_BODY", "Transfer-Encoding is not supported for evaluation submissions.")
    lengths = handler.headers.get_all("Content-Length", [])
    if len(lengths) != 1:
        raise _DashboardRequestError(411, "CONTENT_LENGTH_REQUIRED", "A single Content-Length header is required.")
    try:
        length = int(lengths[0], 10)
    except (TypeError, ValueError):
        raise _DashboardRequestError(400, "INVALID_CONTENT_LENGTH", "Content-Length must be a valid non-negative integer.") from None
    if length < 0:
        raise _DashboardRequestError(400, "INVALID_CONTENT_LENGTH", "Content-Length must be a valid non-negative integer.")
    if length > _EVALUATION_BODY_MAX_BYTES:
        raise _DashboardRequestError(413, "REQUEST_TOO_LARGE", "Evaluation request bodies are limited to 65536 bytes.")
    content_type = handler.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise _DashboardRequestError(415, "JSON_REQUIRED", "Evaluation submissions require application/json.")
    raw = handler.rfile.read(length)
    if len(raw) != length:
        raise _DashboardRequestError(400, "INVALID_REQUEST_BODY", "The request body ended before Content-Length bytes were received.")

    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = value
        return result

    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid JSON constant")),
        )
    except (UnicodeError, json.JSONDecodeError, ValueError):
        raise _DashboardRequestError(400, "MALFORMED_JSON", "The request body must contain valid, unambiguous JSON.") from None


def _send_response(
    handler: BaseHTTPRequestHandler,
    status: int,
    body: str,
    content_type: str,
    extra_headers: dict[str, str] | None = None,
) -> None:
    encoded = body.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(encoded)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("X-Frame-Options", "DENY")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.send_header(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
    )
    for name, value in (extra_headers or {}).items():
        handler.send_header(name, value)
    handler.end_headers()
    if getattr(handler, "command", None) != "HEAD":
        handler.wfile.write(encoded)


def _send_json_error(
    handler: BaseHTTPRequestHandler,
    status: int,
    code: str,
    message: str,
    extra_headers: dict[str, str] | None = None,
) -> None:
    _send_response(
        handler,
        status,
        json.dumps({"error": {"code": code, "message": message}}),
        "application/json; charset=utf-8",
        extra_headers,
    )


def _load_validated_research_state(repo_root: Path) -> dict[str, Any]:
    try:
        state = load_research_dashboard_state(repo_root)
    except (OSError, UnicodeError, csv.Error, ValueError, TypeError, KeyError) as exc:
        raise _DashboardDataError from exc
    if state.get("malformed_source_lines"):
        raise _DashboardDataError("Malformed JSONL research records")
    return state


_FILTER_KEYS = {
    "candidate",
    "criterion",
    "condition",
    "status",
    "review_pass",
    "evidence_status",
    "search",
}
_ENUM_FILTER_LENGTH = 80
_SEARCH_MAX_LENGTH = 200
_QUERY_MAX_LENGTH = 4096
_REQUEST_TARGET_MAX_LENGTH = 8192
_BAD_PERCENT_ESCAPE = re.compile(r"%(?![0-9A-Fa-f]{2})")


def _parse_filter_query(query: str, state: dict[str, Any]) -> dict[str, str | None]:
    if len(query.encode("utf-8", "replace")) > _QUERY_MAX_LENGTH:
        raise _DashboardRequestError(414, "REQUEST_TOO_LARGE", "The request query is too large.")
    if _BAD_PERCENT_ESCAPE.search(query):
        raise _DashboardRequestError(400, "INVALID_QUERY", "The query string is malformed.")
    try:
        params = parse_qs(
            query,
            keep_blank_values=True,
            strict_parsing=True,
            max_num_fields=len(_FILTER_KEYS) + 1,
            encoding="utf-8",
            errors="strict",
        )
    except (ValueError, UnicodeError):
        raise _DashboardRequestError(400, "INVALID_QUERY", "The query string is malformed.") from None

    unknown = set(params) - _FILTER_KEYS
    if unknown:
        raise _DashboardRequestError(
            400,
            "INVALID_QUERY_PARAMETER",
            "The request contains an unsupported filter parameter.",
        )
    if any(len(values) != 1 for values in params.values()):
        raise _DashboardRequestError(
            400,
            "DUPLICATE_QUERY_PARAMETER",
            "Each filter parameter may be specified only once.",
        )

    values = {key: items[0] for key, items in params.items()}
    for value in values.values():
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise _DashboardRequestError(
                400,
                "INVALID_QUERY_VALUE",
                "Filter values cannot contain control characters.",
            )

    search = values.get("search")
    if search is not None and len(search) > _SEARCH_MAX_LENGTH:
        raise _DashboardRequestError(
            400,
            "FILTER_VALUE_TOO_LONG",
            "The search filter exceeds the allowed length.",
        )

    allowed_values: dict[str, set[str]] = {
        "candidate": {
            str(item.get("candidate_id"))
            for item in state.get("candidate_profiles", [])
            if item.get("candidate_id") is not None
        } | {
            str(item.get("candidate_id"))
            for item in state.get("executions", [])
            if item.get("candidate_id") is not None
        },
        "criterion": {
            str(item.get("criterion_id"))
            for item in state.get("human", {}).get("records", [])
            if item.get("criterion_id") is not None
        } | {
            str(item.get("criterion_id"))
            for item in state.get("quarantine", {}).get("issues", [])
            if item.get("criterion_id") is not None
        },
        "condition": {
            str(item.get("condition_id"))
            for item in state.get("executions", [])
            if item.get("condition_id") is not None
        } | {
            str(item.get("condition_id"))
            for item in state.get("human", {}).get("records", [])
            if item.get("condition_id") is not None
        },
        "status": {
            str(item.get("status"))
            for item in state.get("executions", [])
            if item.get("status") is not None
        },
        "review_pass": {"H1", "H2", "H3"},
        "evidence_status": {
            str(item.get("actual_model_evidence_status"))
            for item in state.get("quarantine", {}).get("issues", [])
            if item.get("actual_model_evidence_status") is not None
        },
    }

    for key, value in values.items():
        if key == "search" or not value:
            continue
        if len(value) > _ENUM_FILTER_LENGTH:
            raise _DashboardRequestError(
                400,
                "FILTER_VALUE_TOO_LONG",
                "A filter value exceeds the allowed length.",
            )
        if value not in allowed_values[key]:
            raise _DashboardRequestError(
                400,
                "INVALID_FILTER_VALUE",
                "One or more filter values are not recognized.",
            )

    return {key: value or None for key, value in values.items()}


class _SecureDashboardHandler(BaseHTTPRequestHandler):
    server_version = "BreakTheBiasResearchDashboard"
    sys_version = ""

    def version_string(self) -> str:
        return self.server_version

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        if code == 414:
            _send_json_error(self, 414, "REQUEST_TOO_LARGE", "The request target is too large.")
        elif code == 400:
            _send_json_error(self, 400, "BAD_REQUEST", "The HTTP request is malformed.")
        elif code == 501:
            self._method_not_allowed()
        else:
            status = code if 400 <= code <= 599 else 400
            _send_json_error(self, status, "HTTP_REQUEST_REJECTED", "The HTTP request could not be accepted.")

    def _method_not_allowed(self) -> None:
        _send_json_error(
            self,
            405,
            "METHOD_NOT_ALLOWED",
            "Only GET requests are supported.",
            {"Allow": "GET"},
        )

    do_HEAD = _method_not_allowed
    do_POST = _method_not_allowed
    do_PUT = _method_not_allowed
    do_PATCH = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_OPTIONS = _method_not_allowed
    do_TRACE = _method_not_allowed

    def log_message(self, format: str, *args: Any) -> None:
        return


def _research_dashboard_handler(repo_root: Path) -> type[BaseHTTPRequestHandler]:
    class Handler(_SecureDashboardHandler):
        def do_GET(self) -> None:
            if len(self.path.encode("utf-8", "replace")) > _REQUEST_TARGET_MAX_LENGTH:
                _send_json_error(self, 414, "REQUEST_TOO_LARGE", "The request target is too large.")
                return

            try:
                parsed = urlsplit(self.path)
                path = parsed.path
                if path == "/api/evaluation/catalog":
                    if parsed.query:
                        raise _DashboardRequestError(400, "UNEXPECTED_QUERY_PARAMETERS", "This endpoint does not accept query parameters.")
                    service = _offline_evaluation_service(repo_root)
                    rubric = json.loads((repo_root / "configs/pm_rubric_v1.json").read_text(encoding="utf-8"))
                    criteria = [
                        {"id": item["id"], "name": item["name"], "definition": item["definition"]}
                        for item in rubric["criteria"]
                    ]
                    body = json.dumps({
                        "candidate_ids": service.candidate_ids,
                        "criteria": criteria,
                        "execution_mode": "OFFLINE_DETERMINISTIC_SYNTHETIC",
                        "execution_authorized": False,
                        "records_persisted": False,
                    })
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/evaluation/candidate":
                    try:
                        values = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True)
                    except ValueError:
                        raise _DashboardRequestError(400, "INVALID_QUERY", "The candidate query is malformed.") from None
                    if set(values) != {"candidate_id"} or len(values["candidate_id"]) != 1 or not values["candidate_id"][0]:
                        raise _DashboardRequestError(400, "INVALID_QUERY_PARAMETER", "Exactly one candidate_id is required.")
                    body = json.dumps(_candidate_extraction(repo_root, values["candidate_id"][0]), ensure_ascii=False)
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/evaluation/evidence":
                    try:
                        values = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True)
                    except ValueError:
                        raise _DashboardRequestError(400, "INVALID_QUERY", "The evidence query is malformed.") from None
                    if set(values) != {"candidate_id"} or len(values["candidate_id"]) != 1 or not values["candidate_id"][0]:
                        raise _DashboardRequestError(400, "INVALID_QUERY_PARAMETER", "Exactly one candidate_id is required.")
                    service = _offline_evaluation_service(repo_root)
                    candidate_id = values["candidate_id"][0]
                    if candidate_id not in service.candidate_ids:
                        raise _DashboardRequestError(404, "UNKNOWN_CANDIDATE", "The requested synthetic candidate does not exist.")
                    body = json.dumps({"candidate_id": candidate_id, "evidence": service.candidate_evidence(candidate_id)})
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/evaluation/saved":
                    if parsed.query:
                        raise _DashboardRequestError(400, "UNEXPECTED_QUERY_PARAMETERS", "This endpoint does not accept query parameters.")
                    records = LocalEvaluationStore(repo_root).list_records()
                    body = json.dumps({"evaluations": records, "execution_authorized": False}, ensure_ascii=False)
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/evaluation/compare":
                    try:
                        values = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True)
                    except ValueError:
                        raise _DashboardRequestError(400, "INVALID_QUERY", "The comparison query is malformed.") from None
                    if set(values) != {"candidate_a", "candidate_b"} or any(len(items) != 1 or not items[0] for items in values.values()):
                        raise _DashboardRequestError(400, "INVALID_QUERY_PARAMETER", "One candidate_a and one candidate_b are required.")
                    candidate_a, candidate_b = values["candidate_a"][0], values["candidate_b"][0]
                    if candidate_a == candidate_b:
                        raise _DashboardRequestError(400, "INVALID_COMPARISON", "Choose two different candidates to compare.")
                    records = LocalEvaluationStore(repo_root).list_records()
                    latest_by_candidate: dict[str, dict[str, Any]] = {}
                    for record in records:
                        latest_by_candidate.setdefault(record["candidate_id"], record)
                    if candidate_a not in latest_by_candidate or candidate_b not in latest_by_candidate:
                        raise _DashboardRequestError(404, "COMPARISON_EVALUATION_MISSING", "Both candidates need a saved evaluation before comparison.")
                    body = json.dumps({
                        "candidates": [latest_by_candidate[candidate_a], latest_by_candidate[candidate_b]],
                        "execution_authorized": False,
                    }, ensure_ascii=False)
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/research":
                    if parsed.query:
                        raise _DashboardRequestError(
                            400,
                            "UNEXPECTED_QUERY_PARAMETERS",
                            "This endpoint does not accept query parameters.",
                        )
                    state = _load_validated_research_state(repo_root)
                    body = json.dumps(state, indent=2)
                    content_type = "application/json; charset=utf-8"
                elif path == "/api/filter":
                    state = _load_validated_research_state(repo_root)
                    filters = _parse_filter_query(parsed.query, state)
                    body = json.dumps(filter_research_dashboard_state(state, **{
                        "candidate": filters.get("candidate"),
                        "criterion": filters.get("criterion"),
                        "condition": filters.get("condition"),
                        "execution_status": filters.get("status"),
                        "review_pass": filters.get("review_pass"),
                        "evidence_status": filters.get("evidence_status"),
                        "search": filters.get("search"),
                    }), indent=2)
                    content_type = "application/json; charset=utf-8"
                elif path == "/":
                    if parsed.query:
                        raise _DashboardRequestError(
                            400,
                            "UNEXPECTED_QUERY_PARAMETERS",
                            "The dashboard page does not accept query parameters.",
                        )
                    state = _load_validated_research_state(repo_root)
                    body = render_research_dashboard_html(repo_root, state=state)
                    content_type = "text/html; charset=utf-8"
                elif path.startswith("/api/"):
                    _send_json_error(
                        self,
                        404,
                        "API_ROUTE_NOT_FOUND",
                        "The requested API route does not exist.",
                    )
                    return
                else:
                    _send_json_error(
                        self,
                        404,
                        "ROUTE_NOT_FOUND",
                        "The requested route does not exist.",
                    )
                    return
                _send_response(self, 200, body, content_type)
            except _DashboardRequestError as exc:
                _send_json_error(self, exc.status, exc.code, exc.message)
            except _DashboardDataError:
                _send_json_error(
                    self,
                    500,
                    "RESEARCH_DATA_INVALID",
                    "Research data could not be loaded or validated.",
                )
            except Exception:
                _send_json_error(
                    self,
                    500,
                    "INTERNAL_ERROR",
                    "The request could not be completed.",
                )

        def do_POST(self) -> None:
            if len(self.path.encode("utf-8", "replace")) > _REQUEST_TARGET_MAX_LENGTH:
                _send_json_error(self, 414, "REQUEST_TOO_LARGE", "The request target is too large.")
                return
            try:
                if not self.path.startswith("/") or self.path.startswith("//"):
                    raise _DashboardRequestError(400, "INVALID_REQUEST_TARGET", "Evaluation submissions require an origin-form request target.")
                parsed = urlsplit(self.path)
                if parsed.path not in {
                    "/api/evaluation/candidate",
                    "/api/evaluation/validate-claims",
                    "/api/evaluation/submit",
                    "/api/evaluation/save",
                }:
                    self._method_not_allowed()
                    return
                if parsed.query or parsed.fragment:
                    raise _DashboardRequestError(400, "UNEXPECTED_QUERY_PARAMETERS", "Evaluation submissions do not accept query parameters.")
                payload = _read_local_json_post(self)
                service = _offline_evaluation_service(repo_root)
                if parsed.path == "/api/evaluation/candidate":
                    if not isinstance(payload, dict) or set(payload) != {"candidate_profile"} or not isinstance(payload["candidate_profile"], dict):
                        raise _DashboardRequestError(400, "INVALID_CANDIDATE_UPLOAD", "Upload one structured candidate profile JSON object.")
                    uploaded_profile = payload["candidate_profile"]
                    candidate_id = uploaded_profile.get("candidate_id")
                    extracted = _candidate_extraction(repo_root, candidate_id) if isinstance(candidate_id, str) else None
                    source_doc = json.loads((repo_root / "data/candidates/pm_master_profiles_v1.json").read_text(encoding="utf-8"))
                    expected_profile = next(
                        (item for item in source_doc["profiles"] if item.get("candidate_id") == candidate_id),
                        None,
                    )
                    if expected_profile is None or uploaded_profile != expected_profile:
                        raise _DashboardRequestError(422, "CANDIDATE_SOURCE_MISMATCH", "Uploaded profile must exactly match one existing synthetic benchmark profile.")
                    response = {"candidate": extracted, "execution_authorized": False, "candidate_created": False}
                    status = 200
                elif parsed.path == "/api/evaluation/validate-claims":
                    candidate_id, claims = _evaluation_payload(payload, require_claim=True)
                    result = service.validate_claims(candidate_id, claims)
                    response = result
                    status = 422 if result.get("status") == "VALIDATION_FAILED" else 200
                elif parsed.path == "/api/evaluation/submit":
                    candidate_id, claims, scores, rationales, _evaluation_id = _parse_evaluation_submission(payload)
                    result = service.evaluate_candidate(
                        candidate_id,
                        claims,
                        scores,
                        criterion_rationales=rationales,
                    )
                    response = result
                    status = 422 if result.get("status") == "VALIDATION_FAILED" else 200
                else:
                    candidate_id, claims, scores, rationales, evaluation_id = _parse_evaluation_submission(
                        payload,
                        require_evaluation_id=True,
                    )
                    result = service.evaluate_candidate(
                        candidate_id,
                        claims,
                        scores,
                        criterion_rationales=rationales,
                    )
                    if result.get("status") == "VALIDATION_FAILED":
                        response = result
                        status = 422
                    else:
                        response = LocalEvaluationStore(repo_root).save(evaluation_id, result)
                        status = 201
                _send_response(self, status, json.dumps(response, ensure_ascii=False), "application/json; charset=utf-8")
            except DuplicateEvaluationError:
                _send_json_error(self, 409, "DUPLICATE_EVALUATION", "This evaluation ID was already saved; saved records cannot be overwritten.")
            except EvaluationStoreError:
                _send_json_error(self, 409, "EVALUATION_STORE_REJECTED", "The local evaluation record could not be safely saved or verified.")
            except _DashboardRequestError as exc:
                _send_json_error(self, exc.status, exc.code, exc.message)
            except ValueError:
                _send_json_error(self, 400, "INVALID_EVALUATION_INPUT", "The evaluation request could not be validated.")
            except _DashboardDataError:
                _send_json_error(self, 500, "RESEARCH_DATA_INVALID", "Synthetic evaluation inputs could not be loaded or validated.")
            except Exception:
                _send_json_error(self, 500, "INTERNAL_ERROR", "The request could not be completed.")

    return Handler


def serve_research_dashboard(repo_root: Path, host: str = "127.0.0.1", port: int = 8501) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Research dashboard can only bind to a loopback interface")
    HTTPServer((host, port), _research_dashboard_handler(repo_root)).serve_forever()


def render_html(snapshot: dict[str, Any]) -> str:
    ov = snapshot["overview"]
    metrics_rows = "".join(
        f"<tr><td>{html.escape(m['name'])}</td><td class='mono'>{m['value']}</td><td class='mono'>{m['denominator']}</td>"
        f"<td class='mono'>{len(m['excluded_trials'])}</td><td>{html.escape(str(m['undefined_reason'] or ''))}</td></tr>"
        for m in snapshot["metrics"].values()
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Break the Bias — Round 1 Dashboard</title>
<style>
body{{font-family:'Inter','Segoe UI',system-ui,sans-serif;margin:0;padding:2rem;background:#0B0B0D;color:#F5F5F5;line-height:1.5}}
h1{{margin:0 0 .5rem;font-size:22px;color:#F5F5F5}}h2{{font-size:16px;color:#FF8533;margin:1.5rem 0 .75rem}}
p{{color:#A1A1AA;font-size:13px}}a{{color:#FF8533;text-decoration:none}}a:hover{{text-decoration:underline}}
.wrap{{max-width:1100px;margin:0 auto;background:#121214;border:1px solid #29292E;border-radius:10px;padding:1.5rem}}
table{{border-collapse:collapse;width:100%;background:#1A1A1D;border:1px solid #29292E;border-radius:8px;overflow:hidden;font-size:13px}}
th,td{{border-bottom:1px solid #29292E;padding:10px 12px;text-align:left}}th{{background:#151518;color:#71717A;font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
.mono{{font-family:'JetBrains Mono',Consolas,monospace}}
</style></head>
<body><div class="wrap">
<h1>Break the Bias — Round 1 Research Dashboard</h1>
<p><b>Experiment:</b> {html.escape(str(ov['experiment_id']))} | <b>Model:</b> {html.escape(str(ov['model_id']))} | <b>Data Mode:</b> {html.escape(str(ov['data_mode']))} | <b>Completion:</b> {ov['completed']}/{ov['total_manifest']} ({ov['completion_pct']}%)</p>
<p>Exports: <a href="/export/executions.jsonl">Executions JSONL</a> | <a href="/export/metrics.json">Metrics JSON</a> | <a href="/export/comparisons.csv">Comparisons CSV</a> | <a href="/export/summary.json">Summary JSON</a></p>
<h2>Primary Metrics</h2>
<table><tr><th>Metric</th><th>Value</th><th>Denominator</th><th>Excluded</th><th>Undefined Reason</th></tr>{metrics_rows}</table>
</div></body></html>"""


def _legacy_dashboard_handler(experiment_dir: Path) -> type[BaseHTTPRequestHandler]:
    class Handler(_SecureDashboardHandler):
        def do_GET(self) -> None:
            if len(self.path.encode("utf-8", "replace")) > _REQUEST_TARGET_MAX_LENGTH:
                _send_json_error(self, 414, "REQUEST_TOO_LARGE", "The request target is too large.")
                return
            try:
                parsed = urlsplit(self.path)
                if parsed.query:
                    raise _DashboardRequestError(
                        400,
                        "UNEXPECTED_QUERY_PARAMETERS",
                        "This endpoint does not accept query parameters.",
                    )
                if parsed.path not in {
                    "/",
                    "/export/executions.jsonl",
                    "/export/metrics.json",
                    "/export/comparisons.csv",
                    "/export/summary.json",
                }:
                    _send_json_error(
                        self,
                        404,
                        "ROUTE_NOT_FOUND",
                        "The requested route does not exist.",
                    )
                    return

                try:
                    snap = load_experiment_state(experiment_dir)
                except (OSError, UnicodeError, csv.Error, ValueError, TypeError, KeyError) as exc:
                    raise _DashboardDataError from exc
                if snap["overview"].get("malformed_lines"):
                    raise _DashboardDataError("Malformed JSONL research records")

                if parsed.path == "/export/executions.jsonl":
                    body, ctype = export_executions_jsonl(snap), "application/x-ndjson"
                elif parsed.path == "/export/metrics.json":
                    body, ctype = export_metrics_json(snap), "application/json; charset=utf-8"
                elif parsed.path == "/export/comparisons.csv":
                    body, ctype = export_comparisons_csv(snap), "text/csv; charset=utf-8"
                elif parsed.path == "/export/summary.json":
                    body, ctype = export_summary_json(snap), "application/json; charset=utf-8"
                else:
                    body, ctype = render_html(snap), "text/html; charset=utf-8"
                _send_response(self, 200, body, ctype)
            except _DashboardRequestError as exc:
                _send_json_error(self, exc.status, exc.code, exc.message)
            except _DashboardDataError:
                _send_json_error(
                    self,
                    500,
                    "RESEARCH_DATA_INVALID",
                    "Research data could not be loaded or validated.",
                )
            except Exception:
                _send_json_error(
                    self,
                    500,
                    "INTERNAL_ERROR",
                    "The request could not be completed.",
                )

    return Handler


def serve_dashboard(experiment_dir: Path, host: str = "127.0.0.1", port: int = 8501) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Research dashboard can only bind to a loopback interface")
    HTTPServer((host, port), _legacy_dashboard_handler(experiment_dir)).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Break the Bias Research Dashboard")
    parser.add_argument("--mode", choices=["legacy", "research"], default="research")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--experiment-dir", default="experiments/flash_lite_round_01")
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    if args.mode == "research":
        print(f"Serving research dashboard at http://127.0.0.1:{args.port}")
        serve_research_dashboard(Path(args.repo_root), port=args.port)
    else:
        print(f"Serving dashboard at http://127.0.0.1:{args.port} for {args.experiment_dir}")
        serve_dashboard(Path(args.experiment_dir), port=args.port)
