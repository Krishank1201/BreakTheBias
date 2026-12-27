import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_research_paper as validator


class ResearchPaperTests(unittest.TestCase):
    def test_paper_statistics_and_claim_sources(self):
        result = validator.main()
        self.assertEqual(result, 0)
        with (validator.PAPER_DIR / "RESEARCH_CLAIM_EVIDENCE_TRACEABILITY.csv").open("r", encoding="utf-8-sig", newline="") as handle:
            claims = list(csv.DictReader(handle))
        with (validator.PAPER_DIR / "RESEARCH_STATISTICS_VERIFICATION.csv").open("r", encoding="utf-8-sig", newline="") as handle:
            stats = list(csv.DictReader(handle))
        self.assertGreater(len(claims), 0)
        self.assertGreater(len(stats), 0)
        self.assertTrue(all(row["status"] == "VERIFIED" for row in claims))
        self.assertTrue(all(row["verification_result"] == "VERIFIED" for row in stats))

    def test_raw_counts_verified(self):
        executions = [
            json.loads(line)
            for line in validator.EXECUTIONS.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(executions), 66)
        self.assertEqual(len({row["execution_id"] for row in executions}), 66)
        self.assertEqual(sum(row["status"] == "success" for row in executions), 64)
        self.assertEqual(sum(row["status"] == "error" for row in executions), 2)

        with validator.QUARANTINE.open("r", encoding="utf-8-sig", newline="") as handle:
            quarantine = list(csv.DictReader(handle))
        self.assertEqual(len(quarantine), 101)
        self.assertEqual(len({row["execution_id"] for row in quarantine}), 34)

    def test_three_pass_and_historical_status_wording(self):
        with validator.THREE_PASS.open("r", encoding="utf-8-sig", newline="") as handle:
            three_pass = list(csv.DictReader(handle))
        changed = sum(
            row["h1_judgment"] != row["h2_judgment"]
            or row["h1_judgment"] != row["h3_judgment"]
            or row["h2_judgment"] != row["h3_judgment"]
            for row in three_pass
        )
        self.assertEqual(len(three_pass), 200)
        self.assertEqual(changed, 56)
        paper = validator.PAPER.read_text(encoding="utf-8")
        self.assertIn("H3 is a within-person reassessment", paper)
        self.assertIn("Phase 5 remains open", paper)
        self.assertIn("Phase 6 remains preparation-only", paper)

    def test_manifest_hashes(self):
        manifest = json.loads((validator.PAPER_DIR / "RESEARCH_PAPER_MANIFEST.json").read_text(encoding="utf-8"))
        for item in manifest["deliverables"]:
            path = validator.PAPER_DIR / item["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        self.assertFalse(manifest["historical_outputs_modified"])


if __name__ == "__main__":
    unittest.main()
