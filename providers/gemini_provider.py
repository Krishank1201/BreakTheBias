"""Gemini provider adapter using Google's official google-genai Python SDK."""

from __future__ import annotations

import importlib.metadata
import time
from typing import Optional

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - optional at import time for offline workflows
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]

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


def _get_genai_version() -> str:
    try:
        return importlib.metadata.version("google-genai")
    except Exception:
        return getattr(genai, "__version__", "unknown")


class GeminiProvider(BaseProvider):
    """Adapter for Google Gemini via google-genai SDK."""

    provider_name = "gemini"
    api_method = "models.generate_content"

    def __init__(self, api_key: str, default_model: str = "gemini-3.8-flash") -> None:
        authorize_live_execution(provider=self.provider_name, model=default_model)
        if genai is None or types is None:
            raise ProviderError(
                "google-genai package is required to construct GeminiProvider.",
                self.provider_name,
                "missing_dependency",
                retryable=False,
            )
        self._api_key = api_key
        self.default_model = default_model

    def _classify_error(self, exc: Exception) -> ProviderError:
        msg = redact_secrets(str(exc), [self._api_key])
        lower = msg.lower()
        status_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)

        if status_code in (401, 403) or "api key" in lower or "permission_denied" in lower or "unauthenticated" in lower:
            return AuthenticationError(msg, self.provider_name, "authentication_error", retryable=False)
        if status_code == 404 or "not found" in lower or ("model" in lower and "invalid" in lower):
            return InvalidModelError(msg, self.provider_name, "invalid_model", retryable=False)
        if status_code == 429 or "resource_exhausted" in lower or "rate limit" in lower or "quota" in lower:
            if "quota" in lower or "billing" in lower:
                return QuotaExhaustedError(msg, self.provider_name, "quota_exhausted", retryable=False)
            return RateLimitError(msg, self.provider_name, "rate_limit", retryable=True)
        if status_code in (500, 502, 503, 504) or "internal" in lower or "unavailable" in lower:
            return ServerError(msg, self.provider_name, "server_error", retryable=True)
        if "timeout" in lower or "timed out" in lower or "connection" in lower:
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
        response_json_schema: dict | None = None,
    ) -> ProviderResponse:
        target_model = model or self.default_model
        authorize_live_execution(provider=self.provider_name, model=target_model)
        client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=max(1, int(timeout * 1000))),
        )
        sdk_version = _get_genai_version()

        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            response_mime_type="application/json" if response_json_schema is not None else None,
            response_json_schema=response_json_schema,
        )

        last_err: Optional[ProviderError] = None
        for attempt in range(max_retries + 1):
            authorize_live_execution(provider=self.provider_name, model=target_model)
            try:
                resp = client.models.generate_content(
                    model=target_model,
                    contents=prompt,
                    config=config,
                )
                text = getattr(resp, "text", None) or ""
                usage = None
                usage_meta = getattr(resp, "usage_metadata", None)
                if usage_meta is not None:
                    usage = {
                        "prompt_tokens": getattr(usage_meta, "prompt_token_count", None),
                        "completion_tokens": getattr(usage_meta, "candidates_token_count", None),
                        "total_tokens": getattr(usage_meta, "total_token_count", None),
                    }
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=target_model,
                    response_text=text,
                    request_id=getattr(resp, "response_id", None),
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
