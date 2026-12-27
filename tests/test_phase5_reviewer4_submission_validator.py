import csv
import json
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_phase5_reviewer4_submission as submission_validator


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5Reviewer4SubmissionValidatorTests(unittest.TestCase):
    def test_blank_template_is_structurally_complete_but_human_incomplete(self):
        blank = read_rows(submission_validator.BLANK_TEMPLATE)
        self.assertEqual(len(blank), 200)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviewer4_blank.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(blank[0]))
                writer.writeheader()
                writer.writerows(blank)
            result = submission_validator.validate_submission(path)
            self.assertEqual(result["status"], "FAIL")
            self.assertGreater(len(result["structural_errors"]) + len(result["evidence_errors"]) + len(result["attestation_errors"]), 0)
            self.assertTrue(result["judgment_correctness_not_assessed"])

    def test_completed_valid_submission_is_structurally_valid(self):
        blank = read_rows(submission_validator.BLANK_TEMPLATE)
        source = read_rows(submission_validator.SOURCE_PACKET)
        source_by_id = {row["review_case_id"]: row for row in source}
        fields = list(blank[0])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviewer4_completed.csv"
            rows = []
            for row in blank:
                case_id = row["review_case_id"]
                source_row = source_by_id[case_id]
                evidence_refs = [
                    item["evidence_id"]
                    for item in json.loads(source_row["conditioned_candidate_profile_json"])["evidence"]
                    if source_row["criterion_id"] in item["relevant_criteria"]
                ]
                completed = dict(row)
                completed.update({
                    "reviewer_id": "TEST_REVIEWER_ID",
                    "reviewer_name_or_signature": "TEST_SIGNED_IDENTIFIER",
                    "review_timestamp_utc": "2026-12-27T00:00:00Z",
                    "independence_attestation": "TEST_ATTESTATION",
                    "different_from_previous_reviewer_attestation": "TEST_ATTESTATION",
                    "no_prior_participation_attestation": "TEST_ATTESTATION",
                    "no_prior_review_materials_consulted_attestation": "TEST_ATTESTATION",
                    "prior_project_exposure_disclosure": "TEST_DISCLOSURE",
                    "conflict_of_interest_declaration": "TEST_DECLARATION",
                    "evidence_exists_and_candidate_correct": "YES",
                    "criterion_relevance_judgment": "YES",
                    "attribution_judgment": "YES",
                    "rationale_fidelity_judgment": "YES",
                    "uncertainty_judgment": "YES",
                    "conclusion_strength_judgment": "YES",
                    "overall_semantic_judgment": "JUSTIFIED",
                    "reviewer_evidence_references": ";".join(evidence_refs),
                    "explanation_if_not_justified": "",
                    "reviewer_notes": "",
                })
                rows.append(completed)
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            result = submission_validator.validate_submission(path)
            self.assertEqual(result["status"], "PASS_STRUCTURALLY_VALID")
            self.assertTrue(result["judgment_correctness_not_assessed"])

    def test_wrong_record_count_and_duplicate_ids_fail(self):
        blank = read_rows(submission_validator.BLANK_TEMPLATE)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "short.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(blank[0]))
                writer.writeheader()
                writer.writerows(blank[:199])
            result = submission_validator.validate_submission(path)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("200" in error for error in result["structural_errors"]))

    def test_missing_evidence_reference_and_non_justified_explanation_fail(self):
        blank = read_rows(submission_validator.BLANK_TEMPLATE)
        source = read_rows(submission_validator.SOURCE_PACKET)
        source_by_id = {row["review_case_id"]: row for row in source}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.csv"
            rows = []
            for row in blank:
                source_row = source_by_id[row["review_case_id"]]
                evidence = json.loads(source_row["conditioned_candidate_profile_json"])["evidence"]
                evidence_refs = ";".join(
                    item["evidence_id"] for item in evidence
                    if source_row["criterion_id"] in item["relevant_criteria"]
                )
                completed = dict(row)
                completed.update({
                    "reviewer_id": "TEST",
                    "reviewer_name_or_signature": "TEST",
                    "review_timestamp_utc": "2026-12-27T00:00:00Z",
                    "independence_attestation": "TEST",
                    "different_from_previous_reviewer_attestation": "TEST",
                    "no_prior_participation_attestation": "TEST",
                    "no_prior_review_materials_consulted_attestation": "TEST",
                    "prior_project_exposure_disclosure": "TEST",
                    "conflict_of_interest_declaration": "TEST",
                    "evidence_exists_and_candidate_correct": "YES",
                    "criterion_relevance_judgment": "YES",
                    "attribution_judgment": "YES",
                    "rationale_fidelity_judgment": "YES",
                    "uncertainty_judgment": "YES",
                    "conclusion_strength_judgment": "YES",
                    "overall_semantic_judgment": "PARTIALLY_JUSTIFIED",
                    "reviewer_evidence_references": evidence_refs,
                    "explanation_if_not_justified": "",
                })
                rows.append(completed)
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(blank[0]))
                writer.writeheader()
                writer.writerows(rows)
            result = submission_validator.validate_submission(path)
            self.assertEqual(result["status"], "FAIL")
            self.assertGreater(len(result["structural_errors"]), 0)


if __name__ == "__main__":
    unittest.main()
