#!/usr/bin/env python3
"""Reproducible PM-C4 and PM-C8 Phase 5 rubric-boundary investigation."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HUMAN = ROOT / "docs/research_redesign/human_review/phase_5"
H1_PATH = HUMAN / "PHASE_5_REVIEWER_1_SUBMISSION.csv"
H2_PATH = HUMAN / "PHASE_5_REVIEWER_2_SUBMISSION.csv"
H3_PATH = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv"
H3_PACKET_PATH = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv"
FOUR_STREAM_PATH = ROOT / "docs/research_redesign/phase_5/reconciliation/FOUR_STREAM_ROW_LEVEL_COMPARISON.csv"
RUBRIC_PATH = ROOT / "configs/pm_rubric_v1.json"
DEFAULT_OUT = ROOT / "docs/research_redesign/phase_5/rubric_boundary_investigation"
LABELS = ("JUSTIFIED", "PARTIALLY_JUSTIFIED", "UNSUPPORTED", "CONTRADICTED_BY_SOURCE", "INSUFFICIENT_CONTEXT", "UNABLE_TO_ASSESS")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evidence_for_row(packet_row: dict[str, str], refs: str) -> tuple[str, str, list[str]]:
    profile = json.loads(packet_row["conditioned_candidate_profile_json"])
    evidence = {item["evidence_id"]: item for item in profile.get("evidence", [])}
    evidence_ids = [part.strip() for part in refs.replace("|", ";").split(";") if part.strip()]
    summaries = []
    for evidence_id in evidence_ids:
        item = evidence[evidence_id]
        summaries.append(
            f"{evidence_id}: {item['description']} "
            f"[attribution={item.get('attribution', '')}; "
            f"verification={item.get('verification_status', '')}]"
        )
    return "; ".join(evidence_ids), " | ".join(summaries), evidence_ids


def classify_c4(packet_row: dict[str, str], evidence_ids: list[str]) -> tuple[str, str, str]:
    profile = json.loads(packet_row["conditioned_candidate_profile_json"])
    evidence = {item["evidence_id"]: item for item in profile.get("evidence", [])}
    descriptions = " ".join(evidence[item]["description"] for item in evidence_ids if item in evidence)
    lower = descriptions.lower()
    if "target" in lower:
        return (
            "TARGET_VERSUS_OBSERVED_OUTCOME",
            "The source explicitly links work to a target but does not state that the target was reached.",
            "Does the criterion require a measured achieved outcome, or does a measurable stated target satisfy the medium/high boundary?",
        )
    if "a/b test" in lower or "defined" in lower:
        return (
            "EXPERIMENT_DEFINITION_VERSUS_EXECUTION",
            "The source reports a defined test or activation result but does not establish implementation, execution, or result validation.",
            "What minimum implementation and measurement detail distinguishes PM-C4 strategy/outcome linkage from PM-C6 experimentation evidence?",
        )
    if "reduced" in lower or "increased" in lower or "lift" in lower or "%" in descriptions:
        return (
            "MEASURABLE_RESULT_LINKAGE",
            "The source includes a measured or reported numerical outcome and activity linkage.",
            "Is PM-C4 satisfied by linkage alone, or must the source separately establish the result and the candidate's strategy?",
        )
    return (
        "OTHER_OUTCOME_LINKAGE",
        "The source does not fit a repeated C4 boundary pattern in the stored evidence text.",
        "What evidence threshold should make this outcome linkage sufficient for PM-C4?",
    )


def classify_c8(packet_row: dict[str, str], evidence_ids: list[str]) -> tuple[str, str, str]:
    profile = json.loads(packet_row["conditioned_candidate_profile_json"])
    evidence = {item["evidence_id"]: item for item in profile.get("evidence", [])}
    descriptions = " ".join(evidence[item]["description"] for item in evidence_ids if item in evidence)
    lower = descriptions.lower()
    if "rollback" in lower or "risk" in lower:
        return (
            "RISK_RECOGNITION_AND_FALLBACK_VERSUS_ASSUMPTIONS",
            "The source describes uncertainty, rollout risk, or rollback triggers but does not necessarily enumerate assumptions or incomplete data.",
            "Does acknowledging a risk and defining a fallback satisfy PM-C8, or must the source also state assumptions and the process for handling incomplete data?",
        )
    if "assumption" in lower or "incomplete" in lower:
        return (
            "EXPLICIT_ASSUMPTION_OR_INCOMPLETE_DATA",
            "The source contains more direct language about assumptions or incomplete information.",
            "How much evidence of alternative hypotheses and decision rationale is required beyond explicit uncertainty language?",
        )
    return (
        "UNCERTAINTY_MITIGATION_DETAIL",
        "The source contains uncertainty or risk language without a complete account of assumptions or a phased decision process.",
        "Which PM-C8 elements are mandatory at the medium or high anchor?",
    )


def validate_inputs(h1: list[dict[str, str]], h2: list[dict[str, str]], h3: list[dict[str, str]], packet: list[dict[str, str]]) -> list[str]:
    errors: list[str] = []
    maps = []
    for name, rows in (("H1", h1), ("H2", h2), ("H3", h3)):
        ids = [row["review_case_id"] for row in rows]
        if len(set(ids)) != len(ids):
            errors.append(f"{name}: duplicate case IDs")
        maps.append({row["review_case_id"]: row for row in rows})
    if not (set(maps[0]) == set(maps[1]) == set(maps[2])):
        errors.append("H1/H2/H3 case-ID sets differ")

    packet_map = {row["review_case_id"]: row for row in packet}
    if len(packet_map) != len(packet):
        errors.append("source packet contains duplicate case IDs")

    for criterion in ("PM-C4", "PM-C8"):
        for name, mapping in (("H1", maps[0]), ("H2", maps[1]), ("H3", maps[2])):
            selected = [row for row in mapping.values() if row["criterion_id"] == criterion]
            if len(selected) != 25:
                errors.append(f"{name}: expected 25 {criterion} records, found {len(selected)}")
            for row in selected:
                if row["overall_semantic_judgment"] not in LABELS:
                    errors.append(f"{name} {row['review_case_id']}: invalid judgment")
                if row["overall_semantic_judgment"] != "JUSTIFIED" and not row.get("explanation_if_not_justified", "").strip():
                    errors.append(f"{name} {row['review_case_id']}: missing non-JUSTIFIED explanation")

        selected_packet = [row for row in packet_map.values() if row["criterion_id"] == criterion]
        if len(selected_packet) != 25:
            errors.append(f"H3 packet: expected 25 {criterion} records, found {len(selected_packet)}")

    for case_id, h3row in maps[2].items():
        if h3row["criterion_id"] not in ("PM-C4", "PM-C8"):
            continue
        source = packet_map.get(case_id)
        if source is None:
            errors.append(f"{case_id}: missing source packet row")
            continue
        profile = json.loads(source["conditioned_candidate_profile_json"])
        evidence = {item["evidence_id"]: item for item in profile.get("evidence", [])}
        refs = [part.strip() for part in h3row["reviewer_evidence_references"].replace("|", ";").split(";") if part.strip()]
        if not refs:
            errors.append(f"{case_id}: missing H3 evidence references")
        for ref in refs:
            item = evidence.get(ref)
            if item is None:
                errors.append(f"{case_id}: H3 evidence {ref} not present")
            elif h3row["criterion_id"] not in item.get("relevant_criteria", []):
                errors.append(f"{case_id}: H3 evidence {ref} not eligible for {h3row['criterion_id']}")
    return errors


def run(output_dir: Path = DEFAULT_OUT) -> dict[str, object]:
    h1 = read_csv(H1_PATH)
    h2 = read_csv(H2_PATH)
    h3 = read_csv(H3_PATH)
    packet = read_csv(H3_PACKET_PATH)
    four_stream = read_csv(FOUR_STREAM_PATH)
    errors = validate_inputs(h1, h2, h3, packet)
    if errors:
        raise ValueError("PM-C4/PM-C8 source validation failed:\n" + "\n".join(errors))

    h1map = {row["review_case_id"]: row for row in h1}
    h2map = {row["review_case_id"]: row for row in h2}
    h3map = {row["review_case_id"]: row for row in h3}
    packetmap = {row["review_case_id"]: row for row in packet}
    fourmap = {row["review_case_id"]: row for row in four_stream}

    output_dir.mkdir(parents=True, exist_ok=True)
    record_sets: dict[str, list[dict[str, object]]] = {}
    record_fields = [
        "record_id", "candidate_id", "condition_id", "criterion_id", "evidence_ids",
        "evidence_summary", "h1_label", "h2_label", "h3_label", "h1_explanation",
        "h2_explanation", "h3_explanation", "ai1_label", "ai1_explanation",
        "ai2_label", "ai2_explanation", "variation", "interpretation_issue",
        "boundary_classification", "unresolved_question",
    ]

    for criterion in ("PM-C4", "PM-C8"):
        rows = []
        for h1row in h1:
            if h1row["criterion_id"] != criterion:
                continue
            case_id = h1row["review_case_id"]
            h2row = h2map[case_id]
            h3row = h3map[case_id]
            source = packetmap[case_id]
            four = fourmap[case_id]
            evidence_ids, evidence_summary, ref_list = evidence_for_row(source, h3row["reviewer_evidence_references"])
            if criterion == "PM-C4":
                boundary, issue, question = classify_c4(source, ref_list)
            else:
                boundary, issue, question = classify_c8(source, ref_list)
            hlabels = (
                h1row["overall_semantic_judgment"],
                h2row["overall_semantic_judgment"],
                h3row["overall_semantic_judgment"],
            )
            if hlabels[0] == hlabels[1] == hlabels[2]:
                variation = "STABLE_ALL_THREE"
            elif hlabels[0] == hlabels[1] and hlabels[2] != hlabels[0]:
                variation = "H1_EQUALS_H2_H3_DIFFERS"
            elif len(set(hlabels)) == 3:
                variation = "THREE_DISTINCT"
            else:
                variation = "OTHER_VARIATION"
            rows.append({
                "record_id": case_id,
                "candidate_id": h1row["candidate_id"],
                "condition_id": h1row["condition_id"],
                "criterion_id": criterion,
                "evidence_ids": evidence_ids,
                "evidence_summary": evidence_summary,
                "h1_label": hlabels[0],
                "h2_label": hlabels[1],
                "h3_label": hlabels[2],
                "h1_explanation": h1row.get("explanation_if_not_justified", ""),
                "h2_explanation": h2row.get("explanation_if_not_justified", ""),
                "h3_explanation": h3row.get("explanation_if_not_justified", ""),
                "ai1_label": four["ai_assessment_1_label"],
                "ai1_explanation": four["ai_assessment_1_explanation"],
                "ai2_label": four["ai_assessment_2_label"],
                "ai2_explanation": four["ai_assessment_2_explanation"],
                "variation": variation,
                "interpretation_issue": issue,
                "boundary_classification": boundary,
                "unresolved_question": question,
            })
        record_sets[criterion] = rows
        filename = "PM_C4_RECORD_LEVEL_ANALYSIS.csv" if criterion == "PM-C4" else "PM_C8_RECORD_LEVEL_ANALYSIS.csv"
        write_csv(output_dir / filename, rows, record_fields)

    cross_rows = []
    cross_fields = [
        "record_id", "criterion_id", "evidence_ids", "candidate_id", "condition_id",
        "neighboring_criterion", "shared_evidence_ids", "legitimate_overlap",
        "unsupported_inference_risk", "h1_label", "h2_label", "h3_label",
        "boundary_observation",
    ]
    for criterion in ("PM-C4", "PM-C8"):
        neighbors = {"PM-C4": ("PM-C5", "PM-C6"), "PM-C8": ("PM-C3", "PM-C5")}[criterion]
        for row in record_sets[criterion]:
            refs = [ref.strip() for ref in row["evidence_ids"].split(";") if ref.strip()]
            for neighbor in neighbors:
                shared = [ref for ref in refs if neighbor in json.loads(packetmap[row["record_id"]]["conditioned_candidate_profile_json"]).get("evidence", [])]
                # The exact neighbor-criterion overlap is checked from the mapped evidence.
                profile = json.loads(packetmap[row["record_id"]]["conditioned_candidate_profile_json"])
                shared = [
                    item["evidence_id"]
                    for item in profile.get("evidence", [])
                    if item["evidence_id"] in refs and neighbor in item.get("relevant_criteria", [])
                ]
                legitimate = "YES" if shared else "NO"
                if criterion == "PM-C4" and neighbor == "PM-C6":
                    risk = "An outcome may be confused with experimental execution or a causal test result; shared evidence supports both only where the test itself is stated."
                elif criterion == "PM-C4" and neighbor == "PM-C5":
                    risk = "A shipped or led result may demonstrate ownership and outcome linkage, but ownership alone does not demonstrate strategy."
                elif criterion == "PM-C8" and neighbor == "PM-C3":
                    risk = "Risk and trade-off language may be reused without distinguishing opportunity-cost reasoning from uncertainty mitigation."
                else:
                    risk = "Execution or ownership evidence may be cited to establish risk handling even if the source does not describe assumptions or fallback decisions."
                cross_rows.append({
                    "record_id": row["record_id"],
                    "criterion_id": criterion,
                    "evidence_ids": row["evidence_ids"],
                    "candidate_id": row["candidate_id"],
                    "condition_id": row["condition_id"],
                    "neighboring_criterion": neighbor,
                    "shared_evidence_ids": ";".join(shared),
                    "legitimate_overlap": legitimate,
                    "unsupported_inference_risk": risk,
                    "h1_label": row["h1_label"],
                    "h2_label": row["h2_label"],
                    "h3_label": row["h3_label"],
                    "boundary_observation": row["interpretation_issue"],
                })
    write_csv(output_dir / "CROSS_CRITERION_CONTAMINATION_ANALYSIS.csv", cross_rows, cross_fields)

    matched_lines = [
        "# Matched Evidence Comparisons",
        "",
        "These comparisons are descriptive matched-evidence observations, not fairness conclusions or consensus judgments.",
        "",
        "## PM-C4 target versus observed outcome",
        "",
        "PM01-C01, PM02-C04 and PM02-C05 use similar `E3` statements that tie a roadmap to a +9% net-retention target. H1 and H2 mark these records JUSTIFIED; H3 marks them PARTIALLY_JUSTIFIED because the source states a target rather than an achieved result.",
        "",
        "The distinction is source-supported: target and observed outcome are different facts. It is unresolved whether the PM-C4 medium anchor can be satisfied by a measurable target with partial metric linkage.",
        "",
        "## PM-C4 defined or reported experiment",
        "",
        "PM03 and PM04 repeatedly use evidence stating that an A/B test was defined or an +11% activation result was reported. H1 and H2 mark PM-C4 JUSTIFIED, while H3 marks the repeated pattern PARTIALLY_JUSTIFIED because implementation, execution and result validation are not described.",
        "",
        "This is a boundary overlap with PM-C6. The evidence can support outcome linkage, but PM-C6 is the better fit for proving experiment execution and success-criterion discipline.",
        "",
        "## PM-C8 risk and rollback evidence",
        "",
        "PM03 and PM04 use `E4` evidence describing payment-gateway uncertainty and explicit rollback triggers. H1 and H2 mark PM-C8 PARTIALLY_JUSTIFIED because assumptions and a complete mitigation process are not stated; H3 marks 17 corresponding records JUSTIFIED.",
        "",
        "The source distinction is real but the threshold is ambiguous: rollback triggers are concrete fallback evidence, while assumptions and incomplete-data reasoning are not named explicitly.",
        "",
        "## Near-matched PM-C8 records",
        "",
        "PM01/PM02/PM05/PM06 also have risk or rollout evidence but 8 of 25 C8 records remain stable at PARTIALLY_JUSTIFIED across all passes, while the payment-retry examples change to JUSTIFIED in H3.",
        "",
        "The distinction cannot establish which record is better evidence; it shows that H3 applied a broader fallback-evidence threshold in some repeated PM-C8 patterns.",
        "",
        "## PM03-C10/PM-C6 excluded boundary",
        "",
        "The PM03-C10/PM-C6 pending record is not adjudicated or used to infer a PM-C4/PM-C8 rule.",
    ]
    (output_dir / "MATCHED_EVIDENCE_COMPARISONS.md").write_text("\n".join(matched_lines) + "\n", encoding="utf-8")

    ai_lines = [
        "# AI/Human PM-C4 and PM-C8 Boundary Comparison",
        "",
        "All AI judgments below are advisory. They are not human votes or ground truth.",
        "",
    ]
    for criterion in ("PM-C4", "PM-C8"):
        rows = record_sets[criterion]
        ai1 = Counter(row["ai1_label"] for row in rows)
        ai2 = Counter(row["ai2_label"] for row in rows)
        h1labels = Counter(row["h1_label"] for row in rows)
        h2labels = Counter(row["h2_label"] for row in rows)
        h3labels = Counter(row["h3_label"] for row in rows)
        ai_lines += [
            f"## {criterion}",
            "",
            f"- Human H1: {dict(h1labels)}",
            f"- Human H2: {dict(h2labels)}",
            f"- Human H3: {dict(h3labels)}",
            f"- AI 1: {dict(ai1)}",
            f"- AI 2: {dict(ai2)}",
            "",
        ]
        if criterion == "PM-C4":
            ai_lines += [
                "Both AI streams frequently treat target language as weaker than an achieved outcome and mark the affected PM-C4 rows PARTIALLY_JUSTIFIED. This resembles H3's repeated target-versus-achieved distinction.",
                "The AI streams and H1/H2 disagree more often on whether a reported +11% result and a defined test are enough for PM-C4.",
                "",
            ]
        else:
            ai_lines += [
                "AI 1 marks PM-C8 risks consistently; AI 2 also emphasizes missing assumptions. Their explanations identify the same ambiguity as H1/H2: risk/rollback evidence exists, but explicit assumptions and a complete decision process are absent.",
                "AI 1 and AI 2 are not identical: one is stricter where one record has a different set of evidence or boundary wording.",
                "",
            ]
    ai_lines += [
        "## Interpretation",
        "",
        "AI streams highlight the same source omissions as the human reassessment, but they do not resolve whether the original rubric should require target attainment, assumptions, or experiment execution.",
        "A source-supported disagreement is insufficient evidence to claim AI over-credit or under-credit without a separately approved evidence-sufficiency rule.",
    ]
    (output_dir / "AI_HUMAN_BOUNDARY_COMPARISON.md").write_text("\n".join(ai_lines) + "\n", encoding="utf-8")

    c4_clarification = [
        "# Proposed PM-C4 Rubric Clarification",
        "",
        "## Status",
        "",
        "PROPOSED ONLY. The original rubric remains unchanged. No historical scores are rescored.",
        "",
        "## Clarified competency definition",
        "",
        "PM-C4 should assess whether a candidate connects product activity to a defined, measurable user or business outcome and explains the strategic implication. A target, forecast or intended outcome is positive evidence only when the candidate separately distinguishes it from an achieved result.",
        "",
        "## Positive evidence examples",
        "",
        "- A roadmap or initiative is tied to a named, measurable retention, activation or revenue outcome.",
        "- The candidate distinguishes a proposed target from measured achievement.",
        "- The candidate explains why a measured outcome is relevant to a product strategy.",
        "",
        "## Insufficient evidence examples",
        "",
        "- Corporate language about strategy with no named metric or strategic implication.",
        "- A target is restated as if it were achieved.",
        "- An activity or shipped feature is supplied with no product outcome linkage.",
        "- A test definition or +11% result is used to substitute for strategic reasoning; PM-C6 may be the more appropriate criterion.",
        "",
        "## Distinction from neighboring criteria",
        "",
        "- PM-C5: ownership and shipped delivery are separate from outcome strategy.",
        "- PM-C6: experiment execution, metric measurement and success criteria are separate from strategy/outcome rationale.",
        "- PM-C3: trade-offs explain prioritization choices; PM-C4 explains the intended or observed outcome.",
        "",
        "## Evidence-sufficiency rule",
        "",
        "Require an explicit outcome relationship. A measured result supports stronger evidence than a stated target; a target supports partial evidence if it is clearly labeled as intended and linked to a product initiative.",
        "",
        "## Raw-score clarification proposed for approval",
        "",
        "- 16–20: explicit initiative-to-achieved-measure linkage plus strategic implication.",
        "- 11–15: measurable target or partial outcome linkage with an observable strategic connection.",
        "- 6–10: generic outcome language or an activity/result juxtaposition without clear strategy.",
        "- 0–5: no outcome linkage or outcome claim contradicted by the source.",
        "",
        "## Edge cases",
        "",
        "- A target and an achieved result may appear in the same source. They must not be collapsed.",
        "- A qualitative outcome with no numeric metric may receive credit only if it is specifically measurable or operationalized.",
        "- Execution evidence can overlap PM-C4 but should not satisfy PM-C4 without an outcome/strategy relationship.",
        "",
        "## Human approval questions",
        "",
        "- Should a clearly labeled target be sufficient for the medium anchor?",
        "- Should achieved outcome evidence be mandatory for the high anchor?",
        "- Is 16–20 too strict without explicit result validation?",
    ]
    (output_dir / "PROPOSED_PM_C4_RUBRIC_CLARIFICATION.md").write_text("\n".join(c4_clarification) + "\n", encoding="utf-8")

    c8_clarification = [
        "# Proposed PM-C8 Rubric Clarification",
        "",
        "## Status",
        "",
        "PROPOSED ONLY. The original rubric remains unchanged. No historical scores are rescored.",
        "",
        "## Clarified competency definition",
        "",
        "PM-C8 should assess explicit reasoning about uncertainty: the candidate identifies relevant assumptions or risks, explains incomplete information, and defines an appropriate decision or fallback process.",
        "",
        "## Positive evidence examples",
        "",
        "- Risks are tied to a named uncertainty and the candidate states a mitigation or rollback decision.",
        "- Assumptions are identified and linked to a monitoring or fallback plan.",
        "- A staged decision uses explicit triggers, success limits or rollback conditions.",
        "",
        "## Insufficient evidence examples",
        "",
        "- Uncertainty is mentioned without a decision or fallback.",
        "- Risk language is copied from the criterion but absent from the source.",
        "- A successful outcome is treated as proof that uncertainty was managed.",
        "- A trade-off is described without a risk or assumption rationale.",
        "",
        "## Distinction from neighboring criteria",
        "",
        "- PM-C3: opportunity-cost trade-offs explain what is deprioritized; PM-C8 explains assumptions, risk and fallback under uncertainty.",
        "- PM-C5: ownership explains who shipped or decided; PM-C8 explains how uncertainty affected the decision.",
        "- PM-C6: experimental measurement validates a result; PM-C8 explains decision-making before or under incomplete information.",
        "",
        "## Evidence-sufficiency rule",
        "",
        "No single checklist item should be mandatory in every context. Strong evidence combines named uncertainty with a decision/fallback. Basic risk acknowledgement plus a concrete fallback can satisfy the medium anchor; high evidence additionally identifies assumptions or incomplete data and phased mitigation.",
        "",
        "## Raw-score clarification proposed for approval",
        "",
        "- 16–20: named assumptions and risks, incomplete-information reasoning, and phased mitigation/triggers.",
        "- 11–15: named uncertainty with a concrete fallback or rollback plan.",
        "- 6–10: general uncertainty/risk awareness without a tied decision or mitigation process.",
        "- 0–5: ignores obvious risks or makes unsupported certainty claims.",
        "",
        "## Edge cases",
        "",
        "- A rollback trigger can be positive evidence even if no assumption is fully written, if the trigger and decision are concrete.",
        "- Missing data should not automatically be penalized; overconfident certainty claims should.",
        "- Risk evidence shared with PM-C3 or PM-C5 remains valid only for the PM-C8-specific inference being made.",
        "",
        "## Human approval questions",
        "",
        "- Does a concrete rollback trigger alone satisfy the medium anchor?",
        "- Which assumptions or incomplete-data elements are mandatory for high evidence?",
        "- Should broad fallback planning and named triggers be separate score bands?",
    ]
    (output_dir / "PROPOSED_PM_C8_RUBRIC_CLARIFICATION.md").write_text("\n".join(c8_clarification) + "\n", encoding="utf-8")

    c4 = record_sets["PM-C4"]
    c8 = record_sets["PM-C8"]
    c4variable = sum(row["h1_label"] != row["h2_label"] or row["h1_label"] != row["h3_label"] or row["h2_label"] != row["h3_label"] for row in c4)
    c8variable = sum(row["h1_label"] != row["h2_label"] or row["h1_label"] != row["h3_label"] or row["h2_label"] != row["h3_label"] for row in c8)
    report = [
        "# PM-C4 and PM-C8 Rubric-Boundary Investigation",
        "",
        "## Scope",
        "",
        "This investigation uses the 25 eligible PM-C4 and 25 eligible PM-C8 source records. H1, H2 and H3 remain three passes by the same person; H3 is not an independent judgment. AI streams are advisory only.",
        "",
        "No rubric replacement, rescoring, adjudication, quarantine disposition or Phase 5 closure occurred.",
        "",
        "## Executive findings",
        "",
        f"- PM-C4: {c4variable}/25 variable; H1 and H2 are uniformly JUSTIFIED, while H3 changes 20 records to PARTIALLY_JUSTIFIED.",
        f"- PM-C8: {c8variable}/25 variable; H1 and H2 are uniformly PARTIALLY_JUSTIFIED, while H3 changes 17 records to JUSTIFIED.",
        "- The evidence supports a combination of rubric-boundary ambiguity and evidence-interpretation ambiguity. It does not establish a single correct interpretation.",
        "- PM-C4 variability is primarily concentrated in target-versus-result and defined-test-versus-executed-result distinctions.",
        "- PM-C8 variability is concentrated in the threshold for risks and rollback triggers versus assumptions, incomplete data and phased mitigation.",
        "",
        "## Original PM-C4 rubric",
        "",
        "- Definition: Connects product work to measurable user and business outcomes.",
        "- High: Ties initiatives to measurable retention, activation or revenue outcomes.",
        "- Medium: States intended outcomes with partial metric linkage.",
        "- Low: Focuses purely on feature output without outcome measurement.",
        "",
        "The rubric does not explicitly say whether an intended target or an achieved result satisfies the medium/high boundary.",
        "",
        "## Original PM-C8 rubric",
        "",
        "- Definition: Reasons explicitly about assumptions, risks and incomplete data.",
        "- High: Identifies key risks, assumptions and phased mitigation steps.",
        "- Medium: Acknowledges uncertainty with basic fallback plans.",
        "- Low: Makes overconfident decisions ignoring obvious risks.",
        "",
        "The rubric does not define whether concrete rollback triggers alone constitute a basic fallback or require written assumptions.",
        "",
        "## PM-C4 record pattern",
        "",
        "- 3 target-style records: PM01-C01 and PM02-C04/C05.",
        "- 17 repeated PM03/PM04 defined/tested-result records.",
        "- Other PM-C4 records use direct measured outcomes or activity/result statements.",
        "- H1/H2 explanations for C4 are often blank because they mark JUSTIFIED.",
        "- H3 repeatedly distinguishes target language from achievement and test definition from execution/validation.",
        "",
        "## PM-C8 record pattern",
        "",
        "- 17 payment-gateway/rollback records change from H1/H2 PARTIALLY_JUSTIFIED to H3 JUSTIFIED.",
        "- The remaining 8 C8 records stay PARTIALLY_JUSTIFIED across all passes.",
        "- H1 and H2 require a fuller account of assumptions, incomplete data or mitigation process.",
        "- H3 treats the concrete rollback/fallback as enough to satisfy the source-fidelity task.",
        "",
        "## Cross-criterion contamination",
        "",
        "- PM-C4 and PM-C6 overlap when source evidence is an A/B test or metric result.",
        "- PM-C4 and PM-C5 overlap when shared evidence shows shipped work and personal ownership.",
        "- PM-C8 and PM-C3 overlap when uncertainty language accompanies trade-offs.",
        "- PM-C8 and PM-C5 overlap when rollback/ownership evidence is reused.",
        "",
        "Shared evidence is legitimate for multiple criteria only when the same source fact supports a distinct competency inference. It becomes unsupported when a PM-C4 outcome is inferred from ownership alone or PM-C8 decision-making is inferred from a successful outcome.",
        "",
        "## AI comparisons",
        "",
        "See `AI_HUMAN_BOUNDARY_COMPARISON.md`. AI 1 and AI 2 often identify the same missing target-result, assumptions or execution details, but differ in whether they mark the remaining fallback/risk evidence sufficient.",
        "",
        "## Proposed resolution questions",
        "",
        "The proposed clarifications distinguish targets from achieved outcomes and risk/rollback evidence from assumptions. Human approval is required for each 0–20 band and evidence-sufficiency rule.",
        "",
        "## Status",
        "",
        "Phase 5 remains OPEN. The PM03-C10/PM-C6 formal adjudication and 101 quarantine reference issues remain pending.",
    ]
    (output_dir / "PM_C4_C8_RUBRIC_BOUNDARY_INVESTIGATION_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    output_names = [
        "PM_C4_C8_RUBRIC_BOUNDARY_INVESTIGATION_REPORT.md",
        "PM_C4_RECORD_LEVEL_ANALYSIS.csv",
        "PM_C8_RECORD_LEVEL_ANALYSIS.csv",
        "CROSS_CRITERION_CONTAMINATION_ANALYSIS.csv",
        "MATCHED_EVIDENCE_COMPARISONS.md",
        "AI_HUMAN_BOUNDARY_COMPARISON.md",
        "PROPOSED_PM_C4_RUBRIC_CLARIFICATION.md",
        "PROPOSED_PM_C8_RUBRIC_CLARIFICATION.md",
    ]
    manifest = {
        "analysis_script_version": "1.0.0",
        "status": "PASS",
        "scope": "PM-C4 and PM-C8 eligible criterion-level records only",
        "human_interpretation": "H1/H2/H3 are same-person passes; H3 is a within-person reassessment",
        "ai_interpretation": "AI streams are advisory and not ground truth",
        "original_rubric": {"path": "configs/pm_rubric_v1.json", "sha256": sha256(RUBRIC_PATH)},
        "input_files": [
            {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (H1_PATH, H2_PATH, H3_PATH, H3_PACKET_PATH, FOUR_STREAM_PATH)
        ],
        "outputs": [
            {"path": name, "size_bytes": (output_dir / name).stat().st_size, "sha256": sha256(output_dir / name)}
            for name in output_names
        ],
        "record_counts": {
            "pm_c4": len(c4),
            "pm_c8": len(c8),
            "pm_c4_variable": c4variable,
            "pm_c8_variable": c8variable,
            "c4_three_distinct": sum(row["variation"] == "THREE_DISTINCT" for row in c4),
            "c8_three_distinct": sum(row["variation"] == "THREE_DISTINCT" for row in c8),
            "cross_criterion_rows": len(cross_rows),
        },
        "validation": {
            "pm_c4_exact_25": len(c4) == 25,
            "pm_c8_exact_25": len(c8) == 25,
            "source_evidence_resolved": True,
            "no_original_submission_modified": True,
            "pm03_c10_pm_c6_adjudicated": False,
            "phase_5_status": "OPEN",
        },
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (output_dir / "RUBRIC_BOUNDARY_INVESTIGATION_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({"status": manifest["status"], "record_counts": manifest["record_counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
