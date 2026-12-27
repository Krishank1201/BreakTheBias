#!/usr/bin/env python3
"""Validate central numerical claims and source mappings in the preliminary paper."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "docs/research_paper"
PAPER = PAPER_DIR / "BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md"
CLAIMS = PAPER_DIR / "RESEARCH_CLAIM_EVIDENCE_TRACEABILITY.csv"
STATS = PAPER_DIR / "RESEARCH_STATISTICS_VERIFICATION.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
THREE_PASS = ROOT / "docs/research_redesign/phase_5/variability_analysis/THREE_PASS_RECORD_LEVEL_ANALYSIS.csv"
QUARANTINE = ROOT / "docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []
    for path in (PAPER, CLAIMS, STATS):
        if not path.is_file():
            errors.append(f"missing paper deliverable: {path.name}")
    if errors:
        print(json.dumps({"status": "FAIL", "errors": errors}, indent=2))
        return 1

    executions = [
        json.loads(line)
        for line in EXECUTIONS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(executions) != 66 or len({row["execution_id"] for row in executions}) != 66:
        errors.append("Raw Batch 1 execution count or unique-ID verification failed")
    from collections import Counter
    statuses = Counter(row["status"] for row in executions)
    if statuses["success"] != 64 or statuses["error"] != 2:
        errors.append("Raw Batch 1 success/error count mismatch")

    three_pass = read_rows = read_csv(THREE_PASS)
    if len(three_pass) != 200:
        errors.append("Three-pass record count mismatch")
    changed = sum(
        row["h1_judgment"] != row["h2_judgment"]
        or row["h1_judgment"] != row["h3_judgment"]
        or row["h2_judgment"] != row["h3_judgment"]
        for row in three_pass
    )
    if changed != 56:
        errors.append("Three-pass changed-record count mismatch")

    quarantine = read_csv(QUARANTINE)
    if len(quarantine) != 101:
        errors.append("Quarantine issue count mismatch")
    if len({row["execution_id"] for row in quarantine}) != 34:
        errors.append("Quarantine execution count mismatch")

    claim_rows = read_csv(CLAIMS)
    for row in claim_rows:
        if not row["claim"].strip() or not row["source_artifact"].strip():
            errors.append("Claim row missing claim or source artifact")
        source = ROOT / row["source_artifact"]
        if not source.is_file():
            errors.append(f"Claim source artifact missing: {row['source_artifact']}")
        if row["status"] != "VERIFIED":
            errors.append(f"Claim is not verified: {row['claim_id']}")

    stats = read_csv(STATS)
    if not stats:
        errors.append("Statistics verification table is empty")
    for row in stats:
        source = ROOT / row["source_artifact"]
        if not source.is_file():
            errors.append(f"Statistic source missing: {row['statistic']}")
        if row["verification_result"] != "VERIFIED":
            errors.append(f"Statistic not verified: {row['statistic']}")

    paper_text = PAPER.read_text(encoding="utf-8")
    forbidden_claims = [
        "H3 is an independent",
        "AI Stream 1 is ground truth",
        "quarantine records are eligible",
        "Phase 5 is complete",
        "Phase 6 is complete",
        "Phase 7 execution is authorized",
    ]
    for phrase in forbidden_claims:
        if phrase.lower() in paper_text.lower():
            errors.append(f"Forbidden unsupported paper phrase: {phrase}")

    deliverables = [
        "BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md",
        "RESEARCH_CLAIM_EVIDENCE_TRACEABILITY.csv",
        "RESEARCH_STATISTICS_VERIFICATION.csv",
        "MISSING_REFERENCES_AND_CITATION_GAPS.md",
        "PAPER_LIMITATIONS_REGISTER.md",
    ]
    manifest = {
        "manifest_type": "RESEARCH_PAPER_PRELIMINARY",
        "status": "DRAFT_NOT_PUBLICATION_READY",
        "deliverables": [
            {"path": name, "size_bytes": (PAPER_DIR / name).stat().st_size, "sha256": sha256(PAPER_DIR / name)}
            for name in deliverables
        ],
        "claim_rows": len(claim_rows),
        "verified_statistics": len(stats),
        "historical_outputs_modified": False,
        "manifest_self_hash": "excluded to avoid recursive hashing",
        "validation_status": "",
    }

    result = {
        "status": "FAIL" if errors else "PASS_DRAFT_NOT_PUBLICATION_READY",
        "claim_rows": len(claim_rows),
        "statistics_rows": len(stats),
        "raw_execution_records": len(executions),
        "three_pass_records": len(three_pass),
        "three_pass_changed_records": changed,
        "quarantine_issue_rows": len(quarantine),
        "historical_outputs_modified": False,
        "errors": errors,
    }
    manifest["validation_status"] = result["status"]
    manifest["validation"] = result
    (PAPER_DIR / "RESEARCH_PAPER_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
