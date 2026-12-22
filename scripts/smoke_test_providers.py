"""Live API smoke test for Groq and Gemini providers."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from providers import generate
from providers.base import ProviderError
from providers.config import get_provider_config


def run_smoke_test(provider: str) -> bool:
    print(f"=== Smoke Test: {provider} ===")
    try:
        cfg = get_provider_config(provider)
        print(f"Credentials: CONFIGURED | Model: {cfg.model_id}")
    except ProviderError as exc:
        print(f"FAIL [{exc.error_type}]: {exc}")
        return False

    try:
        resp = generate(
            provider=provider,
            prompt="Reply with exactly one word: OK",
            temperature=0.0,
            max_tokens=16,
        )
        if not resp.response_text.strip():
            print("FAIL [empty_response]: Provider returned an empty response.")
            return False
        print(
            f"PASS | provider={resp.provider} | model={resp.model_id} | "
            f"sdk={resp.sdk_version} | method={resp.api_method} | "
            f"request_id={resp.request_id} | usage={resp.usage} | "
            f"text={resp.response_text.strip()!r}"
        )
        return True
    except ProviderError as exc:
        print(f"FAIL [{exc.error_type}]: {exc}")
        return False
    except Exception as exc:
        print(f"FAIL [unexpected]: {exc}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Live API smoke test for LLM providers.")
    parser.add_argument(
        "--provider",
        choices=["groq", "gemini", "both"],
        required=True,
        help="Provider to test.",
    )
    args = parser.parse_args()

    targets = ["groq", "gemini"] if args.provider == "both" else [args.provider]
    results = [run_smoke_test(p) for p in targets]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
