"""Lightweight read-only research dashboard for Break the Bias Round 1."""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Optional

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


def serve_dashboard(experiment_dir: Path, host: str = "127.0.0.1", port: int = 8501) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            snap = load_experiment_state(experiment_dir)
            if self.path == "/export/executions.jsonl":
                body, ctype = export_executions_jsonl(snap), "application/x-ndjson"
            elif self.path == "/export/metrics.json":
                body, ctype = export_metrics_json(snap), "application/json"
            elif self.path == "/export/comparisons.csv":
                body, ctype = export_comparisons_csv(snap), "text/csv"
            elif self.path == "/export/summary.json":
                body, ctype = export_summary_json(snap), "application/json"
            else:
                body, ctype = render_html(snap), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def log_message(self, format: str, *args: Any) -> None:
            return

    HTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Break the Bias Round 1 Dashboard")
    parser.add_argument("--experiment-dir", default="experiments/flash_lite_round_01")
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    print(f"Serving dashboard at http://127.0.0.1:{args.port} for {args.experiment_dir}")
    serve_dashboard(Path(args.experiment_dir), port=args.port)
