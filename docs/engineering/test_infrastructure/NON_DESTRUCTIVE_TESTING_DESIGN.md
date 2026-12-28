# Non-Destructive Testing Design

## Core Principles

1. **Read-only default**: Validators (`validate_phase5_closure_package.validate_package(..., write_manifest=False)`) must never write back to repository manifests during read-only checks.
2. **Temporary-output isolation**: Any test that builds or modifies package outputs must pass an explicit `tempfile.TemporaryDirectory()` destination.
3. **Before/After SHA-256 Guard (`ProtectedArtifactGuard`)**:
   - Located in `tests/helpers/protected_artifacts.py`.
   - Snapshots raw-byte SHA-256 digests of protected historical artifacts before test execution.
   - Fails clearly with the exact `test_name`, `path`, `before_sha256`, and `after_sha256` if any mutation occurs.
   - **Never restores files automatically**, preserving forensic evidence of unintended writes.
4. **Regression coverage**: `tests/test_non_destructive_framework.py` verifies mutation detection, no-auto-restore behavior, temporary isolation on simulated test failures, and provider dependency isolation.
