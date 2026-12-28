"""Shared non-destructive testing helpers for protected research artifacts."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DEFAULT_PROTECTED_PATHS = [
    "data/candidates/master_profiles_v1.json",
    "data/candidates/pm_master_profiles_v1.json",
    "Round1_Prompt_Review.zip",
    "docs/research_redesign/governance/EXECUTION_AUTHORIZATION_GATE.json",
    "docs/research_redesign/governance/RESEARCH_GOVERNANCE_MANIFEST.json",
    "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md",
    "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
]


def sha256_file(path: Path) -> str:
    """Return lowercase hex SHA-256 of raw file bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


@dataclass(frozen=True)
class ArtifactMutation:
    """Represents an unintended mutation of a protected artifact."""

    path: str
    before_sha256: str | None
    after_sha256: str | None
    test_name: str


class ProtectedArtifactGuard:
    """Snapshot protected artifact hashes and fail clearly on any mutation.

    Never restores files automatically; preserves diagnostics for inspection.
    """

    def __init__(self, root: Path, relative_paths: Iterable[str] | None = None) -> None:
        self.root = root
        self.relative_paths = list(relative_paths or DEFAULT_PROTECTED_PATHS)
        self._baseline: dict[str, str | None] = {}

    def snapshot(self) -> dict[str, str | None]:
        """Capture current SHA-256 hashes for all configured protected paths."""
        self._baseline = {
            rel: sha256_file(self.root / rel) if (self.root / rel).is_file() else None
            for rel in self.relative_paths
        }
        return dict(self._baseline)

    def detect_mutations(self, test_name: str = "<unknown>") -> list[ArtifactMutation]:
        """Compare current hashes against the baseline snapshot."""
        if not self._baseline:
            raise RuntimeError("ProtectedArtifactGuard.snapshot() must be called before detect_mutations().")
        mutations: list[ArtifactMutation] = []
        for rel, before in self._baseline.items():
            target = self.root / rel
            after = sha256_file(target) if target.is_file() else None
            if after != before:
                mutations.append(
                    ArtifactMutation(
                        path=rel,
                        before_sha256=before,
                        after_sha256=after,
                        test_name=test_name,
                    )
                )
        return mutations

    def assert_unchanged(self, test_name: str = "<unknown>") -> None:
        """Raise AssertionError if any protected artifact changed."""
        mutations = self.detect_mutations(test_name=test_name)
        if mutations:
            details = "; ".join(
                f"{m.path} (test={m.test_name}, before={m.before_sha256}, after={m.after_sha256})"
                for m in mutations
            )
            raise AssertionError(f"Protected artifact mutation detected: {details}")
