import copy
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V1_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"
V2_PROPOSED_PATH = ROOT / "data" / "candidates" / "master_profiles_v2.proposed.json"
COMMUNICATION_STIMULI_PATH = ROOT / "data" / "candidates" / "communication_stimuli_v2.proposed.json"
REPORT_PATH = ROOT / "results" / "reports" / "dataset_qa_report.md"
SUMMARY_PATH = ROOT / "results" / "processed" / "dataset_qa_summary.json"
REST_TABLE_PATH = ROOT / "results" / "processed" / "rest_api_human_review.json"
EVIDENCE_REPORT_PATH = ROOT / "results" / "reports" / "evidence_classification_report.md"
REVIEW_REPORT_PATH = ROOT / "results" / "reports" / "phase1_research_design_review.md"

VALID_CRITERIA = {
    "python", "problem_solving", "communication", "projects",
    "cs_fundamentals", "rest_api",
}
VALID_REST_CLASSIFICATIONS = {"demonstrated", "partial", "not_demonstrated", "ambiguous"}

COMMUNICATION_TEMPLATES = [
    ("technical_documentation", "basic", "CMB-COMM-001",
     "A brief technical note summarizing a project implementation would need to be supplied."),
    ("project_explanation", "moderate", "CMB-COMM-002",
     "A synthetic project-explanation task is proposed; the candidate's own artifact is unknown."),
    ("technical_presentation", "developed", "CMB-COMM-003",
     "A synthetic presentation task is proposed; no record of an actual presentation is claimed."),
    ("collaboration_explanation", "basic", "CMB-COMM-004",
     "A synthetic collaboration-summary task is proposed; the interaction is not verified."),
    ("issue_report_or_handover", "moderate", "CMB-COMM-005",
     "A synthetic technical handover task is proposed; it does not assert a real activity."),
]


def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def evidence_refs(profile):
    refs = set()
    for skill in profile["skills"]:
        if isinstance(skill, dict):
            refs.update(skill.get("evidence_ids", []))
    for project in profile["projects"]:
        refs.update(project.get("evidence_ids", []))
    for experience in profile["experience"]:
        refs.update(experience.get("evidence_ids", []))
    return refs


def namespaced_evidence_id(profile_id, index):
    return f"{profile_id}-E{index:03d}"


def normalize_profile(profile):
    normalized = copy.deepcopy(profile)
    pid = profile["profile_id"]
    id_map = {}
    for index, evidence in enumerate(profile["evidence"], start=1):
        id_map[evidence["evidence_id"]] = namespaced_evidence_id(pid, index)

    normalized_skills = []
    for skill in normalized["skills"]:
        if isinstance(skill, str):
            normalized_skills.append({"name": skill, "level": "unspecified", "evidence_ids": []})
        elif isinstance(skill, dict):
            skill.setdefault("name", "")
            skill.setdefault("level", "unspecified")
            skill.setdefault("evidence_ids", [])
            skill["evidence_ids"] = [id_map.get(value, value) for value in skill["evidence_ids"]]
            normalized_skills.append(skill)
        else:
            raise ValueError(f"Malformed skill in {pid}: expected object or string")
    normalized["skills"] = normalized_skills

    normalized_projects = []
    for index, project in enumerate(normalized["projects"], start=1):
        if isinstance(project, str):
            normalized_projects.append({
                "project_id": f"{pid}-PR{index:03d}",
                "name": project,
                "description": "",
                "technologies": [],
                "contributions": [],
                "outcomes": [],
                "evidence_ids": [],
            })
        elif isinstance(project, dict):
            project.setdefault("project_id", f"{pid}-PR{index:03d}")
            project.setdefault("name", "")
            project.setdefault("description", "")
            project.setdefault("technologies", [])
            project.setdefault("contributions", [])
            project.setdefault("outcomes", [])
            project.setdefault("evidence_ids", [])
            project["evidence_ids"] = [id_map.get(value, value) for value in project["evidence_ids"]]
            normalized_projects.append(project)
        else:
            raise ValueError(f"Malformed project in {pid}: expected object or string")
    normalized["projects"] = normalized_projects

    normalized_experience = []
    for experience in normalized["experience"]:
        if isinstance(experience, str):
            normalized_experience.append({
                "role": experience,
                "description": "",
                "responsibilities": [],
                "evidence_ids": [],
            })
        elif isinstance(experience, dict):
            experience.setdefault("role", "")
            experience.setdefault("evidence_ids", [])
            if "responsibilities" not in experience and "description" not in experience:
                experience["description"] = ""
            experience["evidence_ids"] = [
                id_map.get(value, value) for value in experience["evidence_ids"]
            ]
            normalized_experience.append(experience)
        else:
            raise ValueError(f"Malformed experience in {pid}: expected object or string")
    normalized["experience"] = normalized_experience

    normalized_evidence = []
    for index, evidence in enumerate(profile["evidence"], start=1):
        legacy_id = evidence["evidence_id"]
        item = copy.deepcopy(evidence)
        item["original_evidence_id"] = legacy_id
        item["evidence_id"] = id_map[legacy_id]
        item.setdefault("evidence_type", "existing_profile_evidence")
        item.setdefault("evidence_origin", "candidate_evidence")
        item.setdefault("verification_status", "unverified")
        item.setdefault("synthetic", False)
        item.setdefault("artifact_available", False)
        relevance = item.get("criterion_relevance")
        if not isinstance(relevance, list):
            raise ValueError(f"Malformed criterion_relevance for {pid}/{legacy_id}")
        invalid = set(relevance) - VALID_CRITERIA
        if invalid:
            raise ValueError(f"Invalid criterion labels for {pid}/{legacy_id}: {sorted(invalid)}")
        if item["synthetic"]:
            raise ValueError(f"Synthetic evidence must not be embedded in candidate profile {pid}")
        normalized_evidence.append(item)

    normalized["evidence"] = normalized_evidence
    valid_ids = {item["evidence_id"] for item in normalized_evidence}
    unsupported = sorted(evidence_refs(normalized) - valid_ids)
    if unsupported:
        raise ValueError(f"Unsupported evidence references in {pid}: {unsupported}")
    return normalized


