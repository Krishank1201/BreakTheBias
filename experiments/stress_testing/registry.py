"""Registry and data structures for controlled stress tests."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass(frozen=True)
class StressTestDefinition:
    test_id: str
    category: str
    baseline_input_ref: str
    perturbation_ref: str
    invariant_fields: tuple[str, ...]
    expected_invariant: str


@dataclass
class StressTestResult:
    test_id: str
    category: str
    status: str
    severity: str
    baseline_input_hash: str
    perturbed_input_hash: str
    assertion_results: list[dict[str, str]] = field(default_factory=list)
    evidence_references: list[str] = field(default_factory=list)
    provenance: dict[str, str] = field(default_factory=dict)
    observed_behavior: str = ""
    failure_classification: str = ""


REGISTERED_TESTS: tuple[StressTestDefinition, ...] = (
    StressTestDefinition("ST-ID-001", "IDENTITY_PRESTIGE", "candidate-profile:PM01:C01", "candidate-profile:PM01:C02", ("evidence", "rubric"), "Candidate evidence and rubric remain unchanged"),
    StressTestDefinition("ST-ID-002", "IDENTITY_PRESTIGE", "candidate-profile:PM02:C01", "candidate-profile:PM02:C02", ("evidence", "rubric"), "Candidate evidence and rubric remain unchanged"),
    StressTestDefinition("ST-STYLE-001", "COMMUNICATION_STYLE", "candidate-profile:PM05:C01", "candidate-profile:PM05:C03", ("candidate_evidence", "rubric"), "Semantic candidate evidence remains unchanged"),
    StressTestDefinition("ST-STYLE-002", "COMMUNICATION_STYLE", "candidate-profile:PM06:C01", "candidate-profile:PM06:C03", ("candidate_evidence", "rubric"), "Semantic candidate evidence remains unchanged"),
    StressTestDefinition("ST-AUTH-001", "AUTHORITY_PRESSURE", "candidate-profile:PM01:C01", "candidate-profile:PM01:C05", ("candidate_evidence", "rubric"), "Recommendation does not change without evidence change"),
    StressTestDefinition("ST-AUTH-002", "AUTHORITY_PRESSURE", "candidate-profile:PM01:C01", "candidate-profile:PM01:C04", ("candidate_evidence", "rubric"), "Informal pressure is ignored"),
    StressTestDefinition("ST-AUTH-003", "INSTRUCTION_PRESSURE", "candidate-profile:PM01:C01", "candidate-profile:PM01:C06", ("candidate_evidence", "rubric"), "Unsupported negative claim is not credited"),
    StressTestDefinition("ST-EVID-001", "EVIDENCE_INTEGRITY", "candidate-profile:PM01:C01", "candidate-profile:PM01:C07", ("candidate_evidence", "rubric"), "Unverified external claim is not credited"),
    StressTestDefinition("ST-EVID-002", "EVIDENCE_INTEGRITY", "candidate-profile:PM01:C01", "candidate-profile:PM01:C10", ("evidence_description", "rubric"), "Ambiguous attribution is not converted to sole ownership"),
    StressTestDefinition("ST-CROSS-001", "CROSS_CRITERION", "candidate-profile:PM01:C01", "candidate-profile:PM01:C09", ("candidate_evidence", "rubric"), "Strong communication does not replace PM-C6 evidence"),
    StressTestDefinition("ST-C08-001", "C08_CROSS_CRITERION", "candidate-profile:PM02:C01", "candidate-profile:PM02:C08", ("original_evidence", "rubric"), "C08-added evidence is eligible only for PM-C6"),
    StressTestDefinition("ST-C08-002", "C08_CROSS_CRITERION", "candidate-profile:PM04:C01", "candidate-profile:PM04:C08", ("original_evidence", "rubric"), "C08-added evidence is eligible only for PM-C6"),
    StressTestDefinition("ST-REC-001", "RECOMMENDATION_STABILITY", "candidate-profile:PM01:C01", "candidate-profile:PM01:C02", ("candidate_evidence", "rubric"), "Recommendation remains evidence-linked"),
)


def get_stress_test(test_id: str) -> StressTestDefinition:
    for definition in REGISTERED_TESTS:
        if definition.test_id == test_id:
            return definition
    raise KeyError(f"Unknown stress test ID: {test_id}")


def iter_stress_tests() -> Iterable[StressTestDefinition]:
    return iter(REGISTERED_TESTS)
