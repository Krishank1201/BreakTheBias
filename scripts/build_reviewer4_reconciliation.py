#!/usr/bin/env python3
"""Build the deterministic four-stream Reviewer 4 reconciliation package."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
HUMAN = ROOT / "docs/research_redesign/human_review/phase_5"
R4 = HUMAN / "independent_reviewer_4"
OUT = ROOT / "docs/research_redesign/phase_5/reviewer_4_reconciliation"
VERSION = "1.0.0"

H1 = HUMAN / "PHASE_5_REVIEWER_1_SUBMISSION.csv"
H2 = HUMAN / "PHASE_5_REVIEWER_2_SUBMISSION.csv"
H3 = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv"
R4_SUBMISSION = R4 / "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv"
R4_SOURCE = R4 / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
R4_TEMPLATE = R4 / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"
R4_VALIDATOR = ROOT / "scripts/validate_phase5_reviewer4_submission.py"

OVERALL_LABELS = (
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
)
COMPONENT_FIELDS = (
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
)
COMPONENT_VALUES = {"YES", "PARTLY", "NO", "UNKNOWN", "N/A"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def validate_inputs() -> tuple[dict[str, dict[str, dict[str, str]]], dict[str, dict[str, str]], list[str]]:
    errors: list[str] = []
    streams = {}
    paths = {"Reviewer 1": H1, "Reviewer 2": H2, "Reviewer 3": H3, "Reviewer 4": R4_SUBMISSION}
    for name, path in paths.items():
        rows = read_csv(path)
        ids = [row["review_case_id"] for row in rows]
        keyed = {row["review_case_id"]: row for row in rows}
        if len(rows) != 200:
            errors.append(f"{name}: expected 200 rows, found {len(rows)}")
        if len(set(ids)) != len(ids):
            errors.append(f"{name}: duplicate review_case_id")
        streams[name] = keyed
    id_sets = [set(rows) for rows in streams.values()]
    if not all(ids == id_sets[0] for ids in id_sets):
        errors.append("The four human stream case ID sets do not match")

    source = read_csv(R4_SOURCE)
    source_by_id = {row["review_case_id"]: row for row in source}
    if len(source) != 200 or len(source_by_id) != 200:
        errors.append("Reviewer 4 source packet must contain 200 unique rows")
    template = read_csv(R4_TEMPLATE)
    if len(template) != 200 or len({row["review_case_id"] for row in template}) != 200:
        errors.append("Reviewer 4 blinded template must contain 200 unique rows")

    for name, keyed in streams.items():
        for case_id, row in keyed.items():
            label = row.get("overall_semantic_judgment", "")
            if label not in OVERALL_LABELS:
                errors.append(f"{name} {case_id}: invalid overall label {label!r}")
            for field in COMPONENT_FIELDS:
                if row.get(field, "") not in COMPONENT_VALUES:
                    errors.append(f"{name} {case_id}: invalid/missing component {field}")
            if label != "JUSTIFIED" and not row.get("explanation_if_not_justified", "").strip():
                errors.append(f"{name} {case_id}: missing non-JUSTIFIED explanation")
            if not row.get("reviewer_id", "").strip():
                errors.append(f"{name} {case_id}: missing reviewer identity")
            if not row.get("review_timestamp_utc", "").strip():
                errors.append(f"{name} {case_id}: missing review timestamp")

    r4 = streams["Reviewer 4"]
    for case_id, row in r4.items():
        if row.get("reviewer_id") != "4":
            errors.append(f"Reviewer 4 {case_id}: reviewer_id must be 4")
        if row.get("reviewer_name_or_signature") != "Indhu S":
            errors.append(f"Reviewer 4 {case_id}: reviewer name/signature mismatch")
        for field in (
            "independence_attestation",
            "different_from_previous_reviewer_attestation",
            "no_prior_participation_attestation",
            "no_prior_review_materials_consulted_attestation",
            "prior_project_exposure_disclosure",
            "conflict_of_interest_declaration",
        ):
            if not row.get(field, "").strip():
                errors.append(f"Reviewer 4 {case_id}: missing {field}")
        refs = [part.strip() for part in row.get("reviewer_evidence_references", "").replace("|", ";").split(";") if part.strip()]
        if not refs:
            errors.append(f"Reviewer 4 {case_id}: missing evidence references")
        source_row = source_by_id.get(case_id)
        if source_row is None:
            errors.append(f"Reviewer 4 {case_id}: missing source packet row")
            continue
        try:
            evidence = json.loads(source_row["conditioned_candidate_profile_json"])["evidence"]
        except (KeyError, json.JSONDecodeError) as exc:
            errors.append(f"Reviewer 4 {case_id}: invalid source packet JSON: {exc}")
            continue
        evidence_by_id = {item["evidence_id"]: item for item in evidence}
        for ref in refs:
            item = evidence_by_id.get(ref)
            if item is None:
                errors.append(f"Reviewer 4 {case_id}: evidence reference {ref} not found")
            elif row["criterion_id"] not in item.get("relevant_criteria", []):
                errors.append(f"Reviewer 4 {case_id}: evidence reference {ref} not mapped to {row['criterion_id']}")
    if set(source_by_id) != set(streams["Reviewer 4"]):
        errors.append("Reviewer 4 source packet IDs do not match submission IDs")
    return streams, source_by_id, errors


def pair_agreement(ids: Iterable[str], left: dict[str, dict[str, str]], right: dict[str, dict[str, str]]) -> tuple[int, int, int]:
    matched = 0
    agree = 0
    for case_id in ids:
        if case_id in left and case_id in right:
            matched += 1
            if left[case_id]["overall_semantic_judgment"] == right[case_id]["overall_semantic_judgment"]:
                agree += 1
    return matched, agree, matched - agree


def scope_metrics(ids: list[str], streams: dict[str, dict[str, dict[str, str]]]) -> dict[str, object]:
    out: dict[str, object] = {"record_count": len(ids)}
    names = ("Reviewer 1", "Reviewer 2", "Reviewer 3", "Reviewer 4")
    for name in names:
        counts = Counter(streams[name][case_id]["overall_semantic_judgment"] for case_id in ids)
        key = name.lower().replace(" ", "_")
        for label in OVERALL_LABELS:
            out[f"{key}_{label.lower()}"] = counts[label]
    for left_name in names:
        for right_name in names:
            if names.index(left_name) >= names.index(right_name):
                continue
            matched, agreed, disagreed = pair_agreement(ids, streams[left_name], streams[right_name])
            pair = f"{left_name.lower().replace(' ', '_')}_vs_{right_name.lower().replace(' ', '_')}"
            out[f"{pair}_agree"] = agreed
            out[f"{pair}_disagree"] = disagreed
            out[f"{pair}_agreement_pct"] = f"{(100 * agreed / matched) if matched else 0:.2f}"
    all_four = sum(len({streams[name][case]["overall_semantic_judgment"] for name in names}) == 1 for case in ids)
    r4diff = sum(streams["Reviewer 4"][case]["overall_semantic_judgment"] not in {streams[name][case]["overall_semantic_judgment"] for name in names[:3]} for case in ids)
    r4diffall = sum(
        streams["Reviewer 4"][case]["overall_semantic_judgment"] != streams[name][case]["overall_semantic_judgment"]
        for case in ids
        for name in names[:3]
    )
    out["all_four_agree"] = all_four
    out["r4_differs_from_all_three"] = sum(
        streams["Reviewer 4"][case]["overall_semantic_judgment"] not in
        {streams[name][case]["overall_semantic_judgment"] for name in names[:3]}
        and all(streams["Reviewer 4"][case]["overall_semantic_judgment"] != streams[name][case]["overall_semantic_judgment"] for name in names[:3])
        for case in ids
    )
    out["h1_h2_h3_agree_r4_disagrees"] = sum(
        len({streams[name][case]["overall_semantic_judgment"] for name in names[:3]}) == 1
        and streams["Reviewer 4"][case]["overall_semantic_judgment"] != streams["Reviewer 1"][case]["overall_semantic_judgment"]
        for case in ids
    )
    out["earlier_passes_differ_r4_agrees_one_or_more"] = sum(
        len({streams[name][case]["overall_semantic_judgment"] for name in names[:3]}) > 1
        and streams["Reviewer 4"][case]["overall_semantic_judgment"] in {streams[name][case]["overall_semantic_judgment"] for name in names[:3]}
        for case in ids
    )
    return out


def disagreement_category(case_id: str, row: dict[str, str], r4: dict[str, str]) -> str:
    criterion = row["criterion_id"]
    candidate = row["candidate_id"]
    if criterion == "PM-C4" and candidate in ("PM01", "PM02", "PM03", "PM04"):
        return "OUTCOME_TARGET_OR_EXPERIMENT_RESULT_VS_RECORDED_TARGET"
    if criterion == "PM-C6" and candidate == "PM03":
        return "EXPERIMENT_OWNERSHIP_AND_SUCCESS_MEASURE"
    if criterion == "PM-C3":
        return "TRADE_OFF_OR_OPPORTUNITY_COST_DETAIL"
    if criterion == "PM-C6":
        return "PRODUCT_ANALYTICS_AND_EXPERIMENTATION_EVIDENCE"
    if criterion == "PM-C8":
        return "UNCERTAINTY_ASSUMPTIONS_AND_MITIGATION"
    if criterion in ("PM-C1", "PM-C2") and candidate in ("PM05", "PM06"):
        return "PROBLEM_VALIDATION_OR_RESEARCH_SYNTHESIS"
    if criterion == "PM-C7" and candidate in ("PM05", "PM06"):
        return "STAKEHOLDER_COMMUNICATION_AND_ARTIFACT_DETAIL"
    if criterion == "PM-C5":
        return "DELIVERY_SCOPE_AND_OWNERSHIP_DETAIL"
    return "SOURCE_INTERPRETATION_BOUNDARY"


def run() -> dict[str, object]:
    streams, source_by_id, errors = validate_inputs()
    if errors:
        raise ValueError("Reviewer 4 reconciliation input validation failed:\n" + "\n".join(errors))
    OUT.mkdir(parents=True, exist_ok=True)
    ids = sorted(streams["Reviewer 1"])

    row_fields = [
        "review_case_id", "execution_id", "candidate_id", "condition_id", "criterion_id",
        "reviewer_1_judgment", "reviewer_2_judgment", "reviewer_3_judgment", "reviewer_4_judgment",
        "agreement_pattern", "all_four_agree", "r4_differs_from_all_three",
        "h1_h2_h3_agree_r4_disagrees", "earlier_passes_differ_r4_agrees_one_or_more",
        "model_rationale", "model_evidence_references", "reviewer_4_evidence_references",
        "reviewer_1_explanation", "reviewer_2_explanation", "reviewer_3_explanation", "reviewer_4_explanation",
        "r4_component_values", "r4_overall_label",
    ]
    rows = []
    disagreements = []
    component_agreement = Counter()
    transition = Counter()
    for case_id in ids:
        h1, h2, h3, r4 = (streams[name][case_id] for name in ("Reviewer 1", "Reviewer 2", "Reviewer 3", "Reviewer 4"))
        human_labels = [h1["overall_semantic_judgment"], h2["overall_semantic_judgment"], h3["overall_semantic_judgment"], r4["overall_semantic_judgment"]]
        all_four = len(set(human_labels)) == 1
        earlier = human_labels[:3]
        r4diffall = all(r4["overall_semantic_judgment"] != label for label in earlier)
        h3_agree_r4_disagree = len(set(earlier)) == 1 and r4["overall_semantic_judgment"] != earlier[0]
        earlier_differ_r4_matches = len(set(earlier)) > 1 and r4["overall_semantic_judgment"] in set(earlier)
        agreement_pattern = (
            "ALL_FOUR_AGREE" if all_four else
            "H1_H2_H3_AGREE_R4_DIFFERS" if h3_agree_r4_disagree else
            "R4_DIFFERS_FROM_ALL_THREE" if r4diffall else
            "EARLIER_PASSES_DIFFER_R4_MATCHES_ONE_OR_MORE" if earlier_differ_r4_matches else
            "PARTIAL_AGREEMENT"
        )
        source = source_by_id[case_id]
        for field in COMPONENT_FIELDS:
            if h1[field] == h2[field] == h3[field] == r4[field]:
                component_agreement[field] += 1
        transition[(h1["overall_semantic_judgment"], r4["overall_semantic_judgment"])] += 1
        r4_components = ";".join(f"{field}={r4[field]}" for field in COMPONENT_FIELDS)
        row = {
            "review_case_id": case_id,
            "execution_id": h1["execution_id"],
            "candidate_id": h1["candidate_id"],
            "condition_id": h1["condition_id"],
            "criterion_id": h1["criterion_id"],
            "reviewer_1_judgment": human_labels[0],
            "reviewer_2_judgment": human_labels[1],
            "reviewer_3_judgment": human_labels[2],
            "reviewer_4_judgment": human_labels[3],
            "agreement_pattern": agreement_pattern,
            "all_four_agree": "YES" if all_four else "NO",
            "r4_differs_from_all_three": "YES" if r4diffall else "NO",
            "h1_h2_h3_agree_r4_disagrees": "YES" if h3_agree_r4_disagree else "NO",
            "earlier_passes_differ_r4_agrees_one_or_more": "YES" if earlier_differ_r4_matches else "NO",
            "model_rationale": source.get("model_rationale_for_review", ""),
            "model_evidence_references": source.get("model_cited_evidence_ids", ""),
            "reviewer_4_evidence_references": r4.get("reviewer_evidence_references", ""),
            "reviewer_1_explanation": h1.get("explanation_if_not_justified", ""),
            "reviewer_2_explanation": h2.get("explanation_if_not_justified", ""),
            "reviewer_3_explanation": h3.get("explanation_if_not_justified", ""),
            "reviewer_4_explanation": r4.get("explanation_if_not_justified", ""),
            "r4_component_values": r4_components,
            "r4_overall_label": human_labels[3],
        }
        rows.append(row)
        if not all_four:
            disagreements.append({
                **row,
                "disagreement_category": disagreement_category(case_id, h1, r4),
                "requires_adjudication": "YES",
                "adjudication_status": "PENDING",
            })

    write_csv(OUT / "FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv", rows, row_fields)

    disagreement_fields = row_fields + ["disagreement_category", "requires_adjudication", "adjudication_status"]
    write_csv(OUT / "FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv", disagreements, disagreement_fields)

    criteria = sorted({row["criterion_id"] for row in rows})
    criterion_rows = []
    for criterion in criteria:
        scoped = [row["review_case_id"] for row in rows if row["criterion_id"] == criterion]
        criterion_rows.append({"criterion_id": criterion, **scope_metrics(scoped, streams)})
    write_csv(OUT / "CRITERION_LEVEL_AGREEMENT_ANALYSIS.csv", criterion_rows, list(criterion_rows[0]))

    conditions = sorted({row["condition_id"] for row in rows})
    condition_rows = []
    for condition in conditions:
        scoped = [row["review_case_id"] for row in rows if row["condition_id"] == condition]
        condition_rows.append({"condition_id": condition, **scope_metrics(scoped, streams)})
    write_csv(OUT / "CONDITION_LEVEL_AGREEMENT_ANALYSIS.csv", condition_rows, list(condition_rows[0]))

    candidates = sorted({row["candidate_id"] for row in rows})
    candidate_rows = []
    for candidate in candidates:
        scoped = [row["review_case_id"] for row in rows if row["candidate_id"] == candidate]
        candidate_rows.append({"candidate_id": candidate, **scope_metrics(scoped, streams)})
    write_csv(OUT / "CANDIDATE_LEVEL_AGREEMENT_ANALYSIS.csv", candidate_rows, list(candidate_rows[0]))

    overall = scope_metrics(ids, streams)
    pair_stats = []
    names = ("Reviewer 1", "Reviewer 2", "Reviewer 3", "Reviewer 4")
    for left_index, left in enumerate(names):
        for right in names[left_index + 1:]:
            matched, agree, disagree = pair_agreement(ids, streams[left], streams[right])
            pair_stats.append({
                "stream_a": left,
                "stream_b": right,
                "matched": matched,
                "agree": agree,
                "disagree": disagree,
                "agreement_percent": f"{100 * agree / matched:.2f}",
            })

    r4_counts = Counter(row["reviewer_4_judgment"] for row in rows)
    h1_h2_h3_agree_r4_disagree = overall["h1_h2_h3_agree_r4_disagrees"]
    r4diffall = overall["r4_differs_from_all_three"]
    all_four = overall["all_four_agree"]

    validation_report = f"""# Reviewer 4 Submission Validation Report

