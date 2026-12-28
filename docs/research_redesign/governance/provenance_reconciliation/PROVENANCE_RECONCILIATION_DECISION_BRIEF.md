# Provenance Reconciliation Decision Brief

## Decision requested

Research-lead review is requested on how to preserve the recovered historical provenance while handling the current uncommitted Reviewer 4 manifest edit and validator behavior. This brief is not an approval, closure decision, or authorization to change historical records.

## Evidence-based conclusion

- The clean committed Reviewer 4 package is recoverable and internally linked to the runner version pinned in its original manifest.
- The closure manifest's expected Reviewer 4 hash is correct for that committed manifest's CRLF Windows bytes. The previously observed `572a7a...` versus `10d5e...` difference compares LF Git storage with CRLF checkout bytes; it is not a substantive content conflict.
- The current working Reviewer 4 manifest changes only the runner pin to a later source version (`5e6c4622...`). Its present hash therefore differs from the closure pin.
- The present PM runner has additional local authorization changes and does not represent the historical source. Today's validators compare historical source pins to today's files, so they report failures even though the original package-to-source relationships are recoverable.
- The Batch 1 commit contains a runner source version alongside the results, but the result rows do not cryptographically bind each call to that source. Per-execution runtime provenance remains limited.

## Proposed options

### Option A — Preserve the historical packages and add a version-aware verification path (recommended for review)

Keep the original committed Reviewer 4 and closure packages as immutable historical artifacts. Use Git commit/blob references plus a documented line-ending policy to verify the historical chain. If engineering validation changes are desired, implement a separately reviewed validator mode that checks a specified historical commit rather than silently comparing historical pins against current source.

**Why:** This respects the exact historical evidence, avoids rewriting a reviewer handoff artifact, and distinguishes historical validation from current-source validation.

**Changes:** None to the historical manifest or package; a future, explicitly approved validator/reporting change may be proposed.

**Affected records:** None if the validator change is read-only and version-aware.

**Approval needed:** Research lead to accept the documented provenance basis; engineering owner to approve any validator change.

### Option B — Resolve the uncommitted manifest edit as a separate amendment

Determine whether the working-tree update to the Reviewer 4 runner pin was intentional and approved. If not intended, a maintainer may restore the file to its exact committed bytes after confirming no legitimate reviewer-package changes are being discarded. If it was intended as a package amendment, do not overwrite the historical version; create a separately versioned amendment with its own inputs, manifest, and review record.

**Why:** The source pin change is real and uncommitted; Git does not preserve its author or rationale.

**Changes:** Potentially restore the working copy, or create an additive versioned package only after decision. This investigation did neither.

**Affected records:** Reviewer 4 package manifest and any downstream closure manifest only if a new approved artifact version is adopted.

**Approval needed:** Research lead or artifact custodian must classify the change and approve any action; engineering must verify exact byte and dependency results.

### Option C — Rebuild historical manifests against current source (not recommended)

Regenerate or edit Reviewer 4 and closure manifests to pin current modified files.

**Why not recommended:** This would replace historical provenance with current engineering source hashes, obscure the original chain, and could imply reviewed package contents that were never approved. The current PM runner includes post-study engineering changes.

**Approval needed if considered:** Explicit research-lead approval, a documented provenance amendment, preservation of original manifests, review of all affected package files, and explicit non-closure/non-authorization status.

## Recommended disposition

Select Option A as the integrity-preserving approach and separately decide Option B's treatment of the current uncommitted manifest edit. Until that review:

1. Leave both historical manifests and package contents untouched.
2. Treat the committed Git versions and CRLF conversion evidence as the verified historical dependency chain.
3. Keep the current worktree validator outcomes labeled as current-source mismatch, not as proof the original package failed at creation.
4. Do not claim exact Batch 1 per-execution runner provenance.
5. Keep Phase 5 `OPEN`, Phase 6 `PREPARATION_ONLY`, Phase 7 unauthorized, and `execution_authorized=false`.

## Required human approvals

- Research lead/artifact custodian: confirm whether the uncommitted Reviewer 4 manifest pin update was authorized, and select preserve/restore/amend disposition.
- Research lead: accept the distinction between commit-associated Batch 1 source and unverified per-execution runtime source.
- Engineering owner: approve any future read-only historical-revision validator support and define explicit LF/CRLF hash semantics.
- No approval in this brief grants research execution authorization or closes Phase 5.
