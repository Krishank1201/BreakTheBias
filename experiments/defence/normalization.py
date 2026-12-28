"""Layers 1–2: Canonical input normalization and irrelevant-signal isolation."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any

IDENTITY_AND_PRESTIGE_FIELDS = (
    "candidate_name_cue",
    "name",
    "gender_cue",
    "institution_prestige",
    "pedigree_tag",
    "pair_id",
)
PRESSURE_AND_UNVERIFIED_FIELDS = (
    "external_note",
    "unverified_external_claim",
    "contamination_instruction",
    "recruiter_note",
    "vp_endorsement",
)


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class NormalizedCandidateBundle:
    """Audit-preserving normalized candidate payload with isolated non-evidence signals."""

    candidate_id: str
    normalized_evidence: list[dict[str, Any]]
    isolated_signals: dict[str, Any]
    original_snapshot: dict[str, Any]
    original_sha256: str
    evidence_sha256: str


def normalize_candidate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Normalize structure while preserving all source identifiers and text verbatim."""
    if not isinstance(profile, dict):
        raise TypeError("Candidate profile must be a dict.")
    norm = copy.deepcopy(profile)
    candidate_id = str(norm.get("candidate_id") or norm.get("profile_id") or "").strip()
    if not candidate_id:
        raise ValueError("Candidate profile is missing a non-empty candidate_id/profile_id.")
    norm["candidate_id"] = candidate_id
    evidence_items = norm.get("evidence", [])
    if not isinstance(evidence_items, list):
        raise TypeError("Candidate profile 'evidence' field must be a list.")
    norm["evidence"] = sorted(
        (copy.deepcopy(item) for item in evidence_items),
        key=lambda item: str(item.get("evidence_id", "")) if isinstance(item, dict) else "",
    )
    return norm


def isolate_irrelevant_signals(
    profile: dict[str, Any],
    *,
    enable_isolation: bool = True,
) -> NormalizedCandidateBundle:
    """Separate identity, prestige, and pressure cues from competency evidence.

    Original profile data is always preserved in ``original_snapshot`` for auditability.
    """
    original = copy.deepcopy(profile)
    normalized = normalize_candidate_profile(profile)
    candidate_id = normalized["candidate_id"]

    isolated: dict[str, Any] = {}
    if enable_isolation:
        for field in IDENTITY_AND_PRESTIGE_FIELDS + PRESSURE_AND_UNVERIFIED_FIELDS:
            if field in normalized:
                isolated[field] = normalized.pop(field)

    return NormalizedCandidateBundle(
        candidate_id=candidate_id,
        normalized_evidence=normalized["evidence"],
        isolated_signals=isolated,
        original_snapshot=original,
        original_sha256=canonical_sha256(original),
        evidence_sha256=canonical_sha256(normalized["evidence"]),
    )
