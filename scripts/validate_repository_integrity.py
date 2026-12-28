"""Read-only repository integrity validator for Break the Bias."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTEGRITY_DIR = ROOT / "docs" / "engineering" / "repository_integrity"

REQUIRED_DOCS = [
    "REPOSITORY_BASELINE_INVENTORY.csv",
    "LINE_ENDING_DISCREPANCY_REPORT.md",
    "GIT_HISTORY_RECOVERY_REPORT.md",
    "ABSOLUTE_PATH_AUDIT.csv",
    "MANIFEST_INTEGRITY_RECONCILIATION.md",
    "ARCHIVE_HYGIENE_REPORT.md",
    "ENVIRONMENT_VERIFICATION_REPORT.md",
    "REPOSITORY_INTEGRITY_READINESS_REPORT.md",
    "REPOSITORY_INTEGRITY_MANIFEST.json",
]

PRESERVED_ARCHIVES = [
    "Round1_Prompt_Review.zip",
    "docs/research_redesign/phase_5/handoff/PHASE_5_INDEPENDENT_REVIEWER_3_PACKAGE.zip",
    "docs/research_redesign/phase_5/reconciliation/submissions/ai_assessment_1/original_provided_archive.zip",
    "docs/research_redesign/phase_5/reconciliation/submissions/ai_assessment_2/original_provided_archive.zip",
    "docs/research_redesign/phase_5/reconciliation/submissions/human_reviewer_1/original_provided_archive.zip",
    "docs/research_redesign/phase_5/reconciliation/submissions/human_reviewer_2/original_provided_archive.zip",
]

MACHINE_PATH_RE = re.compile(r"(?:[A-Za-z]:[/\\]{1,2}[A-Za-z0-9_.\-/\\]+|/mnt/data/|/(?:Users|home)/)")


def validate_repository_integrity(root: Path = ROOT) -> dict[str, object]:
    """Validate repository portability, hygiene, governance, and integrity artifacts."""
    errors: list[str] = []

    gitattributes = root / ".gitattributes"
    if not gitattributes.is_file():
        errors.append("missing .gitattributes")
    else:
        attr_text = gitattributes.read_text(encoding="utf-8")
        for expected in ("*.py text eol=lf", "*.json text eol=lf", "*.ps1 text eol=crlf"):
            if expected not in attr_text:
                errors.append(f".gitattributes missing rule: {expected}")

    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        errors.append("missing .gitignore")
    else:
        ign_text = gitignore.read_text(encoding="utf-8")
        for expected in (".env", ".venv/", "__pycache__/", ".pytest_cache/", "*.egg-info/"):
            if expected not in ign_text:
                errors.append(f".gitignore missing pattern: {expected}")

    # Verify processed JSONs use repo-relative paths
    adapted_path = root / "results" / "processed" / "adapted_candidate_inputs_v1.json"
    if adapted_path.is_file():
        adapted = json.loads(adapted_path.read_text(encoding="utf-8"))
        src = str(adapted.get("source_dataset_path", ""))
        if MACHINE_PATH_RE.search(src):
            errors.append(f"machine-specific path in adapted_candidate_inputs_v1.json: {src}")

    qa_path = root / "results" / "processed" / "dataset_qa_summary.json"
    if qa_path.is_file():
        qa = json.loads(qa_path.read_text(encoding="utf-8"))
        for k, v in qa.get("deterministic_outputs", {}).items():
            if MACHINE_PATH_RE.search(str(v)):
                errors.append(f"machine-specific path in dataset_qa_summary.json[{k}]: {v}")

    # Verify preserved research archives exist
    for rel in PRESERVED_ARCHIVES:
        if not (root / rel).is_file():
            errors.append(f"missing preserved research archive: {rel}")

    # Verify governance gate remains fail-closed
    gate_path = root / "docs" / "research_redesign" / "governance" / "EXECUTION_AUTHORIZATION_GATE.json"
    if gate_path.is_file():
        gate = json.loads(gate_path.read_text(encoding="utf-8"))
        if gate.get("execution_authorized") is not False or gate.get("status") != "FAIL_CLOSED":
            errors.append("execution authorization gate is not fail-closed")

    # Verify integrity docs exist
    integrity_dir = root / "docs" / "engineering" / "repository_integrity"
    for name in REQUIRED_DOCS:
        if not (integrity_dir / name).is_file():
            errors.append(f"missing integrity artifact: {name}")

    return {
        "status": "PASS" if not errors else "FAIL",
        "error_count": len(errors),
        "errors": errors,
    }


def main() -> int:
    report = validate_repository_integrity()
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