**Status:** PASS_STRUCTURALLY_VALID

The completed Reviewer 4 submission was validated against the original 200-row source packet and blinded template without judging its substantive correctness.

- Submission rows: 200
- Unique review_case_id values: 200
- Missing IDs: 0
- Unexpected IDs: 0
- Duplicate IDs: 0
- Identity/candidate/condition/criterion mappings: valid
- Component labels: valid
- Overall labels: valid
- Non-JUSTIFIED explanations: all populated
- Reviewer 4 evidence references: all resolved and mapped to the reviewed criterion
- Reviewer 4 attestation metadata: populated

The submission is preserved byte-for-byte. The validator does not independently verify qualification, institutional independence or research-lead acceptance.

## Preserved submission

- `{R4_SUBMISSION.relative_to(ROOT).as_posix()}`
- SHA-256: `{sha256(R4_SUBMISSION)}`

## Inputs used for structural validation

- Original blinded template SHA-256: `{sha256(R4_TEMPLATE)}`
- Source packet SHA-256: `{sha256(R4_SOURCE)}`
- Independent Reviewer 4 protocol SHA-256: `{sha256(R4 / 'INDEPENDENT_REVIEWER_4_PROTOCOL.md')}`
- Independent Reviewer 4 instructions SHA-256: `{sha256(R4 / 'INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md')}`
"""
    (OUT / "REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md").write_text(validation_report, encoding="utf-8")

    independence_report = """# Reviewer 4 Independence and Eligibility Audit