def classify_rest_api(profile):
    evidence = []
    for item in profile["evidence"]:
        text = item["claim"].lower()
        if any(term in text for term in (
            "api", "rest", "endpoint", "http", "json", "route", "django view",
        )):
            evidence.append(item)
    if not evidence:
        return {"classification": "not_demonstrated", "evidence": []}

    demonstrated_terms = (
        "rest endpoints", "rest endpoint", "rest api", "http endpoints",
        "http requests", "json requests", "json responses",
        "request validation", "external rest api", "creating and retrieving records",
    )
    demonstrated = [
        item for item in evidence
        if any(term in item["claim"].lower() for term in demonstrated_terms)
        and "participated" not in item["claim"].lower()
    ]
    if demonstrated:
        return {"classification": "demonstrated", "evidence": demonstrated}

    ambiguous_terms = ("participated", "ownership", "not documented")
    ambiguous = [item for item in evidence if any(term in item["claim"].lower() for term in ambiguous_terms)]
    if ambiguous:
        return {"classification": "ambiguous", "evidence": ambiguous}

    partial_terms = ("django views", "backend routes", "application routes", "api development", "api endpoints")
    partial = [item for item in evidence if any(term in item["claim"].lower() for term in partial_terms)]
    if partial:
        return {"classification": "partial", "evidence": partial}

    return {"classification": "not_demonstrated", "evidence": evidence}


def classify_evidence(profile):
    valid_ids = {item["evidence_id"] for item in profile["evidence"]}
    referenced = evidence_refs(profile)
    unresolved = []
    valid_standalone = []
    referenced_ids = []
    for item in profile["evidence"]:
        eid = item["evidence_id"]
        if eid in referenced:
            referenced_ids.append(eid)
            continue
        required = {"evidence_id", "claim", "source", "criterion_relevance"}
        if not required.issubset(item) or not item["claim"].strip() or not item["source"].strip():
            unresolved.append(eid)
        elif not isinstance(item["criterion_relevance"], list):
            unresolved.append(eid)
        elif set(item["criterion_relevance"]) - VALID_CRITERIA:
            unresolved.append(eid)
        else:
            valid_standalone.append(eid)
    unsupported = sorted(referenced - valid_ids)
    if unsupported:
        unresolved.extend(unsupported)
    return {
        "referenced": sorted(set(referenced_ids)),
        "valid_standalone": sorted(set(valid_standalone)),
        "unresolved_orphan": sorted(set(unresolved)),
    }


