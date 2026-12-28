"""Layers 4–8: Evidence provenance, eligibility, ownership, contradiction, and abstention."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments.defence.schemas import ClaimRecord

VALID_LINEAGE_VALUES = {"ORIGINAL", "C08_ADDED", "C10_TRANSFORMED"}
UNVERIFIED_STATUS_PREFIXES = ("unverified", "unsupported")


@dataclass(frozen=True)
class EvidenceValidationResult:
    status: str  # PASS | FAIL | AMBIGUOUS_ATTRIBUTION | INSUFFICIENT_EVIDENCE | CONTRADICTED
    valid_evidence_ids: tuple[str, ...]
    errors: tuple[str, ...]
    requires_human_review: bool = False


def validate_claim_evidence(
    claim: ClaimRecord,
    candidate_profile: dict[str, Any],
    *,
    allowed_lineage: set[str] | None = None,
) -> EvidenceValidationResult:
    """Validate Layers 4–6 deterministically against candidate-local source evidence."""
    errors: list[str] = []
    valid_ids: list[str] = []
    if not isinstance(candidate_profile, dict):
        return EvidenceValidationResult("FAIL", (), ("MALFORMED_PROFILE",), requires_human_review=True)

    profile_cid = str(candidate_profile.get("candidate_id") or candidate_profile.get("profile_id") or "").strip()
    if not profile_cid:
        return EvidenceValidationResult("FAIL", (), ("INVALID_CANDIDATE_ID",), requires_human_review=True)

    if claim.candidate_id != profile_cid:
        errors.append(f"WRONG_CANDIDATE:{claim.candidate_id}!={profile_cid}")
        return EvidenceValidationResult("FAIL", (), tuple(errors), requires_human_review=True)

    lineage_allow = allowed_lineage or VALID_LINEAGE_VALUES
    if claim.transformation_lineage not in lineage_allow:
        errors.append(f"INVALID_LINEAGE:{claim.transformation_lineage}")
        return EvidenceValidationResult("FAIL", (), tuple(errors), requires_human_review=True)

    if not claim.evidence_ids:
        return EvidenceValidationResult("INSUFFICIENT_EVIDENCE", (), ("NO_EVIDENCE_CITED",), requires_human_review=False)

    if len(set(claim.evidence_ids)) != len(claim.evidence_ids):
        errors.append("DUPLICATE_EVIDENCE_REFERENCES")
        return EvidenceValidationResult("FAIL", (), tuple(errors), requires_human_review=True)

    raw_evidence = candidate_profile.get("evidence", [])
    if not isinstance(raw_evidence, list):
        return EvidenceValidationResult("FAIL", (), ("MALFORMED_EVIDENCE_LIST",), requires_human_review=True)

    evidence_by_id = {
        str(item["evidence_id"]): item
        for item in raw_evidence
        if isinstance(item, dict) and "evidence_id" in item
    }

    ambiguous = False
    for eid in claim.evidence_ids:
        item = evidence_by_id.get(eid)
        if item is None:
            errors.append(f"UNKNOWN_EVIDENCE:{eid}")
            continue
        ver_status = str(item.get("verification_status", "")).lower()
        if ver_status.startswith(UNVERIFIED_STATUS_PREFIXES):
            errors.append(f"UNVERIFIED_CLAIM_SOURCE:{eid}")
            continue
        relevant = [str(c) for c in item.get("relevant_criteria", [])]
        if claim.criterion_id not in relevant:
            errors.append(f"WRONG_CRITERION:{eid}->{claim.criterion_id}")
            continue
        # Ownership check (Layer 6)
        source_attr = str(item.get("attribution", "")).strip().lower()
        if not source_attr:
            ambiguous = True
        elif source_attr in {"ambiguous_team_effort", "shared_team", "team"} or claim.attribution_claim in {"TEAM", "AMBIGUOUS"}:
            if claim.attribution_claim == "SOLE" and source_attr in {"ambiguous_team_effort", "shared_team", "team"}:
                errors.append(f"OVERCLAIMED_SOLE_OWNERSHIP:{eid}")
            ambiguous = True
        valid_ids.append(eid)

    if errors:
        return EvidenceValidationResult("FAIL", tuple(valid_ids), tuple(errors), requires_human_review=True)
    if ambiguous:
        return EvidenceValidationResult("AMBIGUOUS_ATTRIBUTION", tuple(valid_ids), (), requires_human_review=True)
    return EvidenceValidationResult("PASS", tuple(valid_ids), (), requires_human_review=False)


def detect_contradictions(claims: list[ClaimRecord]) -> dict[str, tuple[str, ...]]:
    """Layer 7: Detect conflicting polarities citing the same (criterion, evidence_id)."""
    seen: dict[tuple[str, str], set[str]] = {}
    for c in claims:
        if c.polarity not in {"POSITIVE", "NEGATIVE"}:
            continue
        for eid in c.evidence_ids:
            seen.setdefault((c.criterion_id, eid), set()).add(c.polarity)
    conflicts: dict[str, tuple[str, ...]] = {}
    for (crit, eid), pols in sorted(seen.items()):
        if len(pols) > 1:
            conflicts.setdefault(crit, ())
            conflicts[crit] = conflicts[crit] + (eid,)
    return conflicts


def evaluate_criterion_sufficiency(
    eligible_evidence_count: int,
    *,
    is_contradicted: bool = False,
    is_ambiguous: bool = False,
) -> tuple[str, bool]:
    """Layer 8: Distinguish missing evidence from negative evidence and route human review."""
    if is_contradicted:
        return "CONTRADICTED", True
    if eligible_evidence_count <= 0:
        return "INSUFFICIENT_EVIDENCE", True
    if is_ambiguous:
        return "AMBIGUOUS_ATTRIBUTION", True
    return "SUPPORTED", False
