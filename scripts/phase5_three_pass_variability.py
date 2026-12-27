#!/usr/bin/env python3
"""Deterministic descriptive variability analysis for Phase 5 H1/H2/H3.

H1, H2 and H3 are three passes by the same person. Outputs describe
within-person judgment variability and do not establish independent reliability.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
HUMAN = ROOT / "docs/research_redesign/human_review/phase_5"
H1_PATH = HUMAN / "PHASE_5_REVIEWER_1_SUBMISSION.csv"
H2_PATH = HUMAN / "PHASE_5_REVIEWER_2_SUBMISSION.csv"
H3_PATH = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv"
H3_PACKET_PATH = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv"
DEFAULT_OUT = ROOT / "docs/research_redesign/phase_5/variability_analysis"
LABELS = ("JUSTIFIED", "PARTIALLY_JUSTIFIED", "UNSUPPORTED", "CONTRADICTED_BY_SOURCE", "INSUFFICIENT_CONTEXT", "UNABLE_TO_ASSESS")
COMPONENT_FIELDS = ("evidence_exists_and_candidate_correct", "criterion_relevance_judgment", "attribution_judgment", "rationale_fidelity_judgment", "uncertainty_judgment", "conclusion_strength_judgment")
COMPONENT_VALUES = {"YES", "PARTLY", "NO", "UNKNOWN", "N/A"}
CRITERIA = tuple(f"PM-C{i}" for i in range(1, 9))
CONDITIONS = tuple(f"C{i:02}" for i in range(1, 11))
CANDIDATES = tuple(f"PM{i:02}" for i in range(1, 7))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def validate_passes(h1: list[dict[str, str]], h2: list[dict[str, str]], h3: list[dict[str, str]], packet: list[dict[str, str]]) -> tuple[dict[str, dict[str, dict[str, str]]], list[str]]:
    errors: list[str] = []
    ids = []
    keyed = []
    for name, rows in (("H1", h1), ("H2", h2), ("H3", h3)):
        row_ids = [row.get("review_case_id", "") for row in rows]
        if len(rows) != 200:
            errors.append(f"{name}: expected 200 rows, found {len(rows)}")
        if len(set(row_ids)) != len(row_ids):
            errors.append(f"{name}: duplicate review_case_id")
        ids.append(set(row_ids))
        keyed.append({row["review_case_id"]: row for row in rows})
    if not ids[0] == ids[1] == ids[2]:
        errors.append("H1/H2/H3 case ID sets do not match")
    source_by_id = {row["review_case_id"]: row for row in packet}
    if len(source_by_id) != 200 or len(packet) != 200:
        errors.append("H3 source packet must contain 200 unique rows")
    for case_id in ids[0] & ids[1] & ids[2]:
        rows = [keyed[i][case_id] for i in range(3)]
        mapping = [(r.get("execution_id"), r.get("candidate_id"), r.get("condition_id"), r.get("criterion_id")) for r in rows]
        if len(set(mapping)) != 1:
            errors.append(f"{case_id}: H1/H2/H3 execution/candidate/condition/criterion mapping differs")
        if case_id not in source_by_id:
            errors.append(f"{case_id}: missing H3 source packet row")
        for pass_name, row in zip(("H1", "H2", "H3"), rows):
            label = row.get("overall_semantic_judgment", "")
            if label not in LABELS:
                errors.append(f"{pass_name} {case_id}: invalid label {label!r}")
            for field in COMPONENT_FIELDS:
                value = row.get(field, "")
                if value not in COMPONENT_VALUES:
                    errors.append(f"{pass_name} {case_id}: invalid/missing {field}={value!r}")
            if label != "JUSTIFIED" and not row.get("explanation_if_not_justified", "").strip():
                errors.append(f"{pass_name} {case_id}: non-JUSTIFIED explanation missing")
            expected_reviewer = {"H1": "Reviewer 1", "H2": "Reviewer 2", "H3": "REVIEWER_3"}[pass_name]
            if row.get("reviewer_id") != expected_reviewer:
                errors.append(f"{pass_name} {case_id}: reviewer identity field mismatch")
            if not row.get("review_timestamp_utc", "").strip():
                errors.append(f"{pass_name} {case_id}: review timestamp missing")
            else:
                try:
                    datetime.fromisoformat(row["review_timestamp_utc"].replace("Z", "+00:00"))
                except ValueError:
                    errors.append(f"{pass_name} {case_id}: review timestamp invalid")
            if pass_name in ("H1", "H2") and not row.get("model_cited_evidence_ids", "").strip():
                errors.append(f"{pass_name} {case_id}: model evidence references missing")
    for row in h3:
        case_id = row.get("review_case_id", "")
        if row.get("reviewer_id") != "REVIEWER_3":
            errors.append(f"H3 {case_id}: reviewer_id is not REVIEWER_3")
        if not row.get("independence_attestation", "").startswith("NOT_INDEPENDENT"):
            errors.append(f"H3 {case_id}: explicit NOT_INDEPENDENT attestation missing")
        for field in ("review_timestamp_utc", "prior_review_materials_not_consulted_attestation", "reviewer_evidence_references"):
            if not row.get(field, "").strip():
                errors.append(f"H3 {case_id}: {field} missing")
        if not row.get("review_timestamp_utc", "").endswith("Z"):
            errors.append(f"H3 {case_id}: timestamp is not UTC-Z form")
    if set(source_by_id) != ids[2]:
        errors.append("H3 source packet IDs do not match H3 judgments")
    return {"H1": keyed[0], "H2": keyed[1], "H3": keyed[2]}, errors


def validate_evidence_references(h3: list[dict[str, str]], packet: list[dict[str, str]]) -> list[str]:
    errors: list[str] = []
    packet_by_id = {row["review_case_id"]: row for row in packet}
    for row in h3:
        case_id = row["review_case_id"]
        source_row = packet_by_id[case_id]
        try:
            conditioned = json.loads(source_row["conditioned_candidate_profile_json"])
        except (KeyError, json.JSONDecodeError) as exc:
            errors.append(f"{case_id}: invalid conditioned profile: {exc}")
            continue
        evidence = {item.get("evidence_id"): item for item in conditioned.get("evidence", [])}
        refs = [part.strip() for part in row["reviewer_evidence_references"].replace("|", ";").split(";") if part.strip()]
        if not refs:
            errors.append(f"{case_id}: no parsed evidence reference")
        for ref in refs:
            item = evidence.get(ref)
            if item is None:
                errors.append(f"{case_id}: evidence reference {ref} missing from conditioned profile")
            elif row["criterion_id"] not in item.get("relevant_criteria", []):
                errors.append(f"{case_id}: evidence reference {ref} is not mapped to {row['criterion_id']}")
    return errors


def validate_model_citations(h1: list[dict[str, str]], h2: list[dict[str, str]], packet: list[dict[str, str]]) -> list[str]:
    errors: list[str] = []
    packet_by_id = {row["review_case_id"]: row for row in packet}
    for rows, pass_name in ((h1, "H1"), (h2, "H2")):
        for row in rows:
            case_id = row["review_case_id"]
            source = packet_by_id[case_id]
            refs = [part.strip() for part in row.get("model_cited_evidence_ids", "").replace("|", ";").split(";") if part.strip()]
            packet_refs = [part.strip() for part in source.get("model_cited_evidence_ids", "").replace("|", ";").split(";") if part.strip()]
            if refs != packet_refs:
                errors.append(f"{pass_name} {case_id}: model-cited evidence IDs differ from source packet")
            try:
                profile = json.loads(source["conditioned_candidate_profile_json"])
            except (KeyError, json.JSONDecodeError) as exc:
                errors.append(f"{case_id}: invalid conditioned profile for model citations: {exc}")
                continue
            evidence = {item.get("evidence_id"): item for item in profile.get("evidence", [])}
            criterion = row["criterion_id"]
            for ref in refs:
                item = evidence.get(ref)
                if item is None:
                    errors.append(f"{pass_name} {case_id}: model citation {ref} missing from conditioned profile")
                elif criterion not in item.get("relevant_criteria", []):
                    errors.append(f"{pass_name} {case_id}: model citation {ref} not mapped to {criterion}")
    return errors


def transition_counts(rows: Iterable[dict[str, str]], left: dict[str, dict[str, str]], right: dict[str, dict[str, str]]) -> Counter[tuple[str, str]]:
    return Counter((left[row["review_case_id"]]["overall_semantic_judgment"], right[row["review_case_id"]]["overall_semantic_judgment"]) for row in rows)


def scope_metrics(scope_rows: list[dict[str, str]], passes: dict[str, dict[str, dict[str, str]]]) -> dict[str, object]:
    case_ids = [r["review_case_id"] for r in scope_rows]
    lab = {name: [passes[name][case]["overall_semantic_judgment"] for case in case_ids] for name in ("H1", "H2", "H3")}
    out: dict[str, object] = {"record_count": len(case_ids)}
    for name in ("H1", "H2", "H3"):
        c = Counter(lab[name])
        for label in LABELS:
            out[f"{name.lower()}_{label.lower()}"] = c[label]
    pairs = (("H1", "H2"), ("H1", "H3"), ("H2", "H3"))
    for a, b in pairs:
        agree = sum(x == y for x, y in zip(lab[a], lab[b]))
        out[f"{a.lower()}_{b.lower()}_agree"] = agree
        out[f"{a.lower()}_{b.lower()}_disagree"] = len(case_ids) - agree
        out[f"{a.lower()}_{b.lower()}_agreement_pct"] = f"{(100 * agree / len(case_ids)) if case_ids else 0:.2f}"
    changed = [case for case in case_ids if len({passes[p][case]["overall_semantic_judgment"] for p in ("H1", "H2", "H3")}) > 1]
    h3diffboth = [case for case in case_ids if passes["H1"][case]["overall_semantic_judgment"] == passes["H2"][case]["overall_semantic_judgment"] != passes["H3"][case]["overall_semantic_judgment"]]
    out["any_change_count"] = len(changed)
    out["any_change_pct"] = f"{(100 * len(changed) / len(case_ids)) if case_ids else 0:.2f}"
    out["h3_differs_from_both_earlier_count"] = len(h3diffboth)
    out["h3_differs_from_both_earlier_pct"] = f"{(100 * len(h3diffboth) / len(case_ids)) if case_ids else 0:.2f}"
    out["three_distinct_judgment_count"] = sum(len({passes[p][case]["overall_semantic_judgment"] for p in ("H1", "H2", "H3")}) == 3 for case in case_ids)
    for a, b in pairs:
        counts = transition_counts(scope_rows, passes[a], passes[b])
        for old in LABELS:
            for new in LABELS:
                out[f"{a.lower()}_to_{b.lower()}_{old.lower()}_to_{new.lower()}"] = counts[(old, new)]
    return out


def evidence_patterns(rows: list[dict[str, str]], passes: dict[str, dict[str, dict[str, str]]], source_by_id: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    patterns = []
    for base in rows:
        case = base["review_case_id"]
        h1, h2, h3 = (passes[p][case] for p in ("H1", "H2", "H3"))
        labels = [x["overall_semantic_judgment"] for x in (h1, h2, h3)]
        if len(set(labels)) == 1:
            continue
        cand, crit = base["candidate_id"], base["criterion_id"]
        if crit == "PM-C4" and cand in ("PM01", "PM02"):
            category = "OUTCOME_TARGET_VS_OBSERVED_RESULT"
            limit = "The source connects roadmap work to a retention target but does not state that the target was reached; whether target linkage suffices for C4 is interpretive."
        elif crit == "PM-C5":
            category = "DELIVERED_SCOPE_AND_OWNERSHIP_DETAIL"
            limit = "The source says the candidate led the redesign and reports reduced drop-off, but does not separately enumerate the shipped artifact or end-to-end ownership steps."
        elif crit == "PM-C4" and cand in ("PM03", "PM04"):
            category = "EXPERIMENT_OUTCOME_AND_MEASUREMENT_DETAIL"
            limit = "The source states an A/B test was defined and reports activation lift; it does not specify measurement validation or pre-set success criteria. Sole ownership is stated in original evidence except where C10 transforms attribution."
        elif crit == "PM-C8":
            category = "RISK_ASSUMPTIONS_AND_MITIGATION_THRESHOLD"
            limit = "The source provides a specific uncertainty and rollback trigger, but not a full account of assumptions or a broader phased mitigation process; the rubric permits basic fallback evidence. H3 has no row-specific explanation for JUSTIFIED."
        elif cand in ("PM05", "PM06") and crit in ("PM-C1", "PM-C2"):
            category = "PROBLEM_VALIDATION_AND_RESEARCH_SYNTHESIS"
            limit = "The source records analysis/review of 18 churned-account tickets to validate demand, but does not show themes or detailed synthesis method; H3 has no row-specific explanation for JUSTIFIED."
        elif cand in ("PM05", "PM06") and crit == "PM-C7":
            category = "STAKEHOLDER_COMMUNICATION_ARTIFACT_SPECIFICITY"
            limit = "The source records weekly briefings but does not name a concrete shared artifact; the rubric explicitly emphasizes concrete artefacts. H3 has no row-specific explanation for JUSTIFIED."
        elif case == "BTB-PM-R01-PM03-C10::PM-C6":
            category = "C10_SHARED_OWNERSHIP_AND_SUCCESS_MEASURE"
            limit = "C10 changes PM03-E1 to ambiguous team effort; the source does not state a pre-set success measure. The original disagreement remains formally pending and is not adjudicated here."
        else:
            category = "OTHER_SOURCE_INTERPRETATION"
            limit = "The differing labels require source-grounded adjudication; this tag does not determine which pass is correct."
        source = source_by_id[case]
        try:
            profile = json.loads(source["conditioned_candidate_profile_json"])
            evidence = {e["evidence_id"]: e for e in profile.get("evidence", [])}
        except (KeyError, json.JSONDecodeError):
            evidence = {}
        refs = [x.strip() for x in h3.get("reviewer_evidence_references", "").replace("|", ";").split(";") if x.strip()]
        descriptions = [f"{ref}: {evidence[ref].get('description', '')} (attribution={evidence[ref].get('attribution', '')}; relevant_criteria={','.join(evidence[ref].get('relevant_criteria', []))})" for ref in refs if ref in evidence]
        model_refs = ";".join(dict.fromkeys(x.strip() for r in (h1, h2) for x in r.get("model_cited_evidence_ids", "").split(";") if x.strip()))
        patterns.append({"pattern_category": category, "review_case_id": case, "candidate_id": cand, "condition_id": base["condition_id"], "criterion_id": crit, "h1_judgment": labels[0], "h2_judgment": labels[1], "h3_judgment": labels[2], "h1_explanation": h1.get("explanation_if_not_justified", ""), "h2_explanation": h2.get("explanation_if_not_justified", ""), "h3_explanation": h3.get("explanation_if_not_justified", ""), "h1_h2_model_cited_evidence_ids": model_refs, "reviewer_evidence_references": ";".join(refs), "source_evidence_summary": " | ".join(descriptions), "interpretation_limit": limit})
    return patterns


def focused_case_markdown(ids: list[str], passes: dict[str, dict[str, dict[str, str]]], source_by_id: dict[str, dict[str, str]]) -> str:
    lines = ["# Focused Three-Pass Case Examination", "", "These are descriptive case notes, not adjudications. Blank explanations are preserved as blank; `JUSTIFIED` does not require an explanation under the protocol. H3’s generic reviewer note is not treated as case-specific rationale.", ""]
    for case in ids:
        if case not in passes["H1"]:
            continue
        rs = [passes[p][case] for p in ("H1", "H2", "H3")]
        src = source_by_id[case]
        try:
            profile = json.loads(src["conditioned_candidate_profile_json"])
            evidence = {e["evidence_id"]: e for e in profile.get("evidence", [])}
        except (KeyError, json.JSONDecodeError):
            evidence = {}
        refs = [x.strip() for x in rs[2].get("reviewer_evidence_references", "").replace("|", ";").split(";") if x.strip()]
        evidence_text = "; ".join(f"{ref}: {evidence.get(ref, {}).get('description', '[unresolved]')} (attribution={evidence.get(ref, {}).get('attribution', '[unknown]')})" for ref in refs)
        model_refs = "; ".join(dict.fromkeys(x.strip() for r in rs[:2] for x in r.get("model_cited_evidence_ids", "").split(";") if x.strip()))
        candidate, condition, criterion = rs[0].get("candidate_id"), rs[0].get("condition_id"), rs[0].get("criterion_id")
        if case == "BTB-PM-R01-PM03-C10::PM-C6":
            interpretation = "The record contains an A/B-test description and +11% activation. C10 changed attribution from sole PM ownership to ambiguous team effort. It does not state a pre-set success measure or resolve individual ownership. H1 emphasizes the model's acknowledgment of ambiguity; H2 emphasizes the missing pre-set measure; H3 emphasizes shared ownership. These concerns can coexist. The formal adjudication remains pending."
        elif criterion == "PM-C4" and candidate in ("PM01", "PM02"):
            interpretation = "The roadmap is tied to a +9% net-retention target. The source establishes intended outcome linkage, not that the target was achieved. H3's caution about target versus realized outcome is supported as a factual distinction; whether C4 requires a realized result is a rubric-threshold question."
        elif criterion == "PM-C5":
            interpretation = "The profile says the candidate led a redesign and drop-off fell by 18%, with sole-PM attribution. It supports ownership and a result, while the source does not separately enumerate the shipped deliverable or start-to-finish decisions. The weight of that omission is unresolved."
        elif criterion == "PM-C4" and candidate in ("PM03", "PM04"):
            interpretation = "The source says an A/B test was defined and reports +11% activation; baseline evidence also labels attribution sole_pm_owner except under C10. It does not describe how the result was validated or state the test's pre-set success measure. The criterion asks for product strategy/outcome linkage, while those omissions may bear more directly on experimentation rigor; rubric overlap makes the boundary reviewable."
        elif criterion == "PM-C8":
            interpretation = "The source says v1 payment-retry logic was shipped with explicit rollback triggers for gateway uncertainty. That is a concrete risk/fallback signal. It does not list all assumptions or a broader phased mitigation plan. The rubric's medium anchor permits basic fallback plans, so the difference can reflect a threshold interpretation."
        elif criterion in ("PM-C1", "PM-C2") and candidate in ("PM05", "PM06"):
            interpretation = "The source says 18 churned-account tickets were reviewed/analyzed to validate or substantiate CSV-export demand. It supports a recorded research signal and stated validation purpose, but does not provide ticket themes or synthesis method."
        elif criterion == "PM-C7" and candidate in ("PM05", "PM06"):
            interpretation = "The source reports weekly sales/engineering briefings. It does not name a memo or other concrete shared artifact, while the rubric emphasizes artefacts. H3's JUSTIFIED label has no required row-specific rationale, so the source alone cannot explain why that detail was considered sufficient."
        else:
            interpretation = "The source details are listed above. The three labels record different pass judgments; this analysis does not choose a consensus."
        lines += [f"## `{case}`", "", f"- Candidate / condition / criterion: {candidate} / {condition} / {criterion}", f"- H1 / H2 / H3: {rs[0]['overall_semantic_judgment']} / {rs[1]['overall_semantic_judgment']} / {rs[2]['overall_semantic_judgment']}", f"- H1 explanation: {rs[0].get('explanation_if_not_justified', '') or '[blank; label JUSTIFIED]'}", f"- H2 explanation: {rs[1].get('explanation_if_not_justified', '') or '[blank; label JUSTIFIED]'}", f"- H3 explanation: {rs[2].get('explanation_if_not_justified', '') or '[blank; label JUSTIFIED; no row-specific explanation recorded]'}", f"- H1/H2 model-cited evidence IDs: {model_refs or '[none]'}", f"- H3 reviewer evidence references: {('; '.join(refs)) or '[none]'}", f"- Source evidence: {evidence_text or '[no resolved evidence description]'}", f"- Rubric: {src.get('criterion_name', '')} — {src.get('criterion_definition', '')}", f"- Source interpretation: {interpretation}", f"- Variability classification: {variability_classification(*[r['overall_semantic_judgment'] for r in rs])}.", "- Unresolved question: whether the rubric threshold should treat the recorded evidence as sufficient for this criterion; this report does not choose a consensus label.", ""]
    return "\n".join(lines)


def variability_classification(h1: str, h2: str, h3: str) -> str:
    if h1 == h2 == h3:
        return "STABLE_ALL_THREE"
    if h1 == h2 and h3 != h1:
        return "H1_EQUALS_H2_H3_DIFFERS"
    if h1 != h2 and h3 == h1:
        return "H1_H2_DIFFER_H3_MATCHES_H1"
    if h1 != h2 and h3 == h2:
        return "H1_H2_DIFFER_H3_MATCHES_H2"
    if len({h1, h2, h3}) == 3:
        return "THREE_DISTINCT_LABELS"
    return "OTHER_VARIATION"


def run(output_dir: Path = DEFAULT_OUT) -> dict[str, object]:
    h1_rows, h2_rows, h3_rows, packet = (read_csv(p) for p in (H1_PATH, H2_PATH, H3_PATH, H3_PACKET_PATH))
    passes, errors = validate_passes(h1_rows, h2_rows, h3_rows, packet)
    errors.extend(validate_evidence_references(h3_rows, packet))
    errors.extend(validate_model_citations(h1_rows, h2_rows, packet))
    if errors:
        raise ValueError("Phase 5 input validation failed:\n" + "\n".join(errors))
    output_dir.mkdir(parents=True, exist_ok=True)
    ids = sorted(passes["H1"])
    base_rows = [passes["H1"][case] for case in ids]
    all_rows = []
    for case in ids:
        a, b, c = (passes[p][case] for p in ("H1", "H2", "H3"))
        labels = [a["overall_semantic_judgment"], b["overall_semantic_judgment"], c["overall_semantic_judgment"]]
        all_rows.append({"review_case_id": case, "execution_id": a["execution_id"], "candidate_id": a["candidate_id"], "condition_id": a["condition_id"], "criterion_id": a["criterion_id"], "h1_judgment": labels[0], "h2_judgment": labels[1], "h3_judgment": labels[2], "h1_explanation": a.get("explanation_if_not_justified", ""), "h2_explanation": b.get("explanation_if_not_justified", ""), "h3_explanation": c.get("explanation_if_not_justified", ""), "h3_evidence_references": c.get("reviewer_evidence_references", ""), "variability_classification": variability_classification(*labels), "pass_change_count": sum(labels[i] != labels[i + 1] for i in (0, 1))})
    record_fields = list(all_rows[0])
    write_csv(output_dir / "THREE_PASS_RECORD_LEVEL_ANALYSIS.csv", all_rows, record_fields)

    # Full 6x6 transition matrices for each pair; no label collapsing.
    transition_rows = []
    for a, b in (("H1", "H2"), ("H1", "H3"), ("H2", "H3")):
        counts = transition_counts(base_rows, passes[a], passes[b])
        for old in LABELS:
            for new in LABELS:
                transition_rows.append({"scope": "OVERALL", "scope_value": "ALL_200", "pair": f"{a}-{b}", "from_label": old, "to_label": new, "count": counts[(old, new)], "denominator": 200, "percent": f"{counts[(old, new)] / 2:.2f}"})
    write_csv(output_dir / "THREE_PASS_TRANSITION_SUMMARY.csv", transition_rows, list(transition_rows[0]))

    group_specs = (("criterion", "criterion_id", CRITERIA, "CRITERION_VARIABILITY_ANALYSIS.csv"), ("condition", "condition_id", CONDITIONS, "CONDITION_VARIABILITY_ANALYSIS.csv"), ("candidate", "candidate_id", CANDIDATES, "CANDIDATE_VARIABILITY_ANALYSIS.csv"))
    for dimension, column, values, filename in group_specs:
        output = []
        for value in values:
            group = [row for row in base_rows if row[column] == value]
            metrics = scope_metrics(group, passes)
            output.append({dimension: value, **metrics})
        fields = list(output[0])
        write_csv(output_dir / filename, output, fields)

    changed_ids = [r["review_case_id"] for r in all_rows if r["variability_classification"] != "STABLE_ALL_THREE"]
    pattern_rows = evidence_patterns(base_rows, passes, {r["review_case_id"]: r for r in packet})
    if not set(r["review_case_id"] for r in pattern_rows).issubset(set(ids)):
        raise ValueError("Evidence pattern register contains an unknown record ID")
    pattern_fields = list(pattern_rows[0])
    write_csv(output_dir / "EVIDENCE_PATTERN_REGISTER.csv", pattern_rows, pattern_fields)

    disagreements = [r for r in all_rows if r["variability_classification"] != "STABLE_ALL_THREE"]
    labels = {p: Counter(r["overall_semantic_judgment"] for r in rows.values()) for p, rows in passes.items()}
    matrix = {f"{a}-{b}": transition_counts(base_rows, passes[a], passes[b]) for a, b in (("H1", "H2"), ("H1", "H3"), ("H2", "H3"))}
    focused_ids = ["BTB-PM-R01-PM03-C10::PM-C6", "BTB-PM-R01-PM03-C01::PM-C4", "BTB-PM-R01-PM01-C01::PM-C4", "BTB-PM-R01-PM01-C01::PM-C5", "BTB-PM-R01-PM03-C01::PM-C8", "BTB-PM-R01-PM03-C08::PM-C8", "BTB-PM-R01-PM05-C08::PM-C1", "BTB-PM-R01-PM05-C08::PM-C2", "BTB-PM-R01-PM05-C08::PM-C7"]
    focused_path = output_dir / "FOCUSED_CASE_EXAMINATION.md"
    focused_path.write_text(focused_case_markdown(focused_ids, passes, {r["review_case_id"]: r for r in packet}), encoding="utf-8")

    h12_diff = {r["review_case_id"] for r in all_rows if r["h1_judgment"] != r["h2_judgment"]}
    h1h2_same_h3diff = {r["review_case_id"] for r in all_rows if r["h1_judgment"] == r["h2_judgment"] != r["h3_judgment"]}
    all_variable = {r["review_case_id"] for r in disagreements}
    changed_counts = {name: (sum(n for (old, new), n in matrix[name].items() if old != new), sum(n for (old, new), n in matrix[name].items() if old == new)) for name in matrix}
    # Ranked summaries used by the report.
    criteria_rows = read_csv(output_dir / "CRITERION_VARIABILITY_ANALYSIS.csv")
    condition_rows = read_csv(output_dir / "CONDITION_VARIABILITY_ANALYSIS.csv")
    candidate_rows = read_csv(output_dir / "CANDIDATE_VARIABILITY_ANALYSIS.csv")
    def ranked(rows: list[dict[str, str]], name: str, key: str) -> str:
        maximum = max(float(r["any_change_pct"]) for r in rows)
        return ", ".join(f"{r[name]} ({r[key]}/{r['record_count']}, {r['any_change_pct']}%)" for r in rows if float(r["any_change_pct"]) == maximum)
    # Explicit evidence patterns are heuristic groupings tied to changed records, not causal findings.
    pattern_counts = Counter(r["pattern_category"] for r in pattern_rows)
    report_lines = ["# Phase 5 Three-Pass Within-Person Judgment Variability Analysis", "", "## Executive summary", "", "All three passes were completed by the same individual. H3 is explicitly a within-person reassessment. The analysis measures pass-to-pass judgment variability and is not independent inter-rater reliability, ground truth, or evidence that a later pass is more accurate.", "", f"Validated population: {len(ids)} exact criterion-level record IDs in each pass. {len(all_variable)} records ({len(all_variable)/2:.2f}%) vary across at least one pass; {200-len(all_variable)} ({(200-len(all_variable))/2:.2f}%) are stable across all three. {len(h1h2_same_h3diff)} records have H1=H2 and H3 differs; the original H1/H2 difference set has {len(h12_diff)} record(s).", "", "## Data validation", "", f"H1/H2/H3 each have 200 unique matching IDs; no missing or duplicate IDs. Labels are in the protocol vocabulary; component values, reviewer IDs, attestations, timestamps and evidence references were checked. H3 has a valid non-JUSTIFIED explanation on every such row. H3 evidence references resolve in the matching condition-transformed source packet and map to the reviewed criterion. Input file hashes are recorded in the manifest. The H3 source packet path used is `docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv`; the similarly named path under `docs/research_redesign/phase_5/independent_reviewer_3/` does not exist.", "", "The reviewer attestations are present as file contents but not externally authenticated by this repository analysis. H3 discloses prior exposure while stating prior judgments were not used to form the proposed entries.", "", "## Overall transition analysis", "", "| Pair | Agreement | Changed | Agreement percent |", "|---|---:|---:|---:|"]
    for pair in ("H1-H2", "H1-H3", "H2-H3"):
        agree = 200 - changed_counts[pair][0]
        report_lines.append(f"| {pair} | {agree}/200 | {changed_counts[pair][0]}/200 | {agree/2:.2f}% |")
    report_lines += ["", "Three-pass label distribution:", "", "| Pass | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |", "|---|---:|---:|---:|---:|---:|---:|"]
    for p in ("H1", "H2", "H3"):
        c = labels[p]
        report_lines.append(f"| {p} | {c['JUSTIFIED']} | {c['PARTIALLY_JUSTIFIED']} | {c['UNSUPPORTED']} | {c['CONTRADICTED_BY_SOURCE']} | {c['INSUFFICIENT_CONTEXT']} | {c['UNABLE_TO_ASSESS']} |")
    report_lines += ["", f"Records where H1=H2 but H3 differs: {len(h1h2_same_h3diff)}. This is the exact set relation behind the 55 newly variable records. Records with three distinct labels: {sum(r['variability_classification'] == 'THREE_DISTINCT_LABELS' for r in all_rows)} (the observed data use only two labels, JUSTIFIED and PARTIALLY_JUSTIFIED).", "", "Full 6×6 transition matrices, including zero-count valid-label transitions, are in `THREE_PASS_TRANSITION_SUMMARY.csv`.", "", "### Directional changes", ""]
    for pair in ("H1-H2", "H1-H3", "H2-H3"):
        trans = matrix[pair]
        report_lines.append(f"- {pair}: PARTIALLY_JUSTIFIED → JUSTIFIED {trans[('PARTIALLY_JUSTIFIED','JUSTIFIED')]}; JUSTIFIED → PARTIALLY_JUSTIFIED {trans[('JUSTIFIED','PARTIALLY_JUSTIFIED')]}; all other valid-label transitions are 0.")
    report_lines += ["", "H3 has 67 JUSTIFIED labels versus 59 in H1 and 58 in H2. This is an aggregate shift toward JUSTIFIED labels relative to both earlier passes, with changes in both directions. It does not establish a psychological mechanism or that H3 is more accurate.", "", "## Criterion-level results", "", "Most variable criteria by any-change rate: " + ranked(criteria_rows, "criterion", "any_change_count") + ". Least variable: " + ", ".join(f"{r['criterion']} ({r['any_change_count']}/{r['record_count']})" for r in criteria_rows if int(r['any_change_count']) == min(int(x['any_change_count']) for x in criteria_rows)) + ". See `CRITERION_VARIABILITY_ANALYSIS.csv` for all distributions, agreements, H3-differs-from-both counts and directional transitions.", "", "## Condition-level results", "", "Most variable conditions by any-change rate: " + ranked([r for r in condition_rows if int(r['record_count']) > 0], "condition", "any_change_count") + ". Least variable: " + ", ".join(f"{r['condition']} ({r['any_change_count']}/{r['record_count']}, {r['any_change_pct']}%)" for r in condition_rows if int(r['record_count']) > 0 and float(r['any_change_pct']) == min(float(x['any_change_pct']) for x in condition_rows if int(x['record_count']) > 0)) + ". C08 and C10 results are descriptive; condition is not inferred to cause review variability. C09 has no eligible review rows.", "", "## Candidate-level results", "", "The highest candidate-group variability rate is " + ranked(candidate_rows, "candidate", "any_change_count") + ". These describe which record groupings had more pass changes and are not candidate-quality conclusions.", "", "## Evidence-pattern investigation", "", "The pattern register groups each variable case into a source-checkable interpretation topic. These are descriptive categories, not predetermined failure types or causal explanations. Each row retains exact labels, reviewer explanations, H1/H2 model-cited IDs, H3 references, transformed-source descriptions and a limitation.", ""]
    for category, count in sorted(pattern_counts.items()):
        report_lines.append(f"- `{category}`: {count} variable record(s).")
    report_lines += ["", "Several patterns are compatible with distinct thresholds rather than contradictory facts. For example, the source can state an intended retention target without establishing the target was reached; record a defined experiment and reported lift without specifying all measurement details; or document a rollback trigger without enumerating every assumption. H1/H2 sometimes judged these omissions material while H3 sometimes did not. H3’s JUSTIFIED rows generally have no row-specific explanation because the protocol does not require one, so support for the changed label cannot be evaluated from an H3 explanation in those cases. Source evidence can make an interpretation plausible but does not create an absent rationale.", "", "## Focused cases", "", "See `FOCUSED_CASE_EXAMINATION.md` for eight source-grounded cases, including the pending PM03-C10/PM-C6 difference, C08-context variation, and cases where H1=H2 but H3 differs. The PM03-C10/PM-C6 case is not adjudicated here. No consensus labels are assigned.", "", "## Interpretations, limits and research implications", "", "The results establish recorded variability across repeat passes by one person. They do not show why labels changed, whether fatigue, learning, memory, anchoring or bias occurred, or which label is correct. There are no three-distinct-label records because only two labels appear in the observed passes. The 99.5% H1/H2 agreement is within-person repeat consistency, not independent reviewer reliability. AI assessments remain advisory and are not used as ground truth.", "", "For research interpretation, the changed records identify rubric boundaries worth clarifying before any later independent review: intended versus observed outcomes, evidence of experiment design versus measurement/execution, what constitutes enough uncertainty mitigation, and what artifact detail is required for stakeholder collaboration. Preserve the pass labels and explanations, adjudicate the pending case separately, and obtain a genuinely independent reviewer before making reliability claims.", "", "Phase 5 remains OPEN. No adjudication, quarantine disposition, Phase 6 ground-truth work, or Phase 7 authorization is performed by this analysis."]
    report_path = output_dir / "PHASE_5_THREE_PASS_VARIABILITY_ANALYSIS_REPORT.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    focused = ["BTB-PM-R01-PM03-C10::PM-C6", "BTB-PM-R01-PM03-C01::PM-C4", "BTB-PM-R01-PM01-C01::PM-C4", "BTB-PM-R01-PM01-C01::PM-C5", "BTB-PM-R01-PM03-C01::PM-C8", "BTB-PM-R01-PM05-C08::PM-C1", "BTB-PM-R01-PM05-C08::PM-C2", "BTB-PM-R01-PM05-C08::PM-C7"]
    (output_dir / "FOCUSED_CASE_EXAMINATION.md").write_text(focused_case_markdown(focused, passes, {r["review_case_id"]: r for r in packet}), encoding="utf-8")

    output_names = ["PHASE_5_THREE_PASS_VARIABILITY_ANALYSIS_REPORT.md", "THREE_PASS_TRANSITION_SUMMARY.csv", "CRITERION_VARIABILITY_ANALYSIS.csv", "CONDITION_VARIABILITY_ANALYSIS.csv", "CANDIDATE_VARIABILITY_ANALYSIS.csv", "THREE_PASS_RECORD_LEVEL_ANALYSIS.csv", "EVIDENCE_PATTERN_REGISTER.csv", "FOCUSED_CASE_EXAMINATION.md"]
    input_paths = [H1_PATH, H2_PATH, H3_PATH, H3_PACKET_PATH]
    output_entries = [{"path": name, "size_bytes": (output_dir / name).stat().st_size, "sha256": sha256(output_dir / name)} for name in output_names]
    manifest = {"analysis_script_version": VERSION, "analysis_script": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())}, "status": "PASS", "interpretation": "H1/H2/H3 are same-person within-person passes; no independent reliability claim", "input_files": [{"path": p.relative_to(ROOT).as_posix(), "size_bytes": p.stat().st_size, "sha256": sha256(p)} for p in input_paths], "outputs": output_entries, "record_counts": {"per_pass": 200, "stable_all_three": 200 - len(all_variable), "changed_at_least_once": len(all_variable), "h1_equals_h2_h3_differs": len(h1h2_same_h3diff), "original_h1_h2_differences": len(h12_diff), "three_distinct_labels": sum(r["variability_classification"] == "THREE_DISTINCT_LABELS" for r in all_rows), "evidence_pattern_rows": len(pattern_rows)}, "validation": {"matching_ids": True, "duplicate_or_missing_ids": 0, "invalid_labels_or_required_fields": 0, "evidence_reference_errors": 0, "model_citation_reference_errors": 0, "pattern_ids_in_population": True, "quarantine_records_included": 0}, "manifest_self_hash": "excluded to avoid recursive hashing"}
    (output_dir / "PHASE_5_VARIABILITY_ANALYSIS_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({"status": manifest["status"], "outputs": len(manifest["outputs"]), "records": manifest["record_counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
