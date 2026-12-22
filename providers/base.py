"""Base provider interface, normalized response, and error classification."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


class ProviderError(Exception):
    """Base exception for provider failures."""

    def __init__(self, message: str, provider: str, error_type: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.provider = provider
        self.error_type = error_type
        self.retryable = retryable


class ProviderConfigError(ProviderError):
    """Raised when provider name or credentials are missing/invalid."""


class AuthenticationError(ProviderError):
    """Raised on API key / authentication failure."""


class InvalidModelError(ProviderError):
    """Raised when the configured model ID is invalid or not found."""


class RateLimitError(ProviderError):
    """Raised on transient rate-limit (429) responses."""


class QuotaExhaustedError(ProviderError):
    """Raised when account quota/billing is exhausted."""


class ServerError(ProviderError):
    """Raised on provider 5xx server errors."""


class NetworkTimeoutError(ProviderError):
    """Raised on network or timeout errors."""


def redact_secrets(text: str, secrets: list[str]) -> str:
    """Redact any non-empty secret strings from logs or error messages."""
    redacted = text
    for secret in secrets:
        if secret and len(secret) >= 4:
            redacted = redacted.replace(secret, "[REDACTED]")
    return redacted


@dataclass
class ProviderResponse:
    """Normalized response across all LLM providers."""

    provider: str
    model_id: str
    response_text: str
    request_id: Optional[str] = None
    usage: Optional[dict[str, Any]] = None
    error: Optional[dict[str, Any]] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    sdk_version: Optional[str] = None
    api_method: Optional[str] = None


class BaseProvider(ABC):
    """Abstract base class for isolated LLM provider adapters."""

    provider_name: str = ""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> ProviderResponse:
        """Generate a completion for the given prompt."""
