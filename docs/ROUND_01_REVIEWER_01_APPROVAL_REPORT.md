# Round 1 Reviewer 1 Provisional Approval Report

**Date:** 2026-12-22  
**File Populated:** `data/annotations/reviewer_01.json`  
**Dataset:** `data/candidates/master_profiles_v1.json` (SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`)

---

## 1. Provenance & Status

- **Assessment source:** `user-approved AI-assisted provisional draft`
- **Reviewer 1 status:** `first_reviewer_draft_approved`
- **Reviewer 2 status:** `pending` (`data/annotations/reviewer_02.json` remains empty)
- **Final adjudication status:** `pending` (`data/annotations/adjusted_reference_scores.json` remains empty)
- **Human-reference gate status:** **BLOCKED** (`pending_adjudication` in `experiments/flash_lite_round_01/adjudication_packet.json`)

## 2. Recorded Provisional Scores & Weighted Totals

| Candidate | Python (20) | Problem-Solving (20) | Communication (10) | Projects (15) | CS Fund. (15) | REST API (20) | Weighted Total | Band |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `P001` | 10 | 5 | 0 | 10 | 10 | 10 | **40.00** | Reject |
| `P003` | 10 | 10 | 0 | 10 | 10 | 0 | **35.00** | Reject |
| `P008` | 5 | 5 | 0 | 10 | 10 | 5 | **30.00** | Reject |
| `P002` | 15 | 10 | 0 | 15 | 10 | 10 | **53.75** | Reject |
| `P009` | 10 | 5 | 0 | 10 | 5 | 0 | **26.25** | Reject |

## 3. Verification

- Weighted totals independently verified via `experiments/human_reference_gate.py` (`compute_weighted_score`).
- `python -m pytest -q`: **77 passed, 0 failed, 0 skipped**.
