import csv
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECRUITMENT = ROOT / "docs/research_redesign/human_review/phase_5/recruitment"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5RecruitmentPackageTests(unittest.TestCase):
    def test_required_recruitment_deliverables_exist(self):
        required = [
            "PHASE_5_INDEPENDENT_REVIEWER_RECRUITMENT_BRIEF.md",
            "PHASE_5_REVIEWER_ELIGIBILITY_CRITERIA.md",
            "PHASE_5_REVIEWER_CONFLICT_OF_INTEREST_DECLARATION.md",
            "PHASE_5_REVIEWER_INVITATION_EMAIL.md",
            "PHASE_5_REVIEWER_ONBOARDING_GUIDE.md",
            "PHASE_5_REVIEWER_CONFIDENTIALITY_AND_DATA_HANDLING.md",
            "PHASE_5_REVIEWER_SUBMISSION_INSTRUCTIONS.md",
            "PHASE_5_REVIEWER_RECRUITMENT_TRACKER_TEMPLATE.csv",
            "PHASE_5_RECRUITMENT_OPERATIONAL_READINESS_REPORT.md",
        ]
        for name in required:
            self.assertTrue((RECRUITMENT / name).is_file(), name)

    def test_tracker_is_blank_and_no_reviewer_is_claimed(self):
        tracker = read_rows(RECRUITMENT / "PHASE_5_REVIEWER_RECRUITMENT_TRACKER_TEMPLATE.csv")
        self.assertEqual(len(tracker), 1)
        row = tracker[0]
        self.assertEqual(row["reviewer_identifier"], "NOT_ASSIGNED")
        self.assertEqual(row["eligibility_status"], "NOT_VERIFIED")
        self.assertEqual(row["submission_status"], "NOT_STARTED")

    def test_recruitment_documents_do_not_claim_independent_completion(self):
        for path in RECRUITMENT.glob("*.md"):
            text = path.read_text(encoding="utf-8").lower()
            if "readiness" in path.name.lower():
                continue
            self.assertNotIn("reviewer recruited", text)
            self.assertNotIn("reviewer onboarded", text)
            self.assertNotIn("phase 5 complete", text)


if __name__ == "__main__":
    unittest.main()
