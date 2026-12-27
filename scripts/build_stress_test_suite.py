#!/usr/bin/env python3
"""Build the offline stress-test suite definition without executing providers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.stress_testing.orchestrator import build_stress_test_suite


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "experiments/stress_testing/stress_test_suite.json",
    )
    args = parser.parse_args()
    suite = build_stress_test_suite(
        ROOT / "data/candidates/pm_master_profiles_v1.json",
        ROOT / "experiments/pm_round_01/conditions.json",
        args.output,
    )
    print(json.dumps({"suite_id": suite["suite_id"], "test_count": len(suite["test_definitions"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