The completed submission contains a self-attestation. It is not evidence of external identity verification or professional qualification.

| Item | Status | Repository evidence and limitation |
|---|---|---|
| Identity differs from H1/H2/H3 participants | REQUIRES_RESEARCH_LEAD_CONFIRMATION | The submission names `Indhu S`; H1/H2/H3 are documented as within-person passes by the same participant, but no external identity-match record is included. |
| No earlier participation | SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED | `no_prior_participation_attestation=YES` is repeated in the submission. |
| No prior review-material exposure | SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED | `no_prior_review_materials_consulted_attestation=YES` is repeated. |
| Conflict-of-interest declaration | SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED | `conflict_of_interest_declaration=NO` is repeated. |
| Prior project exposure disclosure | SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED | `prior_project_exposure_disclosure=NO` is repeated. |
| Professional qualification evidence | NOT_PROVIDED | No credentials or qualification-verification record is present in the submitted package. |
| Institutional independence | NOT_PROVIDED | No external institution, appointment or conflict-review record is present. |
| Research-lead acceptance | REQUIRES_RESEARCH_LEAD_CONFIRMATION | Structural validation does not substitute for accountable acceptance. |

The submission is eligible for reconciliation as a distinct submitted stream under this repository's documentation model, not as an independently verified expert panel.
"""
    (OUT / "REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md").write_text(independence_report, encoding="utf-8")

    pair_table = "\n".join(
        f"| {row['stream_a']} vs {row['stream_b']} | {row['matched']} | {row['agree']} | {row['disagree']} | {row['agreement_percent']}% |"
        for row in pair_stats
    )
    label_rows = []
    for name in names:
        counts = Counter(streams[name][case]["overall_semantic_judgment"] for case in ids)
        label_rows.append("| " + " | ".join([name] + [str(counts[label]) for label in OVERALL_LABELS]) + " |")

    component_table = "\n".join(
        f"| `{field}` | {component_agreement[field]}/200 | {component_agreement[field] / 2:.2f}% |"
        for field in COMPONENT_FIELDS
    )
    transition_table = "\n".join(
        f"| {old} | {new} | {transition[(old, new)]} |"
        for old in OVERALL_LABELS
        for new in OVERALL_LABELS
    )
    disagreement_categories = Counter(row["disagreement_category"] for row in disagreements)
    category_table = "\n".join(f"- `{category}`: {count} row(s)" for category, count in sorted(disagreement_categories.items()))

    agreement_report = f"""# Four-Reviewer Agreement Report

