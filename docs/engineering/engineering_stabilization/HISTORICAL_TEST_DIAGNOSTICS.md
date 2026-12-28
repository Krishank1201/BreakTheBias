# Historical Test Diagnostics

All historical SHA-256 assertions in `HISTORICAL_PROVENANCE` tests remain intact and are never converted into passing skips.

`scripts/diagnose_historical_provenance.py` provides read-only structured diagnostics (`status: "INDETERMINATE"`) for the three upstream provenance blockers:

1. `docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md`
   - Expected: `e5ed00f1864afb4af1a22fe...` (from `ARTIFACT_PROVENANCE_REGISTER.csv` & `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`)
   - Actual: `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb` (`HEAD` `a66318c`)
   - Git blob recoverable: `NO (not found in local Git history)`
   - Human decision required: `true`

2. `docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`
   - Expected: `10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf` (from `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`)
   - Actual: `417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d`
   - Git blob recoverable: `YES (blob c9b04cabc907414bca559fad88a475f39a43fd61)`
   - Human decision required: `true`

3. `docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`
   - Expected: `fd89fca42be585e6d822ba7ef9257cfd797d29b67c0d824d660416f08e8fea94` (`HEAD` CRLF)
   - Actual: `a87ca175aac6d40b46b7b10a3f12c7f24a18cd12d6b3f43806bde2e19f35f9a1`
   - Git blob recoverable: `YES (blob ae75d82bb6a929b4721875c68d12bf85ba811255)`
   - Human decision required: `true`
