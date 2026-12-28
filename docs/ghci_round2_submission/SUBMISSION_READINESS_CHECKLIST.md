# Submission Readiness Checklist (GHCI 27 Round 2)

**Submission window:** January 1–3, 2027 (current date: December 28, 2026)

## Mandatory Requirements
- [x] **Working offline prototype**: Loopback dashboard (`dashboard/app.py --mode research --port 8501`), deterministic mock demo (`scripts/demo_stress_testing_mock.py`), verified Python `3.13.2` environment.
- [ ] **Accessible GitHub repository**: Local repo ready (`README.md` updated, `.gitignore`/`.gitattributes` in place, zero exposed secrets); **pending** human review, commit/push, and remote TLS/GitHub check (`schannel: SEC_E_UNTRUSTED_ROOT` on current host).
- [ ] **3–5 minute demo video (MP4, <= 100 MB)**: Storyboard, narration script, and Windows recording guide complete; **actual MP4 recording still pending** (do not create placeholder MP4).
- [ ] **Presentation deck (PPTX/PDF)**: 10-slide verified content and speaker notes complete; **PPTX/PDF visual export still pending**.

## Quality & Integrity Checks
- [x] No credentials/secrets exposed (`.env` gitignored; `.env.example` blank).
- [x] No machine-specific absolute paths in critical setup instructions or processed datasets.
- [x] All claims verified in `CLAIM_VERIFICATION_REGISTER.csv`.
- [x] Clear separation between implemented capabilities, historical Batch 1 data, mock demos, and unexecuted experiments.
- [x] Governance states preserved (`Phase 5: OPEN`, `Phase 6: PREPARATION_ONLY`, `Phase 7: UNAUTHORIZED`, `execution_authorized=false`).

