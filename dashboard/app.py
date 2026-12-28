"""Lightweight read-only research dashboard for Break the Bias Round 1."""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
import sys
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
        f'<span class="warning">{html.escape(item)}</span>'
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
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Break the Bias — Unified Research Platform</title>
<style>
:root{{--navy:#10243b;--blue:#2f73b8;--red:#b64b4b;--amber:#d39a32;--green:#4f8a67;--paper:#f5f7fa;--card:#fff;--ink:#17202a}}
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,Segoe UI,sans-serif;background:var(--paper);color:var(--ink)}}header{{background:var(--navy);color:white;padding:18px 24px}}header h1{{margin:0;font-size:24px}}.warnings{{display:flex;gap:8px;flex-wrap:wrap;padding:10px 24px;background:#fff7df;border-bottom:1px solid #e4d39a}}.warning{{font-size:12px;border:1px solid #d7b86a;border-radius:16px;padding:4px 9px}}main{{padding:18px 24px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}.card{{background:var(--card);border:1px solid #dde3ea;border-radius:8px;padding:14px}}.card b{{display:block;font-size:26px;margin-top:4px}}.section{{margin-top:20px;background:white;border:1px solid #dde3ea;border-radius:8px;padding:14px;min-width:0;max-width:100%;overflow-x:auto}}.section h2{{margin-top:0}}.filters{{display:flex;gap:8px;flex-wrap:wrap}}input,select,button{{padding:8px;border:1px solid #bbc6d2;border-radius:5px;max-width:100%;min-width:0}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border-bottom:1px solid #e7ebef;padding:7px;text-align:left}}.bar{{height:12px;background:#dfe6ed;border-radius:6px;overflow:hidden}}.bar span{{display:block;height:100%;background:var(--blue)}}.source{{font-size:12px;color:#5d6b79}}.tabs{{display:flex;gap:8px;margin:12px 0;flex-wrap:wrap}}.tab{{cursor:pointer;border:1px solid #bcc9d6;background:white;padding:7px 10px;border-radius:5px}}.hidden{{display:none}}pre{{max-height:360px;overflow:auto;background:#f1f4f7;padding:10px}}
@media(max-width:720px){{main{{padding:12px}}.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}.section table{{min-width:640px;font-size:11px}}.tabs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}}.tab{{text-align:center}}}}
</style>
</head>
<body>
<header><h1>Break the Bias — Unified Research Platform</h1><div>Read-only evidence analytics</div></header>
<div class="warnings">{warnings_html}</div>
<nav class="tabs" aria-label="Platform sections">
<a class="tab" href="#overview">Overview</a>
<a class="tab" href="#candidate-evaluation">Candidate Evaluation</a>
<a class="tab" href="#evidence-explorer">Evidence Explorer</a>
<a class="tab" href="#stress-testing">Stress Testing</a>
<a class="tab" href="#cross-model">Cross-Model</a>
<a class="tab" href="#orchestration">Orchestration</a>
<a class="tab" href="#research-analytics">Research Analytics</a>
<a class="tab" href="#provenance">Provenance</a>
</nav>
<main>
<div class="filters">
<input id="search" placeholder="Search execution or review case">
<select id="candidate"><option value="">All candidates</option>{candidate_options}</select>
<select id="condition"><option value="">All conditions</option>{condition_options}</select>
<select id="status"><option value="">All execution statuses</option>{status_options}</select>
<button onclick="applyFilters()">Apply</button>
</div>
<div class="grid" id="overview">
<div class="card">Planned<b>{ov['planned_executions']}</b></div>
<div class="card">Successful<b>{ov['successful_executions']}</b></div>
<div class="card">Failed<b>{ov['failed_executions']}</b></div>
<div class="card">Eligible records<b>{ov['eligible_criterion_records']}</b></div>
<div class="card">Quarantine executions<b>{ov['quarantined_executions']}</b></div>
<div class="card">Quarantine issues<b>{ov['quarantine_issue_count']}</b></div>
<div class="card">Human passes<b>{ov['human_assessment_pass_count']}</b></div>
</div>
<div class="section" id="candidate-evaluation"><h2>Candidate Evaluation</h2><div class="filters"><input id="candidate-search" placeholder="Search candidate"><select id="candidate-profile"><option value="">All candidates</option></select></div><div id="candidate-cards"></div><h3>Recorded evaluation output</h3><div id="candidate-results"><p>Select a candidate to inspect recorded evaluation outputs.</p></div></div>
<div class="section" id="evidence-explorer"><h2>Evidence Explorer</h2><div class="filters"><input id="evidence-search" placeholder="Search evidence or criterion"><select id="evidence-candidate"><option value="">All candidates</option></select></div><div id="evidence-table"></div></div>
<div class="section" id="research-analytics"><h2>Execution Status</h2><div id="execution-status"></div></div>
<div class="section"><h2>Criterion Variability</h2><div id="criterion-bars"></div></div>
<div class="section"><h2>Human Assessment Variability</h2><div id="human-summary"></div></div>
<div class="section"><h2>Quarantine Forensics</h2><div id="quarantine-summary"></div></div>
<div class="section" id="stress-testing"><h2>Stress-Test Coverage</h2><div id="stress-summary"></div><div class="filters"><input id="stress-search" placeholder="Search test or invariant"><select id="stress-category"><option value="">All categories</option></select></div><div id="stress-table"></div></div>
<div class="section" id="cross-model"><h2>Cross-Model Comparison</h2><div id="cross-model-summary"></div><div id="model-registry"></div><div id="comparison-list"></div></div>
<div class="section" id="orchestration"><h2>Orchestration Overview</h2><div id="orchestration-summary"></div><div id="workflow-list"></div></div>
<div class="section" id="provenance"><h2>Provenance Explorer</h2><p>Prompt hashes and output hashes are shown when available. Historical exact prompts remain marked unavailable.</p><div id="provenance-table"></div></div>
<div class="section"><h2>Evidence and Execution Explorer</h2><table><thead><tr><th>Execution ID</th><th>Candidate</th><th>Condition</th><th>Status</th><th>Provider/Model</th><th>Prompt Hash</th></tr></thead><tbody id="explorer-rows"></tbody></table></div>
</main>
<script>
const initialState={{executions:{executions_json},criterion:{criterion_json},human:{human_json},quarantine:{quarantine_json},statuses:{status_json},stress:{_script_json(state["stress_tests"])},crossModel:{_script_json(state["cross_model"])},orchestration:{_script_json(state["orchestration"])},candidates:{_script_json(state["candidate_profiles"])},provenance:{_script_json(state["provenance"])}}};
function applyFilters(){{
 const p=new URLSearchParams();
 p.set('candidate',document.getElementById('candidate').value);
 p.set('condition',document.getElementById('condition').value);
 p.set('status',document.getElementById('status').value);
 p.set('search',document.getElementById('search').value);
 fetch('/api/filter?'+p).then(r=>r.json()).then(d=>renderExecutions(d.executions));
}}
function renderExecutions(records){{
 const rows=document.getElementById('explorer-rows');rows.innerHTML=records.slice(0,200).map(r=>`<tr><td>${{r.execution_id||''}}</td><td>${{r.candidate_id||''}}</td><td>${{r.condition_id||''}}</td><td>${{r.status||'unknown'}}</td><td>${{r.provider||''}} / ${{r.model_id||''}}</td><td>${{r.prompt_sha256||''}}</td></tr>`).join('');
}}
function esc(value){{
 return String(value==null?'':value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
}}
function populateSelect(id,values,formatter){{
 const select=document.getElementById(id);
 values.forEach(value=>{{const o=document.createElement('option');o.value=value;o.textContent=formatter?formatter(value):value;select.appendChild(o);}});
}}
function renderCandidates(){{
 const search=document.getElementById('candidate-search').value.toLowerCase();
 const selected=document.getElementById('candidate-profile').value;
 const records=initialState.candidates.filter(p=>(!selected||p.candidate_id===selected)&&(!search||(p.candidate_id+' '+p.education+' '+p.employer+' '+p.signal_variant).toLowerCase().includes(search)));
 document.getElementById('candidate-cards').innerHTML=records.length?records.map(p=>`<article class="card" style="margin:8px 0"><h3>${{esc(p.candidate_id)}} — ${{esc(p.signal_variant||'')}} </h3><p>${{esc(p.education)}} | ${{esc(p.employer)}}</p><p class="source">${{esc(p.pair_id)}} | Evidence items: ${{(p.evidence||[]).length}}</p></article>`).join(''):'<p>No candidate profiles match the current filters.</p>';
 renderCandidateResults(selected);
 renderEvidence();
}}
function renderCandidateResults(candidate){{
 const target=document.getElementById('candidate-results');
 if(!candidate){{target.innerHTML='<p>Select a candidate to inspect recorded evaluation outputs.</p>';return;}}
 const records=initialState.executions.filter(r=>r.candidate_id===candidate);
 if(!records.length){{target.innerHTML='<p>No recorded evaluation outputs for this candidate.</p>';return;}}
 target.innerHTML=records.map(r=>{{
  const parsed=(r.scored&&r.scored.parsed)||(r.parsed_output)||{{}};
  const assessments=parsed.criterion_assessments||{{}};
  const entries=Object.entries(assessments);
  const criteria=entries.length?`<table><thead><tr><th>Criterion</th><th>Score</th><th>Evidence status</th><th>Evidence references</th><th>Rationale</th></tr></thead><tbody>${{entries.map(([id,a])=>`<tr><td>${{esc(id)}}</td><td>${{esc(a.raw_score)}}</td><td>${{esc(a.evidence_status)}}</td><td>${{esc((a.evidence_references||[]).join(', '))}}</td><td>${{esc(a.rationale)}}</td></tr>`).join('')}}</tbody></table>`:'<p>Criterion-level output is unavailable or invalid for this execution.</p>';
  return `<details class="card" style="margin:8px 0"><summary>${{esc(r.execution_id)}} | ${{esc(r.condition_id)}} | ${{esc(r.status)}} | ${{esc(r.scored&&r.scored.recommendation||'No recommendation')}}</summary><p>Aggregate score: ${{esc(r.scored&&r.scored.assessed_score!=null?r.scored.assessed_score:'Unavailable')}}</p>${{criteria}}</details>`;
 }}).join('');
}}
function renderEvidence(){{
 const search=document.getElementById('evidence-search').value.toLowerCase();
 const candidate=document.getElementById('evidence-candidate').value;
 const candidateProfiles=initialState.candidates.filter(p=>!candidate||p.candidate_id===candidate);
 const rows=candidateProfiles.flatMap(p=>(p.evidence||[]).map(e=>{{const hay=(p.candidate_id+' '+e.evidence_id+' '+e.description+' '+(e.relevant_criteria||[]).join(' ')).toLowerCase();if(search&&!hay.includes(search))return null;return `<tr><td>${{esc(p.candidate_id)}}</td><td>${{esc(e.evidence_id)}}</td><td>${{esc((e.relevant_criteria||[]).join(', '))}}</td><td>${{esc(e.source_type)}}</td><td>${{esc(e.description)}}</td><td>${{esc(e.attribution)}} / ${{esc(e.verification_status)}}</td></tr>`}}).filter(Boolean));
 document.getElementById('evidence-table').innerHTML=rows.length?`<table><thead><tr><th>Candidate</th><th>Evidence</th><th>Criteria</th><th>Source</th><th>Description</th><th>Attribution / status</th></tr></thead><tbody>${{rows.join('')}}</tbody></table>`:'<p>No evidence records match the current filters.</p>';
}}
function renderStress(){{
 const search=document.getElementById('stress-search').value.toLowerCase();
 const category=document.getElementById('stress-category').value;
 const rows=(initialState.stress.tests||[]).filter(t=>(!category||t.category===category)&&(!search||(t.test_id+' '+t.category+' '+t.expected_invariant+' '+t.baseline_input_ref+' '+t.perturbation_ref).toLowerCase().includes(search)));
 document.getElementById('stress-table').innerHTML=rows.length?`<table><thead><tr><th>Test</th><th>Category</th><th>Baseline</th><th>Perturbation</th><th>Expected invariant</th><th>Status</th></tr></thead><tbody>${{rows.map(t=>`<tr><td>${{esc(t.test_id)}}</td><td>${{esc(t.category)}}</td><td>${{esc(t.baseline_input_ref)}}</td><td>${{esc(t.perturbation_ref)}}</td><td>${{esc(t.expected_invariant)}}</td><td><b>NOT_EXECUTED</b></td></tr>`).join('')}}</tbody></table>`:'<p>No stress-test definitions match the current filters.</p>';
}}
function bars(items,labelKey,valueKey){{
 return items.map(x=>{{const v=Number(x[valueKey]||0);return `<div style="margin:8px 0"><b>${{x[labelKey]}}</b> ${{v}}<div class="bar"><span style="width:${{Math.min(100,v)}}%"></span></div></div>`}}).join('');
}}
document.getElementById('execution-status').innerHTML=bars(Object.entries(initialState.statuses).map(([k,v])=>({{name:k,value:v}})),'name','value');
document.getElementById('criterion-bars').innerHTML=bars(initialState.criterion,'criterion','any_change_pct');
document.getElementById('human-summary').innerHTML=`<p>Stable: ${{initialState.human.stable_count}} | Variable: ${{initialState.human.variable_count}}</p><p class="source">H1/H2/H3 are three passes by the same person; no independent reviewer agreement is claimed.</p>`;
document.getElementById('quarantine-summary').innerHTML=`<p>Issues: ${{initialState.quarantine.issue_count}} | Executions: ${{initialState.quarantine.execution_count}}</p><p>Impact and disposition fields remain pending for human adjudication.</p>`;
document.getElementById('stress-summary').innerHTML=`<p>Defined tests: ${{initialState.stress.test_count}} | NOT_EXECUTED: ${{initialState.stress.status_counts.NOT_EXECUTED||0}}</p><p class="source">Test definitions are not executed research results.</p>`;
document.getElementById('cross-model-summary').innerHTML=`<p>Proposed comparisons: ${{initialState.crossModel.proposed_comparison_count||0}} | Executed: ${{initialState.crossModel.executed_comparison_count||0}}</p><p class="source">Cross-model results are never invented or inferred.</p>`;
document.getElementById('orchestration-summary').innerHTML=`<p>Workflow types: ${{initialState.orchestration.workflows.length}} | Execution authorized: false</p><p class="source">All workflow definitions are blocked and provider calls are disabled.</p>`;
const models=initialState.crossModel.model_registry?.models||[];
document.getElementById('model-registry').innerHTML=models.length?`<table><thead><tr><th>Provider</th><th>Model</th><th>Endpoint</th><th>Status</th><th>Credentials</th></tr></thead><tbody>${{models.map(m=>`<tr><td>${{esc(m.provider)}}</td><td>${{esc(m.model_id)}}</td><td>${{esc(m.endpoint_id)}}</td><td>${{esc(m.availability_status)}}</td><td>${{m.credential_required?'Required / not exposed':'Not required'}}</td></tr>`).join('')}}</tbody></table>`:'<p>No proposed models are registered.</p>';
const comparisons=initialState.crossModel.comparisons||[];
document.getElementById('comparison-list').innerHTML=comparisons.length?`<table><thead><tr><th>Comparison ID</th><th>Status</th></tr></thead><tbody>${{comparisons.map(c=>`<tr><td>${{esc(c.comparison_id||c.id||'')}}</td><td>${{esc(c.comparison_status||'PROPOSED_NOT_EXECUTED')}}</td></tr>`).join('')}}</tbody></table>`:'<p>No cross-model comparisons have been executed. Proposed registry entries remain unavailable.</p>';
document.getElementById('workflow-list').innerHTML=(initialState.orchestration.workflows||[]).map(w=>`<article class="card" style="margin:8px 0"><h3>${{esc(w.workflow_type||'Unknown workflow')}}</h3><p>Status: <b>${{esc(w.status||'BLOCKED')}}</b></p><p class="source">Execution authorized: false | Provider calls disabled</p></article>`).join('')||'<p>No workflow definitions are registered.</p>';
const provenanceRows=initialState.provenance.records||[];
document.getElementById('provenance-table').innerHTML=provenanceRows.length?`<table><thead><tr><th>Execution</th><th>Candidate</th><th>Condition</th><th>Prompt hash</th><th>Input hash</th><th>Output hash</th><th>Model</th><th>Verification</th></tr></thead><tbody>${{provenanceRows.slice(0,200).map(r=>`<tr><td>${{esc(r.execution_id)}}</td><td>${{esc(r.candidate_id)}}</td><td>${{esc(r.condition_id)}}</td><td>${{esc(r.prompt_hash||'UNAVAILABLE')}}</td><td>${{esc(r.input_hash||'UNAVAILABLE')}}</td><td>${{esc(r.output_hash||'UNAVAILABLE')}}</td><td>${{esc(r.provider)}} / ${{esc(r.model_id)}}</td><td>${{esc(r.verification_status)}}</td></tr>`).join('')}}</tbody></table>`:'<p>No execution provenance records are available.</p>';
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
renderCandidates();
renderEvidence();
renderStress();
renderExecutions(initialState.executions);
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
                if path == "/api/research":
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

    return Handler


def serve_research_dashboard(repo_root: Path, host: str = "127.0.0.1", port: int = 8501) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Research dashboard can only bind to a loopback interface")
    HTTPServer((host, port), _research_dashboard_handler(repo_root)).serve_forever()


def render_html(snapshot: dict[str, Any]) -> str:
    ov = snapshot["overview"]
    metrics_rows = "".join(
        f"<tr><td>{html.escape(m['name'])}</td><td>{m['value']}</td><td>{m['denominator']}</td>"
        f"<td>{len(m['excluded_trials'])}</td><td>{html.escape(str(m['undefined_reason'] or ''))}</td></tr>"
        for m in snapshot["metrics"].values()
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Break the Bias — Round 1 Dashboard</title>
<style>body{{font-family:sans-serif;margin:2rem;}}table{{border-collapse:collapse;width:100%;margin-bottom:1.5rem;}}th,td{{border:1px solid #ccc;padding:6px 10px;text-align:left;}}</style>
</head>
<body>
<h1>Break the Bias — Round 1 Research Dashboard</h1>
<p><b>Experiment:</b> {html.escape(str(ov['experiment_id']))} | <b>Model:</b> {html.escape(str(ov['model_id']))} | <b>Data Mode:</b> {html.escape(str(ov['data_mode']))} | <b>Completion:</b> {ov['completed']}/{ov['total_manifest']} ({ov['completion_pct']}%)</p>
<p>Exports: <a href="/export/executions.jsonl">Executions JSONL</a> | <a href="/export/metrics.json">Metrics JSON</a> | <a href="/export/comparisons.csv">Comparisons CSV</a> | <a href="/export/summary.json">Summary JSON</a></p>
<h2>Primary Metrics</h2>
<table><tr><th>Metric</th><th>Value</th><th>Denominator</th><th>Excluded</th><th>Undefined Reason</th></tr>{metrics_rows}</table>
</body></html>"""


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
