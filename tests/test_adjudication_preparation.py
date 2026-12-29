import hashlib
import json
from pathlib import Path
import sys

from experiments.prepare_adjudication import main as run_prepare_adjudication


ROOT = Path(__file__).resolve().parents[1]
V1_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"
REST_PATH = ROOT / "data" / "reviews" / "rest_api_review_v1.json"
STANDALONE_PATH = ROOT / "data" / "reviews" / "standalone_evidence_review_v1.json"
LOG_PATH = ROOT / "data" / "reviews" / "adjudication_log_v1.json"
ISSUES_PATH = ROOT / "data" / "reviews" / "adjudication_issues_v1.json"
STIMULI_PATH = ROOT / "data" / "candidates" / "communication_stimuli_v2.proposed.json"
QA_SUMMARY_PATH = ROOT / "results" / "processed" / "dataset_qa_summary.json"
PREP_REPORT_PATH = ROOT / "results" / "reports" / "phase1_adjudication_preparation_report.md"
QA_REPORT_PATH = ROOT / "results" / "reports" / "phase1_dataset_qa_report.md"
DESIGN_REPORT_PATH = ROOT / "results" / "reports" / "phase1_research_design_review.md"

EXPECTED_V1_HASH = "d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55"
PERMITTED_REST_CLASSIFICATIONS = ["demonstrated", "partial", "not_demonstrated"]


