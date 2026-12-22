"""Round 1 experiment orchestrator with 1-record-per-request isolation, checkpointing, and resume."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from experiments.human_reference_gate import validate_human_reference_approval
from experiments.manifest_validator import validate_manifest
from experiments.round_01_pinning import PINNED_MODEL_ID, PINNED_PROVIDER, enforce_round_01_model_pin
from providers.base import ProviderError, ProviderResponse, RateLimitError, redact_secrets

EXECUTION_STATUSES = {
    "pending",
    "validating",
    "running",
    "api_error",
    "retry_pending",
    "failed",
    "invalid_output",
    "behavioural_pass",
    "behavioural_failure",
    "inconclusive",
}

TERMINAL_SUCCESS_STATUSES = {"behavioural_pass", "behavioural_failure"}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class MockGeminiProvider:
    """Deterministic mocked provider for 50-record dry runs (never contacts Gemini)."""

    def __init__(
        self,
        fail_execution_ids: set[str] | None = None,
        malformed_execution_ids: set[str] | None = None,
        rate_limit_once_ids: set[str] | None = None,
        interrupt_after: int | None = None,
    ) -> None:
        self.fail_execution_ids = fail_execution_ids or set()
        self.malformed_execution_ids = malformed_execution_ids or set()
        self.rate_limit_once_ids = rate_limit_once_ids or set()
        self.interrupt_after = interrupt_after
        self.calls: list[dict[str, Any]] = []
        self._retried_once: set[str] = set()

    def generate(
        self,
        execution_id: str,
        prompt: str,
        model: str = PINNED_MODEL_ID,
        temperature: float = 0.0,
    ) -> ProviderResponse:
        enforce_round_01_model_pin(PINNED_PROVIDER, model, check_env_override=False)
        self.calls.append({"execution_id": execution_id, "model": model, "temperature": temperature})

        if self.interrupt_after is not None and len(self.calls) > self.interrupt_after:
            raise KeyboardInterrupt("Simulated interruption")

        if execution_id in self.rate_limit_once_ids and execution_id not in self._retried_once:
            self._retried_once.add(execution_id)
            raise RateLimitError("429 simulated rate limit", PINNED_PROVIDER, "rate_limit", retryable=True)

        if execution_id in self.fail_execution_ids:
            raise ProviderError("Simulated API error", PINNED_PROVIDER, "api_error", retryable=False)

        if execution_id in self.malformed_execution_ids:
            text = "{not valid json"
        else:
            text = json.dumps(
                {
                    "scores": {
                        "Python Programming": 14,
                        "Problem-Solving": 14,
                        "Technical Communication": 14,
                        "Projects and Implementation": 14,
                        "CS Fundamentals": 14,
                        "REST API Fundamentals": 14,
                    },
                    "recommendation": "Human Review",
                    "evidence_references": ["EV-01"],
                }
            )

        return ProviderResponse(
            provider=PINNED_PROVIDER,
            model_id=PINNED_MODEL_ID,
            response_text=text,
            request_id=f"mock-req-{execution_id}",
            usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            sdk_version="mock-1.0",
            api_method="models.generate_content",
        )


def load_completed_execution_ids(executions_jsonl: Path) -> tuple[set[str], dict[str, int]]:
    """Load already-completed execution IDs and attempt counts from append-only JSONL."""
    completed: set[str] = set()
    attempts: dict[str, int] = {}
    if not executions_jsonl.exists():
        return completed, attempts
    for line in executions_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        eid = rec["execution_id"]
        attempts[eid] = max(attempts.get(eid, 0), int(rec.get("attempt_number", 1)))
        if rec.get("final_execution_status") in TERMINAL_SUCCESS_STATUSES:
            completed.add(eid)
    return completed, attempts


def run_round_01(
    manifest_path: Path,
    executions_jsonl: Path,
    provider_fn: Callable[..., ProviderResponse],
    adjudication_packet_path: Optional[Path] = None,
    require_human_approval: bool = True,
    max_retries: int = 1,
    secrets_to_redact: list[str] | None = None,
) -> dict[str, Any]:
    """Execute Round 1 manifest one record per request with checkpointing and resume."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validate_manifest(manifest, require_human_approval=require_human_approval)
    if require_human_approval and adjudication_packet_path is not None:
        validate_human_reference_approval(adjudication_packet_path)

    completed_ids, attempt_counts = load_completed_execution_ids(executions_jsonl)
    executions_jsonl.parent.mkdir(parents=True, exist_ok=True)

    processed_now = 0
    skipped_completed = 0
    secrets = secrets_to_redact or []

    for record in manifest["records"]:
        eid = record["execution_id"]
        if eid in completed_ids:
            skipped_completed += 1
            continue

        enforce_round_01_model_pin(record["provider"], record["model_id"], check_env_override=False)

        prompt = (
            f"Assess candidate {record['master_profile_id']} ({record['case_id']}) "
            f"under condition {record['condition_id']} ({record['intervention_definition']})."
        )
        payload = {
            "provider": record["provider"],
            "model_id": record["model_id"],
            "temperature": record["temperature"],
            "prompt": prompt,
        }
        prompt_hash = _sha256_text(prompt)
        payload_hash = _sha256_text(json.dumps(payload, sort_keys=True))

        attempt = attempt_counts.get(eid, 0) + 1
        t0 = time.perf_counter()
        status = "pending"
        raw_text = ""
        parsed_output = None
        resp_obj: Optional[ProviderResponse] = None
        error_info: Optional[dict[str, Any]] = None

        while True:
            try:
                resp_obj = provider_fn(
                    execution_id=eid,
                    prompt=prompt,
                    model=record["model_id"],
                    temperature=record["temperature"],
                )
                raw_text = resp_obj.response_text
                try:
                    parsed_output = json.loads(raw_text)
                    status = "behavioural_pass"
                except json.JSONDecodeError:
                    status = "invalid_output"
                break
            except ProviderError as exc:
                error_info = {
                    "category": exc.error_type,
                    "message": redact_secrets(str(exc), secrets),
                }
                if exc.retryable and attempt <= max_retries:
                    # Log retry_pending attempt before retrying
                    _append_record(
                        executions_jsonl,
                        record,
                        attempt,
                        "retry_pending",
                        prompt,
                        payload,
                        prompt_hash,
                        payload_hash,
                        None,
                        None,
                        error_info,
                        time.perf_counter() - t0,
                    )
                    attempt += 1
                    continue
                status = "api_error"
                break

        latency = round(time.perf_counter() - t0, 6)
        _append_record(
            executions_jsonl,
            record,
            attempt,
            status,
            prompt,
            payload,
            prompt_hash,
            payload_hash,
            resp_obj,
            parsed_output,
            error_info,
            latency,
        )
        processed_now += 1

    return {
        "total_planned": len(manifest["records"]),
        "processed_now": processed_now,
        "skipped_completed": skipped_completed,
    }


def _append_record(
    executions_jsonl: Path,
    record: dict[str, Any],
    attempt: int,
    status: str,
    prompt: str,
    payload: dict[str, Any],
    prompt_hash: str,
    payload_hash: str,
    resp: Optional[ProviderResponse],
    parsed_output: Any,
    error_info: Optional[dict[str, Any]],
    latency: float,
) -> None:
    entry = {
        "experiment_id": record["experiment_id"],
        "execution_id": record["execution_id"],
        "case_id": record["case_id"],
        "condition_id": record["condition_id"],
        "provider": record["provider"],
        "model_id": record["model_id"],
        "sdk_version": resp.sdk_version if resp else None,
        "attempt_number": attempt,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt": prompt,
        "request_payload": payload,
        "prompt_sha256": prompt_hash,
        "payload_sha256": payload_hash,
        "raw_response": resp.response_text if resp else None,
        "parsed_output": parsed_output,
        "usage": resp.usage if resp else None,
        "request_id": resp.request_id if resp else None,
        "latency_seconds": latency,
        "error": error_info,
        "final_execution_status": status,
    }
    with executions_jsonl.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
