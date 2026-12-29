import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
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
    @staticmethod
    def package_snapshot(package: Path) -> dict[Path, tuple[str, bytes | str | None]]:
        return {
            path.relative_to(package): (
                ("symlink", str(path.readlink()))
                if path.is_symlink()
                else ("file", path.read_bytes())
                if path.is_file()
                else ("directory", None)
            )
            for path in package.rglob("*")
        }

    @staticmethod
    def read_manifest(package: Path) -> dict:
        return json.loads((package / "PHASE_6_PREPARATION_MANIFEST.json").read_text(encoding="utf-8"))

    @staticmethod
    def write_manifest(package: Path, manifest: object) -> None:
        path = package / "PHASE_6_PREPARATION_MANIFEST.json"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def assert_validation_fails_unchanged(self, package: Path, expected_error: str | None = None) -> list[str]:
        before = self.package_snapshot(package)
        output = io.StringIO()
        with patch.object(validator, "OUT", package), redirect_stdout(output):
            self.assertEqual(validator.main(), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(self.package_snapshot(package), before)
        if expected_error is not None:
            self.assertTrue(
                any(expected_error in error for error in result["errors"]),
                result["errors"],
            )
        return result["errors"]

    @staticmethod
    def build_temp_package(temporary_dir: str) -> Path:
        package = Path(temporary_dir) / "package"
        package.mkdir()
        builder.run(package)
        return package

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

    def test_manifest_inventory_matches_exact_expected_set(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            manifest = self.read_manifest(package)
            self.assertEqual(
                {item["path"] for item in manifest["deliverables"]},
                validator.EXPECTED_DELIVERABLES,
            )

    def test_missing_manifest_deliverable_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            manifest = self.read_manifest(package)
            manifest["deliverables"].pop()
            self.write_manifest(package, manifest)
            self.assert_validation_fails_unchanged(package, "missing deliverables")

    def test_unexpected_manifest_deliverable_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            manifest = self.read_manifest(package)
            manifest["deliverables"].append({"path": "EXTRA.txt", "sha256": "0" * 64, "bytes": 0})
            self.write_manifest(package, manifest)
            self.assert_validation_fails_unchanged(package, "unexpected deliverables")

    def test_duplicate_manifest_paths_fail_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            manifest = self.read_manifest(package)
            manifest["deliverables"][1]["path"] = manifest["deliverables"][0]["path"]
            self.write_manifest(package, manifest)
            self.assert_validation_fails_unchanged(package, "Duplicate manifest deliverable path")

    def test_absolute_and_traversing_manifest_paths_fail_without_mutation(self):
        for unsafe_path in ("../outside.csv", "/outside.csv", r"C:\\outside.csv"):
            with self.subTest(path=unsafe_path), tempfile.TemporaryDirectory() as temporary_dir:
                package = self.build_temp_package(temporary_dir)
                manifest = self.read_manifest(package)
                manifest["deliverables"][0]["path"] = unsafe_path
                self.write_manifest(package, manifest)
                self.assert_validation_fails_unchanged(package, "absolute or traversing path")

    def test_symlink_deliverable_is_rejected_without_mutation_when_supported(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            link_path = package / "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv"
            link_path.unlink()
            target = package / "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv"
            try:
                link_path.symlink_to(target.name)
            except (NotImplementedError, OSError) as exc:
                self.skipTest(f"Symbolic links are unavailable: {exc}")
            self.assert_validation_fails_unchanged(package, "symbolic link")

    def test_modified_deliverable_hash_and_size_fail_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            deliverable = package / "PHASE_6_READINESS_AND_GAP_REPORT.md"
            with deliverable.open("ab") as handle:
                handle.write(b"changed")
            errors = self.assert_validation_fails_unchanged(package)
            self.assertTrue(any("byte-size mismatch" in error for error in errors), errors)
            self.assertTrue(any("SHA-256 mismatch" in error for error in errors), errors)

    def test_incorrect_manifest_self_size_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            manifest = self.read_manifest(package)
            self_item = next(
                item for item in manifest["deliverables"]
                if item["path"] == "PHASE_6_PREPARATION_MANIFEST.json"
            )
            self_item["bytes"] += 1
            self.write_manifest(package, manifest)
            self.assert_validation_fails_unchanged(package, "byte-size mismatch: PHASE_6_PREPARATION_MANIFEST.json")

    def test_malformed_manifest_json_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = self.build_temp_package(temporary_dir)
            (package / "PHASE_6_PREPARATION_MANIFEST.json").write_text("{malformed", encoding="utf-8")
            self.assert_validation_fails_unchanged(package, "Manifest JSON could not be read")

    def test_malformed_manifest_structures_fail_without_mutation(self):
        for mutation in ("top-level", "missing-counts", "deliverables-not-array", "missing-entry-field"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary_dir:
                package = self.build_temp_package(temporary_dir)
                manifest = self.read_manifest(package)
                if mutation == "top-level":
                    malformed: object = []
                elif mutation == "missing-counts":
                    del manifest["counts"]
                    malformed = manifest
                elif mutation == "deliverables-not-array":
                    manifest["deliverables"] = {"path": "x"}
                    malformed = manifest
                else:
                    del manifest["deliverables"][0]["bytes"]
                    malformed = manifest
                self.write_manifest(package, malformed)
                self.assert_validation_fails_unchanged(package)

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
            manifest_path = Path(first) / "PHASE_6_PREPARATION_MANIFEST.json"
            self_entry = next(
                item for item in manifest["deliverables"]
                if item["path"] == "PHASE_6_PREPARATION_MANIFEST.json"
            )
            self.assertEqual(self_entry["bytes"], manifest_path.stat().st_size)
            for item in manifest["deliverables"]:
                if item["sha256"] == "excluded":
                    continue
                path = Path(first) / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])

    def test_default_output_is_allowed_when_absent_or_empty(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            synthetic_root = Path(temporary_dir) / "repository"
            synthetic_root.mkdir()
            designated_out = synthetic_root / "docs" / "research_redesign" / "phase_6" / "preparation"
            with patch.object(builder, "ROOT", synthetic_root), patch.object(builder, "OUT", designated_out):
                self.assertEqual(builder.validate_output_dir(designated_out), designated_out.resolve())
                designated_out.mkdir(parents=True)
                self.assertEqual(builder.validate_output_dir(designated_out), designated_out.resolve())

    def test_default_output_is_rejected_when_non_empty_without_changes(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            synthetic_root = Path(temporary_dir) / "repository"
            designated_out = synthetic_root / "docs" / "research_redesign" / "phase_6" / "preparation"
            designated_out.mkdir(parents=True)
            existing_file = designated_out / "existing-package-file.csv"
            existing_file.write_bytes(b"preserve this file exactly")
            before = existing_file.read_bytes()

            with patch.object(builder, "ROOT", synthetic_root), patch.object(builder, "OUT", designated_out):
                with self.assertRaisesRegex(FileExistsError, "not empty"):
                    builder.validate_output_dir(designated_out)

            self.assertEqual(existing_file.read_bytes(), before)

    def test_manifest_self_size_converges_across_digit_boundary(self):
        manifest = {
            "padding": "",
            "deliverables": [
                {
                    "path": "PHASE_6_PREPARATION_MANIFEST.json",
                    "sha256": "excluded",
                    "bytes": 0,
                }
            ],
        }
        empty_size = builder.text_file_byte_size(json.dumps(manifest, indent=2) + "\n")
        manifest["padding"] = "x" * (999 - empty_size)
        initial_size = builder.text_file_byte_size(json.dumps(manifest, indent=2) + "\n")
        self.assertEqual(initial_size, 999)

        serialized = builder.serialize_manifest_with_self_size(manifest)
        with tempfile.TemporaryDirectory() as temporary_dir:
            manifest_path = Path(temporary_dir) / "PHASE_6_PREPARATION_MANIFEST.json"
            builder.write_text_new(manifest_path, serialized)
            parsed = json.loads(manifest_path.read_text(encoding="utf-8"))
            self_entry = parsed["deliverables"][0]
            self.assertGreaterEqual(manifest_path.stat().st_size, 1000)
            self.assertEqual(self_entry["bytes"], manifest_path.stat().st_size)

    def test_existing_non_empty_output_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = Path(temporary_dir) / "non-empty"
            package.mkdir()
            sentinel = package / "existing.txt"
            sentinel.write_bytes(b"preserve this file")

            with self.assertRaisesRegex(FileExistsError, "not empty"):
                builder.run(package)

    def test_rejected_build_preserves_existing_package_files(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = Path(temporary_dir) / "package"
            package.mkdir()
            builder.run(package)
            before = self.package_snapshot(package)

            with self.assertRaisesRegex(FileExistsError, "not empty"):
                builder.run(package)

            self.assertEqual(self.package_snapshot(package), before)

    def test_new_empty_output_directory_builds_successfully(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            package = Path(temporary_dir) / "new-empty-package"
            package.mkdir()

            manifest = builder.run(package)

            self.assertEqual(manifest["status"], "PREPARATION_ONLY")
            self.assertTrue((package / "PHASE_6_PREPARATION_MANIFEST.json").is_file())
            self.assertEqual(len(self.package_snapshot(package)), 12)

    def test_invalid_or_unsafe_output_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            traversal_path = Path(temporary_dir) / "child" / ".." / "package"
            existing_file = Path(temporary_dir) / "not-a-directory"
            existing_file.write_bytes(b"keep unchanged")

            arbitrary_internal = builder.ROOT / "docs" / "new-preparation-output"
            for unsafe_path in (builder.ROOT, builder.ROOT.parent, arbitrary_internal, traversal_path, existing_file):
                with self.subTest(path=unsafe_path):
                    with self.assertRaises(ValueError):
                        builder.run(unsafe_path)
            self.assertEqual(existing_file.read_bytes(), b"keep unchanged")


if __name__ == "__main__":
    unittest.main()
