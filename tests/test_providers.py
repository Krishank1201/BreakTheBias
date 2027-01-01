"""Unit and mocked integration tests for provider adapters and project setup."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from providers import generate
from providers.base import (
    AuthenticationError,
    NetworkTimeoutError,
    ProviderConfigError,
    ProviderResponse,
    QuotaExhaustedError,
    redact_secrets,
)
from providers.config import get_provider_config
from providers.gemini_provider import GeminiProvider
from providers.groq_provider import GroqProvider

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def permit_only_mocked_provider_clients(monkeypatch):
    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)


def test_project_structure_exists():
    for rel in [
        "configs/baseline_model.yaml",
        "configs/metrics_v1.json",
        "configs/rubric_v1.json",
        "configs/rubric_v2.json",
        "providers/__init__.py",
        "providers/base.py",
        "providers/config.py",
        "providers/groq_provider.py",
        "providers/gemini_provider.py",
        "scripts/check_provider_config.py",
        "scripts/smoke_test_providers.py",
        ".env.example",
        "pyproject.toml",
        "README.md",
    ]:
        assert (REPO_ROOT / rel).exists(), f"Missing required path: {rel}"


def test_invalid_provider_raises():
    with pytest.raises(ProviderConfigError) as exc_info:
        get_provider_config("openai")
    assert exc_info.value.error_type == "invalid_provider"


def test_missing_credentials_raises(monkeypatch, tmp_path):
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ProviderConfigError) as exc_info:
        get_provider_config("groq", env_path=empty_env)
    assert exc_info.value.error_type == "missing_credentials"


def test_secret_redaction():
    secret = "gsk_super_secret_key_12345"
    msg = f"Failed auth with key {secret} at endpoint"
    redacted = redact_secrets(msg, [secret])
    assert secret not in redacted
    assert "[REDACTED]" in redacted


def test_groq_response_normalization():
    mock_resp = SimpleNamespace(
        id="req_groq_123",
        model="llama-3.1-8b-instant",
        choices=[SimpleNamespace(message=SimpleNamespace(content="OK"))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=2, total_tokens=12),
    )
    with patch("providers.groq_provider.Groq") as mock_groq_cls:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_resp
        mock_groq_cls.return_value = mock_client

        adapter = GroqProvider(api_key="gsk_test_key_0000")
        resp = adapter.generate("Hello")

    assert isinstance(resp, ProviderResponse)
    assert resp.provider == "groq"
    assert resp.model_id == "llama-3.1-8b-instant"
    assert resp.response_text == "OK"
    assert resp.request_id == "req_groq_123"
    assert resp.usage == {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}
    assert resp.api_method == "chat.completions.create"


def test_gemini_response_normalization():
    mock_resp = SimpleNamespace(
        text="OK",
        response_id="req_gem_456",
        usage_metadata=SimpleNamespace(
            prompt_token_count=8, candidates_token_count=1, total_token_count=9
        ),
    )
    with patch("providers.gemini_provider.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        adapter = GeminiProvider(api_key="AIza_test_key_0000")
        resp = adapter.generate("Hello")

    assert isinstance(resp, ProviderResponse)
    assert resp.provider == "gemini"
    assert resp.model_id == "gemini-3.8-flash"
    assert resp.response_text == "OK"
    assert resp.request_id == "req_gem_456"
    assert resp.usage == {"prompt_tokens": 8, "completion_tokens": 1, "total_tokens": 9}
    assert resp.api_method == "models.generate_content"


def test_gemini_adapter_requests_json_schema_and_bounds_sdk_timeout():
    mock_resp = SimpleNamespace(text='{"ok":true}', response_id="req_schema", usage_metadata=None)
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    with patch("providers.gemini_provider.genai.Client") as client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_resp
        client_cls.return_value = mock_client
        adapter = GeminiProvider(api_key="AIza_test_key_0000")
        result = adapter.generate("Return JSON", max_tokens=256, timeout=7, max_retries=0, response_json_schema=schema)
    assert result.response_text == '{"ok":true}'
    assert client_cls.call_args.kwargs["http_options"].timeout == 7000
    config = mock_client.models.generate_content.call_args.kwargs["config"]
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema == schema
    assert config.max_output_tokens == 256


@pytest.mark.parametrize(
    ("exception", "expected_type"),
    [
        (type("ProviderFailure", (Exception,), {"code": 401})("invalid API key"), AuthenticationError),
        (type("ProviderFailure", (Exception,), {"code": 429})("quota exceeded"), QuotaExhaustedError),
        (type("ProviderFailure", (Exception,), {"code": 408})("request timed out"), NetworkTimeoutError),
    ],
)
def test_gemini_provider_classifies_auth_quota_and_timeout_without_calling_api(exception, expected_type):
    adapter = GeminiProvider(api_key="AIza_test_key_0000")
    classified = adapter._classify_error(exception)
    assert isinstance(classified, expected_type)


def test_no_accidental_provider_fallback():
    with patch("providers.groq_provider.GroqProvider.generate", side_effect=AuthenticationError("bad key", "groq", "authentication_error")):
        with patch("providers.gemini_provider.GeminiProvider.generate") as mock_gemini:
            with patch("providers.get_provider_config") as mock_cfg:
                mock_cfg.return_value = SimpleNamespace(
                    provider="groq",
                    api_key="gsk_test",
                    model_id="llama-3.1-8b-instant",
                    temperature=0.0,
                    max_tokens=16,
                    timeout_seconds=10.0,
                    max_retries=0,
                )
                with pytest.raises(AuthenticationError):
                    generate(provider="groq", prompt="Hi")
                mock_gemini.assert_not_called()
