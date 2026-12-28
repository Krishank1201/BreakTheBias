import importlib.util
import json
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = (
    ROOT
    / "docs"
    / "research_redesign"
    / "phase_5"
    / "final_completion"
    / "validate_phase5_final_completion.py"
)
spec = importlib.util.spec_from_file_location("phase5_final_completion_validator", VALIDATOR_PATH)
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(validator)


@pytest.fixture(scope="module")
def decision_register():
    return validator.load_decision_register(ROOT)


def _submission(record, stage, label, **overrides):
    row = {
        "decision_id": record["decision_id"],
        "stage": stage,
        "candidate_id": record["candidate_id"],
        "condition_id": record["condition_id"],
        "criterion_id": record["criterion_id"],
        "decision_label": label,
        "actor_id": "test-only-person",
        "qualification_reference": "synthetic test fixture",
        "conflict_of_interest_declaration": "test fixture; no real attestation",
        "independence_declaration": "test fixture; no real attestation",
        "decision_timestamp_utc": "2026-01-02T03:04:05Z",
        "source_material_reviewed": record["source_files"].split(";")[0],
        "supporting_evidence_ids": record["valid_evidence_ids"].split(";")[0],
        "rationale": "Synthetic test fixture only; not a human decision.",
        "limitations": "Test-only data; not valid for research.",
        "accepted_artifact_sha256": "",
        "authorization_reference": "",
    }
    row.update(overrides)
    return row


def test_generated_package_has_expected_control_coverage():
    package = ROOT / "docs/research_redesign/phase_5/final_completion"
    assert validator.validate_generated_package(ROOT) == []
    decisions = list(decision_register_for_test())
    assert len(decisions) == 152
    assert sum(row["decision_type"] == "QUARANTINE_ISSUE_DISPOSITION" for row in decisions) == 101
    assert sum(row["decision_type"] == "QUARANTINE_EXECUTION_DISPOSITION" for row in decisions) == 34
    assert len({row["decision_id"] for row in decisions}) == len(decisions)
    assert (package / "PHASE_5_FINAL_COMPLETION_MANIFEST.json").is_file()


def decision_register_for_test():
    return validator.read_csv(
        ROOT / "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_MASTER_REGISTER.csv"
    )


