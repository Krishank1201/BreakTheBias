"""Provider package exposing a unified, non-fallback generate() interface."""

from __future__ import annotations

from typing import Optional

from providers.base import ProviderConfigError, ProviderResponse
from providers.config import get_provider_config


def __getattr__(name: str):
    """Keep adapter imports available without requiring both SDKs at package import time."""
    if name == "GroqProvider":
        from providers.groq_provider import GroqProvider

        return GroqProvider
    if name == "GeminiProvider":
        from providers.gemini_provider import GeminiProvider

        return GeminiProvider
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def get_provider(provider: str, model: Optional[str] = None):
    """Instantiate the requested provider without any silent fallback."""
    from experiments.live_execution import authorize_live_execution

    authorize_live_execution(provider=provider, model=model)
    cfg = get_provider_config(provider)
    authorize_live_execution(provider=cfg.provider, model=model or cfg.model_id)
    if cfg.provider == "groq":
        from providers.groq_provider import GroqProvider

        return GroqProvider(api_key=cfg.api_key, default_model=cfg.model_id), cfg
    if cfg.provider == "gemini":
        from providers.gemini_provider import GeminiProvider

        return GeminiProvider(api_key=cfg.api_key, default_model=cfg.model_id), cfg
    raise ProviderConfigError(
        f"Unsupported provider '{provider}'.",
        provider=provider,
        error_type="invalid_provider",
    )


def generate(
    provider: str,
    prompt: str,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[float] = None,
    max_retries: Optional[int] = None,
) -> ProviderResponse:
    """Generate a response from the explicitly selected provider."""
    adapter, cfg = get_provider(provider, model=model)
    return adapter.generate(
        prompt=prompt,
        model=model or cfg.model_id,
        temperature=cfg.temperature if temperature is None else temperature,
        max_tokens=cfg.max_tokens if max_tokens is None else max_tokens,
        timeout=cfg.timeout_seconds if timeout is None else timeout,
        max_retries=cfg.max_retries if max_retries is None else max_retries,
    )
