#!/usr/bin/env python3
"""Read-only independent validation of the Reviewer 4 reconciliation package."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/research_redesign/phase_5/reviewer_4_reconciliation"
ROW_COMPARISON = OUT / "FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv"
DISAGREEMENT = OUT / "FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv"
MANIFEST = OUT / "REVIEWER_4_RECONCILIATION_MANIFEST.json"
SUBMISSION = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    required = [
        ROW_COMPARISON,
        DISAGREEMENT,
        OUT / "REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md",
        OUT / "REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md",
        OUT / "FOUR_REVIEWER_AGREEMENT_REPORT.md",
        OUT / "CRITERION_LEVEL_AGREEMENT_ANALYSIS.csv",
        OUT / "CONDITION_LEVEL_AGREEMENT_ANALYSIS.csv",
        OUT / "CANDIDATE_LEVEL_AGREEMENT_ANALYSIS.csv",
        OUT / "REVIEWER_4_RECONCILIATION_README.md",
        MANIFEST,
    ]
    for path in required:
        if not path.is_file():
            errors.append(f"Missing required artifact: {path.relative_to(ROOT).as_posix()}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    rows = read_csv(ROW_COMPARISON)
    disagreements = read_csv(DISAGREEMENT)
    submission = read_csv(SUBMISSION)
    if len(rows) != 200 or len({row["review_case_id"] for row in rows}) != 200:
        errors.append("Row-level comparison must contain 200 unique IDs")
    if len(submission) != 200 or len({row["review_case_id"] for row in submission}) != 200:
        errors.append("Completed Reviewer 4 submission must contain 200 unique IDs")
    if len(disagreements) != sum(row["all_four_agree"] == "NO" for row in rows):
        errors.append("Disagreement register count differs from row-level disagreements")
    if any(row["adjudication_status"] != "PENDING" for row in disagreements):
        errors.append("Disagreement register contains a non-PENDING adjudication status")
    if any(row["requires_adjudication"] != "YES" for row in disagreements):
        errors.append("A disagreement row does not require adjudication")

    comparison_ids = {row["review_case_id"] for row in rows}
    submission_ids = {row["review_case_id"] for row in submission}
    if comparison_ids != submission_ids:
        errors.append("Row-level comparison IDs do not match the completed submission")

    pair_pairs = {
        ("Reviewer 1", "Reviewer 4"): 142,
        ("Reviewer 2", "Reviewer 4"): 143,
        ("Reviewer 3", "Reviewer 4"): 136,
    }
    for (left, right), expected in pair_pairs.items():
        left_field = "reviewer_" + left.split()[1]
        right_field = "reviewer_4_judgment"
        agreed = sum(row[left_field + "_judgment"] == row[right_field] for row in rows)
        if agreed != expected:
            errors.append(f"{left} vs Reviewer 4 agreement expected {expected}, found {agreed}")

    all_four = sum(row["all_four_agree"] == "YES" for row in rows)
    r4diffall = sum(row["r4_differs_from_all_three"] == "YES" for row in rows)
    if all_four != 111:
        errors.append(f"All-four-agree count expected 111, found {all_four}")
    if r4diffall != 33:
        errors.append(f"Reviewer 4 differs-from-all-three count expected 33, found {r4diffall}")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("phase5_status") != "OPEN":
        errors.append("Manifest phase5_status is not OPEN")
    if manifest.get("phase6_status") != "PREPARATION_ONLY":
        errors.append("Manifest phase6_status is not PREPARATION_ONLY")
    if manifest.get("phase7_status") != "UNAUTHORIZED":
        errors.append("Manifest phase7_status is not UNAUTHORIZED")
    if manifest.get("execution_authorized") is not False:
        errors.append("Manifest execution_authorized is not false")
    for item in manifest.get("output_artifacts", []):
        path = ROOT / item["path"]
        if not path.is_file():
            errors.append(f"Manifest output missing: {item['path']}")
        elif sha256(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
            errors.append(f"Manifest output hash/size mismatch: {item['path']}")

    result = {
        "status": "FAIL" if errors else "PASS",
        "row_count": len(rows),
        "unique_ids": len(comparison_ids),
        "disagreement_rows": len(disagreements),
        "all_four_agree": all_four,
        "reviewer_4_differs_from_all_three": r4diffall,
        "phase5_status": manifest.get("phase5_status"),
        "phase6_status": manifest.get("phase6_status"),
        "phase7_status": manifest.get("phase7_status"),
        "execution_authorized": manifest.get("execution_authorized"),
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
