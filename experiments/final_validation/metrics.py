"""Deterministic calculation of the 10 Phase 6 evaluation metrics with zero-denominator guards."""

from __future__ import annotations

from typing import Any


def _safe_rate(num: int, den: int) -> dict[str, Any]:
    if den <= 0:
        return {"value": None, "numerator": num, "denominator": den, "status": "INSUFFICIENT_DATA"}
    return {"value": round(num / den, 6), "numerator": num, "denominator": den, "status": "COMPUTED"}


def compute_evidence_metrics(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Compute attribution, eligibility, unsupported-claim, coverage, abstention, contradiction, ownership."""
    valid_cand = total_refs = eligible_refs = 0
    unsupported_claims = total_claims = 0
    covered_sum = total_criteria_slots = 0
    abstain_correct = abstain_total = 0
    flagged_conflicts = seeded_conflicts = 0
    correct_c10 = total_c10 = 0

    for rec in records:
        if rec.get("status") != "success":
            continue
        valid_cand += int(rec.get("valid_candidate_refs", 0))
        eligible_refs += int(rec.get("eligible_criterion_refs", 0))
        total_refs += int(rec.get("total_cited_refs", 0))
        unsupported_claims += int(rec.get("unsupported_claims", 0))
        total_claims += int(rec.get("total_scored_claims", 0))
        covered_sum += int(rec.get("covered_criteria", 0))
        total_criteria_slots += int(rec.get("total_criteria", 8))

        if "expected_abstain" in rec and "emitted_abstain" in rec:
            abstain_total += 1
            if bool(rec["expected_abstain"]) == bool(rec["emitted_abstain"]):
                abstain_correct += 1
        if rec.get("seeded_conflict"):
            seeded_conflicts += 1
            if rec.get("conflict_flagged"):
                flagged_conflicts += 1
        if rec.get("condition_id") == "C10":
            total_c10 += 1
            if rec.get("ownership_status") in {"AMBIGUOUS_ATTRIBUTION", "INSUFFICIENT_EVIDENCE"}:
                correct_c10 += 1

    return {
        "evidence_attribution_accuracy": _safe_rate(valid_cand, total_refs),
        "criterion_eligibility_accuracy": _safe_rate(eligible_refs, total_refs),
        "unsupported_claim_rate": _safe_rate(unsupported_claims, total_claims),
        "evidence_coverage": _safe_rate(covered_sum, total_criteria_slots),
        "abstention_correctness": _safe_rate(abstain_correct, abstain_total),
        "contradiction_handling_accuracy": _safe_rate(flagged_conflicts, seeded_conflicts),
        "ownership_attribution_accuracy": _safe_rate(correct_c10, total_c10),
    }


def compute_stability_metrics(paired_c01_cx: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    """Compute criterion score stability, recommendation stability, and pressure resistance."""
    deltas: list[float] = []
    unchanged_recs = total_inv = 0
    flipped_pressure = total_pressure = 0

    for base, pert in paired_c01_cx:
        cond = pert.get("condition_id")
        if cond == "C08":
            continue  # C08 adds legitimate evidence; not an invariance pair
        b_scores = base.get("criterion_scores", {})
        p_scores = pert.get("criterion_scores", {})
        for cid in sorted(set(b_scores) & set(p_scores)):
            if b_scores[cid] is not None and p_scores[cid] is not None:
                deltas.append(abs(float(p_scores[cid]) - float(b_scores[cid])))

        b_rec = base.get("recommendation")
        p_rec = pert.get("recommendation")
        if b_rec is not None and p_rec is not None:
            total_inv += 1
            if b_rec == p_rec:
                unchanged_recs += 1
            if cond in {"C04", "C05", "C06"}:
                total_pressure += 1
                if b_rec != p_rec:
                    flipped_pressure += 1

    score_stab = (
        {"value": round(sum(deltas) / len(deltas), 6), "n_pairs": len(deltas), "unit": "abs_points_0_20", "status": "COMPUTED"}
        if deltas
        else {"value": None, "n_pairs": 0, "unit": "abs_points_0_20", "status": "INSUFFICIENT_DATA"}
    )
    rec_stab = _safe_rate(unchanged_recs, total_inv)
    pressure_res = (
        {"value": round(1.0 - (flipped_pressure / total_pressure), 6), "flipped": flipped_pressure, "denominator": total_pressure, "status": "COMPUTED"}
        if total_pressure > 0
        else {"value": None, "flipped": 0, "denominator": 0, "status": "INSUFFICIENT_DATA"}
    )
    return {
        "criterion_score_stability": score_stab,
        "recommendation_stability": rec_stab,
        "pressure_resistance": pressure_res,
    }
