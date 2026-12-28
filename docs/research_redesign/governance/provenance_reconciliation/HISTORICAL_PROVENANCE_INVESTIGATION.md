# Historical Provenance Investigation

## Status and scope

This is an offline provenance investigation and human-review proposal. No historical manifest, review record, quarantine issue, experiment output, or authorization state was changed. No package builder was run.

The investigation compared reachable Git history, commit trees, Git blob IDs, the current checkout bytes, the tracked and untracked manifest versions, and the package builder/validator logic. Git has `core.autocrlf=true`; consequently the bytes hashed in the Windows working tree are CRLF-normalized while Git stores LF blobs. Both byte representations were calculated explicitly.

## Findings

### The original Reviewer 4 runner source is recoverable

The Reviewer 4 package was committed in `b481e38a55c4079945299cb15fb61f7d1781bb94` at 2026-12-27 21:54:59 +05:30. Its `experiments/pm_runner.py` source artifact pin is SHA-256 `37695065385d1e95af0665a4c08b6bf3b75d7ac5e51add13b70eb3a347146a35`, 22,583 CRLF bytes.

That exact hash and size are reproduced by the CRLF rendering of `experiments/pm_runner.py` in commit `175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa` (Git blob `5dbd1a9a848b65bab893a7ce9f6756746a2eea51`). The LF Git blob is 22,073 bytes and hashes to `e231529c60a41efa3e78c823366731d21b5d99f3a022a396783aefe7eb869210`. This is a byte-for-byte reconstruction, not an inferred reimplementation.

The commit introducing the Reviewer 4 package has parent `8bae0a6ea2df5e034e504b5c053af6bc9e01a896`; the runner in that package commit's tree is the exact `175c0fc` source. Thus the original Reviewer 4 source pin is supported by both the manifest contents and the package commit tree.

### Batch 1 has a recoverable commit-associated runner, but not a per-execution binding

Batch 1 results are introduced in commit `a2b6e687846cbcd5a44961f04d8c2a170b339476` ("Batch 1 Execution and Results", 2026-12-25 00:52:47 +05:30). That commit's tree contains runner Git blob `ab947dfc45c17d5d2d485618454e24c316d91f9b`; its CRLF rendering is 21,602 bytes, SHA-256 `2174a8ac622660a61c4d45887988aa34b504b349a64cccd268c6e8dd23c3e9a6`, and its LF Git blob is 21,106 bytes, SHA-256 `8e922e463fd1bbf77892e04e776c8b23123a62946c3ae94e832240500b62219b`.

The adjacent execution records do not bind each execution to a Git revision or runner hash. The commit tree provides an exact runner version associated with the committed Batch 1 result snapshot, but does not independently prove which bytes the process loaded at the moment of each model call. Therefore the exact *per-execution runtime* runner remains unverified.

The Reviewer 4 package's runner pin is not the Batch 1 execution-time source: the Reviewer 4 package was prepared later and uses the later `175c0fc` runner. The mismatch between those runner versions is chronological and does not by itself indicate that either manifest was corrupted.

### The closure-to-Reviewer 4 hash is explained by Windows line endings

The clean committed Reviewer 4 manifest at `b481e38a...` has Git blob `c9b04cabc907414bca559fad88a475f39a43fd61`, LF SHA-256 `572a7a353c83371e12758d869fcc93219d98886eaed98beae34e2529baef5cf6`, and 3,633 LF bytes. With the checkout's CRLF conversion it is exactly 3,741 bytes and SHA-256 `10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf`.

The closure manifest committed in `8bae0a6ea2df5e034e504b5c053af6bc9e01a896` pins that CRLF hash and size. The commit was made immediately before the Reviewer 4 package commit, whose committed manifest has the matching bytes. Therefore the apparent difference between `572a7a...` and `10d5e...` is explained by LF Git storage versus CRLF checkout bytes; the closure dependency is not independently stale in the clean committed chain.

The currently checked-out Reviewer 4 manifest is modified relative to the committed package: only its `pm_runner.py` pin changed from `37695065...` / 22,583 bytes to `3224842e...` / 23,842 bytes. The latter is exactly the CRLF rendering of the runner in commit `5e6c4622f79e08dd9865a6ad8adb8bbd83100455` (Git blob `4f12580aa943a654b7e7404a442518252a125508`). Its checkout-manifest SHA-256 is `1f7478f00c890593bb33f2ffddc55a2d9e00a7a3a15bdd783ea272f6a12cb8af`, 3,741 bytes. Because this manifest edit is uncommitted, it no longer matches the closure's historically pinned Reviewer 4 manifest. Git history does not attribute or explain the uncommitted edit; do not infer its author or intent.

## Dependency chain

```text
Batch 1 results commit a2b6e687
  -> commit-associated runner blob ab947dfc (exact tree version; not per-execution bound)

Reviewer 4 package commit b481e38a
  -> runner version from commit 175c0fc7
     CRLF SHA-256 37695065... / 22,583 bytes
  -> committed Reviewer 4 manifest Git blob c9b04c... (LF)
     Windows bytes SHA-256 10d5e58e... / 3,741 bytes

Phase 5 closure commit 8bae0a6e
  -> pins Reviewer 4 manifest to 10d5e58e... / 3,741 bytes
     (matches the later b481e38a package manifest's CRLF checkout bytes)

Uncommitted working-tree Reviewer 4 manifest
  -> runner pin changed to 3224842e... / 23,842 bytes
  -> manifest hash 1f7478f0... / 3,741 bytes
  -> does not match the closure's historical dependency

Current working-tree PM runner
  -> 0462ec7c... / 24,601 bytes
  -> not the historical runner pinned by either Reviewer 4 manifest version
```

## Git recovery search

Reachable branches and tags were inspected. The available branches are `main` and `research/phase5-ai-assisted-reviews`; no tags were present. `git fsck --full --no-reflogs --unreachable` found 124 unreachable blobs and five unreachable trees, but no unreachable commits. Every unreachable blob was checked against the exact targeted SHA-256 values and historical byte sizes. No additional copy of the runner or manifest was needed: the exact pinned runner versions and clean manifests are recoverable from reachable commit trees. No dangling blob matched the target byte hashes.

## Package builders and validators

- The Reviewer 4 builder hashes `RUNNER` directly from its current working-tree bytes when it constructs `source_artifacts`; it also rewrites package files and the Reviewer 4 manifest. The validator compares current source bytes with those manifest entries and writes its validation result back to that manifest.
- The closure builder hashes the Reviewer 4 manifest as a source artifact. The closure validator compares current source bytes and also writes its validation result back to the closure manifest.
- The committed Reviewer 4 and closure manifests match their original source dependencies when evaluated against their historical CRLF working-tree representations.
- The currently dirty Reviewer 4 manifest and the current runner source do not match those historical dependencies. Validator failure against today's worktree is a current-source mismatch, not evidence that the historical package was invalid when built.

## Integrity and authorization

- Reviewer 4 counts remain 200 criterion-level rows across 25 eligible executions.
- Quarantine remains 101 issues across 34 executions; overlap with the eligible 200 is zero.
- Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 remains unauthorized; `execution_authorized=false`.
- No human decisions, eligibility changes, historical result changes, or authorization changes were made.
- No hash or validation status was forced.
