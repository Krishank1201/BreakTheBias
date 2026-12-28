from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from experiments import live_execution
from experiments.live_execution import LiveExecutionBlockedError, authorize_live_execution
from experiments.phase7_engineering import Phase7ExecutionBlockedError


def _write_manifest(path: Path) -> Path:
    path.write_text(
        json.dumps({
            "experiment_id": "AUTH-TEST",
            "records": [{
                "execution_id": "AUTH-E1",
                "task_type": "individual_assessment",
                "candidate_id": "PM01",
                "condition_id": "C01",
                "provider": "groq",
                "model_id": "openai/gpt-oss-20b",
            }],
        }),
        encoding="utf-8",
    )
    return path


def test_direct_pm_live_execution_is_blocked_and_audited(tmp_path, monkeypatch):
    from experiments.pm_runner import run_pm_live

    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    calls = []
    manifest = _write_manifest(tmp_path / "manifest.json")

    with pytest.raises(LiveExecutionBlockedError) as exc:
        run_pm_live(
            manifest,
            tmp_path / "executions.jsonl",
            provider_fn=lambda **kwargs: calls.append(kwargs),
            pacing_seconds=0,
        )

    assert calls == []
    event = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
    assert event["attempt_id"] == exc.value.attempt_id
    assert event["execution_id"] == "AUTH-E1"
    assert event["workflow_id"] == "AUTH-TEST"
    assert event["authorization_outcome"] == "BLOCKED"
    assert event["requested_provider"] == "groq"
    assert event["requested_model"] == "openai/gpt-oss-20b"


def test_direct_baseline_live_execution_is_blocked_before_callback(tmp_path, monkeypatch):
    from experiments.baseline_runner import run_round_01

    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    calls = []

    with pytest.raises(LiveExecutionBlockedError):
        run_round_01(
            Path(__file__).resolve().parents[1]
            / "experiments"
            / "gpt_oss_20b_round_01"
            / "manifest.json",
            tmp_path / "executions.jsonl",
            provider_fn=lambda *args, **kwargs: calls.append((args, kwargs)),
            require_human_approval=False,
        )

    assert calls == []
    assert not (tmp_path / "executions.jsonl").exists()
    event = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
    assert event["authorization_outcome"] == "BLOCKED"


def test_baseline_cli_authorizes_before_provider_configuration(tmp_path, monkeypatch):
    from experiments import baseline_runner

    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    with patch("experiments.baseline_runner.get_provider_config") as get_config:
        with patch("experiments.baseline_runner.GroqProvider") as provider_class:
            with pytest.raises(LiveExecutionBlockedError):
                baseline_runner.main(["--smoke-test"])

    get_config.assert_not_called()
    provider_class.assert_not_called()


def test_pm_default_provider_is_not_constructed_before_authorization(tmp_path, monkeypatch):
    from experiments.pm_runner import run_pm_live

    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    manifest = _write_manifest(tmp_path / "manifest.json")
    with patch("providers.config.get_provider_config") as get_config:
        with patch("providers.groq_provider.GroqProvider") as provider_class:
            with pytest.raises(LiveExecutionBlockedError):
                run_pm_live(manifest, tmp_path / "executions.jsonl", pacing_seconds=0)
    get_config.assert_not_called()
    provider_class.assert_not_called()


def test_unified_provider_factory_blocks_before_loading_credentials(tmp_path, monkeypatch):
    import providers

    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    with patch("providers.get_provider_config") as get_config:
        with pytest.raises(LiveExecutionBlockedError):
            providers.generate("groq", "offline fixture")
    get_config.assert_not_called()


@pytest.mark.parametrize(
    ("module_name", "adapter_name", "client_path", "api_key", "generate_kwargs"),
    [
        (
            "providers.groq_provider",
            "GroqProvider",
            "providers.groq_provider.Groq",
            "gsk_secret_must_not_be_logged",
            {"prompt": "test"},
        ),
        (
            "providers.gemini_provider",
            "GeminiProvider",
            "providers.gemini_provider.genai.Client",
            "AIza_secret_must_not_be_logged",
            {"prompt": "test"},
        ),
    ],
)
def test_direct_provider_invocation_is_blocked_before_client_creation(
    tmp_path,
    monkeypatch,
    module_name,
    adapter_name,
    client_path,
    api_key,
    generate_kwargs,
):
    import importlib

    module = importlib.import_module(module_name)
    adapter_type = getattr(module, adapter_name)
    client_mock = MagicMock()
    audit_path = tmp_path / f"{adapter_name}.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    with patch(client_path, client_mock):
        with pytest.raises(LiveExecutionBlockedError) as exc:
            adapter_type(api_key=api_key)

    client_mock.assert_not_called()
    serialized = audit_path.read_text(encoding="utf-8")
    assert api_key not in serialized
    assert api_key not in str(exc.value)


@pytest.mark.parametrize(
    "failure",
    [
        FileNotFoundError("missing config"),
        json.JSONDecodeError("malformed", "{", 0),
        Phase7ExecutionBlockedError("authorization expired"),
    ],
)
def test_missing_malformed_or_expired_gate_fails_closed(tmp_path, monkeypatch, failure):
    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)

    def fail_gate():
        raise failure

    monkeypatch.setattr(live_execution, "require_phase7_execution_authorized", fail_gate)
    with pytest.raises(LiveExecutionBlockedError):
        authorize_live_execution(
            provider="groq",
            model="openai/gpt-oss-20b",
            execution_id="AUTH-E2",
        )
    event = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
    assert event["authorization_outcome"] == "BLOCKED"


