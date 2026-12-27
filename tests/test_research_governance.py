import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_research_governance as audit


class ResearchGovernanceTests(unittest.TestCase):
    def test_governance_audit_and_authorization(self):
        manifest = audit.validate_governance()
        self.assertEqual(manifest["status"], "PASS")
        self.assertFalse(manifest["execution_authorized"])
        self.assertEqual(manifest["gate_status"], "FAIL_CLOSED")
        self.assertEqual(manifest["counts"]["artifacts_resolved"], manifest["counts"]["artifacts_registered"])

    def test_approval_dependencies_resolve(self):
        approvals = audit.read_csv(audit.APPROVALS)
        ids = {row["approval_id"] for row in approvals}
        for row in approvals:
            for dep in [item.strip() for item in row["dependency"].split(";") if item.strip() and item.strip().upper() != "NONE"]:
                self.assertIn(dep, ids)
            self.assertEqual(row["blocking"], "true")

    def test_gate_requires_no_approved_blocking_status(self):
        gate = json.loads(audit.GATE.read_text(encoding="utf-8"))
        self.assertFalse(gate["execution_authorized"])
        self.assertFalse(gate["allow_engineering_tests_to_authorize"])
        self.assertTrue(all(row["blocking"] for row in gate["requirements"]))
        self.assertTrue(all(row["status"] != "APPROVED" for row in gate["requirements"]))

    def test_manifest_determinism_and_artifact_hashes(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            audit.run(Path(first))
            audit.run(Path(second))
            first_manifest = (Path(first) / "RESEARCH_GOVERNANCE_MANIFEST.json").read_bytes()
            second_manifest = (Path(second) / "RESEARCH_GOVERNANCE_MANIFEST.json").read_bytes()
            self.assertEqual(first_manifest, second_manifest)
            manifest = audit.validate_governance()
            for row in audit.read_csv(audit.ARTIFACTS):
                path = audit.ROOT / row["artifact_path"]
                self.assertEqual(audit.sha256(path).lower(), row["sha256"].lower())


if __name__ == "__main__":
    unittest.main()
