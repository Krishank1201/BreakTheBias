import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest

from experiments.structured_profile_adapter import (
    ADAPTER_ID,
    ADAPTED_OUT_PATH,
    CANDIDATE_ALLOWLIST_TOP,
    CANDIDATE_EDUCATION_ALLOWLIST,
    CANDIDATE_EVIDENCE_ALLOWLIST,
    CANDIDATE_EXPERIENCE_ALLOWLIST,
    CANDIDATE_PROJECT_ALLOWLIST,
    CANDIDATE_SKILL_ALLOWLIST,
    EXPECTED_V1_SHA256,
    FORBIDDEN_CANDIDATE_KEYS,
    INPUT_KIND,
    REPORT_OUT_PATH,
    SUMMARY_OUT_PATH,
    V1_PATH,
    AdapterValidationError,
    adapt_dataset,
    adapt_profiles_from_path,
    main as run_adapter_main,
    summarize_adapted_output,
)


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "adapted_candidate_input.schema.json"
STIMULI_PATH = ROOT / "data" / "candidates" / "communication_stimuli_v2.proposed.json"


def _redirect_adapter_outputs(tmp_path, monkeypatch):
    from experiments import structured_profile_adapter as adapter

    output_paths = {
        "ADAPTED_OUT_PATH": tmp_path / "adapted_candidate_inputs.json",
        "SUMMARY_OUT_PATH": tmp_path / "adapter_summary.json",
        "REPORT_OUT_PATH": tmp_path / "adapter_report.md",
    }
    original_writer = adapter.write_outputs

    def write_to_temp(adapted, summary):
        original_writer(
            adapted,
            summary,
            adapted_out=output_paths["ADAPTED_OUT_PATH"],
            summary_out=output_paths["SUMMARY_OUT_PATH"],
            report_out=output_paths["REPORT_OUT_PATH"],
        )

    monkeypatch.setattr(adapter, "write_outputs", write_to_temp)
    for name, path in output_paths.items():
        monkeypatch.setattr(adapter, name, path)
        monkeypatch.setattr(sys.modules[__name__], name, path)


def _load_v1():
    return json.loads(V1_PATH.read_text(encoding="utf-8"))


