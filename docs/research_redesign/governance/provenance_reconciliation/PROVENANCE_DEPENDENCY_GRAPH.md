# Provenance Dependency Graph

## Graph

```text
Batch 1 result snapshot
  commit a2b6e687846cbcd5a44961f04d8c2a170b339476
  ├─ executions.jsonl committed in this tree
  └─ pm_runner.py blob ab947dfc...
     └─ CRLF SHA-256 2174a8ac... (21,602 bytes)
        NOTE: tree association is recoverable; executions do not record this hash.

Reviewer 4 package
  commit b481e38a55c4079945299cb15fb61f7d1781bb94
  ├─ package source artifacts and blank 200-row review template
  ├─ pm_runner.py from commit 175c0fc7...
  │  └─ CRLF SHA-256 37695065... (22,583 bytes)
  └─ committed manifest Git blob c9b04c...
     ├─ LF SHA-256 572a7a35... (3,633 bytes)
     └─ Windows CRLF SHA-256 10d5e58e... (3,741 bytes)
        └─ this is the hash/size pinned by the closure package

Phase 5 closure package
  commit 8bae0a6ea2df5e034e504b5c053af6bc9e01a896
  └─ source_artifact pin to Reviewer 4 manifest:
     10d5e58e... / 3,741 Windows bytes
     └─ matches the committed Reviewer 4 package's CRLF checkout bytes

Uncommitted working tree state
  ├─ Reviewer 4 manifest pin was changed to runner 3224842e... / 23,842 bytes
  │  ├─ that runner is recoverable at commit 5e6c4622...
  │  └─ changed manifest hash is 1f7478f0... / 3,741 bytes
  │     └─ no longer matches the closure's pinned historical manifest
  └─ PM runner has further local engineering changes:
     0462ec7c... / 24,601 bytes
     └─ intentionally not a historical research runner version
```

## Edge verification

| Edge | Evidence | Result |
|---|---|---|
| Batch 1 result commit → runner blob | Commit tree `a2b6e687`; Git blob `ab947dfc`; exact file recovered | Verified as commit-associated; not bound to each model call |
| Reviewer 4 manifest → runner `175c0fc` | Manifest stores CRLF SHA `37695065...`, 22,583 bytes; exact CRLF conversion of Git blob `5dbd1a9a...` | Verified |
| Reviewer 4 package commit → manifest | Commit `b481e38a` records original runner pin and contains the corresponding manifest | Verified |
| Closure manifest → clean Reviewer 4 manifest | Closure stores SHA `10d5e58e...`, 3,741 bytes; exact CRLF conversion of manifest blob `c9b04c...` in `b481e38a` | Verified; apparent hash difference is line-ending normalization |
| Current dirty Reviewer 4 manifest → closure | Current manifest SHA `1f7478f0...`, 3,741 bytes, differs from expected `10d5e58e...` | Fails because current manifest content differs |
| Batch 1 execution rows → exact runtime source | No per-record revision/hash field found | Unresolved |

## Interpretation

There are two distinct issues that should not be conflated:

1. **Historical chain:** the committed Reviewer 4 runner pin and the closure-to-Reviewer 4 dependency are reconstructable and mutually consistent when evaluated using the CRLF bytes used on the Windows checkout.
2. **Current worktree:** the Reviewer 4 manifest has an uncommitted runner-pin change, and the PM runner has local authorization changes. The current validators compare the historical pins against these current bytes and therefore report source mismatches. This does not invalidate the historical committed chain.

No artifact should be rewritten simply to make a present-day validator pass. A future validator improvement could take an explicit historical Git revision and documented byte-normalization policy, but its scope and acceptance require review.
