"""Read-only diagnostic reporter for HISTORICAL_PROVENANCE discrepancies."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha256_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _git_blob_recoverable(rel_path: str, expected_prefix: str) -> str:
    res = subprocess.run(["git", "-C", str(ROOT), "rev-list", "--all", "--objects"], capture_output=True, text=True)
    if res.returncode != 0:
        return "UNKNOWN"
    for line in res.stdout.splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1] == rel_path:
            blob = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", parts[0]], capture_output=True)
            if blob.returncode == 0:
                lf_sha = hashlib.sha256(blob.stdout.replace(b"\r\n", b"\n")).hexdigest()
                crlf_sha = hashlib.sha256(blob.stdout.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")).hexdigest()
                if lf_sha.startswith(expected_prefix) or crlf_sha.startswith(expected_prefix):
                    return f"YES (blob {parts[0]})"
    return "NO (not found in local Git history)"


def collect_historical_diagnostics() -> list[dict[str, object]]:
    """Collect structured diagnostics without modifying any repository file."""
    audit_path = ROOT / "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md"
    r4_path = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json"
    closure_path = ROOT / "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json"

    return [
        {
            "source_artifact": "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md",
            "expected_hash": "e5ed00f1864afb4af1a22fe... (historical pin)",
            "actual_hash": _sha256_file(audit_path),
            "expected_source_register": "ARTIFACT_PROVENANCE_REGISTER.csv & PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
            "git_blob_recoverable": _git_blob_recoverable(
                "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md",
                "e5ed00f1",
            ),
            "human_decision_required": True,
            "status": "INDETERMINATE",
        },
        {
            "source_artifact": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
            "expected_hash": "10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf",
            "actual_hash": _sha256_file(r4_path),
            "expected_source_register": "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
            "git_blob_recoverable": _git_blob_recoverable(
                "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
                "10d5e58e",
            ),
            "human_decision_required": True,
            "status": "INDETERMINATE",
        },
        {
            "source_artifact": "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
            "expected_hash": "fd89fca42be585e6d822ba7ef9257cfd797d29b67c0d824d660416f08e8fea94 (HEAD CRLF)",
            "actual_hash": _sha256_file(closure_path),
            "expected_source_register": "GOVERNANCE_RECONCILIATION_MANIFEST.json & PHASE_5_FINAL_CLOSURE_AUDIT_MANIFEST.json",
            "git_blob_recoverable": _git_blob_recoverable(
                "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
                "fd89fca4",
            ),
            "human_decision_required": True,
            "status": "INDETERMINATE",
        },
    ]


def main() -> int:
    print(json.dumps({"status": "INDETERMINATE", "diagnostics": collect_historical_diagnostics()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