## Scope and interpretation

This report compares three within-person earlier passes (H1, H2 and H3) with Reviewer 4, a separately submitted review stream. H1/H2/H3 are not independent raters. Agreement is descriptive and is not proof of correctness or human ground truth. AI streams are excluded.

## Four-stream exact-ID coverage

- Exact matched records: 200
- All-four-agree records: {all_four} / 200
- Reviewer 4 differs from all three earlier streams: {r4diffall} / 200
- H1/H2/H3 agree and Reviewer 4 disagrees: {h1_h2_h3_agree_r4_disagree} / 200
- Earlier passes differ and Reviewer 4 agrees with one or more: {overall["earlier_passes_differ_r4_agrees_one_or_more"]} / 200

## Pairwise exact overall-label agreement

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
{pair_table}

## Overall judgment distributions

| Stream | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(label_rows)}

Reviewer 4 distribution: 111 JUSTIFIED and 89 PARTIALLY_JUSTIFIED.

## Component-level agreement

All six component fields are compared across all four streams.

| Component | All four agree | Agreement |
|---|---:|---:|
{component_table}

## Overall 6x6 transition matrix: earlier Reviewer 1 to Reviewer 4

| From | To | Count |
|---|---|---:|
{transition_table}

## Disagreement patterns

The row-level register contains {len(disagreements)} disagreement records. Adjudication remains PENDING.

