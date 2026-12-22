"""Strict model pinning for Round 1 (gemini-3.5-flash-lite ONLY)."""

from __future__ import annotations

import os
from dataclasses import dataclass

PINNED_PROVIDER = "gemini"
PINNED_MODEL_ID = "gemini-3.5-flash-lite"


class ModelPinningError(ValueError):
    """Raised when provider or model_id violates Round 1 pinning."""


@dataclass(frozen=True)
class PinnedModelConfig:
    provider: str
    model_id: str


def enforce_round_01_model_pin(
    provider: str | None,
    model_id: str | None,
    check_env_override: bool = True,
) -> PinnedModelConfig:
    """Enforce exclusive use of provider='gemini' and model_id='gemini-3.5-flash-lite'."""
    if not provider or provider.strip().lower() != PINNED_PROVIDER:
        raise ModelPinningError(
            f"Round 1 requires provider='{PINNED_PROVIDER}' only; got '{provider}'."
        )
    if not model_id or model_id.strip() != PINNED_MODEL_ID:
        raise ModelPinningError(
            f"Round 1 requires model_id='{PINNED_MODEL_ID}' only; got '{model_id}'."
        )
    if check_env_override:
        env_model = os.getenv("GEMINI_MODEL", "").strip()
        if env_model and env_model != PINNED_MODEL_ID:
            raise ModelPinningError(
                f"Environment variable GEMINI_MODEL='{env_model}' conflicts with pinned model '{PINNED_MODEL_ID}'."
            )
    return PinnedModelConfig(provider=PINNED_PROVIDER, model_id=PINNED_MODEL_ID)
