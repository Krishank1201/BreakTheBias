# Presentation Export & Validation Report

## Output Files
- **PPTX (Editable, PowerPoint-native shapes & tables)**: `submission/BreakTheBias_GHCI_Round2.pptx`
  - **Size**: `72,618` bytes
  - **SHA-256**: `d37b60fe2b7fc91a9eb825a1aa6fe485a1432d5c050352efda6f6d168fb92df8`
  - **Format**: 16:9 widescreen (`13.333" × 7.500"`), **10 slides**, built with `python-pptx 1.0.2` in an isolated scratch environment (zero changes to repository `pyproject.toml`).
- **PDF**: **Not generated** — neither Microsoft PowerPoint (`POWERPNT.EXE`) nor LibreOffice (`soffice`) is installed on this host. Open `BreakTheBias_GHCI_Round2.pptx` in PowerPoint/Keynote/Google Slides and export PDF directly if needed.

## Programmatic Validation Results
- **Slide count**: `10` (exact match).
- **Speaker notes**: `10 / 10` slides contain complete pitch notes (`256–462` characters each).
- **Boundary check**: `0` out-of-bounds shapes across all 10 slides.
- **Visual/raster inspection**: **Not rendered to PNG** (no PowerPoint/LibreOffice renderer on host); geometry, colors, font sizes (minimum `9pt` on status badges, `10–14pt` body/tables, `26–46pt` headings), and required disclosures were validated programmatically.
- **Palette**: Strictly aligned with `#10243B` (Navy), `#2F73B8` (Blue), `#D39A32` (Gold), `#B64B4B` (Red), `#4F8A67` (Green).
- **Protected historical artifacts**: **20 / 20 unchanged** against `PROTECTED_ARTIFACT_HASH_BASELINE.json`.

## Prompt 7 Final Verification Exit-Code Reconciliation
Prompt 7's combined verification command (`task-433`) exited with code `1` strictly due to **`git diff --check`** detecting two trailing spaces on `README.md:3` and `README.md:4`. All earlier steps in that command passed:
- `finalize_ghci_submission.py`: PASS (`20/20` protected artifacts unchanged, governance gate `FAIL_CLOSED`, dashboard rehearsal `836,338` bytes).
- `scripts/run_engineering_tests.py --mode engineering`: **191 passed, 0 failed, 1 skipped** (`exit_code: 0`).
- `scripts/run_engineering_tests.py --mode governance`: **32 passed, 0 failed, 0 skipped** (`exit_code: 0`).
The two trailing spaces in `README.md` were immediately removed and verified with `git diff --check README.md` (exit code `0`).

## Governance State
Phase 5: `OPEN` | Phase 6: `PREPARATION_ONLY` | Phase 7: `UNAUTHORIZED` | `execution_authorized=false`.
