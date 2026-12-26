"""Show Phase 7 engineering status without invoking any model or provider."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.phase7_engineering import phase7_readiness


def main() -> int:
    readiness = phase7_readiness()
    print(json.dumps(readiness, indent=2))
    return 0 if readiness["execution_authorized"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
