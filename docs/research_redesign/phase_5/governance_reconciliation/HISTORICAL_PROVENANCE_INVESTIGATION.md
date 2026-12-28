# Historical Provenance Investigation

## Method

Git history was examined read-only. Git blob bytes (LF), exact CRLF renderings, current worktree bytes, manifest pins, and the closure's expected hashes are kept distinct. Historical commit references are resolved from this repository; no external source or reconstructed substitute was used.

## Reviewer 4 package chain

- Original Reviewer 4 package commit: `b481e38a55c4079945299cb15fb61f7d1781bb94`.
- Original reviewer runner source commit: `175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa`. Its CRLF form is hashed in the reconciliation CSV and matches the original package pin.
- Historical closure package commit: `8bae0a6ea2df5e034e504b5c053af6bc9e01a896`. Its expected Reviewer 4 manifest hash matches the original package manifest's CRLF form.
- Current HEAD: `eeb18250f5ab66bf686ee92073cb3928ca2a828e`. Its committed Reviewer 4 manifest is a later content version pinning `3224842e98d307975546e8a8a6e4504903e3a36f9399634a23c62a1c058407ff` / 23842 bytes.
- Current worktree manifest pin: `0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8` / 24601 bytes; current manifest SHA-256: `417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d`.

Consequently, a clean historical closure-to-original-manifest relationship can be verified, but the current HEAD manifest and current worktree manifest are later/different versions and do not match the closure's historical pin. The current manifest is preserved untouched.

## Completion-audit discrepancy

The closure expects `6449` bytes / SHA-256 `e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2` for `PHASE_5_FINAL_COMPLETION_AUDIT.md`. Current HEAD and worktree contain 6448 bytes / SHA-256 `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb`. The all-object scan examined 1193 Git objects, including unreachable objects; 0 blob(s) had the expected size, and an exact hash match was found: `false`. The intended content/version cannot be determined from repository evidence.

## Existing provenance snapshot

The pre-existing provenance package remains unchanged. Its older intermediate snapshot records manifest hash `1f7478f00c890593bb33f2ffddc55a2d9e00a7a3a15bdd783ea272f6a12cb8af` and the `322...` runner pin. Those values correspond to the current HEAD manifest rendered as CRLF, not to the current modified worktree manifest. The prior narrative's characterization of the 322... update as an uncommitted change conflicts with the current reachable Git history, where that version is committed. This new report records the discrepancy rather than rewriting the earlier record.

## Limits

Batch 1's result commit may associate a runner version with a committed snapshot, but execution rows do not bind each call to a source revision. No per-execution runtime source is asserted. Historical hashes do not prove which source a process loaded. No experimental outputs or review submissions were modified.
