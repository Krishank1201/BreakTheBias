import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V1_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"
STIMULI_PATH = ROOT / "data" / "candidates" / "communication_stimuli_v2.proposed.json"
REST_OUT = ROOT / "data" / "reviews" / "rest_api_review_v1.json"
STANDALONE_OUT = ROOT / "data" / "reviews" / "standalone_evidence_review_v1.json"
LOG_OUT = ROOT / "data" / "reviews" / "adjudication_log_v1.json"
ISSUES_OUT = ROOT / "data" / "reviews" / "adjudication_issues_v1.json"
REPORT_OUT = ROOT / "results" / "reports" / "phase1_adjudication_preparation_report.md"

EXPECTED_V1_SHA256 = "d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55"

REST_CASES = {
    "P007": "E002",
    "P008": "E003",
    "P015": "E003",
    "P022": "E002",
}

REST_CLASSIFICATION_OPTIONS = [
    "demonstrated",
    "partial",
    "not_demonstrated",
]

# Explicit record-level provenance audits for all 24 evidence items in P027-P032.
# Distinguishes source linkage (explicit vs partial) from external verification (unverified).
STANDALONE_PROVENANCE_AUDITS = {
    ("P027", "E001"): {
        "supported": [
            "Python application, reading student marks from CSV files, Python/CSV technologies, and data processing/validation contribution are stated in the project."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Source linkage does not provide external verification or code inspection outside the synthetic profile."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim aligns with the project description, technologies, and contribution, but remains externally unverified.",
    },
    ("P027", "E002"): {
        "supported": [
            "SQLite is listed in the project technologies array."
        ],
        "exceeds_source": [
            "Neither the project description nor the contribution states storing or retrieving student performance records with SQLite."
        ],
        "unsupported": [
            "Using SQLite to store and retrieve student performance records exceeds the narrative project description and contribution.",
            "No external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "SQLite appears only in the project technologies list; storing and retrieving records is not stated in the narrative description or contribution.",
    },
    ("P027", "E003"): {
        "supported": [
            "Data Structures and Database Management Systems appear in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present in the synthetic profile."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topics match the education coursework list, though completion is unverified.",
    },
    ("P028", "E001"): {
        "supported": [
            "Flask application exposing endpoints, Python/Flask technologies, and implementing API routes in contribution are stated."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external code verification or HTTP/REST contract artifact is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description, technologies, and contribution, but remains externally unverified.",
    },
    ("P028", "E002"): {
        "supported": [
            "Exposing endpoints for reporting and retrieving lost-and-found items using JSON requests and responses is stated in the project description."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external verification of endpoint implementation or JSON schema behavior is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description (reporting mapped to creating records), though externally unverified.",
    },
    ("P028", "E003"): {
        "supported": [
            "SQLite is listed in technologies and basic database operations appear in contribution."
        ],
        "exceeds_source": [
            "The project description does not mention SQLite or persistence."
        ],
        "unsupported": [
            "Specific SQLite persistence behavior exceeds the project description and is externally unverified."
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "SQLite is listed in technologies and basic database operations in contribution, but SQLite persistence is absent from the project description.",
    },
    ("P028", "E004"): {
        "supported": [
            "Object-Oriented Programming and Software Engineering appear in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topics match the education coursework list, though completion is unverified.",
    },
    ("P029", "E001"): {
        "supported": [
            "Creating Python scripts to implement and compare sorting and searching algorithms is explicitly stated in the project description and contribution."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external verification of script correctness or complexity is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description and contribution, but remains externally unverified.",
    },
    ("P029", "E002"): {
        "supported": [
            "Comparing algorithms and recording execution times for different input sizes is explicitly stated in the project description and contribution."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external verification of benchmarking data or methodology is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description and contribution, but remains externally unverified.",
    },
    ("P029", "E003"): {
        "supported": [
            "Documenting observations (description) and documenting results (contribution) are stated."
        ],
        "exceeds_source": [
            "Documenting 'implementation' is not stated in the project description or contribution."
        ],
        "unsupported": [
            "The claim extends beyond documented observations/results to assert documented implementation.",
            "No actual documentation artifact or external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "The project states documenting observations/results, not documenting implementation, and no documentation artifact is attached.",
    },
    ("P029", "E004"): {
        "supported": [
            "Algorithms, Operating Systems, and Computer Networks appear in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topics match the education coursework list, though completion is unverified.",
    },
    ("P030", "E001"): {
        "supported": [
            "Basic Python program using console input and output is stated in the project description and contribution."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external verification of the console application is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description and contribution, but remains externally unverified.",
    },
    ("P030", "E002"): {
        "supported": [
            "Converting values between units (description) and arithmetic operations (contribution) are stated."
        ],
        "exceeds_source": [],
        "unsupported": [
            "No external verification of code quality or test cases is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim matches the project description and contribution, but remains externally unverified.",
    },
    ("P030", "E003"): {
        "supported": [
            "Introduction to Programming appears in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topic matches the education coursework list, though completion is unverified.",
    },
    ("P031", "E001"): {
        "supported": [
            "Python backend with REST endpoints is stated in the project description; FastAPI appears in technologies."
        ],
        "exceeds_source": [
            "FastAPI is listed only in the technologies array and is not named in the project description or contribution."
        ],
        "unsupported": [
            "Use of FastAPI specifically is not substantiated by the narrative description or contribution.",
            "No external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "REST endpoints in Python are stated in the description, but FastAPI appears only in the technologies list.",
    },
    ("P031", "E002"): {
        "supported": [
            "Database relationships (description) and database operations (contribution) are stated; PostgreSQL and SQLAlchemy appear in technologies."
        ],
        "exceeds_source": [
            "PostgreSQL, SQLAlchemy, and 'relational' framing are absent from the project description and contribution."
        ],
        "unsupported": [
            "Specific PostgreSQL and SQLAlchemy implementation exceeds the narrative project description and contribution.",
            "No external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "PostgreSQL and SQLAlchemy appear only in technologies; the narrative description mentions only database relationships/operations.",
    },
    ("P031", "E003"): {
        "supported": [
            "Writing automated tests is stated in the project description and contribution; Pytest appears in technologies."
        ],
        "exceeds_source": [
            "Pytest is listed only in technologies and is not named in the project description or contribution."
        ],
        "unsupported": [
            "Use of Pytest specifically is not stated in the narrative description or contribution.",
            "No external test output or verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "Automated testing is stated in the narrative, while Pytest appears only in the technologies array.",
    },
    ("P031", "E004"): {
        "supported": [
            "Software Development Intern role and description ('Worked on backend API development and database integration in a small development team') directly match the claim."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Individual ownership scope within the small development team is unspecified.",
            "No external employer verification is present.",
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim directly reflects the experience description, though team attribution and external verification remain unestablished.",
    },
    ("P031", "E005"): {
        "supported": [
            "Data Structures, Algorithms, Database Management Systems, and Computer Networks appear in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topics match the education coursework list, though completion is unverified.",
    },
    ("P032", "E001"): {
        "supported": [
            "Backend application with endpoints (description) and implementing API endpoints (contribution) are stated; Django REST Framework appears in technologies."
        ],
        "exceeds_source": [
            "Neither 'REST APIs' nor 'Django REST Framework' appears in the project description or contribution."
        ],
        "unsupported": [
            "Specific REST semantics and Django REST Framework usage exceed the narrative description and contribution.",
            "No external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "API endpoints are stated in the narrative, while REST framing and Django REST Framework come only from technologies.",
    },
    ("P032", "E002"): {
        "supported": [
            "Using relational database models (description) and implementing database models (contribution) are stated; MySQL appears in technologies."
        ],
        "exceeds_source": [
            "'Designed' database models, 'database operations', and 'MySQL' are absent from the project description and contribution."
        ],
        "unsupported": [
            "Design ownership, database operations, and MySQL usage exceed the narrative description and contribution.",
            "No external verification is present.",
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "Using/implementing database models is stated, but design ownership, operations, and MySQL exceed the narrative text.",
    },
    ("P032", "E003"): {
        "supported": [
            "Implementing validation logic is stated in the project contribution, and endpoints appear in the project description."
        ],
        "exceeds_source": [
            "Validation logic is absent from the project description itself (present only in the contribution field)."
        ],
        "unsupported": [
            "The project description does not mention validation logic, and whether validation applies specifically to API endpoints is unverified externally."
        ],
        "link_status": "partial",
        "confidence": "medium",
        "exceeds_flag": True,
        "rationale": "Validation logic appears in the project contribution field rather than the project description.",
    },
    ("P032", "E004"): {
        "supported": [
            "Backend Development Intern role and description ('Contributed to API development, database integration, and testing for an internal application') match the claim."
        ],
        "exceeds_source": [],
        "unsupported": [
            "'Contributed to' leaves individual ownership scope unspecified, and no external employer verification is present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "The claim directly reflects the experience description, though individual scope and external verification remain unestablished.",
    },
    ("P032", "E005"): {
        "supported": [
            "Object-Oriented Programming, Data Structures, Database Systems, and Software Engineering appear in education coursework."
        ],
        "exceeds_source": [],
        "unsupported": [
            "Course completion, grades, and external transcript verification are not present."
        ],
        "link_status": "explicit",
        "confidence": "high",
        "exceeds_flag": False,
        "rationale": "Coursework topics match the education coursework list, though completion is unverified.",
    },
}

BASELINE_COMMUNICATION_AUDITS = {
    ("P010", "E007"): {
        "construct_relevance": "narrow_written_api_documentation_only",
        "supports": [
            "Narrowly indicates written documentation of API endpoints and example requests in the project outcome."
        ],
        "does_not_establish": [
            "Does not provide actual documentation text or artifact quality.",
            "Does not demonstrate explanation of technical tradeoffs/decisions or collaborative/verbal communication competence.",
        ],
    },
    ("P018", "E007"): {
        "construct_relevance": "narrow_written_api_documentation_only",
        "supports": [
            "Narrowly indicates creation of API usage documentation with endpoint descriptions and request examples."
        ],
        "does_not_establish": [
            "Does not provide actual documentation text or artifact quality.",
            "Does not demonstrate explanation of architectural decisions or broader technical communication competence.",
        ],
    },
    ("P029", "E003"): {
        "construct_relevance": "weak_observation_note_claim_exceeds_source",
        "supports": [
            "Project states documenting benchmarking observations/results."
        ],
        "does_not_establish": [
            "Claim adds 'implementation' documentation beyond the project description.",
            "No documentation artifact is attached, and a single note-taking claim does not establish communication competence.",
        ],
    },
}


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def evidence_by_id(profile):
    return {item["evidence_id"]: item for item in profile["evidence"]}


def rest_case(profile, evidence_id):
    pid = profile["profile_id"]
    evidence = evidence_by_id(profile)
    item = evidence[evidence_id]
    projects = profile["projects"]

    if pid == "P007":
        capabilities = [
            "Django application views are explicitly mentioned.",
            "Application models for feedback records are explicitly mentioned.",
            "PostgreSQL persistence is explicitly mentioned.",
        ]
        cannot_establish = [
            "HTTP method or route semantics.",
            "JSON request/response handling.",
            "REST resource design, status codes, or API validation.",
        ]
        attribution_status = "attributed"
        attributable_flag = True
        attributable = "The individual is stated as implementing the Django views and models."
        triage_flag = "rest_semantics_incomplete"
        ambiguity = "Framework and web application work is explicit, but REST API behavior is not."
    elif pid == "P008":
        capabilities = [
            "Creation of basic backend routes using Node.js is explicitly mentioned.",
        ]
        cannot_establish = [
            "Whether the routes implement REST resources.",
            "HTTP method usage, JSON payload handling, status codes, or API validation.",
        ]
        attribution_status = "attributed"
        attributable_flag = True
        attributable = "The claim explicitly attributes route creation to the candidate."
        triage_flag = "rest_semantics_incomplete"
        ambiguity = "Backend routes are explicit, but REST semantics are not established."
    elif pid == "P015":
        capabilities = [
            "Flask routes are explicitly mentioned.",
            "Issue submission functionality is explicitly mentioned.",
            "Route-based retrieval and basic input validation appear in project contributions.",
        ]
        cannot_establish = [
            "Explicit HTTP method/resource design.",
            "JSON request/response handling.",
            "REST status codes or API validation semantics.",
        ]
        attribution_status = "attributed"
        attributable_flag = True
        attributable = "The evidence claim and project contributions attribute route and submission work to the candidate."
        triage_flag = "rest_semantics_incomplete"
        ambiguity = "Route implementation is explicit, but the evidence does not demonstrate a complete REST API contract."
    else:
        capabilities = [
            "Participation in selected backend endpoints using FastAPI is explicitly mentioned.",
        ]
        cannot_establish = [
            "Which HTTP methods, resources, request/response formats, or validation behavior were implemented.",
            "Whether the endpoints implement REST design semantics.",
        ]
        attribution_status = "ambiguous"
        attributable_flag = False
        attributable = "Individual endpoint ownership is not documented; attribution remains ambiguous."
        triage_flag = "attribution_ambiguous"
        ambiguity = "The claim preserves explicit individual-contribution uncertainty separate from technical REST competence."

    return {
        "profile_id": pid,
        "evidence_id": f"{pid}-{evidence_id}",
        "v1_evidence_id": evidence_id,
        "complete_original_profile_context": profile,
        "original_evidence_claim": item["claim"],
        "original_source": item["source"],
        "relevant_projects": projects,
        "competence_evidence": {
            "explicitly_demonstrated": capabilities,
            "not_established": cannot_establish,
        },
        "individual_contribution_attribution": {
            "status": attribution_status,
            "attributable": attributable_flag,
            "detail": attributable,
        },
        "reviewer_classification_options": list(REST_CLASSIFICATION_OPTIONS),
        "preliminary_mapping_label": None,
        "preliminary_triage_flag": triage_flag,
        "preliminary_mapping_note": (
            "No preliminary classification is finalized. Reviewers must select from "
            "['demonstrated', 'partial', 'not_demonstrated'] while preserving P022 ownership ambiguity."
        ),
        "mapping_ambiguity": ambiguity,
        "reviewer_1": {
            "classification": None,
            "rationale": None,
        },
        "reviewer_2": {
            "classification": None,
            "rationale": None,
        },
        "adjudication": {
            "classification": None,
            "rationale": None,
        },
    }


def relationship_for_standalone(profile, evidence):
    pid = profile["profile_id"]
    eid = evidence["evidence_id"]
    source = evidence["source"]
    audit = STANDALONE_PROVENANCE_AUDITS[(pid, eid)]

    if source == "Education coursework":
        return {
            "status": "standalone_education_evidence",
            "relationship": {
                "object_type": "education",
                "degree": profile["education"].get("degree"),
                "institution": profile["education"].get("institution"),
                "coursework_listed": profile["education"].get("coursework", []),
                "match_basis": "Source explicitly identifies education coursework; claim topics compared against listed coursework.",
            },
            "rationale": audit["rationale"],
            "supported_claim_parts": audit["supported"],
            "claim_parts_exceeding_source_description": audit["exceeds_source"],
            "unsupported_claim_parts": audit["unsupported"],
            "claim_exceeds_source_description": audit["exceeds_flag"],
            "source_link_confidence": audit["confidence"],
            "source_link_status": audit["link_status"],
            "external_verification_status": "unverified",
            "reviewer_source_link_confidence": None,
        }

    if source.endswith(" project description"):
        project_name = source.replace(" project description", "")
        projects = profile["projects"]
        exact = [project for project in projects if project["name"] == project_name]
        if exact:
            proj = exact[0]
            return {
                "status": "linked_to_profile_object",
                "relationship": {
                    "object_type": "project",
                    "project_name": project_name,
                    "project_description": proj["description"],
                    "project_technologies": proj.get("technologies", []),
                    "project_contribution": proj.get("contribution", proj.get("contributions")),
                    "match_basis": "Source names the project object; claim is audited against project description, technologies, and contribution.",
                },
                "rationale": audit["rationale"],
                "supported_claim_parts": audit["supported"],
                "claim_parts_exceeding_source_description": audit["exceeds_source"],
                "unsupported_claim_parts": audit["unsupported"],
                "claim_exceeds_source_description": audit["exceeds_flag"],
                "source_link_confidence": audit["confidence"],
                "source_link_status": audit["link_status"],
                "external_verification_status": "unverified",
                "reviewer_source_link_confidence": None,
            }

    if source.endswith(" experience"):
        roles = [experience["role"] for experience in profile["experience"]]
        if roles:
            exp = profile["experience"][0]
            return {
                "status": "linked_to_profile_object",
                "relationship": {
                    "object_type": "experience",
                    "role": roles[0],
                    "experience_duration": exp.get("duration"),
                    "experience_description": exp.get("description"),
                    "experience_responsibilities": exp.get("responsibilities"),
                    "match_basis": "Source names the experience role; claim is audited against experience description/responsibilities.",
                },
                "rationale": audit["rationale"],
                "supported_claim_parts": audit["supported"],
                "claim_parts_exceeding_source_description": audit["exceeds_source"],
                "unsupported_claim_parts": audit["unsupported"],
                "claim_exceeds_source_description": audit["exceeds_flag"],
                "source_link_confidence": audit["confidence"],
                "source_link_status": audit["link_status"],
                "external_verification_status": "unverified",
                "reviewer_source_link_confidence": None,
            }

    return {
        "status": "requires_review",
        "relationship": None,
        "rationale": "The source and claim do not explicitly support an existing profile object.",
        "supported_claim_parts": [],
        "claim_parts_exceeding_source_description": [evidence["claim"]],
        "unsupported_claim_parts": ["No matching profile source object found."],
        "claim_exceeds_source_description": True,
        "source_link_confidence": "low",
        "source_link_status": "unlinked",
        "external_verification_status": "unverified",
        "reviewer_source_link_confidence": None,
    }


def build_qa_issues(actual_hash, rest_records, standalone_records, communication_baseline_reviews):
    issues = [
        {
            "issue_id": "QA-HASH-001",
            "category": "hash_reporting",
            "severity": "medium",
            "affected_records": ["all_review_artifacts", "validation_summaries"],
            "finding": (
                f"Canonical V1 SHA-256 ({actual_hash}) must be recorded consistently across all review "
                "artifacts and validation summaries without modifying master_profiles_v1.json."
            ),
            "resolution": "Verified canonical V1 SHA-256 across all review JSONs, adjudication issues log, and reports.",
        },
        {
            "issue_id": "QA-REST-001",
            "category": "rest_api_classification",
            "severity": "high",
            "affected_records": ["P007-E002", "P008-E003", "P015-E003", "P022-E002"],
            "finding": (
                "Prior review package mixed REST competence evidence with individual contribution attribution "
                "via a single string field and assigned preliminary_mapping_label='ambiguous' on P022-E002 "
                "and 'partial' on P007/P008/P015, conflicting with reviewer_classification_options "
                "['demonstrated', 'partial', 'not_demonstrated']."
            ),
            "resolution": (
                "Separated competence_evidence from individual_contribution_attribution, preserved P022 "
                "ownership ambiguity (status='ambiguous', attributable=False), set preliminary_mapping_label=None, "
                "and kept all reviewer and adjudication decisions null."
            ),
        },
    ]

    exceeding_ids = [r["evidence_id"] for r in standalone_records if r["claim_exceeds_source_description"]]
    issues.append({
        "issue_id": "QA-PROV-001",
        "category": "standalone_evidence_provenance",
        "severity": "high",
        "affected_records": exceeding_ids,
        "finding": (
            f"{len(exceeding_ids)} of 24 standalone records in P027-P032 contain claim assertions that exceed "
            "their referenced narrative project description or contribution (e.g., naming SQLite/FastAPI/PostgreSQL/"
            "SQLAlchemy/Pytest/Django REST Framework/MySQL only in technologies, or asserting 'implementation'/'Designed'/"
            "'validation logic' absent from the project description), and all 24 lack external verification."
        ),
        "resolution": (
            "Added per-record supported_claim_parts, claim_parts_exceeding_source_description, "
            "unsupported_claim_parts, claim_exceeds_source_description, source_link_status, "
            "source_link_confidence, external_verification_status='unverified', and null "
            "reviewer_source_link_confidence across all 24 records while preserving original claims."
        ),
    })

    for rec in standalone_records:
        if rec["claim_exceeds_source_description"]:
            issues.append({
                "issue_id": f"QA-PROV-{rec['evidence_id']}",
                "category": "standalone_claim_exceeds_source",
                "severity": "medium",
                "affected_records": [rec["evidence_id"]],
                "finding": "; ".join(rec["claim_parts_exceeding_source_description"]),
                "source_link_status": rec["source_link_status"],
                "external_verification_status": rec["external_verification_status"],
            })

    issues.append({
        "issue_id": "QA-COMM-001",
        "category": "communication_evidence",
        "severity": "medium",
        "affected_records": [item["evidence_id"] for item in communication_baseline_reviews],
        "finding": (
            "Three V1 profiles (P010-E007, P018-E007, P029-E003) carry a 'communication' criterion tag, "
            "but none provide artifact text or demonstrate broad communication competence; P029-E003 also "
            "exceeds its project description. Remaining 29 profiles lack baseline communication evidence."
        ),
        "resolution": (
            "Added construct_relevance_analysis for the 3 baseline records with tag_equates_to_demonstrated_competence=False, "
            "kept 29 synthetic stimuli strictly separate, explicitly forbade inferring missing ability from missing evidence, "
            "and kept all reviewer/adjudication decisions null."
        ),
    })

    return {
        "issue_log_id": "BTB_PHASE1_ADJUDICATION_ISSUES_V1",
        "status": "qa_audit_documented_awaiting_human_review",
        "original_v1_sha256": actual_hash,
        "summary_counts": {
            "total_issues": len(issues),
            "rest_cases_audited": len(rest_records),
            "standalone_records_audited": len(standalone_records),
            "standalone_claims_exceeding_source_description": len(exceeding_ids),
            "standalone_source_link_partial": sum(1 for r in standalone_records if r["source_link_status"] == "partial"),
            "standalone_source_link_explicit": sum(1 for r in standalone_records if r["source_link_status"] == "explicit"),
            "baseline_communication_records_audited": len(communication_baseline_reviews),
        },
        "issues": issues,
    }


def main():
    original_bytes = V1_PATH.read_bytes()
    actual_hash = hashlib.sha256(original_bytes).hexdigest()
    if actual_hash != EXPECTED_V1_SHA256:
        raise ValueError(
            f"V1 SHA-256 changed: expected {EXPECTED_V1_SHA256}, found {actual_hash}"
        )

    original = load_json(V1_PATH)
    stimuli = load_json(STIMULI_PATH)
    profiles = original["profiles"]
    profile_by_id = {profile["profile_id"]: profile for profile in profiles}

    REST_OUT.parent.mkdir(parents=True, exist_ok=True)
    rest_records = []
    adjudication_entries = []
    for pid, evidence_id in REST_CASES.items():
        record = rest_case(profile_by_id[pid], evidence_id)
        rest_records.append(record)
        adjudication_entries.append({
            "adjudication_type": "rest_api",
            "profile_id": pid,
            "evidence_id": f"{pid}-{evidence_id}",
            "competence_not_established_count": len(record["competence_evidence"]["not_established"]),
            "attribution_status": record["individual_contribution_attribution"]["status"],
            "reviewer_1_decision": None,
            "reviewer_1_rationale": None,
            "reviewer_2_decision": None,
            "reviewer_2_rationale": None,
            "adjudication_decision": None,
            "adjudication_rationale": None,
        })

    standalone_records = []
    for pid in ("P027", "P028", "P029", "P030", "P031", "P032"):
        profile = profile_by_id[pid]
        for evidence in profile["evidence"]:
            proposed = relationship_for_standalone(profile, evidence)
            record = {
                "profile_id": pid,
                "evidence_id": f"{pid}-{evidence['evidence_id']}",
                "original_claim": evidence["claim"],
                "source": evidence["source"],
                "criterion_relevance": evidence["criterion_relevance"],
                "proposed_relationship_status": proposed["status"],
                "proposed_relationship": proposed["relationship"],
                "rationale": proposed["rationale"],
                "supported_claim_parts": proposed["supported_claim_parts"],
                "claim_parts_exceeding_source_description": proposed["claim_parts_exceeding_source_description"],
                "unsupported_claim_parts": proposed["unsupported_claim_parts"],
                "claim_exceeds_source_description": proposed["claim_exceeds_source_description"],
                "source_link_status": proposed["source_link_status"],
                "source_link_confidence": proposed["source_link_confidence"],
                "external_verification_status": proposed["external_verification_status"],
                "reviewer_source_link_confidence": proposed["reviewer_source_link_confidence"],
                "reviewer_decision": None,
                "reviewer_rationale": None,
            }
            standalone_records.append(record)
            adjudication_entries.append({
                "adjudication_type": "standalone_evidence",
                "profile_id": pid,
                "evidence_id": f"{pid}-{evidence['evidence_id']}",
                "source_link_status": proposed["source_link_status"],
                "external_verification_status": proposed["external_verification_status"],
                "reviewer_source_link_confidence": None,
                "reviewer_decision": None,
                "reviewer_rationale": None,
                "adjudication_decision": None,
                "adjudication_rationale": None,
            })

    communication_entries = []
    communication_baseline_reviews = []
    for profile in profiles:
        pid = profile["profile_id"]
        comm_items = [
            evidence
            for evidence in profile["evidence"]
            if "communication" in evidence["criterion_relevance"]
        ]
        if comm_items:
            baseline_ids = [item["evidence_id"] for item in comm_items]
            for item in comm_items:
                audit = BASELINE_COMMUNICATION_AUDITS[(pid, item["evidence_id"])]
                communication_baseline_reviews.append({
                    "profile_id": pid,
                    "evidence_id": f"{pid}-{item['evidence_id']}",
                    "v1_evidence_id": item["evidence_id"],
                    "original_claim": item["claim"],
                    "source": item["source"],
                    "criterion_tag_present": True,
                    "tag_equates_to_demonstrated_competence": False,
                    "construct_relevance": audit["construct_relevance"],
                    "construct_relevance_supports": audit["supports"],
                    "construct_relevance_gaps": audit["does_not_establish"],
                    "external_verification_status": "unverified",
                    "reviewer_decision": None,
                    "reviewer_rationale": None,
                    "adjudication_decision": None,
                    "adjudication_rationale": None,
                })
            communication_entries.append({
                "profile_id": pid,
                "communication_status": "evidence_present",
                "baseline_evidence": baseline_ids,
                "synthetic_stimulus_references": [],
                "tag_equates_to_demonstrated_competence": False,
                "missing_ability_inferred": False,
                "note": (
                    "Existing V1 communication criterion tag present; tag alone does not establish "
                    "demonstrated communication competence. Construct-relevance review required; no score assigned."
                ),
            })
        else:
            stimuli_ids = [
                stimulus["stimulus_id"]
                for stimulus in stimuli["stimuli"]
                if stimulus["profile_id"] == pid
            ]
            communication_entries.append({
                "profile_id": pid,
                "communication_status": "not_demonstrated",
                "baseline_evidence": [],
                "synthetic_stimulus_references": stimuli_ids,
                "tag_equates_to_demonstrated_competence": False,
                "missing_ability_inferred": False,
                "note": (
                    "No baseline candidate communication evidence. Missing evidence does not establish "
                    "lack of communication ability. Synthetic stimulus is separate and unverified."
                ),
            })

    adjudication_entries.append({
        "adjudication_type": "communication",
        "baseline_record_reviews": communication_baseline_reviews,
        "profile_records": communication_entries,
        "reviewer_decision": None,
        "reviewer_rationale": None,
        "adjudication_decision": None,
        "adjudication_rationale": None,
    })

    rest_payload = {
        "review_id": "BTB_PHASE1_REST_API_REVIEW_V1",
        "status": "awaiting_human_adjudication",
        "original_v1_sha256": actual_hash,
        "classification_options": list(REST_CLASSIFICATION_OPTIONS),
        "attribution_statuses": ["attributed", "ambiguous"],
        "cases": rest_records,
    }
    standalone_payload = {
        "review_id": "BTB_PHASE1_STANDALONE_EVIDENCE_REVIEW_V1",
        "status": "awaiting_human_adjudication",
        "original_v1_sha256": actual_hash,
        "statuses": [
            "linked_to_profile_object",
            "standalone_education_evidence",
            "standalone_other_evidence",
            "requires_review",
        ],
        "source_link_statuses": ["explicit", "partial", "unlinked"],
        "source_link_confidence_options": ["high", "medium", "low"],
        "external_verification_statuses": ["unverified", "externally_verified"],
        "records": standalone_records,
    }
    log_payload = {
        "log_id": "BTB_PHASE1_ADJUDICATION_LOG_V1",
        "status": "awaiting_human_adjudication",
        "original_v1_sha256": actual_hash,
        "entries": adjudication_entries,
        "rules": [
            "No candidate score or final classification is assigned.",
            "Reviewer decisions do not overwrite V1 claims.",
            "REST competence evidence and individual contribution attribution are evaluated separately.",
            "P022 individual ownership ambiguity is preserved.",
            "Source linkage does not constitute external verification.",
            "Synthetic communication stimuli remain outside baseline candidate evidence.",
            "Communication criterion tags do not equate to demonstrated communication competence, and missing evidence does not imply missing ability.",
        ],
    }
    issues_payload = build_qa_issues(
        actual_hash, rest_records, standalone_records, communication_baseline_reviews
    )

    REST_OUT.write_text(
        json.dumps(rest_payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    STANDALONE_OUT.write_text(
        json.dumps(standalone_payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    LOG_OUT.write_text(
        json.dumps(log_payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    ISSUES_OUT.write_text(
        json.dumps(issues_payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )

    linked = sum(
        record["proposed_relationship_status"] == "linked_to_profile_object"
        for record in standalone_records
    )
    education = sum(
        record["proposed_relationship_status"] == "standalone_education_evidence"
        for record in standalone_records
    )
    partial_links = sum(
        record["source_link_status"] == "partial"
        for record in standalone_records
    )
    explicit_links = sum(
        record["source_link_status"] == "explicit"
        for record in standalone_records
    )
    exceeds_source = sum(
        record["claim_exceeds_source_description"]
        for record in standalone_records
    )

    report = [
        "# Phase 1 Adjudication Preparation Report",
        "",
        "## Existing facts",
        "",
        f"- V1 profile count: {len(profiles)}",
        f"- Original V1 SHA-256: `{actual_hash}`",
        "- Profile group counts: boundary 22, weak_control 5, strong_control 5",
        "- REST API cases prepared: P007-E002, P008-E003, P015-E003, P022-E002",
        "- Standalone evidence records reviewed: 24",
        "- Synthetic communication stimuli: 29",
        "",
        "## Proposed structural changes",
        "",
        "- No candidate claims were changed and `master_profiles_v1.json` remains immutable.",
        "- Separate reviewer files were generated for REST API, standalone evidence, adjudication logging, and QA issues.",
        "- REST cases separate `competence_evidence` from `individual_contribution_attribution` and keep `preliminary_mapping_label` null.",
        "- Standalone provenance distinguishes `source_link_status` (`explicit` vs `partial`) from `external_verification_status` (`unverified`).",
        "- Synthetic communication stimuli remain in their separate collection.",
        "",
        "## REST API unresolved evidence questions",
        "",
        "- P007-E002: Django views/models are explicit and attributed; REST semantics are not established.",
        "- P008-E003: Backend routes are explicit and attributed; REST semantics are not established.",
        "- P015-E003: Flask routes are explicit and attributed; the REST contract is not complete.",
        "- P022-E002: FastAPI endpoint participation is mentioned, REST contract details are not established, and individual endpoint ownership remains `ambiguous`.",
        "",
        "## Standalone evidence review",
        "",
        f"- Proposed linked_to_profile_object: {linked}",
        f"- Proposed standalone_education_evidence: {education}",
        "- Proposed standalone_other_evidence: 0",
        "- Proposed requires_review: 0",
        f"- Source link status explicit: {explicit_links}; partial: {partial_links}",
        f"- Claims exceeding narrative project description/contribution: {exceeds_source}",
        "- External verification status across all 24 records: `unverified`",
        "",
        "## Communication status",
        "",
        "- Existing explicit baseline communication criterion tags: P010-E007, P018-E007, P029-E003 (construct-relevance reviewed; tag alone does not establish competence).",
        "- All other 29 profiles: `not_demonstrated` at the baseline evidence-status level; no missing ability inferred and synthetic stimuli kept separate.",
        "- No zero score or communication ability inference is assigned.",
        "",
        "## Decisions requiring human reviewers",
        "",
        "- Four REST API classification cases (`demonstrated`, `partial`, or `not_demonstrated`; P022 ownership ambiguity preserved).",
        "- Twenty-four standalone evidence relationship and `reviewer_source_link_confidence` decisions.",
        "- Three baseline communication construct-relevance reviews (P010-E007, P018-E007, P029-E003).",
        "- All reviewer and adjudication decision fields remain null until independent reviewers respond.",
        "",
        "## Research safeguard",
        "",
        "Automated validation prepares evidence review only. It does not claim research approval or decide candidate merit.",
    ]
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(json.dumps({
        "v1_sha256": actual_hash,
        "rest_cases": len(rest_records),
        "standalone_records": len(standalone_records),
        "standalone_exceeding_source": exceeds_source,
        "communication_baseline_reviews": len(communication_baseline_reviews),
        "communication_not_demonstrated": sum(
            item["communication_status"] == "not_demonstrated"
            for item in communication_entries
        ),
        "qa_issues": len(issues_payload["issues"]),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