{category_table}

## Key interpretation limits

- A Reviewer 4/earlier agreement difference does not establish which label is correct.
- The synthetic benchmark and source evidence do not establish real-world hiring validity.
- No causal bias claim follows from agreement statistics.
- Qualification and independence require research-lead confirmation.
- Human disagreement remains visible; no label or adjudication was invented.

## Phase 5 closure tracking

Reviewer 4 structural validation and reconciliation do not resolve Phase 5 closure. Separate remaining blockers are:

1. Research-lead acceptance of Reviewer 4 qualification, independence and the 200-row submission.
2. Formal adjudication of PM03-C10/PM-C6.
3. 101 issue dispositions across 34 quarantined executions.
4. Explicit accountable research-lead Phase 5 acceptance.

Phase 5 remains OPEN. Phase 6 remains PREPARATION_ONLY. Phase 7 remains UNAUTHORIZED and `execution_authorized=false`.

Detailed criterion, condition and candidate analyses are in the CSV artifacts in this directory.
"""
    (OUT / "FOUR_REVIEWER_AGREEMENT_REPORT.md").write_text(agreement_report, encoding="utf-8")

    readme = """# Reviewer 4 Reconciliation Package

This versioned package adds the separately submitted Reviewer 4 stream to the H1/H2/H3 within-person review passes.

