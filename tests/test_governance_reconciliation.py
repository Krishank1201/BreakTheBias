from __future__ import annotations

import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "docs/research_redesign/phase_5/governance_reconciliation"
sys.path.insert(0, str(PACKAGE_DIR))

import build_governance_reconciliation as builder
import validate_governance_reconciliation as validator


class GovernanceReconciliationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.package_copy = Path(self.temp.name) / "package"
        shutil.copytree(PACKAGE_DIR, self.package_copy)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_package_validates_against_source_csvs_and_hashes(self) -> None:
        self.assertEqual([], validator.validate_package(ROOT, PACKAGE_DIR))

    def test_duplicate_and_missing_reviewer_ids_are_rejected(self) -> None:
        good = [{"review_case_id": f"case-{index}"} for index in range(200)]
        streams = {name: list(good) for name in ("H1", "H2", "H3", "R4")}
        self.assertEqual([], builder.validate_stream_rows(streams))
        streams["R4"][-1] = {"review_case_id": "case-0"}
        errors = builder.validate_stream_rows(streams)
        self.assertTrue(any("R4: duplicate" in error for error in errors))
        streams["R4"] = good[:-1]
        errors = builder.validate_stream_rows(streams)
        self.assertTrue(any("expected 200 rows" in error for error in errors))
        self.assertTrue(any("ID sets do not match" in error for error in errors))

    def test_source_calculation_detects_statistics_tampering(self) -> None:
        path = self.package_copy / "REVIEWER_4_AGREEMENT_RECALCULATION.csv"
        with path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        rows[0]["agreements"] = str(int(rows[0]["agreements"]) + 1)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        self.assertTrue(any("Source-recalculated statistics differ" in error for error in validator.validate_package(ROOT, self.package_copy)))

    def test_missing_artifact_and_inaccurate_artifact_hash_are_rejected(self) -> None:
        target = self.package_copy / "PROVENANCE_DEPENDENCY_GRAPH.md"
        target.unlink()
        errors = validator.validate_package(ROOT, self.package_copy)
        self.assertTrue(any("Manifest artifact missing" in error for error in errors))

        shutil.copy2(PACKAGE_DIR / "PROVENANCE_DEPENDENCY_GRAPH.md", target)
        manifest_path = self.package_copy / builder.MANIFEST_NAME
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["package_artifacts"][0]["sha256"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        errors = validator.validate_package(ROOT, self.package_copy)
        self.assertTrue(any("artifact hash/size mismatch" in error for error in errors))

    def test_qualification_cannot_be_promoted_by_manifest_edit(self) -> None:
        manifest_path = self.package_copy / builder.MANIFEST_NAME
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["reviewer4_validation"]["independence_verified"] = True
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        errors = validator.validate_package(ROOT, self.package_copy)
        self.assertTrue(any("Unsupported reviewer/decision claim" in error for error in errors))

    def test_human_acceptance_and_execution_must_remain_pending_and_false(self) -> None:
        manifest_path = self.package_copy / builder.MANIFEST_NAME
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["human_decisions"]["research_lead_acceptance"] = "ACCEPTED"
        manifest["external_activity"]["experiment_runs"] = 1
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        errors = validator.validate_package(ROOT, self.package_copy)
        self.assertTrue(any("must remain pending" in error for error in errors))
        self.assertTrue(any("Unexpected external or execution activity" in error for error in errors))

    def test_wrong_governance_status_is_rejected(self) -> None:
        manifest_path = self.package_copy / builder.MANIFEST_NAME
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["research_status"]["phase5"] = "CLOSED"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        errors = validator.validate_package(ROOT, self.package_copy)
        self.assertTrue(any("Governance status differs" in error for error in errors))

    def test_protected_source_change_and_missing_git_object_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as source_temp:
            source_root = Path(source_temp)
            protected = source_root / "protected.csv"
            protected.write_text("before\n", encoding="utf-8")
            record = {"path": "protected.csv", "sha256": "0" * 64, "bytes": 7}
            errors = validator.validate_source_snapshot(source_root, [record])
            self.assertTrue(any("Protected source hash changed" in error for error in errors))
        self.assertFalse(builder.git_ref_exists(ROOT, "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef"))

    def test_input_recalculation_excludes_no_reviewer_and_preserves_known_pair_count(self) -> None:
        streams, errors, _ = builder.collect_inputs(ROOT)
        self.assertEqual([], errors)
        agreement, _, _ = builder.calculate_agreement(streams)
        row = next(
            row for row in agreement
            if row["analysis"] == "PAIRWISE_OVERALL"
            and row["scope_type"] == "ALL"
            and row["stream_a"] == "H1"
            and row["stream_b"] == "H2"
        )
        self.assertEqual(200, row["records"])
        self.assertEqual(199, row["agreements"])
        self.assertEqual(1, row["disagreements"])


if __name__ == "__main__":
    unittest.main()
