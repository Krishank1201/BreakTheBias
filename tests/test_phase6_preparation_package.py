import csv
import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_phase6_preparation_package as builder
import validate_phase6_preparation_package as validator


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase6PreparationPackageTests(unittest.TestCase):
    def test_exact_6_by_8_population(self):
        index = read_rows(validator.OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv")
        reviewer1 = read_rows(validator.OUT / "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv")
        reviewer2 = read_rows(validator.OUT / "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv")
        adjudication = read_rows(validator.OUT / "PHASE_6_ADJUDICATION_TEMPLATE.csv")
        self.assertEqual(len(index), 48)
        self.assertEqual(len(reviewer1), 48)
        self.assertEqual(len(reviewer2), 48)
        self.assertEqual(len(adjudication), 48)
        self.assertEqual(len({row["candidate_id"] for row in index}), 6)
        self.assertEqual(len({row["criterion_id"] for row in index}), 8)
        self.assertEqual(len({(row["candidate_id"], row["criterion_id"]) for row in index}), 48)

    def test_source_evidence_and_blank_templates(self):
        profiles = json.loads(builder.PROFILES.read_text(encoding="utf-8"))["profiles"]
        profile_by_id = {profile["candidate_id"]: profile for profile in profiles}
        index = read_rows(validator.OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv")
        for row in index:
            evidence_by_id = {
                item["evidence_id"]: item
                for item in profile_by_id[row["candidate_id"]]["evidence"]
            }
            self.assertEqual(row["original_profile_evidence_only"], "YES")
            self.assertEqual(row["quarantined_execution_excluded"], "YES")
            for evidence_id in [item for item in row["evidence_ids"].split(";") if item]:
                item = evidence_by_id[evidence_id]
                self.assertIn(row["criterion_id"], item["relevant_criteria"])

        blank_fields = [
            "raw_score_0_to_20_or_null",
            "evidence_status",
            "evidence_ids",
            "written_justification",
            "confidence_level",
            "reviewer_id",
            "review_timestamp_utc",
            "abstention_reason",
        ]
        for template_name in (
            "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv",
            "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv",
        ):
            for row in read_rows(validator.OUT / template_name):
                for field in blank_fields:
                    self.assertEqual(row[field], "")

    def test_proposed_clarifications_not_treated_as_approved(self):
        index = read_rows(validator.OUT / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv")
        for row in index:
            if row["criterion_id"] in {"PM-C4", "PM-C8"}:
                self.assertEqual(row["proposed_pm_c4_or_pm_c8_clarification_status"], "PROPOSED_NOT_APPROVED")
        approval = read_rows(validator.OUT / "PHASE_6_APPROVAL_GATE.csv")
        self.assertTrue(all(row["current_status"] == "NOT_STARTED" for row in approval))
        self.assertTrue(all(row["blocking"] == "true" for row in approval))

    def test_validator_and_source_immutability(self):
        source_paths = (
            builder.PROFILES,
            builder.RUBRIC,
            builder.CONDITIONS,
            builder.PROTOCOL,
            builder.SCORING,
            builder.REVIEWER1_TEMPLATE,
            builder.REVIEWER2_TEMPLATE,
            builder.ADJUDICATION_TEMPLATE,
            builder.ATTESTATION,
        )
        original = {path: builder.sha256(path) for path in source_paths}
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = Path(temporary_dir)
            builder.run(package)
            with patch.object(validator, "OUT", package):
                self.assertEqual(validator.main(), 0)
        for path, digest in original.items():
            self.assertEqual(builder.sha256(path), digest)

    def test_validator_leaves_complete_package_and_manifest_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = Path(temporary_dir)
            builder.run(package)
            before = {
                path.relative_to(package): path.read_bytes()
                for path in package.rglob("*")
                if path.is_file()
            }
            manifest_path = package / "PHASE_6_PREPARATION_MANIFEST.json"
            manifest_before = manifest_path.read_bytes()

            with patch.object(validator, "OUT", package):
                self.assertEqual(validator.main(), 0)

            after = {
                path.relative_to(package): path.read_bytes()
                for path in package.rglob("*")
                if path.is_file()
            }
            self.assertEqual(after, before)
            self.assertEqual(manifest_path.read_bytes(), manifest_before)

    def test_deterministic_rebuild_and_manifest_hashes(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            builder.run(Path(first))
            builder.run(Path(second))
            names = [
                "PHASE_6_READINESS_AND_GAP_REPORT.md",
                "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv",
                "PHASE_6_REVIEWER_ONBOARDING_CHECKLIST.csv",
                "PHASE_6_REVIEWER_1_HANDOFF_INSTRUCTIONS.md",
                "PHASE_6_REVIEWER_2_HANDOFF_INSTRUCTIONS.md",
                "PHASE_6_ADJUDICATION_WORKFLOW.md",
                "PHASE_6_STATISTICAL_ANALYSIS_PLAN.md",
                "PHASE_6_APPROVAL_GATE.csv",
                "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv",
                "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv",
                "PHASE_6_ADJUDICATION_TEMPLATE.csv",
            ]
            for name in names:
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    name,
                )
            manifest = json.loads((Path(first) / "PHASE_6_PREPARATION_MANIFEST.json").read_text(encoding="utf-8"))
            for item in manifest["deliverables"]:
                if item["sha256"] == "excluded":
                    continue
                path = Path(first) / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])


if __name__ == "__main__":
    unittest.main()