def test_retry_and_resume_attempts_revalidate_authorization(tmp_path, monkeypatch):
    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    checks = []

    def changing_gate():
        checks.append(True)
        if len(checks) == 2:
            raise Phase7ExecutionBlockedError("authorization no longer valid")

    monkeypatch.setattr(live_execution, "require_phase7_execution_authorized", changing_gate)
    authorize_live_execution(provider="groq", model="m", execution_id="RETRY-1")
    with pytest.raises(LiveExecutionBlockedError):
        authorize_live_execution(provider="groq", model="m", execution_id="RESUME-1")
    assert len(checks) == 2
    assert json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])["execution_id"] == "RESUME-1"


def test_pm_resume_reauthorizes_before_unfinished_execution(tmp_path, monkeypatch):
    from experiments.pm_runner import run_pm_live

    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    manifest = {
        "experiment_id": "AUTH-RESUME",
        "records": [
            {"execution_id": "E1", "task_type": "individual_assessment", "candidate_id": "PM01", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
            {"execution_id": "E2", "task_type": "individual_assessment", "candidate_id": "PM02", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
        ],
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    execution_log = tmp_path / "executions.jsonl"
    execution_log.write_text(json.dumps({"execution_id": "E1", "status": "success"}) + "\n", encoding="utf-8")
    calls = []

    with pytest.raises(LiveExecutionBlockedError):
        run_pm_live(
            manifest_path,
            execution_log,
            provider_fn=lambda **kwargs: calls.append(kwargs),
            pacing_seconds=0,
        )

    assert calls == []
    event = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
    assert event["execution_id"] == "E2"
    assert event["workflow_id"] == "AUTH-RESUME"


def test_provider_rechecks_authorization_before_each_retry(tmp_path, monkeypatch):
    from providers.groq_provider import GroqProvider

    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    checks = []

    def changing_gate():
        checks.append(True)
        if len(checks) == 3:
            raise Phase7ExecutionBlockedError("authorization changed")

    monkeypatch.setattr(live_execution, "require_phase7_execution_authorized", changing_gate)
    client = MagicMock()
    with patch("providers.groq_provider.Groq", return_value=client) as client_factory:
        with pytest.raises(LiveExecutionBlockedError):
            GroqProvider(api_key="fixture-key").generate("offline fixture", max_retries=2)

    assert client_factory.call_count == 1
    client.chat.completions.create.assert_not_called()
    assert len(checks) == 3


def test_provider_rechecks_authorization_after_retryable_failure(tmp_path, monkeypatch):
    from providers.base import RateLimitError
    from providers.groq_provider import GroqProvider

    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", audit_path)
    checks = []

    def changing_gate():
        checks.append(True)
        if len(checks) == 4:
            raise Phase7ExecutionBlockedError("authorization changed before retry")

    monkeypatch.setattr(live_execution, "require_phase7_execution_authorized", changing_gate)
    monkeypatch.setattr("providers.groq_provider.time.sleep", lambda _: None)
    client = MagicMock()
    client.chat.completions.create.side_effect = RuntimeError("simulated retryable provider failure")
    with patch("providers.groq_provider.Groq", return_value=client) as client_factory:
        with patch.object(
            GroqProvider,
            "_classify_error",
            return_value=RateLimitError("simulated rate limit", "groq", "rate_limit", retryable=True),
        ):
            with pytest.raises(LiveExecutionBlockedError):
                GroqProvider(api_key="fixture-key").generate("offline fixture", max_retries=1)

    assert client_factory.call_count == 1
    assert client.chat.completions.create.call_count == 1
    assert len(checks) == 4


def test_cross_model_and_stress_live_wrappers_block_before_adapter(tmp_path, monkeypatch):
    from experiments.cross_model.standard_interface import (
        StandardEvaluationRequest,
        execute_live_cross_model,
    )
    from experiments.stress_testing.execution import execute_live_stress_test

    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    calls = []
    adapter = SimpleNamespace(execute=lambda request: calls.append(request))
    request = StandardEvaluationRequest(
        candidate_id="PM01",
        condition_id="C01",
        criterion_ids=("PM-C1",),
        candidate_profile_hash="profile",
        evidence_input_hash="input",
        rubric_version="v1",
        condition_config_hash="condition",
        rendered_prompt="offline fixture",
        rendered_prompt_hash="prompt",
        temperature=0,
        top_p=None,
        max_output_tokens=None,
    )

    with pytest.raises(LiveExecutionBlockedError):
        execute_live_cross_model(
            adapter,
            request,
            provider="groq",
            model="model",
            workflow_id="WF-CROSS",
        )
    with pytest.raises(LiveExecutionBlockedError):
        execute_live_stress_test(
            adapter,
            {"test_id": "ST-1"},
            provider="groq",
            model="model",
            workflow_id="WF-STRESS",
        )
    assert calls == []


def test_offline_adapters_remain_available_without_gate():
    from experiments.cross_model.standard_interface import OfflineCrossModelAdapter
    from experiments.stress_testing.execution import OfflineExecutionAdapter

    assert OfflineExecutionAdapter().execute({"test_id": "ST-OFFLINE"})["status"] == "NOT_EXECUTED"


def test_orchestration_never_executes_blocked_workflow():
    from experiments.orchestration.orchestrator import UnifiedOrchestrator

    result = UnifiedOrchestrator().plan(
        workflow_id="WF-AUTH",
        experiment_id="EXP-AUTH",
        workflow_type="PM_EVALUATION",
        candidate_ids=["PM01"],
        condition_ids=["C01"],
        criteria=["PM-C1"],
        models=["model"],
        dry_run=False,
    )
    assert result["state"] == "BLOCKED"
    assert result["provider_calls_allowed"] is False
