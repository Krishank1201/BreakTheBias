# Phase 5 provenance exception decision packets

All three exceptions remain pending. This packet presents source-register facts only; no option is selected.

## PROV-001

Question: Can the closure-pinned 6,449-byte completion audit be resolved to an authoritative historical source?

Observed facts: Closure pin e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2 / 6,449 bytes; current HEAD/worktree is 531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb / 6,448 bytes; no matching Git blob was found.

Exact source references: docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md;docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv

Available versions: HEAD blob f201d4db (531d8f51 LF / 15884cd4 CRLF); e5ed00f1 not in local Git

Options recorded in the source register: Option A: Accept additive exception linking 531d8f51 | Option B: Supply original 6,449 B file from external backup

Risks recorded: Option A preserves historical pin as unresolved exception; Option B restores exact historical match if file exists

Accountable roles: Artifact Custodian + Research Lead

Required approval evidence: Signed provenance exception or external source verification

Blank decision fields:

- Decision / disposition: ______________________________
- Evidence examined and references: ______________________________
- Rationale and limitations: ______________________________
- Custodian identity / authority: ______________________________
- UTC timestamp: ______________________________
- Separate research-lead acceptance / reference: ______________________________

## PROV-002

Question: Which Reviewer 4 manifest version is the accepted closure dependency?

Observed facts: The original package manifest at b481e38a55c4079945299cb15fb61f7d1781bb94 converts to the historical closure pin 10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf. Current HEAD's manifest CRLF hash is 1f7478f00c890593bb33f2ffddc55a2d9e00a7a3a15bdd783ea272f6a12cb8af and pins runner 3224842e98d307975546e8a8a6e4504903e3a36f9399634a23c62a1c058407ff; the pre-existing modified worktree manifest is 417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d and pins runner 0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8. The manifest versions are not interchangeable.

Exact source references: docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv;docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md;docs/research_redesign/phase_5/governance_reconciliation/PROVENANCE_DEPENDENCY_GRAPH.md

Available versions: b481e38a (10d5e58e CRLF); HEAD eeb1825 (1f7478f0 CRLF); uncommitted WT (417778c2 CRLF)

Options recorded in the source register: Select authoritative closure dependency version and record transition register for all 3

Risks recorded: Selecting b481e38a preserves original package pin; selecting HEAD/WT requires documented re-baselining

Accountable roles: Artifact Custodian + Research Lead

Required approval evidence: Signed version-selection record preserving all 3 hashes

Blank decision fields:

- Decision / disposition: ______________________________
- Evidence examined and references: ______________________________
- Rationale and limitations: ______________________________
- Custodian identity / authority: ______________________________
- UTC timestamp: ______________________________
- Separate research-lead acceptance / reference: ______________________________

## PROV-003

Question: Does the Reviewer 3 packet runner pin establish the source used by each historical Batch 1 execution?

Observed facts: R3 packet runner pin 37695065385d1e95af0665a4c08b6bf3b75d7ac5e51add13b70eb3a347146a35 / 22,583 CRLF bytes matches the review-packet Git source chain at a66318cd0bc03413ca375bc2c3961c0cbb1adbc0 and source commit 175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa. Batch 1 result commit a2b6e687846cbcd5a44961f04d8c2a170b339476 contains a different runner (2174a8ac622660a61c4d45887988aa34b504b349a64cccd268c6e8dd23c3e9a6 / 21,602 bytes). No per-execution runtime source binding is established.

Exact source references: docs/research_redesign/phase_5/governance_reconciliation/PROVENANCE_DEPENDENCY_GRAPH.md;docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md;docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv

Available versions: 175c0fc7 (37695065 CRLF) vs a2b6e687 (2174a8ac CRLF); executions.jsonl has 0/66 runner commits

Options recorded in the source register: Accept documented reproducibility limitation (PARTIAL) or supply external runtime provenance

Risks recorded: Accepting limits exact-run reproduction claims; external logs would require independent verification

Accountable roles: Research Lead + Artifact Custodian

Required approval evidence: Signed limitations acceptance or verified runtime log

Blank decision fields:

- Decision / disposition: ______________________________
- Evidence examined and references: ______________________________
- Rationale and limitations: ______________________________
- Custodian identity / authority: ______________________________
- UTC timestamp: ______________________________
- Separate research-lead acceptance / reference: ______________________________
