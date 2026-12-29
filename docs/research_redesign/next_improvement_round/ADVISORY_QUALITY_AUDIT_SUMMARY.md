# Break the Bias — Advisory Quality Audit Summary

Full deliverables reside in `docs/research_redesign/phase_5/advisory_quality_audit/` (leaving the committed `advisory_reviews/` package untouched):
- `ADVISORY_QUALITY_AUDIT.md`
- `ADVISORY_QUALITY_AUDIT.csv` (`101` rows, `13` columns)
- `ADVISORY_QUALITY_FINDINGS.md`
- `ADVISORY_QUALITY_VALIDATION_REPORT.md`
- `ADVISORY_QUALITY_GOVERNANCE_STATUS.md`

## Verified Highlights
- **Coverage**: `101 / 101` unique issues (`QI-001`–`QI-101`), `6 / 6` internal assertions **PASS**.
- **Conservative caution**: `0 / 101` overclaimed as `SUPPORTED` (`12` `INSUFFICIENT_EVIDENCE`, `88` partial action/metric stated synthetic, `1` target/claim only).
- **Reasoning quality**: `4` strong case-specific (`QI-016`, `QI-017`, `QI-036`, `QI-043`), `1` ownership-specific (`QI-101`), `96` adequate conservative template rationales that human adjudicators may enrich with criterion-specific anchor references.
- **Provenance & C10 boundaries**: `QI-036` and `QI-043` preserved as unresolved `C08-ADDED-E1` provenance exceptions. All `15` `C10` issues preserve strict `target_evidence_index=0` boundaries (`11` target `*-E1`, `4` non-target unmodified including `QI-017`).
- **Human Review**: All `101 / 101` remain `REQUIRED_PENDING`.