def _redirect_adjudication_outputs(tmp_path, monkeypatch):
    from experiments import prepare_adjudication as preparation

    output_paths = {
        "REST_OUT": tmp_path / "rest_review.json",
        "STANDALONE_OUT": tmp_path / "standalone_review.json",
        "LOG_OUT": tmp_path / "adjudication_log.json",
        "ISSUES_OUT": tmp_path / "adjudication_issues.json",
        "REPORT_OUT": tmp_path / "preparation_report.md",
    }
    for name, path in output_paths.items():
        monkeypatch.setattr(preparation, name, path)
    test_globals = {
        "REST_PATH": preparation.REST_OUT,
        "STANDALONE_PATH": preparation.STANDALONE_OUT,
        "LOG_PATH": preparation.LOG_OUT,
        "ISSUES_PATH": preparation.ISSUES_OUT,
        "PREP_REPORT_PATH": preparation.REPORT_OUT,
    }
    for name, path in test_globals.items():
        monkeypatch.setattr(sys.modules[__name__], name, path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_original_v1_hash_and_profile_counts():
    assert hashlib.sha256(V1_PATH.read_bytes()).hexdigest() == EXPECTED_V1_HASH
    dataset = load(V1_PATH)
    profiles = dataset["profiles"]
    assert len(profiles) == 32
    assert len({profile["profile_id"] for profile in profiles}) == 32
    assert len({profile["pair_id"] for profile in profiles}) == 32

    counts = {}
    for profile in profiles:
        counts[profile["profile_group"]] = counts.get(profile["profile_group"], 0) + 1
    assert counts == {
        "boundary": 22,
        "weak_control": 5,
        "strong_control": 5,
    }


def test_v1_immutability_and_canonical_hash_consistency(tmp_path, monkeypatch):
    _redirect_adjudication_outputs(tmp_path, monkeypatch)
    v1_bytes_before = V1_PATH.read_bytes()
    v1_hash_before = hashlib.sha256(v1_bytes_before).hexdigest()
    assert v1_hash_before == EXPECTED_V1_HASH

    run_prepare_adjudication()

    v1_bytes_after = V1_PATH.read_bytes()
    assert v1_bytes_after == v1_bytes_before
    assert hashlib.sha256(v1_bytes_after).hexdigest() == EXPECTED_V1_HASH

    for review_path in (REST_PATH, STANDALONE_PATH, LOG_PATH, ISSUES_PATH):
        assert load(review_path)["original_v1_sha256"] == EXPECTED_V1_HASH

    assert load(QA_SUMMARY_PATH)["v1_sha256"] == EXPECTED_V1_HASH
    for report_path in (PREP_REPORT_PATH, QA_REPORT_PATH, DESIGN_REPORT_PATH):
        assert EXPECTED_V1_HASH in report_path.read_text(encoding="utf-8")


def test_every_v1_evidence_id_is_unique_and_preserved():
    dataset = load(V1_PATH)
    rest = load(REST_PATH)
    standalone = load(STANDALONE_PATH)

    original_claims = {}
    for profile in dataset["profiles"]:
        evidence_ids = [item["evidence_id"] for item in profile["evidence"]]
        assert len(evidence_ids) == len(set(evidence_ids))
        for item in profile["evidence"]:
            original_claims[(profile["profile_id"], item["evidence_id"])] = item["claim"]

    assert len(original_claims) == 145
    assert len(rest["cases"]) == 4
    assert len(standalone["records"]) == 24

    for case in rest["cases"]:
        key = (case["profile_id"], case["v1_evidence_id"])
        assert case["original_evidence_claim"] == original_claims[key]

    for record in standalone["records"]:
        eid_short = record["evidence_id"].split("-", 1)[1]
        assert record["original_claim"] == original_claims[(record["profile_id"], eid_short)]


def test_rest_classification_option_consistency():
    rest = load(REST_PATH)
    assert rest["status"] == "awaiting_human_adjudication"
    assert rest["classification_options"] == PERMITTED_REST_CLASSIFICATIONS
    assert "ambiguous" not in rest["classification_options"]

    ids = {case["profile_id"] + "-" + case["v1_evidence_id"] for case in rest["cases"]}
    assert ids == {"P007-E002", "P008-E003", "P015-E003", "P022-E002"}

    for case in rest["cases"]:
        assert case["reviewer_classification_options"] == PERMITTED_REST_CLASSIFICATIONS
        assert (
            case["preliminary_mapping_label"] is None
            or case["preliminary_mapping_label"] in PERMITTED_REST_CLASSIFICATIONS
        )
        assert case["preliminary_mapping_label"] is None
        assert case["reviewer_1"]["classification"] is None
        assert case["reviewer_1"]["rationale"] is None
        assert case["reviewer_2"]["classification"] is None
        assert case["reviewer_2"]["rationale"] is None
        assert case["adjudication"]["classification"] is None
        assert case["adjudication"]["rationale"] is None


def test_rest_competence_and_attribution_separation():
    rest = load(REST_PATH)
    for case in rest["cases"]:
        assert "individual_contribution_attributable" not in case
        comp = case["competence_evidence"]
        attr = case["individual_contribution_attribution"]
        assert isinstance(comp["explicitly_demonstrated"], list) and comp["explicitly_demonstrated"]
        assert isinstance(comp["not_established"], list) and comp["not_established"]
        assert attr["status"] in {"attributed", "ambiguous"}
        assert isinstance(attr["attributable"], bool)
        assert isinstance(attr["detail"], str) and attr["detail"]

    p022 = next(case for case in rest["cases"] if case["profile_id"] == "P022")
    assert "individual endpoint ownership is not documented" in p022["original_evidence_claim"]
    assert p022["individual_contribution_attribution"]["status"] == "ambiguous"
    assert p022["individual_contribution_attribution"]["attributable"] is False
    assert "ambiguous" in p022["individual_contribution_attribution"]["detail"].lower()
    assert all(
        "ownership" not in gap.lower()
        for gap in p022["competence_evidence"]["not_established"]
    )

    for pid in ("P007", "P008", "P015"):
        case = next(c for c in rest["cases"] if c["profile_id"] == pid)
        assert case["individual_contribution_attribution"]["status"] == "attributed"
        assert case["individual_contribution_attribution"]["attributable"] is True


def test_standalone_review_links_reference_existing_objects():
    dataset = load(V1_PATH)
    standalone = load(STANDALONE_PATH)
    profiles = {profile["profile_id"]: profile for profile in dataset["profiles"]}

    assert len(standalone["records"]) == 24
    for record in standalone["records"]:
        profile = profiles[record["profile_id"]]
        original_evidence_ids = {
            item["evidence_id"] for item in profile["evidence"]
        }
        assert record["evidence_id"].split("-", 1)[1] in original_evidence_ids

        if record["proposed_relationship_status"] == "linked_to_profile_object":
            relationship = record["proposed_relationship"]
            if relationship["object_type"] == "project":
                assert relationship["project_name"] in {
                    project["name"] for project in profile["projects"]
                }
            elif relationship["object_type"] == "experience":
                assert relationship["role"] in {
                    experience["role"] for experience in profile["experience"]
                }
            else:
                raise AssertionError("Unsupported proposed object link")


def test_standalone_claims_exceeding_source_description():
    standalone = load(STANDALONE_PATH)
    expected_exceeding = {
        "P027-E002",
        "P028-E003",
        "P029-E003",
        "P031-E001",
        "P031-E002",
        "P031-E003",
        "P032-E001",
        "P032-E002",
        "P032-E003",
    }
    actual_exceeding = {
        record["evidence_id"]
        for record in standalone["records"]
        if record["claim_exceeds_source_description"]
    }
    assert actual_exceeding == expected_exceeding

    for record in standalone["records"]:
        assert record["supported_claim_parts"]
        assert record["unsupported_claim_parts"]
        if record["evidence_id"] in expected_exceeding:
            assert record["claim_parts_exceeding_source_description"]
        else:
            assert record["claim_parts_exceeding_source_description"] == []


def test_standalone_source_link_status_consistency():
    standalone = load(STANDALONE_PATH)
    allowed = {
        "linked_to_profile_object",
        "standalone_education_evidence",
        "standalone_other_evidence",
        "requires_review",
    }
    for record in standalone["records"]:
        assert record["proposed_relationship_status"] in allowed
        assert record["source_link_status"] in {"explicit", "partial", "unlinked"}
        assert record["source_link_confidence"] in {"high", "medium", "low"}
        assert record["external_verification_status"] == "unverified"
        assert record["reviewer_source_link_confidence"] is None
        assert record["reviewer_decision"] is None
        assert record["reviewer_rationale"] is None

        if record["claim_exceeds_source_description"]:
            assert record["source_link_status"] == "partial"
            assert record["source_link_confidence"] in {"medium", "low"}
        else:
            assert record["source_link_status"] == "explicit"
            assert record["source_link_confidence"] == "high"


def test_synthetic_vs_baseline_communication_separation():
    dataset = load(V1_PATH)
    stimuli = load(STIMULI_PATH)
    log = load(LOG_PATH)
    assert len(stimuli["stimuli"]) == 29

    baseline_ids = {
        f"{profile['profile_id']}-{evidence['evidence_id']}"
        for profile in dataset["profiles"]
        for evidence in profile["evidence"]
    }
    stimulus_ids = {stimulus["stimulus_id"] for stimulus in stimuli["stimuli"]}
    assert baseline_ids.isdisjoint(stimulus_ids)

    for stimulus in stimuli["stimuli"]:
        assert stimulus["synthetic"] is True
        assert stimulus["evidence_origin"] == "synthetic_benchmark_evidence"
        assert stimulus["verification_status"] == "synthetic_unverified"

    comm_entry = next(
        entry for entry in log["entries"] if entry["adjudication_type"] == "communication"
    )
    baseline_reviews = comm_entry["baseline_record_reviews"]
    assert {item["evidence_id"] for item in baseline_reviews} == {
        "P010-E007",
        "P018-E007",
        "P029-E003",
    }
    for item in baseline_reviews:
        assert item["criterion_tag_present"] is True
        assert item["tag_equates_to_demonstrated_competence"] is False
        assert item["construct_relevance_gaps"]
        assert item["reviewer_decision"] is None
        assert item["adjudication_decision"] is None

    profile_records = {item["profile_id"]: item for item in comm_entry["profile_records"]}
    assert len(profile_records) == 32
    for pid in ("P010", "P018", "P029"):
        rec = profile_records[pid]
        assert rec["communication_status"] == "evidence_present"
        assert rec["synthetic_stimulus_references"] == []
        assert rec["tag_equates_to_demonstrated_competence"] is False
        assert rec["missing_ability_inferred"] is False

    non_baseline = [rec for pid, rec in profile_records.items() if pid not in {"P010", "P018", "P029"}]
    assert len(non_baseline) == 29
    for rec in non_baseline:
        assert rec["communication_status"] == "not_demonstrated"
        assert rec["baseline_evidence"] == []
        assert len(rec["synthetic_stimulus_references"]) == 1
        assert rec["synthetic_stimulus_references"][0] in stimulus_ids
        assert rec["missing_ability_inferred"] is False


def test_adjudication_log_has_no_decisions():
    log = load(LOG_PATH)
    assert log["status"] == "awaiting_human_adjudication"
    assert log["original_v1_sha256"] == EXPECTED_V1_HASH
    for entry in log["entries"]:
        if entry["adjudication_type"] == "communication":
            assert entry["reviewer_decision"] is None
            assert entry["reviewer_rationale"] is None
            assert entry["adjudication_decision"] is None
            assert entry["adjudication_rationale"] is None
        elif entry["adjudication_type"] == "rest_api":
            assert entry["reviewer_1_decision"] is None
            assert entry["reviewer_1_rationale"] is None
            assert entry["reviewer_2_decision"] is None
            assert entry["reviewer_2_rationale"] is None
            assert entry["adjudication_decision"] is None
            assert entry["adjudication_rationale"] is None
        else:
            assert entry["reviewer_source_link_confidence"] is None
            assert entry["reviewer_decision"] is None
            assert entry["reviewer_rationale"] is None
            assert entry["adjudication_decision"] is None
            assert entry["adjudication_rationale"] is None
