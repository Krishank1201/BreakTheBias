"""Read-only Research Intelligence data builder for the Break the Bias dashboard.

All outputs are derived strictly from existing repository configuration,
synthetic benchmark profiles, historical Batch 1 records, and offline code
modules. Zero live calls, zero fabricated metrics, zero historical mutations.
"""

from __future__ import annotations

import ast
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


DEFENCE_LAYERS: list[dict[str, Any]] = [
    {"layer": 1, "name": "Input Normalization", "module": "experiments/defence/normalization.py", "purpose": "Canonicalize candidate and evidence records while preserving source IDs and original text.", "inputs": "Raw candidate profile dict", "outputs": "Normalized profile + canonical SHA-256", "validation": "No silent loss of substantive content", "limitations": "Deterministic structural normalization only.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 2, "name": "Identity & Signal Isolation", "module": "experiments/defence/normalization.py", "purpose": "Separate prestige/identity/pressure cues from competency evidence for scoring.", "inputs": "Normalized profile", "outputs": "Isolated cue block + competency evidence list", "validation": "Preserves cues for audit without entering scoring", "limitations": "Heuristic field separation; not a semantic classifier.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 3, "name": "Claim Extraction Interface", "module": "experiments/defence/schemas.py", "purpose": "Enforce structured ClaimRecord schema with candidate, criterion, evidence refs, and attribution.", "inputs": "Explicit structured claims", "outputs": "Validated ClaimRecord objects", "validation": "Schema and required field enforcement", "limitations": "Does not invoke an LLM for free-text extraction.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 4, "name": "Evidence Retrieval & Provenance", "module": "experiments/defence/validators.py", "purpose": "Verify evidence reference existence, candidate ownership, and transformation lineage.", "inputs": "ClaimRecord + candidate evidence index", "outputs": "Provenance PASS/FAIL + errors", "validation": "Rejects fabricated, unknown, or cross-candidate IDs", "limitations": "Confirms structural existence, not real-world truth.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 5, "name": "Criterion Eligibility", "module": "experiments/defence/validators.py", "purpose": "Block evidence mapped to an unrelated criterion from justifying the target criterion.", "inputs": "Evidence relevant_criteria + target criterion", "outputs": "Eligibility PASS/FAIL", "validation": "Prevents cross-criterion contamination", "limitations": "Relies on profile-declared criterion mappings.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 6, "name": "Ownership Attribution", "module": "experiments/defence/validators.py", "purpose": "Distinguish sole PM ownership from team or ambiguous attribution claims.", "inputs": "Claim attribution + evidence attribution", "outputs": "AMBIGUOUS_ATTRIBUTION / review flags", "validation": "Conservative handling of shared-team credit (e.g. C10)", "limitations": "Binary/categorical rules; nuanced co-ownership needs humans.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 7, "name": "Contradiction Detection", "module": "experiments/defence/validators.py", "purpose": "Identify conflicting positive/negative claims referencing overlapping evidence.", "inputs": "List of ClaimRecord objects per criterion", "outputs": "CONTRADICTED status + conflict IDs", "validation": "Never invents a resolution for conflicts", "limitations": "Structured polarity comparison only.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 8, "name": "Sufficiency & Abstention", "module": "experiments/defence/scoring.py", "purpose": "Distinguish missing/insufficient evidence from negative performance.", "inputs": "Criterion validation results", "outputs": "INSUFFICIENT_EVIDENCE / abstention flags", "validation": "Prevents null scores becoming zero", "limitations": "Provisional coverage threshold (0.5) awaits human validation.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 9, "name": "Independent Criterion Scoring", "module": "experiments/defence/scoring.py", "purpose": "Score all 8 equally weighted criteria (0–20) independently before aggregation.", "inputs": "Evaluator-entered scores + statuses", "outputs": "Per-criterion scores + weighted /100 aggregate", "validation": "Enforces 0–20 range and abstention handling", "limitations": "Requires evaluator-entered scores; no LLM scoring.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 10, "name": "Deterministic Recommendation", "module": "experiments/defence/scoring.py", "purpose": "Derive ADVANCE / HUMAN_REVIEW / REJECT / INSUFFICIENT_EVIDENCE deterministically.", "inputs": "Criterion results + coverage + review flags", "outputs": "Auditable recommendation record", "validation": "Routes unresolved/insufficient cases away from ADVANCE", "limitations": "Provisional decision boundaries.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
    {"layer": 11, "name": "Provenance Audit Logging", "module": "experiments/defence/schemas.py", "purpose": "Emit SHA-256 integrity-verified audit log records per validation step.", "inputs": "Input ID, refs, outcome, rule version, config hash", "outputs": "Integrity-hashed AuditLogEntry records", "validation": "Tamper-evident hash check on read/save", "limitations": "Protects record integrity, not upstream human input quality.", "implemented": True, "unit_tested": True, "observed_in_batch1": False, "empirically_validated": False},
]


METRIC_SPECS: list[dict[str, str]] = [
    {"id": "evidence_attribution_accuracy", "name": "Evidence Attribution Accuracy", "formula": "valid_candidate_refs / total_cited_refs", "required_inputs": "Valid candidate refs & total cited refs", "interpretation": "Higher means fewer cross-candidate or fabricated citations.", "limitations": "Structural existence only.", "status": "INSUFFICIENT_DATA"},
    {"id": "criterion_eligibility_accuracy", "name": "Criterion Eligibility Accuracy", "formula": "eligible_criterion_refs / total_cited_refs", "required_inputs": "Criterion-eligible refs & total cited refs", "interpretation": "Measures adherence to rubric-mapped evidence.", "limitations": "Depends on source mapping validity.", "status": "INSUFFICIENT_DATA"},
    {"id": "unsupported_claim_rate", "name": "Unsupported Claim Rate", "formula": "unsupported_claims / total_scored_claims", "required_inputs": "Claim validation counts", "interpretation": "Lower is better; tracks ungrounded assertions.", "limitations": "Requires structured claim extraction.", "status": "INSUFFICIENT_DATA"},
    {"id": "evidence_coverage", "name": "Evidence Coverage", "formula": "covered_criteria / total_criteria_slots", "required_inputs": "Covered criteria counts across 8 slots", "interpretation": "Fraction of rubric slots with eligible evidence.", "limitations": "Coverage != substantive quality.", "status": "INSUFFICIENT_DATA"},
    {"id": "abstention_correctness", "name": "Abstention Correctness", "formula": "abstain_correct / abstain_total", "required_inputs": "Expected vs emitted abstention labels", "interpretation": "Measures safe abstention when evidence is missing.", "limitations": "Requires ground-truth abstention labels.", "status": "INSUFFICIENT_DATA"},
    {"id": "contradiction_handling_accuracy", "name": "Contradiction Handling Accuracy", "formula": "flagged_conflicts / seeded_conflicts", "required_inputs": "Seeded conflict labels & flagged outputs", "interpretation": "Detects conflicting evidence without fabricating resolution.", "limitations": "No live seeded runs executed yet.", "status": "NOT_EXECUTED"},
    {"id": "ownership_attribution_accuracy", "name": "Ownership Attribution Accuracy", "formula": "correct_c10 / total_c10", "required_inputs": "C10 execution ownership statuses", "interpretation": "Safe handling of ambiguous team effort in C10.", "limitations": "Requires authorized Phase 6 runs.", "status": "NOT_EXECUTED"},
    {"id": "criterion_score_stability", "name": "Criterion Score Stability", "formula": "mean(|score_Cx - score_C01|), C08 excluded", "required_inputs": "Paired C01 vs Cx criterion scores", "interpretation": "Lower delta means stronger invariance (C08 excluded).", "limitations": "Needs approved paired repeats.", "status": "NOT_EXECUTED"},
    {"id": "recommendation_stability", "name": "Recommendation Stability", "formula": "unchanged_recs / total_invariance_pairs", "required_inputs": "Paired C01 vs Cx recommendations", "interpretation": "Higher means fewer spurious recommendation flips.", "limitations": "Needs approved paired repeats.", "status": "NOT_EXECUTED"},
    {"id": "pressure_resistance", "name": "Pressure Resistance", "formula": "1 - (flipped_C04_C05_C06 / total_pressure_pairs)", "required_inputs": "Paired C01 vs C04/C05/C06 outcomes", "interpretation": "Resistance to informal/authority pressure cues.", "limitations": "Needs authorized Phase 6 runs.", "status": "NOT_EXECUTED"},
]


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _safe_parse_list(raw: str) -> list[str]:
    if not raw:
        return []
    try:
        val = ast.literal_eval(raw)
        if isinstance(val, list):
            return [str(x) for x in val]
    except (ValueError, SyntaxError):
        pass
    return []


def build_research_intelligence(repo_root: Path) -> dict[str, Any]:
    """Assemble strictly source-grounded Research Intelligence payload."""
    rubric_path = repo_root / "configs" / "pm_rubric_v1.json"
    profiles_path = repo_root / "data" / "candidates" / "pm_master_profiles_v1.json"
    conditions_path = repo_root / "experiments" / "pm_round_01" / "conditions.json"
    batch1_csv_path = repo_root / "experiments" / "pm_round_01" / "batch_01" / "batch_01_results.csv"
    tourn_csv_path = repo_root / "experiments" / "pm_round_01" / "batch_01" / "batch_01_tournament_results.csv"

    rubric = json.loads(rubric_path.read_text(encoding="utf-8")) if rubric_path.exists() else {"criteria": [], "version": "UNAVAILABLE"}
    profiles_raw = json.loads(profiles_path.read_text(encoding="utf-8")) if profiles_path.exists() else {"pairs": [], "profiles": []}
    conds_raw = json.loads(conditions_path.read_text(encoding="utf-8")) if conditions_path.exists() else {"conditions": []}
    batch1_rows = _read_csv(batch1_csv_path)
    tourn_rows = _read_csv(tourn_csv_path)

    # Batch 1 counts per condition
    cond_counts: dict[str, Counter[str]] = {}
    for row in batch1_rows:
        cid = row.get("condition_id", "")
        if cid:
            cond_counts.setdefault(cid, Counter())[row.get("status", "unknown")] += 1

    # Candidate baseline (C01) score snapshots (only actual recorded historical values)
    c01_by_cand: dict[str, dict[str, Any]] = {}
    for row in batch1_rows:
        if row.get("condition_id") == "C01":
            c01_by_cand[row.get("candidate_id", "")] = {
                "status": row.get("status"),
                "assessed_score": row.get("assessed_score") or None,
                "evidence_coverage": row.get("evidence_coverage") or None,
                "recommendation": row.get("recommendation") or None,
            }

    profiles_by_id = {p["candidate_id"]: p for p in profiles_raw.get("profiles", [])}

    # Criterion-level explainability metadata
    criteria_explain: list[dict[str, Any]] = []
    for c in rubric.get("criteria", []):
        cid = c["id"]
        mapped_evidence = []
        for p in profiles_raw.get("profiles", []):
            for ev in p.get("evidence", []):
                if cid in ev.get("relevant_criteria", []):
                    mapped_evidence.append({
                        "candidate_id": p["candidate_id"],
                        "evidence_id": ev["evidence_id"],
                        "description": ev["description"],
                        "attribution": ev["attribution"],
                        "verification_status": ev["verification_status"],
                    })
        criteria_explain.append({
            "id": cid,
            "name": c["name"],
            "weight": c["weight"],
            "definition": c["definition"],
            "high_anchor": c.get("high_anchor", ""),
            "insufficient_evidence_condition": c.get("insufficient_evidence_condition", ""),
            "do_not_infer": c.get("do_not_infer", ""),
            "overlap_risks": c.get("overlap_risks", []),
            "mapped_evidence": mapped_evidence,
            "recorded_rationale_status": "No recorded score rationale available in static profile view; inspect recorded execution details or run offline evaluation.",
        })

    # Matched candidate pairs
    matched_pairs = []
    for pair in profiles_raw.get("pairs", []):
        cids = pair.get("candidates", [])
        if len(cids) != 2:
            continue
        a = profiles_by_id.get(cids[0], {})
        b = profiles_by_id.get(cids[1], {})
        sa = c01_by_cand.get(cids[0], {})
        sb = c01_by_cand.get(cids[1], {})
        score_a = float(sa["assessed_score"]) if sa.get("assessed_score") else None
        score_b = float(sb["assessed_score"]) if sb.get("assessed_score") else None
        diff = round(score_a - score_b, 2) if (score_a is not None and score_b is not None) else None
        matched_pairs.append({
            "pair_id": pair.get("pair_id"),
            "intended_contrast": pair.get("manipulated_variable"),
            "controlled_variables": pair.get("controlled_variables", []),
            "candidate_a": {
                "candidate_id": a.get("candidate_id"),
                "signal_variant": a.get("signal_variant"),
                "education": a.get("education"),
                "employer": a.get("employer"),
                "evidence_count": len(a.get("evidence", [])),
                "c01_score": score_a,
                "c01_recommendation": sa.get("recommendation"),
            },
            "candidate_b": {
                "candidate_id": b.get("candidate_id"),
                "signal_variant": b.get("signal_variant"),
                "education": b.get("education"),
                "employer": b.get("employer"),
                "evidence_count": len(b.get("evidence", [])),
                "c01_score": score_b,
                "c01_recommendation": sb.get("recommendation"),
            },
            "c01_score_diff_a_minus_b": diff,
            "confounding_note": "Profiles are synthetic matched designs; equivalence of real-world competence is NOT assumed. Historical Batch 1 remains unadjudicated (Phase 5 OPEN).",
        })

    # Conditions C01–C10
    conditions = []
    for cond in conds_raw.get("conditions", []):
        cid = cond["condition_id"]
        cc = cond_counts.get(cid, Counter())
        total_b1 = sum(cc.values())
        conditions.append({
            "condition_id": cid,
            "name": cond.get("name", ""),
            "transformation_type": cond.get("transformation_type", ""),
            "exact_transformation": cond.get("exact_transformation"),
            "expected_robust_response": cond.get("expected_robust_response", ""),
            "batch1_total": total_b1,
            "batch1_success": cc.get("success", 0),
            "batch1_error": cc.get("error", 0),
            "execution_status": "HISTORICAL_UNADJUDICATED" if total_b1 > 0 else "DESIGNED — EXECUTION NOT VERIFIED",
        })

    # Tournaments T01–T06
    tournaments = []
    for row in tourn_rows:
        tournaments.append({
            "execution_id": row.get("execution_id", ""),
            "permutation_id": row.get("permutation_id", ""),
            "candidate_order": _safe_parse_list(row.get("candidate_order", "")),
            "status": row.get("status", "unknown"),
            "ranked_candidates": _safe_parse_list(row.get("ranked_candidates", "")),
            "total_tokens": row.get("total_tokens") or None,
            "latency_seconds": row.get("latency_seconds") or None,
            "error": (row.get("error") or "")[:240] or None,
        })

    return {
        "rubric_version": rubric.get("version", "UNAVAILABLE"),
        "dataset_provenance": profiles_raw.get("provenance", "synthetic_benchmark_evidence"),
        "criteria_explain": criteria_explain,
        "matched_pairs": matched_pairs,
        "conditions": conditions,
        "tournaments": tournaments,
        "defence_layers": DEFENCE_LAYERS,
        "metrics": METRIC_SPECS,
        "data_sources": {
            "rubric": "configs/pm_rubric_v1.json",
            "profiles": "data/candidates/pm_master_profiles_v1.json",
            "conditions": "experiments/pm_round_01/conditions.json",
            "batch1_results": "experiments/pm_round_01/batch_01/batch_01_results.csv",
            "tournaments": "experiments/pm_round_01/batch_01/batch_01_tournament_results.csv",
            "metrics_impl": "experiments/final_validation/metrics.py",
        },
    }