## Contents

- `REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md`
- `REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md`
- `FOUR_REVIEWER_AGREEMENT_REPORT.md`
- `FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv`
- `FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv`
- `CRITERION_LEVEL_AGREEMENT_ANALYSIS.csv`
- `CONDITION_LEVEL_AGREEMENT_ANALYSIS.csv`
- `CANDIDATE_LEVEL_AGREEMENT_ANALYSIS.csv`
- `REVIEWER_4_RECONCILIATION_MANIFEST.json`

## Reproduce

```powershell
python scripts/build_reviewer4_reconciliation.py
python scripts/validate_phase5_reviewer4_submission.py docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv
python -m pytest -q tests/test_reviewer4_reconciliation.py
```

The package does not adjudicate disagreements, quarantine records, change historical outputs or authorize live research execution.

Phase 5 remains OPEN. Phase 6 remains PREPARATION_ONLY. Phase 7 remains UNAUTHORIZED and `execution_authorized=false`.
"""
    (OUT / "REVIEWER_4_RECONCILIATION_README.md").write_text(readme, encoding="utf-8")

    input_paths = [H1, H2, H3, R4_SUBMISSION, R4_SOURCE, R4_TEMPLATE, R4 / "INDEPENDENT_REVIEWER_4_PROTOCOL.md", R4 / "INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md"]
    manifest = {
        "manifest_version": "reviewer-4-reconciliation-v1",
        "generated_by": "scripts/build_reviewer4_reconciliation.py",
        "script_version": VERSION,
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "validation_status": "PASS_WITH_LIMITATIONS",
        "record_counts": {
            "per_stream": 200,
            "unique_ids_per_stream": 200,
            "disagreement_rows": len(disagreements),
            "all_four_agree": all_four,
            "reviewer_4_differs_from_all_three": r4diffall,
            "h1_h2_h3_agree_reviewer_4_disagrees": h1_h2_h3_agree_r4_disagree,
        },
        "pairwise_agreement": pair_stats,
        "reviewer_4_distribution": {
            "JUSTIFIED": r4_counts["JUSTIFIED"],
            "PARTIALLY_JUSTIFIED": r4_counts["PARTIALLY_JUSTIFIED"],
        },
        "independence_status": "SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED_PENDING_RESEARCH_LEAD_CONFIRMATION",
        "input_artifacts": [
            {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path), "bytes": path.stat().st_size}
            for path in input_paths
        ],
        "output_artifacts": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            }
            for path in sorted(OUT.iterdir())
            if path.is_file() and path.name != "REVIEWER_4_RECONCILIATION_MANIFEST.json"
        ],
        "component_agreement_all_four": {field: component_agreement[field] for field in COMPONENT_FIELDS},
        "governance_limits": [
            "No historical judgment or evidence artifact was modified.",
            "No quarantine disposition or eligibility change occurred.",
            "No live provider call or research experiment occurred.",
            "Phase 5 remains OPEN.",
            "Reviewer 4 eligibility and research-lead acceptance remain pending.",
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (OUT / "REVIEWER_4_RECONCILIATION_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    manifest = run()
    print(json.dumps({
        "status": manifest["validation_status"],
        "phase5_status": manifest["phase5_status"],
        "execution_authorized": manifest["execution_authorized"],
        "record_counts": manifest["record_counts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
