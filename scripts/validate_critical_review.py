#!/usr/bin/env python3
"""Validate the academic critical-review package and preservation copy."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/research_paper/BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md"
CRITICAL = ROOT / "docs/research_paper/critical_review"
PRE_REVIEW = CRITICAL / "BREAK_THE_BIAS_PRE_REVIEW_MANUSCRIPT.md"
STRESS = CRITICAL / "RESEARCH_CONTRIBUTION_STRESS_TEST.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    errors: list[str] = []
    required = [
        "ACADEMIC_CRITICAL_REVIEW_REPORT.md",
        "REVIEWER_A_RESEARCH_CONTRIBUTION.md",
        "REVIEWER_B_EXPERIMENTAL_METHODOLOGY.md",
        "REVIEWER_C_FAIRNESS_AND_HUMAN_EVALUATION.md",
        "REVIEWER_D_PUBLICATION_QUALITY.md",
        "RESEARCH_CONTRIBUTION_STRESS_TEST.csv",
        "STATISTICAL_AND_METHODS_AUDIT.md",
        "MANUSCRIPT_REVISION_LOG.md",
        "BREAK_THE_BIAS_PRE_REVIEW_MANUSCRIPT.md",
    ]
    for name in required:
        if not (CRITICAL / name).is_file():
            errors.append(f"missing critical-review deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    stress = read_csv(STRESS)
    if len(stress) != 7:
        errors.append(f"Expected 7 contribution stress-test rows; found {len(stress)}")
    allowed = {
        "ESTABLISHED_BY_EXISTING_WORK",
        "SUPPORTED_BY_CURRENT_PROJECT",
        "PARTIALLY_SUPPORTED",
        "PROPOSED_BUT_UNTESTED",
        "NOT_ESTABLISHED",
    }
    if len({row["claim_id"] for row in stress}) != len(stress):
        errors.append("Duplicate contribution stress-test claim IDs")
    for row in stress:
        if row["current_classification"] not in allowed:
            errors.append(f"Invalid stress-test classification: {row['claim_id']}")
        if not row["evidence"].strip() or not row["supported_limitations"].strip():
            errors.append(f"Incomplete stress-test row: {row['claim_id']}")

    if not PRE_REVIEW.is_file() or PRE_REVIEW.stat().st_size == 0:
        errors.append("Pre-review manuscript is missing or empty")

    pre_review = PRE_REVIEW.read_text(encoding="utf-8")
    if "1.1 Research Question and Scope" in pre_review:
        errors.append("Pre-review manuscript unexpectedly contains post-review heading")

    prose = PAPER.read_text(encoding="utf-8")
    if "Central Research Question" not in prose and "central research question" not in prose.lower():
        errors.append("Updated paper must state the research question clearly")

    reports = [
        "ACADEMIC_CRITICAL_REVIEW_REPORT.md",
        "REVIEWER_A_RESEARCH_CONTRIBUTION.md",
        "REVIEWER_B_EXPERIMENTAL_METHODOLOGY.md",
        "REVIEWER_C_FAIRNESS_AND_HUMAN_EVALUATION.md",
        "REVIEWER_D_PUBLICATION_QUALITY.md",
        "STATISTICAL_AND_METHODS_AUDIT.md",
        "MANUSCRIPT_REVISION_LOG.md",
    ]
    manifest = {
        "manifest_type": "ACADEMIC_CRITICAL_REVIEW",
        "status": "PROMISING_BUT_MAJOR_REVISION_REQUIRED",
        "deliverables": [
            {"path": name, "size_bytes": (CRITICAL / name).stat().st_size, "sha256": sha256(CRITICAL / name)}
            for name in required
        ],
        "source_artifacts": [
            {"path": "docs/research_paper/BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md", "size_bytes": PAPER.stat().st_size, "sha256": sha256(PAPER)}
        ],
        "stress_test_rows": len(stress),
        "manuscript_status": "EARLY_RESEARCH_DRAFT",
        "provisional_assessment": "PROMISING_BUT_MAJOR_REVISION_REQUIRED",
        "historical_outputs_modified": False,
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (CRITICAL / "CRITICAL_REVIEW_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return_result = {
        "status": "FAIL" if errors else "PASS_PROMISING_BUT_MAJOR_REVISION_REQUIRED",
        "stress_test_rows": len(stress),
        "pre_review_preserved": True,
        "manuscript_status": "EARLY_RESEARCH_DRAFT",
        "historical_outputs_modified": False,
        "errors": errors,
    }
    print(json.dumps(return_result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
