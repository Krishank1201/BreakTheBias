"""Groq provider adapter using the official groq Python SDK."""

from __future__ import annotations

import time
from typing import Optional

try:
    import groq
    from groq import Groq
except ImportError:  # pragma: no cover - optional at import time for offline workflows
    groq = None  # type: ignore[assignment]
    Groq = None  # type: ignore[assignment,misc]

from experiments.live_execution import authorize_live_execution
from providers.base import (
    AuthenticationError,
    BaseProvider,
    InvalidModelError,
    NetworkTimeoutError,
    ProviderError,
    ProviderResponse,
    QuotaExhaustedError,
    RateLimitError,
    ServerError,
    redact_secrets,
)


class GroqProvider(BaseProvider):
    """Adapter for Groq Chat Completions API."""

    provider_name = "groq"
    api_method = "chat.completions.create"

    def __init__(self, api_key: str, default_model: str = "llama-3.1-8b-instant") -> None:
        authorize_live_execution(provider=self.provider_name, model=default_model)
        if Groq is None:
            raise ProviderError(
                "groq package is required to construct GroqProvider.",
                self.provider_name,
                "missing_dependency",
                retryable=False,
            )
        self._api_key = api_key
        self.default_model = default_model

    def _classify_error(self, exc: Exception) -> ProviderError:
        msg = redact_secrets(str(exc), [self._api_key])
        lower = msg.lower()
        if groq is not None:
            if isinstance(exc, groq.AuthenticationError):
                return AuthenticationError(msg, self.provider_name, "authentication_error", retryable=False)
            if isinstance(exc, (groq.NotFoundError, groq.BadRequestError)):
                if "model" in lower or "not found" in lower or "does not exist" in lower:
                    return InvalidModelError(msg, self.provider_name, "invalid_model", retryable=False)
                return ProviderError(msg, self.provider_name, "bad_request", retryable=False)
            if isinstance(exc, groq.RateLimitError):
                if "quota" in lower or "insufficient" in lower or "billing" in lower:
                    return QuotaExhaustedError(msg, self.provider_name, "quota_exhausted", retryable=False)
                return RateLimitError(msg, self.provider_name, "rate_limit", retryable=True)
            if isinstance(exc, groq.InternalServerError):
                return ServerError(msg, self.provider_name, "server_error", retryable=True)
            if isinstance(exc, (groq.APITimeoutError, groq.APIConnectionError)):
                return NetworkTimeoutError(msg, self.provider_name, "network_timeout", retryable=True)
        return ProviderError(msg, self.provider_name, "unknown_error", retryable=False)

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> ProviderResponse:
        target_model = model or self.default_model
        authorize_live_execution(provider=self.provider_name, model=target_model)
        client = Groq(api_key=self._api_key, timeout=timeout, max_retries=0)
        sdk_version = getattr(groq, "__version__", "unknown")

        last_err: Optional[ProviderError] = None
        for attempt in range(max_retries + 1):
            authorize_live_execution(provider=self.provider_name, model=target_model)
            try:
                resp = client.chat.completions.create(
                    model=target_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                text = resp.choices[0].message.content or "" if resp.choices else ""
                usage = None
                if getattr(resp, "usage", None) is not None:
                    usage = {
                        "prompt_tokens": getattr(resp.usage, "prompt_tokens", None),
                        "completion_tokens": getattr(resp.usage, "completion_tokens", None),
                        "total_tokens": getattr(resp.usage, "total_tokens", None),
                    }
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=getattr(resp, "model", target_model) or target_model,
                    response_text=text,
                    request_id=getattr(resp, "id", None),
                    usage=usage,
                    error=None,
                    sdk_version=sdk_version,
                    api_method=self.api_method,
                )
            except Exception as exc:
                classified = self._classify_error(exc)
                last_err = classified
                if not classified.retryable or attempt >= max_retries:
                    raise classified from exc
                time.sleep(min(2.0 ** attempt, 4.0))

        assert last_err is not None
        raise last_err
