"""Check provider credential and model configuration without exposing secrets."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from providers.base import ProviderConfigError
from providers.config import SUPPORTED_PROVIDERS, get_provider_config


def main() -> int:
    all_ok = True
    for name in SUPPORTED_PROVIDERS:
        try:
            cfg = get_provider_config(name)
            print(f"[OK] {name}: credentials=CONFIGURED, model={cfg.model_id}")
        except ProviderConfigError as exc:
            all_ok = False
            print(f"[MISSING] {name}: {exc}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
