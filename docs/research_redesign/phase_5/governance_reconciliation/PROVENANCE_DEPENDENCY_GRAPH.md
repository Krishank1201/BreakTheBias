# Provenance Dependency Graph

```text
Original Reviewer 4 package commit b481e38a...
  -> original Reviewer 4 manifest (LF 572a7a353c83371e12758d869fcc93219d98886eaed98beae34e2529baef5cf6)
  -> CRLF rendering 10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf
     -> matches the closure's historical Reviewer 4 manifest pin

Later engineering/demo commit 6b99d7d...
  -> committed Reviewer 4 manifest pin 322... / 23,842 CRLF bytes
  -> CRLF manifest hash 1f7478f00c890593bb33f2ffddc55a2d9e00a7a3a15bdd783ea272f6a12cb8af
  -> this version differs from the older closure dependency

Current worktree
  -> modified Reviewer 4 manifest pin 0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8 / 24601 bytes
  -> manifest hash 417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d
  -> not equal to current HEAD or closure-pinned manifest

Phase 5 completion audit
  -> closure expects e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2 / 6449 bytes
  -> current HEAD/worktree audit differs
  -> no matching blob found in the enumerated Git object database
```

The full hashes, byte representations, commit references, and statuses are recorded in `HISTORICAL_HASH_RECONCILIATION.csv`. Line-ending transformations explain only the original Git-LF versus Windows-CRLF representation; they do not explain differing manifest content or the completion-audit hash.
