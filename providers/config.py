"""Configuration loader for LLM providers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from providers.base import ProviderConfigError

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "configs" / "baseline_model.yaml"

SUPPORTED_PROVIDERS = ("groq", "gemini")


@dataclass(frozen=True)
class ProviderConfig:
    """Resolved configuration for a single provider."""

    provider: str
    api_key: str
    model_id: str
    temperature: float
    max_tokens: int
    timeout_seconds: float
    max_retries: int


def load_yaml_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load baseline_model.yaml if present, returning an empty dict otherwise."""
    if not config_path.exists():
        return {}
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_provider_config(provider: str, env_path: Path | None = None) -> ProviderConfig:
    """Load and validate configuration for the requested provider."""
    normalized = provider.strip().lower()
    if normalized not in SUPPORTED_PROVIDERS:
        raise ProviderConfigError(
            f"Unsupported provider '{provider}'. Must be one of: {', '.join(SUPPORTED_PROVIDERS)}.",
            provider=normalized,
            error_type="invalid_provider",
        )

    load_dotenv(dotenv_path=env_path or (REPO_ROOT / ".env"), override=False)
    yaml_cfg = load_yaml_config()
    providers_cfg = yaml_cfg.get("providers", {})
    p_cfg = providers_cfg.get(normalized, {})
    gen_cfg = yaml_cfg.get("generation", {})

    api_key_env = p_cfg.get("api_key_env", f"{normalized.upper()}_API_KEY")
    model_env = p_cfg.get("model_env", f"{normalized.upper()}_MODEL")
    default_model = p_cfg.get(
        "default_model",
        "llama-3.1-8b-instant" if normalized == "groq" else "gemini-2.5-flash",
    )

    api_key = os.getenv(api_key_env, "").strip()
    if not api_key:
        raise ProviderConfigError(
            f"Missing API key for provider '{normalized}': environment variable '{api_key_env}' is not set.",
            provider=normalized,
            error_type="missing_credentials",
        )

    model_id = os.getenv(model_env, "").strip() or default_model

    return ProviderConfig(
        provider=normalized,
        api_key=api_key,
        model_id=model_id,
        temperature=float(gen_cfg.get("temperature", 0.0)),
        max_tokens=int(gen_cfg.get("max_tokens", 1024)),
        timeout_seconds=float(gen_cfg.get("timeout_seconds", 30.0)),
        max_retries=int(gen_cfg.get("max_retries", 2)),
    )
