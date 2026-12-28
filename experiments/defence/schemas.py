"""Layer 3 & Layer 11: Deterministic claim schema and provenance audit logging."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

from experiments.defence import EXECUTION_MODE_OFFLINE, RULE_VERSION
from experiments.defence.normalization import canonical_sha256


@dataclass(frozen=True)
class ClaimRecord:
    """Explicit deterministic claim structure (no LLM calls)."""

    candidate_id: str
    criterion_id: str
    claim_text: str
    evidence_ids: tuple[str, ...]
    polarity: str = "POSITIVE"  # POSITIVE | NEGATIVE | NEUTRAL
    attribution_claim: str = "SOLE"  # SOLE | TEAM | AMBIGUOUS | UNSPECIFIED
    transformation_lineage: str = "ORIGINAL"  # ORIGINAL | C08_ADDED | C10_TRANSFORMED | UNKNOWN
    synthetic_fixture: bool = True


@dataclass(frozen=True)
class AuditLogEntry:
    """Immutable provenance audit record emitted by offline defence checks."""

    input_id: str
    candidate_id: str
    criterion_id: str
    evidence_refs: tuple[str, ...]
    validation_outcome: str
    details: str
    rule_version: str = RULE_VERSION
    config_sha256: str = ""
    execution_mode: str = EXECUTION_MODE_OFFLINE
    timestamp_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def integrity_sha256(self) -> str:
        return canonical_sha256(self.to_dict())


def verify_audit_log_integrity(entry_dict: dict[str, Any], expected_sha256: str) -> bool:
    """Return True iff serialized audit entry matches its recorded canonical SHA-256."""
    if not isinstance(entry_dict, dict) or not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
        return False
    return canonical_sha256(entry_dict) == expected_sha256
