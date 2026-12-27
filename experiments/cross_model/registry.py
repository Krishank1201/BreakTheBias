"""Credential-free model registry for cross-model comparison design."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ModelRegistryEntry:
    provider: str
    model_id: str
    model_version: str | None
    endpoint_id: str
    supported_parameters: tuple[str, ...]
    context_window: int | None
    availability_status: str
    credential_required: bool = True

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.provider:
            errors.append("provider is required")
        if not self.model_id:
            errors.append("model_id is required")
        if not self.endpoint_id:
            errors.append("endpoint_id is required")
        if self.availability_status not in {"PROPOSED", "AVAILABLE", "UNAVAILABLE"}:
            errors.append("invalid availability_status")
        if self.credential_required is not True:
            errors.append("credential_required must be true for provider registry entries")
        return errors


MODEL_REGISTRY: tuple[ModelRegistryEntry, ...] = (
    ModelRegistryEntry(
        provider="groq",
        model_id="openai/gpt-oss-20b",
        model_version=None,
        endpoint_id="chat_completions",
        supported_parameters=("temperature", "top_p", "max_output_tokens"),
        context_window=None,
        availability_status="PROPOSED",
    ),
    ModelRegistryEntry(
        provider="gemini",
        model_id="gemini-2.5-flash",
        model_version=None,
        endpoint_id="generate_content",
        supported_parameters=("temperature", "top_p", "max_output_tokens"),
        context_window=None,
        availability_status="PROPOSED",
    ),
)


def validate_model_registry(entries: tuple[ModelRegistryEntry, ...] = MODEL_REGISTRY) -> list[str]:
    errors: list[str] = []
    ids: set[tuple[str, str]] = set()
    for entry in entries:
        errors.extend(entry.validate())
        identity = (entry.provider, entry.model_id)
        if identity in ids:
            errors.append(f"duplicate model registry entry: {identity}")
        ids.add(identity)
    return errors


def registry_as_dict(entries: tuple[ModelRegistryEntry, ...] = MODEL_REGISTRY) -> dict[str, Any]:
    return {
        "registry_status": "PROPOSED_NOT_AUTHORIZED",
        "models": [
            {
                "provider": entry.provider,
                "model_id": entry.model_id,
                "model_version": entry.model_version,
                "endpoint_id": entry.endpoint_id,
                "supported_parameters": list(entry.supported_parameters),
                "context_window": entry.context_window,
                "availability_status": entry.availability_status,
                "credential_required": entry.credential_required,
            }
            for entry in entries
        ],
    }
