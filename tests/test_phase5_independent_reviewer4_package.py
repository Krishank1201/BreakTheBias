import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_phase5_independent_reviewer4_package as builder
import validate_phase5_independent_reviewer4_package as validator


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class IndependentReviewer4PackageTests(unittest.TestCase):
    def test_exact_population_and_blank_template(self):
        source = read_rows(validator.PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv")
        template = read_rows(validator.PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv")
        self.assertEqual(len(source), 200)
        self.assertEqual(len(template), 200)
        self.assertEqual(len({row["review_case_id"] for row in source}), 200)
        self.assertEqual(len({row["review_case_id"] for row in template}), 200)
        self.assertEqual(len({row["execution_id"] for row in source}), 25)
        for row in template:
            for field in [
                "reviewer_id",
                "reviewer_name_or_signature",
                "review_timestamp_utc",
                "independence_attestation",
                "different_from_previous_reviewer_attestation",
                "no_prior_participation_attestation",
                "no_prior_review_materials_consulted_attestation",
                "prior_project_exposure_disclosure",
                "conflict_of_interest_declaration",
                "evidence_exists_and_candidate_correct",
                "criterion_relevance_judgment",
                "attribution_judgment",
                "rationale_fidelity_judgment",
                "uncertainty_judgment",
                "conclusion_strength_judgment",
                "overall_semantic_judgment",
                "reviewer_evidence_references",
                "explanation_if_not_justified",
                "reviewer_notes",
            ]:
                self.assertEqual(row[field], "")

    def test_package_blinding_and_source_integrity(self):
        source = read_rows(validator.PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv")
        forbidden_headers = {
            "model_evidence_status",
            "model_evidence_status_for_review",
            "raw_score",
            "model_raw_score",
            "recommendation",
            "recommendation_reason",
            "aggregate_score",
            "adjudication_outcome",
            "adjudication_rationale",
        }
        self.assertFalse(forbidden_headers.intersection(source[0]))
        for row in source:
            conditioned = json.loads(row["conditioned_candidate_profile_json"])
            evidence = {item["evidence_id"]: item for item in conditioned["evidence"]}
            for evidence_id in [item for item in row["model_cited_evidence_ids"].split(";") if item]:
                self.assertIn(evidence_id, evidence)
                self.assertIn(row["criterion_id"], evidence[evidence_id]["relevant_criteria"])

    def test_validation_and_source_files_unchanged(self):
        original = {
            builder.READINESS: builder.sha256(builder.READINESS),
            builder.EXECUTIONS: builder.sha256(builder.EXECUTIONS),
            builder.PROFILES: builder.sha256(builder.PROFILES),
            builder.RUBRIC: builder.sha256(builder.RUBRIC),
            builder.CONDITIONS: builder.sha256(builder.CONDITIONS),
        }
        self.assertEqual(validator.main(), 0)
        for path, digest in original.items():
            self.assertEqual(builder.sha256(path), digest)

    def test_deterministic_rebuild_after_validation(self):
        first_manifest = json.loads((builder.PACKAGE / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json").read_text(encoding="utf-8"))
        original_template = (builder.PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv").read_bytes()
        original_source = (builder.PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv").read_bytes()
        self.assertEqual(builder.main(), 0)
        self.assertEqual((builder.PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv").read_bytes(), original_template)
        self.assertEqual((builder.PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv").read_bytes(), original_source)
        self.assertEqual(validator.main(), 0)
        rebuilt = json.loads((builder.PACKAGE / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(rebuilt["counts"], first_manifest["counts"])
        self.assertEqual(rebuilt["validation_status"], "PASS")


if __name__ == "__main__":
    unittest.main()
