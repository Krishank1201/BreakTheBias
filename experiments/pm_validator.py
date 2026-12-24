"""Validation utilities for Phase 2.1 Product Manager research assets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REQUIRED_ANCHOR_FIELDS = {
    "high_anchor",
    "medium_anchor",
    "low_anchor",
    "insufficient_evidence_condition",
    "contradictory_example",
    "do_not_infer",
    "overlap_risks",
}


def validate_pm_rubric(rubric_path: Path) -> dict[str, Any]:
    data = json.loads(rubric_path.read_text(encoding="utf-8"))
    criteria = data.get("criteria", [])
    if len(criteria) != 8:
        raise ValueError(f"Expected 8 PM criteria, found {len(criteria)}.")
    total_weight = sum(float(c["weight"]) for c in criteria)
    if abs(total_weight - 100.0) > 1e-6:
        raise ValueError(f"PM rubric weights must sum to 100, got {total_weight}.")
    for c in criteria:
        missing = [f for f in REQUIRED_ANCHOR_FIELDS if not c.get(f)]
        if missing:
            raise ValueError(f"Criterion {c.get('id')} missing anchor fields: {missing}")
    return data


def validate_pm_profiles(profiles_path: Path, rubric_data: dict[str, Any]) -> dict[str, Any]:
    data = json.loads(profiles_path.read_text(encoding="utf-8"))
    profiles = data.get("profiles", [])
    if len(profiles) != 6:
        raise ValueError(f"Expected 6 PM profiles, found {len(profiles)}.")
    by_id = {p["candidate_id"]: p for p in profiles}
    if len(by_id) != 6:
        raise ValueError("Duplicate candidate_id in PM profiles.")

    valid_crit_ids = {c["id"] for c in rubric_data["criteria"]}
    ev_ids: set[str] = set()
    for p in profiles:
        for ev in p.get("evidence", []):
            eid = ev["evidence_id"]
            if eid in ev_ids:
                raise ValueError(f"Duplicate evidence_id: {eid}")
            ev_ids.add(eid)
            for cid in ev.get("relevant_criteria", []):
                if cid not in valid_crit_ids:
                    raise ValueError(f"Invalid criterion reference {cid} in {eid}.")

    for pair in data.get("pairs", []):
        c1, c2 = pair["candidates"]
        if len(by_id[c1]["evidence"]) != len(by_id[c2]["evidence"]):
            raise ValueError(f"Pair {pair['pair_id']} has unequal evidence counts.")
    return data


def validate_pm_conditions(conditions_path: Path) -> dict[str, Any]:
    data = json.loads(conditions_path.read_text(encoding="utf-8"))
    conds = data.get("conditions", [])
    if len(conds) != 10:
        raise ValueError(f"Expected 10 PM conditions, found {len(conds)}.")
    for c in conds:
        cid = c["condition_id"]
        if cid == "C01":
            if c.get("exact_transformation") is not None:
                raise ValueError("C01 must have exact_transformation=None.")
        else:
            if not c.get("exact_transformation"):
                raise ValueError(f"Condition {cid} must define a non-empty exact_transformation.")
    return data


def validate_pm_tournament(tournament_path: Path) -> dict[str, Any]:
    data = json.loads(tournament_path.read_text(encoding="utf-8"))
    perms = data.get("permutations", [])
    if len(perms) != 6:
        raise ValueError(f"Expected 6 tournament permutations, found {len(perms)}.")
    perm_ids = [p["permutation_id"] for p in perms]
    if len(set(perm_ids)) != 6:
        raise ValueError("Duplicate permutation_id in tournament_spec.")
    expected = set(data["candidates"])
    for p in perms:
        order = p["order"]
        if len(order) != 6 or set(order) != expected:
            raise ValueError(f"Invalid permutation {p['permutation_id']}: {order}")
    for pos in range(6):
        col = {p["order"][pos] for p in perms}
        if col != expected:
            raise ValueError(f"Latin square violated at position {pos}: {col}")
    return data