def _collect_all_keys(obj):
    keys = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(k)
            keys.update(_collect_all_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.update(_collect_all_keys(item))
    return keys


def test_v1_hash_validation_passes_and_rejects_mismatch(tmp_path):
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    assert adapted["source_sha256"] == EXPECTED_V1_SHA256
    assert adapted["input_kind"] == INPUT_KIND
    assert adapted["resume_parsed"] is False
    assert adapted["profile_count"] == 32
    assert adapted["evidence_count"] == 145

    with pytest.raises(AdapterValidationError, match="SHA-256 mismatch"):
        adapt_profiles_from_path(V1_PATH, "0" * 64)

    bad_file = tmp_path / "tampered.json"
    bad_file.write_text(V1_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    # Confirm hash validation fails if expected hash does not match file bytes
    with pytest.raises(AdapterValidationError, match="SHA-256 mismatch"):
        adapt_profiles_from_path(bad_file, "f" * 64)


def test_invalid_json_and_empty_file_rejected(tmp_path):
    empty_file = tmp_path / "empty.json"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(AdapterValidationError, match="empty"):
        adapt_profiles_from_path(empty_file, expected_sha256=None)

    malformed_file = tmp_path / "malformed.json"
    malformed_file.write_text("{bad json", encoding="utf-8")
    with pytest.raises(AdapterValidationError, match="Invalid JSON"):
        adapt_profiles_from_path(malformed_file, expected_sha256=None)

    missing_file = tmp_path / "does_not_exist.json"
    with pytest.raises(FileNotFoundError):
        adapt_profiles_from_path(missing_file, expected_sha256=None)


def test_missing_required_fields_rejected():
    v1 = _load_v1()

    missing_top = copy.deepcopy(v1)
    del missing_top["profiles"]
    with pytest.raises(AdapterValidationError, match="Missing required top-level keys"):
        adapt_dataset(missing_top, EXPECTED_V1_SHA256)

    missing_prof_key = copy.deepcopy(v1)
    del missing_prof_key["profiles"][0]["education"]
    with pytest.raises(AdapterValidationError, match="missing required keys"):
        adapt_dataset(missing_prof_key, EXPECTED_V1_SHA256)

    missing_ev_key = copy.deepcopy(v1)
    del missing_ev_key["profiles"][0]["evidence"][0]["claim"]
    with pytest.raises(AdapterValidationError, match="missing required keys"):
        adapt_dataset(missing_ev_key, EXPECTED_V1_SHA256)


def test_duplicate_profile_ids_rejected():
    v1 = _load_v1()
    dup = copy.deepcopy(v1)
    dup["profiles"][1]["profile_id"] = dup["profiles"][0]["profile_id"]
    with pytest.raises(AdapterValidationError, match="Duplicate profile_id"):
        adapt_dataset(dup, EXPECTED_V1_SHA256)


def test_duplicate_evidence_ids_within_profile_rejected():
    v1 = _load_v1()
    dup = copy.deepcopy(v1)
    dup["profiles"][0]["evidence"][1]["evidence_id"] = dup["profiles"][0]["evidence"][0]["evidence_id"]
    with pytest.raises(AdapterValidationError, match="Duplicate evidence_id"):
        adapt_dataset(dup, EXPECTED_V1_SHA256)


def test_original_claims_and_raw_profiles_preserved():
    v1 = _load_v1()
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)

    assert len(adapted["profiles"]) == 32
    for orig_prof, ad_prof in zip(v1["profiles"], adapted["profiles"]):
        assert ad_prof["raw_original_profile"] == orig_prof
        assert ad_prof["internal_record_linkage"]["profile_id"] == orig_prof["profile_id"]

        orig_claims = [ev["claim"] for ev in orig_prof["evidence"]]
        cand_claims = [ev["claim"] for ev in ad_prof["candidate_facing_input"]["evidence_claims"]]
        prov_claims = [ev["original_claim"] for ev in ad_prof["evidence_provenance"]]
        assert cand_claims == orig_claims
        assert prov_claims == orig_claims


def test_evidence_provenance_correctness():
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    total_ev = 0
    for idx, prof in enumerate(adapted["profiles"]):
        pid = prof["internal_record_linkage"]["profile_id"]
        for e_idx, prov in enumerate(prof["evidence_provenance"]):
            total_ev += 1
            assert prov["evidence_id"].startswith(f"{pid}-E")
            assert prov["original_evidence_id"].startswith("E")
            assert prov["original_json_path"] == f"profiles[{idx}].evidence[{e_idx}]"
            assert prov["extraction_status"] == "pre_structured_json_adapted"
            assert prov["verification_status"] == "unverified"
            assert prov["synthetic"] is False
            assert prov["link_method"] in {"explicit_evidence_id", "source_name_match", "unlinked"}
            if prov["related_project"] is not None:
                assert prov["related_project"]["project_name"]
                assert prov["related_project"]["source_json_path"].startswith(f"profiles[{idx}].projects[")
            if prov["related_experience"] is not None:
                assert prov["related_experience"]["role"]
                assert prov["related_experience"]["source_json_path"].startswith(f"profiles[{idx}].experience[")
    assert total_ev == 145


def test_metadata_leakage_prevention_and_allowlists():
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    for prof in adapted["profiles"]:
        cfi = prof["candidate_facing_input"]
        assert set(cfi.keys()) == set(CANDIDATE_ALLOWLIST_TOP)
        assert set(cfi["education"].keys()) == set(CANDIDATE_EDUCATION_ALLOWLIST)
        for skill in cfi["skills"]:
            assert set(skill.keys()) == set(CANDIDATE_SKILL_ALLOWLIST)
        for proj in cfi["projects"]:
            assert set(proj.keys()) == set(CANDIDATE_PROJECT_ALLOWLIST)
        for exp in cfi["experience"]:
            assert set(exp.keys()) == set(CANDIDATE_EXPERIENCE_ALLOWLIST)
        for ev in cfi["evidence_claims"]:
            assert set(ev.keys()) == set(CANDIDATE_EVIDENCE_ALLOWLIST)

        all_keys = _collect_all_keys(cfi)
        assert all_keys.isdisjoint(FORBIDDEN_CANDIDATE_KEYS)
        serialized = json.dumps(cfi)
        assert "PAIR" not in serialized
        assert "boundary" not in serialized
        assert "weak_control" not in serialized
        assert "strong_control" not in serialized
        assert "COMM-SYNTH" not in serialized


def test_synthetic_communication_stimulus_isolation():
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    stimuli = json.loads(STIMULI_PATH.read_text(encoding="utf-8"))
    stimulus_ids = {s["stimulus_id"] for s in stimuli["stimuli"]}

    all_adapted_eids = {
        ev["evidence_id"]
        for prof in adapted["profiles"]
        for ev in prof["evidence_provenance"]
    }
    assert all_adapted_eids.isdisjoint(stimulus_ids)
    assert all(ev["synthetic"] is False for p in adapted["profiles"] for ev in p["evidence_provenance"])


def test_missing_optional_fields_explicitly_recorded_without_fabrication():
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    summary = summarize_adapted_output(adapted)

    assert summary["missing_optional_field_counts"]["missing_profile_sections"] == {"experience": 27}
    assert summary["missing_optional_field_counts"]["skills_missing_level_or_evidence_ids"] == 30
    assert summary["missing_optional_field_counts"]["projects_missing_optional_fields"] == 8
    assert summary["missing_optional_field_counts"]["experience_missing_optional_fields"] == 5

    by_pid = {p["internal_record_linkage"]["profile_id"]: p for p in adapted["profiles"]}
    # P001 has empty experience, missing education institution/graduation_year
    p001 = by_pid["P001"]
    assert p001["candidate_facing_input"]["experience"] == []
    assert "experience" in p001["missing_information"]["missing_profile_sections"]
    assert p001["candidate_facing_input"]["education"]["institution"] is None
    assert p001["candidate_facing_input"]["education"]["graduation_year"] is None

    # P027 has string skills (level must remain None, not fabricated)
    p027 = by_pid["P027"]
    assert all(s["level"] is None and s["evidence_ids"] == [] for s in p027["candidate_facing_input"]["skills"])
    assert p027["candidate_facing_input"]["projects"][0]["project_id"] is None
    assert p027["candidate_facing_input"]["projects"][0]["outcomes"] == []


def test_schema_contract_and_deterministic_repeatability_and_v1_immutability(tmp_path, monkeypatch):
    _redirect_adapter_outputs(tmp_path, monkeypatch)
    v1_bytes_before = V1_PATH.read_bytes()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["properties"]["input_kind"]["const"] == "structured_master_profile_json"
    assert schema["properties"]["resume_parsed"]["const"] is False

    assert run_adapter_main() == 0
    first_adapted = ADAPTED_OUT_PATH.read_bytes()
    first_summary = SUMMARY_OUT_PATH.read_bytes()
    first_report = REPORT_OUT_PATH.read_bytes()

    assert run_adapter_main() == 0
    assert ADAPTED_OUT_PATH.read_bytes() == first_adapted
    assert SUMMARY_OUT_PATH.read_bytes() == first_summary
    assert REPORT_OUT_PATH.read_bytes() == first_report

    # Confirm V1 untouched
    assert V1_PATH.read_bytes() == v1_bytes_before
    assert hashlib.sha256(V1_PATH.read_bytes()).hexdigest() == EXPECTED_V1_SHA256

    # Verify top-level required schema keys on serialized output
    loaded = json.loads(first_adapted.decode("utf-8"))
    assert set(schema["required"]).issubset(loaded.keys())
    assert loaded["adapter_id"] == ADAPTER_ID
