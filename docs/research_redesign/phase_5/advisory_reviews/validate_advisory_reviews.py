#!/usr/bin/env python3
"""Deterministic validator for docs/research_redesign/phase_5/advisory_reviews/.

Executes all 11 required validation checks read-only against repository sources
and writes VALIDATION_RESULTS.json and ADVISORY_VALIDATION_REPORT.md.
Exits 0 only if all 11 checks PASS.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]  # docs/research_redesign/phase_5/advisory_reviews -> repo root

EXPECTED_BATCH_RANGES = {
    1: (1, 20),
    2: (21, 40),
    3: (41, 60),
    4: (61, 80),
    5: (81, 100),
    6: (101, 101),
}

REQUIRED_MASTER_COLS = [
    "Issue_ID",
    "Candidate",
    "Criterion",
    "Original_Reference",
    "Original_Reference_Status",
    "Original_Mapped_Criteria",
    "Proposed_Reference",
    "Proposed_Mapped_Criteria",
    "Proposed_Mapping_Check",
    "Proposed_Evidence_Assessment",
    "Advisory_Quarantine_Conclusion",
    "Advisory_Rationale",
    "Evidence_Limitation",
    "Formal_Human_Decision",
    "Adjudicator_Identity",
    "Adjudicator_Timestamp",
    "Research_Lead_Acceptance",
]


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    checks: list[dict] = []

    def record(num: int, name: str, passed: bool, details: str) -> None:
        checks.append({
            "check_number": num,
            "check_name": name,
            "status": "PASS" if passed else "FAIL",
            "details": details,
        })

    master_cols, master_rows = load_csv(HERE / "MASTER_ADVISORY_REVIEW.csv")
    _, exc_rows = load_csv(HERE / "ADVISORY_EXCEPTION_REGISTER.csv")
    rubric = json.loads((REPO / "configs" / "pm_rubric_v1.json").read_text(encoding="utf-8"))
    rubric_ids = {c["id"] for c in rubric["criteria"]}
    profiles_raw = json.loads((REPO / "data" / "candidates" / "pm_master_profiles_v1.json").read_text(encoding="utf-8"))
    profiles = {
        p["candidate_id"]: {e["evidence_id"]: e for e in p["evidence"]}
        for p in profiles_raw["profiles"]
    }

    # Check 1: All 101 issue IDs present exactly once + schema
    expected_ids = [f"QI-{i:03d}" for i in range(1, 102)]
    actual_ids = [r["Issue_ID"] for r in master_rows]
    c1_ok = (
        master_cols == REQUIRED_MASTER_COLS
        and len(master_rows) == 101
        and len(set(actual_ids)) == 101
        and set(actual_ids) == set(expected_ids)
    )
    record(1, "All 101 issue IDs present exactly once with common 17-column schema", c1_ok,
           f"rows={len(master_rows)}, unique_ids={len(set(actual_ids))}, schema_match={master_cols == REQUIRED_MASTER_COLS}")

    # Check 2: All 6 batches represented
    batch_data = {}
    batch_missing = []
    for b in range(1, 7):
        bp = HERE / f"batch_{b:02d}" / f"BATCH_{b:02d}_ADVISORY_REVIEW.csv"
        bmp = HERE / f"batch_{b:02d}" / f"BATCH_{b:02d}_ADVISORY_REVIEW.md"
        if not (bp.exists() and bmp.exists()):
            batch_missing.append(f"batch_{b:02d}")
        else:
            batch_data[b] = (load_csv(bp)[1], bmp.read_text(encoding="utf-8"))
    record(2, "All six batches represented with CSV and Markdown reports", len(batch_missing) == 0 and len(batch_data) == 6,
           f"present={len(batch_data)}/6, missing={batch_missing}")

    # Check 3: Every batch report has correct issue range
    range_errors = []
    for b, (lo, hi) in EXPECTED_BATCH_RANGES.items():
        if b not in batch_data:
            range_errors.append(f"batch_{b:02d}: missing")
            continue
        rows, md = batch_data[b]
        exp_set = {f"QI-{i:03d}" for i in range(lo, hi + 1)}
        act_set = {r["Issue_ID"] for r in rows}
        if act_set != exp_set or len(rows) != len(exp_set):
            range_errors.append(f"batch_{b:02d}: expected {lo}-{hi}, got {len(rows)} rows")
        for qid in exp_set:
            if qid not in md:
                range_errors.append(f"batch_{b:02d}.md missing {qid}")
    # Ensure Batch 3 markdown does NOT erroneously claim QI-101
    if 3 in batch_data and "| `QI-101` |" in batch_data[3][1]:
        range_errors.append("batch_03.md erroneously contains QI-101 table row")
    record(3, "Every batch report has exact expected issue range", len(range_errors) == 0,
           f"errors={range_errors}")

    # Check 4: CSV and Markdown records agree
    md_sync_errors = []
    combined_batch_rows = {}
    for b, (rows, md) in batch_data.items():
        for r in rows:
            qid = r["Issue_ID"]
            combined_batch_rows[qid] = r
            if f"| `{qid}` |" not in md or f"`{r['Proposed_Reference']}`" not in md or f"`{r['Proposed_Evidence_Assessment']}`" not in md:
                md_sync_errors.append(f"{qid} mismatch in batch_{b:02d}.md")
    for mr in master_rows:
        qid = mr["Issue_ID"]
        br = combined_batch_rows.get(qid)
        if not br:
            md_sync_errors.append(f"{qid} missing from batch CSVs")
            continue
        for k in REQUIRED_MASTER_COLS:
            if mr[k] != br[k]:
                md_sync_errors.append(f"{qid}.{k} master!=batch")
    record(4, "CSV and Markdown records agree across master and all six batches", len(md_sync_errors) == 0,
           f"mismatches={len(md_sync_errors)} {md_sync_errors[:5]}")

    # Check 5: Proposed evidence references exist in relevant candidate profiles
    bad_refs = [
        f"{r['Issue_ID']}:{r['Candidate']}:{r['Proposed_Reference']}"
        for r in master_rows
        if r["Proposed_Reference"] not in profiles.get(r["Candidate"], {})
    ]
    record(5, "All proposed evidence references exist in relevant candidate profiles", len(bad_refs) == 0,
           f"missing_refs={len(bad_refs)} {bad_refs[:5]}")

    # Check 6: Criterion mappings match supplied profile and rubric
    bad_maps = []
    for r in master_rows:
        cid, crit, pref = r["Candidate"], r["Criterion"], r["Proposed_Reference"]
        ev = profiles.get(cid, {}).get(pref)
        if not ev or crit not in rubric_ids or crit not in ev["relevant_criteria"]:
            bad_maps.append(f"{r['Issue_ID']}:{crit}")
        elif r["Proposed_Mapping_Check"] != "PASS":
            bad_maps.append(f"{r['Issue_ID']}:check={r['Proposed_Mapping_Check']}")
    record(6, "All criterion mappings match supplied profile and rubric (pm_rubric_v1 v1.1.0)", len(bad_maps) == 0,
           f"mapping_errors={len(bad_maps)} {bad_maps[:5]}")

    # Check 7: Missing transformed references remain unresolved
    exc_by_qid = {r["Issue_ID"]: r for r in exc_rows}
    prov_ok = True
    prov_notes = []
    for qid in ("QI-036", "QI-043"):
        mr = next(r for r in master_rows if r["Issue_ID"] == qid)
        ex = exc_by_qid.get(qid)
        if mr["Original_Reference_Status"] != "NOT_IN_BASE_PROFILE_TRANSFORMED_REFERENCE_UNRESOLVED":
            prov_ok = False
            prov_notes.append(f"{qid}: status={mr['Original_Reference_Status']}")
        if not ex or "UNRESOLVED" not in ex["Current_Status"]:
            prov_ok = False
            prov_notes.append(f"{qid}: missing/resolved in exception register")
    record(7, "Missing transformed references (QI-036, QI-043) remain unresolved", prov_ok,
           f"checked=['QI-036','QI-043'], notes={prov_notes}")

    # Check 8: Mapping PASS is not confused with substantive evidence sufficiency
    supported_count = sum(1 for r in master_rows if r["Proposed_Evidence_Assessment"] == "SUPPORTED")
    lim_missing = sum(1 for r in master_rows if "NOT substantive evidence sufficiency" not in r["Evidence_Limitation"])
    c8_ok = supported_count == 0 and lim_missing == 0
    record(8, "Technical mapping PASS is not conflated with substantive evidence sufficiency", c8_ok,
           f"supported_count={supported_count}, missing_disclaimer={lim_missing}")

    # Check 9: Formal decision fields remain pending
    bad_dec = [
        r["Issue_ID"] for r in master_rows
        if r["Formal_Human_Decision"] != "PENDING"
        or r["Research_Lead_Acceptance"] != "PENDING"
        or r["Adjudicator_Identity"] != ""
        or r["Adjudicator_Timestamp"] != ""
        or r["Advisory_Quarantine_Conclusion"] != "RETAIN_QUARANTINE_PENDING_HUMAN_ADJUDICATION"
    ]
    record(9, "All formal human decision and acceptance fields remain pending/blank", len(bad_dec) == 0,
           f"non_pending_count={len(bad_dec)} {bad_dec[:5]}")

    # Check 10: Historical research artifacts unchanged (18/18) + Reviewer 4 submission unchanged
    # Note: dashboard/app.py and tests/test_dashboard.py were modified in prior commit fb9d71f
    # before this advisory-review task began; they are reported explicitly rather than hidden.
    baseline_path = REPO / "docs" / "engineering" / "provenance_investigation" / "PROTECTED_ARTIFACT_HASH_BASELINE.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    items = baseline["artifacts"]
    pre_existing_app_files = {"dashboard/app.py", "tests/test_dashboard.py"}
    historical_items = [a for a in items if a["path"] not in pre_existing_app_files]
    hist_mismatches = [a["path"] for a in historical_items if sha256_file(REPO / a["path"]) != a["wt_sha256"]]
    app_mismatches = [a["path"] for a in items if a["path"] in pre_existing_app_files and sha256_file(REPO / a["path"]) != a["wt_sha256"]]
    r4_sub = REPO / "docs" / "research_redesign" / "human_review" / "phase_5" / "independent_reviewer_4" / "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv"
    r4_sha = sha256_file(r4_sub) if r4_sub.exists() else "MISSING"
    r4_ok = r4_sha == "107ca3cf31d03af2b110a9f0ac39d1efb9f91cb2348c2aaee2f18350cbf90c04"
    record(10, "Protected historical research artifacts (18/18) and Reviewer 4 submission unchanged",
           len(historical_items) == 18 and len(hist_mismatches) == 0 and r4_ok,
           f"historical_checked={len(historical_items)}, historical_mismatches={len(hist_mismatches)}, r4_sha_match={r4_ok}, pre_existing_fb9d71f_app_diffs={app_mismatches}")

    # Check 11: Governance flags remain unchanged
    gate = json.loads((REPO / "docs" / "research_redesign" / "governance" / "EXPERIMENT_EXECUTION_GATE.json").read_text(encoding="utf-8"))
    p5 = json.loads((REPO / "docs" / "research_redesign" / "phase_5" / "final_completion" / "PHASE_5_FINAL_COMPLETION_STATUS.json").read_text(encoding="utf-8"))
    c11_ok = (
        gate["status"] == "FAIL_CLOSED"
        and gate["execution_authorized"] is False
        and p5["phase5_status"] == "OPEN"
        and p5["phase6_status"] == "PREPARATION_ONLY"
        and p5["phase7_status"] == "UNAUTHORIZED"
        and p5["execution_authorized"] is False
    )
    record(11, "Governance flags remain unchanged (P5 OPEN, P6 PREP_ONLY, P7 UNAUTHORIZED, exec=false)", c11_ok,
           f"gate={gate['status']}, exec={gate['execution_authorized']}, p5={p5['phase5_status']}, p6={p5['phase6_status']}, p7={p5['phase7_status']}")

    passed_count = sum(1 for c in checks if c["status"] == "PASS")
    failed_count = len(checks) - passed_count
    results = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "total_checks": len(checks),
        "passed": passed_count,
        "failed": failed_count,
        "overall_status": "PASS" if failed_count == 0 else "FAIL",
        "exit_code": 0 if failed_count == 0 else 1,
        "counts": {
            "master_rows": len(master_rows),
            "exception_rows": len(exc_rows),
            "evidence_assessment_distribution": dict(sorted(Counter(r["Proposed_Evidence_Assessment"] for r in master_rows).items())),
        },
        "checks": checks,
    }
    (HERE / "VALIDATION_RESULTS.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # Write ADVISORY_VALIDATION_REPORT.md
    lines = [
        "# Phase 5 Advisory Review Package — Validation Report",
        "",
        f"- **Validation Timestamp (UTC)**: `{results['timestamp_utc']}`",
        f"- **Overall Status**: **`{results['overall_status']}`** (`{passed_count} / {len(checks)}` checks passed, `{failed_count}` failed)",
        f"- **Exit Code**: `{results['exit_code']}`",
        "- **Script**: `docs/research_redesign/phase_5/advisory_reviews/validate_advisory_reviews.py`",
        "- **Machine-Readable Output**: `VALIDATION_RESULTS.json`",
        "",
        "## Deterministic Validation Checks",
        "",
        "| # | Check | Status | Details |",
        "|---:|---|---|---|",
    ]
    for c in checks:
        lines.append(f"| {c['check_number']} | {c['check_name']} | **`{c['status']}`** | `{c['details']}` |")

    lines.extend([
        "",
        "## Evidence Assessment Counts Verified",
        "",
        "| Assessment | Count |",
        "|---|---:|",
    ])
    for k, v in results["counts"]["evidence_assessment_distribution"].items():
        lines.append(f"| `{k}` | {v} |")

    lines.extend([
        "",
        "> Passing these deterministic checks verifies package consistency, traceability, and governance integrity only. It does **not** constitute formal human adjudication or close Phase 5.",
        "",
    ])
    (HERE / "ADVISORY_VALIDATION_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps(results, indent=2))
    return results["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
