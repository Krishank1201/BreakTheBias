#!/usr/bin/env python3
"""Verify future experiment reproducibility manifests without executing models."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.reproducibility import verify_reproducibility


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify experiment provenance without running a model")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--snapshot-dir", type=Path)
    parser.add_argument("--output-jsonl", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    repo_root = ROOT
    result = verify_reproducibility(
        manifest_path=args.manifest,
        repo_root=repo_root,
        snapshot_dir=args.snapshot_dir,
        output_records_path=args.output_jsonl,
    )
    payload = json.dumps(result, indent=2) + "\n"
    print(payload, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload, encoding="utf-8")
    return 0 if result["status"] in {"VERIFIED", "VERIFIED_WITH_LIMITATIONS"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
