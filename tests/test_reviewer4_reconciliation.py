import csv
import hashlib
import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_reviewer4_reconciliation as reconciliation


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> bytes:
    return hashlib.sha256(path.read_bytes()).digest()


class Reviewer4ReconciliationTests(unittest.TestCase):
    def test_four_stream_inputs_have_exact_unique_coverage(self):
        streams, source, errors = reconciliation.validate_inputs()
        self.assertEqual(errors, [])
        self.assertEqual(set(streams), {"Reviewer 1", "Reviewer 2", "Reviewer 3", "Reviewer 4"})
        for rows in streams.values():
            self.assertEqual(len(rows), 200)
            self.assertEqual(len(set(rows)), 200)
        self.assertEqual(len(source), 200)

    def test_pairwise_agreement_arithmetic(self):
        streams, _, errors = reconciliation.validate_inputs()
        self.assertEqual(errors, [])
        ids = sorted(streams["Reviewer 1"])
        for left_name in ("Reviewer 1", "Reviewer 2", "Reviewer 3"):
            matched, agreed, disagreed = reconciliation.pair_agreement(
                ids,
                streams[left_name],
                streams["Reviewer 4"],
            )
            self.assertEqual(matched, 200)
            self.assertEqual(agreed + disagreed, matched)
        r1r4 = reconciliation.pair_agreement(ids, streams["Reviewer 1"], streams["Reviewer 4"])
        r2r4 = reconciliation.pair_agreement(ids, streams["Reviewer 2"], streams["Reviewer 4"])
        r3r4 = reconciliation.pair_agreement(ids, streams["Reviewer 3"], streams["Reviewer 4"])
        self.assertEqual(r1r4, (200, 142, 58))
        self.assertEqual(r2r4, (200, 143, 57))
        self.assertEqual(r3r4, (200, 136, 64))

    def test_generated_totals_and_transition_totals(self):
        manifest = reconciliation.run()
        counts = manifest["record_counts"]
        self.assertEqual(counts["per_stream"], 200)
        self.assertEqual(counts["unique_ids_per_stream"], 200)

        rows = read_csv(reconciliation.OUT / "FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv")
        self.assertEqual(len(rows), 200)
        self.assertEqual(len({row["review_case_id"] for row in rows}), 200)

        disagreement_rows = read_csv(reconciliation.OUT / "FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv")
        self.assertEqual(len(disagreement_rows), counts["disagreement_rows"])
        self.assertTrue(all(row["adjudication_status"] == "PENDING" for row in disagreement_rows))
        self.assertTrue(all(row["requires_adjudication"] == "YES" for row in disagreement_rows))

        for filename, key in (
            ("CRITERION_LEVEL_AGREEMENT_ANALYSIS.csv", "criterion_id"),
            ("CONDITION_LEVEL_AGREEMENT_ANALYSIS.csv", "condition_id"),
            ("CANDIDATE_LEVEL_AGREEMENT_ANALYSIS.csv", "candidate_id"),
        ):
            grouped = read_csv(reconciliation.OUT / filename)
            self.assertGreater(len(grouped), 0)
            self.assertTrue(all(int(row["record_count"]) >= 0 for row in grouped))

    def test_original_historical_and_completed_submission_are_not_modified(self):
        protected = [
            reconciliation.H1,
            reconciliation.H2,
            reconciliation.H3,
            reconciliation.R4_SUBMISSION,
            reconciliation.R4_SOURCE,
            reconciliation.R4_TEMPLATE,
        ]
        before = {path: sha256(path) for path in protected}
        reconciliation.run()
        after = {path: sha256(path) for path in protected}
        self.assertEqual(before, after)

    def test_governance_and_authorization_remain_disabled(self):
        manifest = reconciliation.run()
        self.assertEqual(manifest["phase5_status"], "OPEN")
        self.assertEqual(manifest["phase6_status"], "PREPARATION_ONLY")
        self.assertEqual(manifest["phase7_status"], "UNAUTHORIZED")
        self.assertFalse(manifest["execution_authorized"])

    def test_independent_reconciliation_validator_passes(self):
        reconciliation.run()
        import validate_reviewer4_reconciliation as validator
        self.assertEqual(validator.main(), 0)


if __name__ == "__main__":
    unittest.main()