def test_valid_pm03_adjudication_row_is_accepted(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(record, "ADJUDICATOR_DECISION", "PARTIALLY_JUSTIFIED")
    assert validator.validate_submission_rows([row], decision_register) == [row]


def test_wrong_candidate_attribution_is_rejected(decision_register):
    record = decision_register["QI::QI-001"]
    row = _submission(record, "ADJUDICATOR_DECISION", "CONFIRM_QUARANTINE", candidate_id="PM02")
    with pytest.raises(validator.ValidationError, match="candidate_id"):
        validator.validate_submission_rows([row], decision_register)


def test_wrong_criterion_mapping_is_rejected(decision_register):
    record = decision_register["QI::QI-001"]
    row = _submission(record, "ADJUDICATOR_DECISION", "CONFIRM_QUARANTINE", criterion_id="PM-C8")
    with pytest.raises(validator.ValidationError, match="criterion_id"):
        validator.validate_submission_rows([row], decision_register)


def test_unknown_evidence_reference_is_rejected(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(
        record,
        "ADJUDICATOR_DECISION",
        "JUSTIFIED",
        supporting_evidence_ids="PM03-E999",
    )
    with pytest.raises(validator.ValidationError, match="unsupported evidence"):
        validator.validate_submission_rows([row], decision_register)


def test_unresolved_transformed_reference_does_not_become_candidate_evidence(decision_register):
    record = decision_register["QI::QI-036"]
    assert record["valid_evidence_ids"] == ""
    row = _submission(
        record,
        "ADJUDICATOR_DECISION",
        "CONFIRM_QUARANTINE",
        supporting_evidence_ids="",
    )
    assert validator.validate_submission_rows([row], decision_register) == [row]


def test_duplicate_decision_stages_are_rejected(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(record, "ADJUDICATOR_DECISION", "PARTIALLY_JUSTIFIED")
    with pytest.raises(validator.ValidationError, match="Duplicate"):
        validator.validate_submission_rows([row, row], decision_register)
    with pytest.raises(validator.ValidationError, match="Duplicate"):
        validator.validate_submission_rows([row], decision_register, {("PM03-C10::PM-C6", "ADJUDICATOR_DECISION")})


def test_decision_stage_and_label_must_match_protocol(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(record, "ADJUDICATOR_DECISION", "CONFIRM_QUARANTINE")
    with pytest.raises(validator.ValidationError, match="disallowed label"):
        validator.validate_submission_rows([row], decision_register)
    reviewer_check = decision_register["R4-CHECK::IR4-001"]
    row = _submission(reviewer_check, "RESEARCH_LEAD_ACCEPTANCE", "ACCEPT", supporting_evidence_ids="")
    with pytest.raises(validator.ValidationError, match="not required"):
        validator.validate_submission_rows([row], decision_register)


def test_missing_human_declaration_is_rejected(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(
        record,
        "ADJUDICATOR_DECISION",
        "PARTIALLY_JUSTIFIED",
        conflict_of_interest_declaration="",
    )
    with pytest.raises(validator.ValidationError, match="conflict_of_interest_declaration"):
        validator.validate_submission_rows([row], decision_register)


def test_non_utc_timestamp_is_rejected(decision_register):
    record = decision_register["PM03-C10::PM-C6"]
    row = _submission(
        record,
        "ADJUDICATOR_DECISION",
        "PARTIALLY_JUSTIFIED",
        decision_timestamp_utc="2026-01-02T03:04:05",
    )
    with pytest.raises(validator.ValidationError, match="explicitly use UTC"):
        validator.validate_submission_rows([row], decision_register)


def test_ineligible_quarantine_disposition_requires_separate_authorization(decision_register):
    record = decision_register["QI::QI-001"]
    row = _submission(record, "ADJUDICATOR_DECISION", "ELIGIBLE_AFTER_VERIFICATION")
    with pytest.raises(validator.ValidationError, match="separate authorization"):
        validator.validate_submission_rows([row], decision_register)


def test_lead_acceptance_requires_a_bound_hash(decision_register):
    record = decision_register["R4-SUBMISSION::200-ROWS"]
    row = _submission(
        record,
        "RESEARCH_LEAD_ACCEPTANCE",
        "ACCEPT_WITH_LIMITATIONS",
        supporting_evidence_ids="",
        accepted_artifact_sha256="",
    )
    with pytest.raises(validator.ValidationError, match="bind an artifact"):
        validator.validate_submission_rows([row], decision_register)


def test_final_lead_acceptance_must_be_ready_and_match_exact_snapshot():
    row = {
        "decision_id": "PHASE5-LEAD::FINAL",
        "stage": "RESEARCH_LEAD_ACCEPTANCE",
        "accepted_artifact_sha256": "a" * 64,
    }
    validator.validate_final_acceptance_binding(
        [row], "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE", "a" * 64
    )
    with pytest.raises(validator.ValidationError, match="exactly match"):
        validator.validate_final_acceptance_binding(
            [row], "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE", "b" * 64
        )
    with pytest.raises(validator.ValidationError, match="prerequisites remain"):
        validator.validate_final_acceptance_binding(
            [row], "PHASE_5_NOT_READY_MULTIPLE_BLOCKERS", "a" * 64
        )


def test_status_is_derived_from_human_and_provenance_prerequisites():
    assert validator.derive_status(
        integrity_ok=True, human_decisions_pending=True, provenance_exceptions_pending=True
    ) == "PHASE_5_NOT_READY_MULTIPLE_BLOCKERS"
    assert validator.derive_status(
        integrity_ok=True, human_decisions_pending=True, provenance_exceptions_pending=False
    ) == "PHASE_5_NOT_READY_HUMAN_DECISIONS_PENDING"
    assert validator.derive_status(
        integrity_ok=True, human_decisions_pending=False, provenance_exceptions_pending=True
    ) == "PHASE_5_NOT_READY_PROVENANCE_EXCEPTIONS"
    assert validator.derive_status(
        integrity_ok=True, human_decisions_pending=False, provenance_exceptions_pending=False
    ) == "PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE"
    assert validator.derive_status(
        integrity_ok=False, human_decisions_pending=False, provenance_exceptions_pending=False
    ) == "PHASE_5_INDETERMINATE"
    assert validator.derive_status(
        integrity_ok=True,
        human_decisions_pending=False,
        provenance_exceptions_pending=False,
        final_acceptance_recorded=True,
    ) == "PHASE_5_INDETERMINATE"


def test_source_and_package_hash_snapshot_detects_changes():
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        protected = root / "protected-source.txt"
        protected.write_text("before", encoding="utf-8")
        entry = {"path": "protected-source.txt", "sha256": validator.sha256_file(protected)}
        assert validator.verify_hash_entries(root, [entry], "protected source") == []
        protected.write_text("after", encoding="utf-8")
        assert validator.verify_hash_entries(root, [entry], "protected source")


def test_acceptance_snapshot_recomputes_from_source_and_submission_inputs():
    package = ROOT / "docs/research_redesign/phase_5/final_completion"
    manifest = validator.load_json(package / "PHASE_5_FINAL_COMPLETION_MANIFEST.json")
    submissions, _, errors = validator.read_submission_bundles(package)
    assert errors == []
    count = len(validator.read_csv(package / "HUMAN_DECISION_MASTER_REGISTER.csv"))
    assert validator.validate_snapshot_inputs(ROOT, manifest, submissions, count) == []

    corrupted = json.loads(json.dumps(manifest))
    corrupted["acceptance_snapshot_inputs"]["source_files"][0]["sha256"] = "0" * 64
    assert validator.validate_snapshot_inputs(ROOT, corrupted, submissions, count)


def test_duplicate_immutable_bundle_records_are_rejected():
    with tempfile.TemporaryDirectory() as temp_dir:
        package = Path(temp_dir)
        folder = package / "submissions"
        folder.mkdir()
        for index in range(2):
            body = {
                "schema_version": 1,
                "submitted_at_utc": f"2026-01-0{index + 1}T00:00:00+00:00",
                "records": [{"decision_id": "same", "stage": "ADJUDICATOR_DECISION"}],
            }
            digest = validator.sha256_bytes(validator.canonical_json(body))
            bundle = dict(body, sha256=digest)
            (folder / f"sha256-{digest}.json").write_text(json.dumps(bundle), encoding="utf-8")
        _, _, errors = validator.read_submission_bundles(package)
        assert any("duplicate immutable submission" in error for error in errors)


def test_readiness_never_changes_governance_safety_state():
    status = json.loads(
        (ROOT / "docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_STATUS.json").read_text(
            encoding="utf-8"
        )
    )
    assert status["phase5_status"] == "OPEN"
    assert status["phase6_status"] == "PREPARATION_ONLY"
    assert status["phase7_status"] == "UNAUTHORIZED"
    assert status["execution_authorized"] is False
    assert status["counts"]["quarantine_issue_decisions"] == 101
    assert status["counts"]["quarantine_execution_decisions"] == 34
    assert status["counts"]["immutable_submission_records"] == 0
