# Archive and Generated-File Hygiene Report

## Inventory of Archives, Caches, and Generated Artifacts

### 1. ZIP Archives (6 total — all tracked research artifacts, PRESERVED)
All 6 `.zip` files in the repository were inspected (read-only) and confirmed to be research evidence or handoff packages:
1. `Round1_Prompt_Review.zip` (`116,927` bytes, 59 entries under `prompt_review/`) — tracked in `HEAD`; original Round 1 prompt review archive. **Preserve.**
2. `docs/research_redesign/phase_5/handoff/PHASE_5_INDEPENDENT_REVIEWER_3_PACKAGE.zip` (`63,381` bytes, 6 entries) — tracked; Reviewer 3 handoff package. **Preserve.**
3. `docs/research_redesign/phase_5/reconciliation/submissions/ai_assessment_1/original_provided_archive.zip` (`35,434` bytes, 7 entries) — tracked; original AI Stream 1 submission. **Preserve.**
4. `docs/research_redesign/phase_5/reconciliation/submissions/ai_assessment_2/original_provided_archive.zip` (`38,903` bytes, 7 entries) — tracked; original AI Stream 2 submission. **Preserve.**
5. `docs/research_redesign/phase_5/reconciliation/submissions/human_reviewer_1/original_provided_archive.zip` (`16,492` bytes, 4 entries) — tracked; original Human Reviewer 1 submission. **Preserve.**
6. `docs/research_redesign/phase_5/reconciliation/submissions/human_reviewer_2/original_provided_archive.zip` (`16,493` bytes, 4 entries) — tracked; original Human Reviewer 2 submission. **Preserve.**

No duplicate source archives or unauthorized nested ZIPs were found.

### 2. Ignored / Generated Cache Artifacts (174 paths at baseline)
- `__pycache__/` directories and `*.pyc` files across `dashboard/`, `evaluation/`, `experiments/`, `providers/`, `scripts/`, `tests/`, and `docs/research_redesign/phase_5/*` (untracked, ignored by `.gitignore`).
- `break_the_bias.egg-info/` (untracked, ignored by `*.egg-info/` in `.gitignore`).
- `.pytest_cache/` (untracked; previously missing from `.gitignore`, now added).

## `.gitignore` Updates Applied

Updated `.gitignore` to cover:
- `.pytest_cache/`
- `build/`, `dist/`
- `.env.*` with `!.env.example`
- `venv/`
- `*$py.class`, `*.tmp`, `*.bak`, `*.orig`, `.DS_Store`, `Thumbs.db`

No untracked files, research evidence, or source archives were deleted.
