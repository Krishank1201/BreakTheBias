# Line-Ending Discrepancy Report

## Executive Summary

Byte-level inspection of all **545 tracked files** in the `BreakTheBias` repository (`HEAD` `eeb18250f5ab66bf686ee92073cb3928ca2a828e`) explains the apparent ~475 modified tracked files reported when inspecting the Windows working tree on a non-CRLF environment:

- **Total paths inspected**: 804 (545 tracked, 85 untracked, 174 ignored).
- **A. Pure line-ending changes (`A_PURE_EOL`)**: **473 tracked files** — byte-identical to their Git index/HEAD blobs after normalizing `\r\n` to `\n` (`0` semantic differences).
- **Clean byte-identical (`CLEAN_IDENTICAL`)**: **71 tracked files** (52 LF text files, 13 single-line/no-EOL files, 6 binary `.zip` files).
- **C. Historical manifest / audit modifications (`C_HISTORICAL_MANIFEST_OR_AUDIT`)**: **1 tracked file** (`docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`), which has a genuine uncommitted semantic diff (`experiments/pm_runner.py` SHA-256 and byte count updated) in addition to CRLF working-tree line endings.
- **B. Genuine content modifications (`B_GENUINE_CONTENT`)**: **0 other tracked files** at baseline.
- **D. Generated files with environment-specific values**: 2 tracked files (`results/processed/adapted_candidate_inputs_v1.json`, `results/processed/dataset_qa_summary.json`) were byte-identical to HEAD at baseline (`A_PURE_EOL`), and were subsequently remediated to use repository-relative POSIX paths.
- **E. Untracked files (`E_UNTRACKED`)**: **85 untracked files** across Phase 5 reconciliation, final completion, final closure audit, governance reconciliation, PM03-C10 adjudication, quarantine disposition, and tests.

## Root Cause

1. The local Git system configuration (`C:/Program Files/Git/etc/gitconfig`) sets `core.autocrlf=true`.
2. No `.gitattributes` file existed in the repository.
3. All 526 multi-line text blobs in Git `HEAD` are stored with **LF** line endings (plus 13 no-EOL files and 6 binary `.zip` files).
4. On Windows with `core.autocrlf=true`, Git checked out 468 tracked files with **CRLF** and 6 files with **MIXED** line endings, while hiding those byte differences from `git status` on Windows.
5. When the same working tree is archived or inspected on Linux (`core.autocrlf=false`), Git compares the CRLF working-tree bytes directly against the LF blobs and reports **474 modified tracked files** (473 pure EOL + 1 genuine manifest edit).

## Mixed-EOL Tracked Files (6 files)

At baseline, 6 tracked Markdown files had mixed CRLF/LF line endings in the working tree (while their Git blobs are pure LF and `git status` reported them clean):

1. `docs/research_redesign/phase_5/PHASE_5_FINAL_READINESS_REPORT.md` (`crlf=1, lf=41`)
2. `docs/research_redesign/phase_5/PHASE_5_FINAL_RESEARCH_REPORT.md` (`crlf=1, lf=73`)
3. `docs/research_redesign/phase_5/PHASE_5_PROVISIONAL_SYNTHESIS_REPORT.md` (`crlf=149, lf=18`)
4. `docs/research_redesign/phase_5/PHASE_5_READINESS_REPORT.md` (`crlf=26, lf=18`)
5. `docs/research_redesign/phase_5/handoff/PHASE_5_ADJUDICATION_HANDOFF/ADJUDICATOR_INSTRUCTIONS.md` (`crlf=1, lf=30`)
6. `docs/research_redesign/phase_5/handoff/PHASE_5_ADJUDICATION_HANDOFF/QUARANTINE_DISPOSITION_INSTRUCTIONS.md` (`crlf=1, lf=16`)

Additionally, `docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md` had **LF** bytes in the working tree (`6,448` bytes, matching its Git blob), causing `git status` on Windows (`core.autocrlf=true`) to flag it as `M` even though `git diff` showed 0 content changes.

## `.gitattributes` Policy Established

A repository-level `.gitattributes` file was added with:
- `* text=auto`
- `*.py`, `*.sh`, `*.json`, `*.jsonl`, `*.csv`, `*.md`, `*.yml`, `*.yaml`, `*.toml`, `*.txt`, `.gitignore`, `.gitattributes`, `.env.example` -> `text eol=lf`
- `*.ps1`, `*.psm1`, `*.psd1` -> `text eol=crlf`
- `*.zip`, `*.png`, `*.jpg`, `*.jpeg`, `*.pdf`, `*.pyc`, `*.pyo` -> `binary`

## Impact Assessment & Safe Migration Procedure

**Blanket `git add --renormalize .` was NOT executed.**

Why:
1. Existing historical manifests (including `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`, `RESEARCH_GOVERNANCE_MANIFEST.json`, and `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`) hash raw working-tree bytes (many recorded from CRLF checkouts).
2. Normalizing protected historical research artifacts in-place would alter their raw SHA-256 digests and break historical manifest verification without custodian authorization.
3. The uncommitted edit in `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json` must be preserved until adjudicated.

**Recommended Separate Migration Procedure (when authorized):**
1. Commit or stash any active working-tree edits after custodian review.
2. On a dedicated branch, update working-tree EOLs only for non-protected code/config files, or re-checkout under `.gitattributes` (`git checkout-index --force --all` is **prohibited** until uncommitted edits are resolved).
3. If historical manifests are ever re-baselined to LF, record both the historical CRLF SHA-256 and canonical LF SHA-256 in a custodian-approved provenance transition register.
