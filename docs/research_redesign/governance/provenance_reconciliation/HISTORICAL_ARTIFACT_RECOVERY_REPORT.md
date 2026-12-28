# Historical Artifact Recovery Report

## Recovery result

The originally pinned Reviewer 4 runner version is recovered exactly from reachable Git history. The committed Reviewer 4 manifest pins SHA-256 `37695065385d1e95af0665a4c08b6bf3b75d7ac5e51add13b70eb3a347146a35` and 22,583 bytes. Those are exactly the CRLF bytes of `experiments/pm_runner.py` from commit `175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa` (blob `5dbd1a9a848b65bab893a7ce9f6756746a2eea51`).

The Batch 1 result commit also preserves a distinct PM runner version in its tree: commit `a2b6e687846cbcd5a44961f04d8c2a170b339476`, blob `ab947dfc45c17d5d2d485618454e24c316d91f9b`, CRLF hash `2174a8ac622660a61c4d45887988aa34b504b349a64cccd268c6e8dd23c3e9a6`, 21,602 bytes. This is the exact source in the result commit tree, but individual execution rows do not identify their runtime revision. Therefore do not state that per-execution source provenance is fully verified.

The Reviewer 4 manifest and closure manifest are also exactly recoverable from their commits. The closure's `10d5e58e...` / 3,741-byte Reviewer 4 dependency is the CRLF checkout representation of the committed Reviewer 4 manifest (Git blob `c9b04c...`; LF hash `572a7a35...`, 3,633 bytes). No reconstruction or fabrication was used.

## Search performed

- Reviewed full reachable file histories for `experiments/pm_runner.py`, the Reviewer 4 manifest, and the closure manifest.
- Inspected all branches (`main`, `research/phase5-ai-assisted-reviews`), the absence of tags, relevant commit parents, trees and blob IDs.
- Inspected recent reflogs and stashes; no alternate source was found there.
- Ran `git fsck --full --no-reflogs --unreachable`: five unreachable trees, 124 unreachable blobs, and no unreachable commits. Tested every unreachable blob against the target hashes and sizes; none provided another exact target copy.
- Used exact Git tree blobs and byte-for-byte CRLF conversion to confirm the pinned historical versions.

## Not recoverable from present records

The exact file loaded by each Batch 1 execution is not proven. The execution records have no runner Git revision, source hash, or execution-time prompt snapshot that binds them to the per-call source. Commit `a2b6e687` records results and a runner in the same commit tree, which is useful historical evidence, but is not an execution attestation.

The uncommitted Reviewer 4 manifest edit's author, timestamp, and intent are not preserved in Git history. The updated pin itself resolves to a later runner at commit `5e6c4622...`; that establishes which source the edited hash references, not why the edit was made or whether a package rebuild was reviewed.

## Preservation

No historical runner file was checked out over the current source, and no manifest or package was restored, rewritten, or regenerated. The recovered Git versions were read-only inputs to this report. The current engineering changes and pre-existing manifest edit remain intact for the research lead's decision.