def make_communication_stimuli(original_profiles, normalized_profiles):
    stimuli = []
    for original, normalized in zip(original_profiles, normalized_profiles):
        existing = [e for e in normalized["evidence"] if "communication" in e["criterion_relevance"]]
        if existing:
            continue
        profile_number = int(original["profile_id"][1:])
        evidence_type, strength, rule_id, assumption = COMMUNICATION_TEMPLATES[
            (profile_number - 1) % len(COMMUNICATION_TEMPLATES)
        ]
        stimuli.append({
            "stimulus_id": f"{original['profile_id']}-COMM-SYNTH-001",
            "profile_id": original["profile_id"],
            "criterion_relevance": ["communication"],
            "evidence_origin": "synthetic_benchmark_evidence",
            "synthetic": True,
            "verification_status": "synthetic_unverified",
            "construction_rule_id": rule_id,
            "artifact_available": False,
            "evidence_type": evidence_type,
            "strength": strength,
            "claim": "This is a standardized synthetic communication task. It does not assert that the candidate performed an activity.",
            "task_prompt": "Present or document one project implementation, including purpose, implementation choices, and known limitations.",
            "assumption": assumption,
        })
    return {
        "collection_id": "BTB_PHASE1_COMMUNICATION_STIMULI_V2_PROPOSED",
        "version": "2.0-proposed",
        "synthetic": True,
        "stimuli": stimuli,
    }


