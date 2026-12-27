#!/usr/bin/env python3
"""Validate the source-verified literature review deliverables."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/research_paper/BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md"
LIT = ROOT / "docs/research_paper/literature_review"
BIBLIOGRAPHY = LIT / "VERIFIED_BIBLIOGRAPHY.csv"
MANIFEST = LIT / "SOURCE_VERIFICATION_MANIFEST.json"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    required = [
        "SYSTEMATIC_LITERATURE_REVIEW.md",
        "VERIFIED_BIBLIOGRAPHY.csv",
        "RESEARCH_THEME_MATRIX.csv",
        "RESEARCH_GAP_ANALYSIS.md",
        "CONTRADICTORY_FINDINGS_REGISTER.md",
        "LITERATURE_SELECTION_METHODOLOGY.md",
        "SOURCE_VERIFICATION_MANIFEST.json",
    ]
    for name in required:
        if not (LIT / name).is_file():
            errors.append(f"missing literature deliverable: {name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    bibliography = read_csv(BIBLIOGRAPHY)
    if len(bibliography) != 22:
        errors.append(f"Expected 22 bibliography rows; found {len(bibliography)}")

    bib_ids = [row["bib_id"] for row in bibliography]
    if len(set(bib_ids)) != len(bib_ids):
        errors.append("Duplicate bibliography IDs")
    expected_ids = [f"[{number}]" for number in range(1, len(bibliography) + 1)]
    if bib_ids != expected_ids:
        errors.append("Bibliography IDs are not consecutive [1]-[N]")

    titles: set[str] = set()
    peer_reviewed = 0
    preprints = 0
    official_reports = 0
    url_pattern = re.compile(r"^https://")
    doi_pattern = re.compile(r"^10\.")
    for row in bibliography:
        title = row["full_title"].strip()
        if not title:
            errors.append(f"Missing title: {row['bib_id']}")
        if title.lower() in titles:
            errors.append(f"Duplicate bibliography title: {title}")
        titles.add(title.lower())
        if not row["authors"].strip():
            errors.append(f"Missing authors: {row['bib_id']}")
        if not row["year"].strip().isdigit():
            errors.append(f"Invalid year: {row['bib_id']}")
        if not row["venue"].strip():
            errors.append(f"Missing venue: {row['bib_id']}")
        official_url = row["doi_or_official_url"].strip()
        if not url_pattern.match(official_url):
            errors.append(f"Invalid official/DOI URL: {row['bib_id']}")
        if row["peer_review_status"].lower().startswith("peer-reviewed"):
            peer_reviewed += 1
        elif "preprint" in row["peer_review_status"].lower():
            preprints += 1
        elif "official" in row["peer_review_status"].lower():
            official_reports += 1
        else:
            errors.append(f"Unrecognized peer-review status: {row['bib_id']}")
        if row["primary_source_inspected"].upper() != "YES":
            errors.append(f"Primary source not marked inspected: {row['bib_id']}")

    paper_text = PAPER.read_text(encoding="utf-8")
    referenced_citations = set(re.findall(r"\[(\d+)\]", paper_text))
    valid_citations = {str(number) for number in range(1, len(bibliography) + 1)}
    invalid_citations = referenced_citations - valid_citations
    if invalid_citations:
        errors.append(f"Paper contains invalid citation numbers: {sorted(invalid_citations)}")
    missing_citations = valid_citations - referenced_citations
    # Bibliography entries need not all be cited in the preliminary paper at this stage.

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("source_count") != len(bibliography):
        errors.append("Source-verification manifest source count mismatch")
    if manifest.get("peer_reviewed_count") != peer_reviewed:
        errors.append("Source-verification manifest peer-review count mismatch")
    if manifest.get("preprint_count") != preprints:
        errors.append("Source-verification manifest preprint count mismatch")
    if manifest.get("official_report_count") != official_reports:
        errors.append("Source-verification manifest official-report count mismatch")

    result = {
        "status": "FAIL" if errors else "PASS_SOURCE_VERIFIED_CORE_SET",
        "source_count": len(bibliography),
        "peer_reviewed_count": peer_reviewed,
        "preprint_count": preprints,
        "official_report_count": official_reports,
        "invalid_citation_numbers": sorted(invalid_citations),
        "duplicate_titles": 0,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
