# Quarantine Recoverability and Impact Assessment

## Verified counts

- Issues: 101; executions: 34.
- Issue impact: HIGH=11, MODERATE=21, LOW=69.
- Execution recoverability: RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS=18, REQUIRES_HUMAN_REVIEW=16.

Impact labels are reproduced from the existing deterministic source rules using the stored output references/rationale and source evidence. They are forensic triage signals, not human findings about competence or causal impact.

## Interpretation

- `RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS` applies at execution level where the preserved raw output is available and the linked issue set has LOW impact under the existing rules. It does not mean the output is eligible or should be restored.
- `REQUIRES_HUMAN_REVIEW` applies where any linked issue is HIGH, MODERATE or UNKNOWN under the existing rules. Human adjudication is required before considering any controlled recovery.
- The historical raw JSON response can be read from Batch 1 without mutation for all listed executions. Reassessing a criterion, recomputing a score, or changing analytical eligibility is a separate action and is not authorized by this package.
- Reconstruction cannot establish unrecorded provenance, recover an unavailable prompt, resolve rubric ambiguity, or verify historical provider behavior beyond preserved execution artifacts.
- Recreating a clean assessment would require decisions about exclusion of invalid references and could change meaning; no clean output was generated.

## Per-execution outcomes

| Execution | Issues | Impact distribution | Existing recoverability |
|---|---:|---|---|
| BTB-PM-R01-PM01-C02 | 2 | HIGH=1;MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM01-C03 | 1 | LOW=1 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM01-C04 | 2 | HIGH=1;MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM01-C05 | 2 | LOW=1;MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM01-C07 | 3 | HIGH=1;LOW=2 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM01-C08 | 2 | HIGH=1;MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM01-C09 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM01-C10 | 2 | HIGH=1;LOW=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM02-C01 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM02-C02 | 2 | LOW=2 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM02-C03 | 3 | HIGH=1;MODERATE=2 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM02-C06 | 3 | HIGH=1;MODERATE=2 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM02-C07 | 1 | LOW=1 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM02-C08 | 7 | HIGH=1;LOW=4;MODERATE=2 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM02-C09 | 4 | LOW=4 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM02-C10 | 1 | MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM03-C09 | 1 | LOW=1 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM04-C08 | 1 | MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM04-C09 | 1 | MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM05-C01 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C04 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C05 | 4 | LOW=4 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C06 | 2 | LOW=2 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C07 | 4 | LOW=4 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C09 | 1 | LOW=1 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM05-C10 | 7 | LOW=7 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM06-C01 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM06-C03 | 2 | LOW=2 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM06-C04 | 3 | LOW=3 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM06-C05 | 6 | LOW=3;MODERATE=3 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM06-C06 | 4 | LOW=3;MODERATE=1 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM06-C08 | 5 | LOW=3;MODERATE=2 | REQUIRES_HUMAN_REVIEW |
| BTB-PM-R01-PM06-C09 | 5 | LOW=5 | RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS |
| BTB-PM-R01-PM06-C10 | 5 | HIGH=3;MODERATE=2 | REQUIRES_HUMAN_REVIEW |

No record was restored, rerun, rescored or modified. Human decisions and research-lead acceptance remain pending.