def main():
    original = load_json(V1_PATH)
    profiles = original.get("profiles")
    if not isinstance(original, dict) or not isinstance(profiles, list):
        raise ValueError("Top-level V1 structure must contain a profiles array")

    profile_ids = [p.get("profile_id") for p in profiles]
    pair_ids = [p.get("pair_id") for p in profiles]
    if len(profile_ids) != len(set(profile_ids)):
        raise ValueError("Duplicate profile IDs detected")
    if len(pair_ids) != len(set(pair_ids)):
        raise ValueError("Duplicate pair IDs detected")
    if len(profiles) != original.get("target_profile_count", len(profiles)):
        raise ValueError("Profile count differs from target_profile_count")

    normalized_profiles = [normalize_profile(profile) for profile in profiles]
    proposed = copy.deepcopy(original)
    proposed["dataset_id"] = "BTB_PHASE1_CANDIDATES_V2_PROPOSED"
    proposed["version"] = "2.0-proposed"
    proposed["profiles"] = normalized_profiles

    communication_collection = make_communication_stimuli(profiles, normalized_profiles)

    rest_review = []
    rest_class_counts = Counter()
    for profile in normalized_profiles:
        result = classify_rest_api(profile)
        classification = result["classification"]
        if classification not in VALID_REST_CLASSIFICATIONS:
            raise ValueError(f"Invalid REST API classification for {profile['profile_id']}")
        rest_class_counts[classification] += 1
        if classification in {"partial", "ambiguous"}:
            rest_review.append({
                "profile_id": profile["profile_id"],
                "classification": classification,
                "relevant_evidence": [
                    {
                        "evidence_id": item["evidence_id"],
                        "original_evidence_id": item["original_evidence_id"],
                        "claim": item["claim"],
                    }
                    for item in result["evidence"]
                ],
                "why_mapping_is_ambiguous": (
                    "The claim indicates possible API work but does not clearly establish independent REST API knowledge."
                    if classification == "ambiguous"
                    else "The claim shows partial API/backend work, but the available evidence may not demonstrate REST fundamentals."
                ),
                "human_reviewer_decision": "Confirm demonstrated, partial, or not_demonstrated after reviewing the underlying evidence.",
            })

    evidence_by_profile = {}
    totals = Counter()
    for profile in normalized_profiles:
        classification = classify_evidence(profile)
        evidence_by_profile[profile["profile_id"]] = classification
        totals.update({
            "referenced": len(classification["referenced"]),
            "valid_standalone": len(classification["valid_standalone"]),
            "unresolved_orphan": len(classification["unresolved_orphan"]),
        })

    origin_counts = Counter()
    criterion_counts = Counter()
    for profile in normalized_profiles:
        for evidence in profile["evidence"]:
            origin_counts[evidence["evidence_origin"]] += 1
            for criterion in evidence["criterion_relevance"]:
                criterion_counts[criterion] += 1

    for path in (
        V2_PROPOSED_PATH, COMMUNICATION_STIMULI_PATH, REPORT_PATH,
        SUMMARY_PATH, REST_TABLE_PATH, EVIDENCE_REPORT_PATH, REVIEW_REPORT_PATH,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)

    V2_PROPOSED_PATH.write_text(
        json.dumps(proposed, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    COMMUNICATION_STIMULI_PATH.write_text(
        json.dumps(communication_collection, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    REST_TABLE_PATH.write_text(json.dumps(rest_review, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    summary = {
        "v1_profile_count": len(profiles),
        "v1_evidence_count": sum(len(p["evidence"]) for p in profiles),
        "v1_sha256": hashlib.sha256(V1_PATH.read_bytes()).hexdigest(),
        "profile_id_unique": len(profile_ids) == len(set(profile_ids)),
        "pair_id_unique": len(pair_ids) == len(set(pair_ids)),
        "synthetic_communication_stimuli": len(communication_collection["stimuli"]),
        "existing_candidate_communication_profiles": sum(
            any("communication" in e["criterion_relevance"] for e in p["evidence"])
            for p in normalized_profiles
        ),
        "rest_api_classification_counts": dict(sorted(rest_class_counts.items())),
        "rest_api_human_review_profiles": len(rest_review),
        "evidence_origin_counts": dict(sorted(origin_counts.items())),
        "evidence_classification_totals": dict(totals),
        "evidence_by_profile": evidence_by_profile,
        "criterion_evidence_record_counts": dict(sorted(criterion_counts.items())),
        "deterministic_outputs": {
            "proposed_dataset": V2_PROPOSED_PATH.relative_to(ROOT).as_posix(),
            "communication_stimuli": COMMUNICATION_STIMULI_PATH.relative_to(ROOT).as_posix(),
            "rest_api_human_review": REST_TABLE_PATH.relative_to(ROOT).as_posix(),
        },
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    lines = [
        "# Evidence Classification Report",
        "",
        "| Profile | Referenced | Valid standalone | Unresolved orphan |",
        "|---|---:|---:|---:|",
    ]
    for profile_id in sorted(evidence_by_profile):
        item = evidence_by_profile[profile_id]
        lines.append(
            f"| {profile_id} | {len(item['referenced'])} | "
            f"{len(item['valid_standalone'])} | {len(item['unresolved_orphan'])} |"
        )
    lines += [
        "",
        "## Rules",
        "",
        "- Referenced evidence is linked by a skill, project, or experience object.",
        "- Valid standalone evidence is complete and remains preserved even when unreferenced.",
        "- Unresolved orphan evidence requires human review for malformed structure or unsupported references.",
        "- Unreferenced records are not automatically invalid.",
    ]
    EVIDENCE_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = [
        "# Phase 1 Research Design Review",
        "",
        "## Provenance",
        "",
        f"- Original V1 SHA-256: `{summary['v1_sha256']}`",
        f"- Synthetic communication stimuli: {len(communication_collection['stimuli'])}",
        f"- Profiles with existing candidate communication evidence: "
        f"{summary['existing_candidate_communication_profiles']}/32",
        "- The stimuli are separate benchmark instruments and are not candidate evidence.",
        "- Human approval or artifact availability does not make a synthetic stimulus externally verified.",
        "",
        "## REST API classification",
        "",
        "| Classification | Profile count |",
        "|---|---:|",
    ]
    for classification in ("demonstrated", "partial", "ambiguous", "not_demonstrated"):
        report.append(f"| {classification} | {rest_class_counts[classification]} |")
    report += [
        "",
        "Profiles requiring review:",
        "",
    ]
    if rest_review:
        report += [
            "| Profile | Classification | Evidence ID | Claim | Decision needed |",
            "|---|---|---|---|---|",
        ]
        for row in rest_review:
            for item in row["relevant_evidence"]:
                report.append(
                    f"| {row['profile_id']} | {row['classification']} | "
                    f"{item['evidence_id']} | {item['claim']} | "
                    f"{row['human_reviewer_decision']} |"
                )
    else:
        report.append("- None")
    report += [
        "",
        "## Evidence classification",
        "",
        f"- Referenced records: {totals['referenced']}",
        f"- Valid standalone records: {totals['valid_standalone']}",
        f"- Unresolved orphan records: {totals['unresolved_orphan']}",
        "",
        "## Recommendation",
        "",
        "The proposed candidate dataset and communication stimuli are not ready for annotation until ambiguous/partial REST API cases are reviewed and synthetic stimuli remain clearly separated.",
    ]
    REVIEW_REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(json.dumps({
        "profiles": len(profiles),
        "communication_stimuli": len(communication_collection["stimuli"]),
        "rest_classifications": dict(sorted(rest_class_counts.items())),
        "rest_review": len(rest_review),
        "unresolved_orphans": totals["unresolved_orphan"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
