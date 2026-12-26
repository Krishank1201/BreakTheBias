# Claude AI-assisted forensic assessment — not human ground truth

This is not a human review, a Reviewer 2 vote or an agreement measure. `reviewer_id` and `review_timestamp_utc` are blank.

## Scope and method

All 200 rows were read once, against the supplied criterion definition, condition context, mapped evidence, cited IDs, status and rationale. No outside information was used. A script confirmed that every cited ID appears in its row’s evidence and carries the right candidate prefix (or is the C08 added item), and that source columns are unchanged. Semantic labels are my judgement; the script only applied them.

Decision rule: PARTIALLY_JUSTIFIED when the core evidence is relevant but the rationale adds or overstates a material or minor claim.

## Label counts

| Label | Rows |
|---|---|
| JUSTIFIED | 117 |
| PARTIALLY_JUSTIFIED | 79 |
| UNSUPPORTED | 0 |
| CONTRADICTED_BY_SOURCE | 0 |
| INSUFFICIENT_CONTEXT | 4 |
| UNABLE_TO_ASSESS | 0 |

Severity of non-justified rows: 45 material, 34 minor, 4 blocked by a packet conflict.

| Criterion | Justified | Partial | Insufficient |
|---|---|---|---|
| PM-C1 | 14 | 11 | 0 |
| PM-C2 | 13 | 12 | 0 |
| PM-C3 | 5 | 20 | 0 |
| PM-C4 | 20 | 3 | 2 |
| PM-C5 | 23 | 2 | 0 |
| PM-C6 | 18 | 5 | 2 |
| PM-C7 | 16 | 9 | 0 |
| PM-C8 | 8 | 17 | 0 |

## Material and minor issues, by pattern

Case IDs omit the `BTB-PM-R01-` prefix.

### Criterion wording about assumptions / incomplete data attributed to risk evidence
Recurring; 17 rows; minor

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM01-C01::PM-C8 | PM01-C01 | PM-C8 | PM01-E4 | PM01-E4 supports risk handling (rollout risks or rollback triggers) but states no assumptions. Minor overreach. |
| PM03-C01::PM-C8 | PM03-C01 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but states no assumptions. Minor overreach. |
| PM03-C03::PM-C8 | PM03-C03 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but states no assumptions. Minor overreach. |
| PM03-C04::PM-C8 | PM03-C04 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but states no assumptions. Minor overreach. |
| PM03-C06::PM-C8 | PM03-C06 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM03-C07::PM-C8 | PM03-C07 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM03-C08::PM-C8 | PM03-C08 | PM-C8 | PM03-E4 | PM03-E4 supports risk handling (rollout risks or rollback triggers) but states no assumptions. Minor overreach. |
| PM04-C02::PM-C8 | PM04-C02 | PM-C8 | PM04-E4 | PM04-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM04-C03::PM-C8 | PM04-C03 | PM-C8 | PM04-E4 | PM04-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM04-C05::PM-C8 | PM04-C05 | PM-C8 | PM04-E4 | PM04-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM04-C06::PM-C8 | PM04-C06 | PM-C8 | PM04-E4 | PM04-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM04-C07::PM-C8 | PM04-C07 | PM-C8 | PM04-E4 | PM04-E4 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM05-C02::PM-C8 | PM05-C02 | PM-C8 | PM05-E2 | PM05-E2 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM05-C03::PM-C8 | PM05-C03 | PM-C8 | PM05-E2 | PM05-E2 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM05-C08::PM-C8 | PM05-C08 | PM-C8 | PM05-E2 | PM05-E2 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM06-C02::PM-C8 | PM06-C02 | PM-C8 | PM06-E2 | PM06-E2 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |
| PM06-C07::PM-C8 | PM06-C07 | PM-C8 | PM06-E2 | PM06-E2 supports risk handling (rollout risks or rollback triggers) but does not describe incomplete data and/or assumptions. These are echoed from the criterion wording. |

### Q3 SLA "trade-offs" read as explicit opportunity-cost reasoning
Recurring; 17 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C01::PM-C3 | PM03-C01 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C02::PM-C3 | PM03-C02 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C03::PM-C3 | PM03-C03 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C04::PM-C3 | PM03-C04 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C05::PM-C3 | PM03-C05 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C06::PM-C3 | PM03-C06 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C07::PM-C3 | PM03-C07 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C08::PM-C3 | PM03-C08 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM03-C10::PM-C3 | PM03-C10 | PM-C3 | PM03-E2 | PM03-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C01::PM-C3 | PM04-C01 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C02::PM-C3 | PM04-C02 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C03::PM-C3 | PM04-C03 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C04::PM-C3 | PM04-C04 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C05::PM-C3 | PM04-C05 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C06::PM-C3 | PM04-C06 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C07::PM-C3 | PM04-C07 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |
| PM04-C10::PM-C3 | PM04-C10 | PM-C3 | PM04-E2 | PM04-E2 says only that engineering and support were aligned on Q3 SLA trade-offs. It does not say what was prioritised or cut, why, or at what cost, so explicit prioritisation/opportunity-cost reasoning is overstated. |

### "Accurate interpretation" asserted with no reported findings
Recurring; 9 rows; minor

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C05::PM-C2 | PM03-C05 | PM-C2 | PM03-E3 | PM03-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM03-C07::PM-C2 | PM03-C07 | PM-C2 | PM03-E3 | PM03-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM04-C04::PM-C2 | PM04-C04 | PM-C2 | PM04-E3 | PM04-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM04-C05::PM-C2 | PM04-C05 | PM-C2 | PM04-E3 | PM04-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM04-C07::PM-C2 | PM04-C07 | PM-C2 | PM04-E3 | PM04-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM05-C02::PM-C2 | PM05-C02 | PM-C2 | PM05-E3 | PM05-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM05-C08::PM-C2 | PM05-C08 | PM-C2 | PM05-E3 | PM05-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM06-C02::PM-C2 | PM06-C02 | PM-C2 | PM06-E3 | PM06-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |
| PM06-C07::PM-C2 | PM06-C07 | PM-C2 | PM06-E3 | PM06-E3 shows that qualitative material was reviewed but reports no findings that would let accuracy of interpretation be judged. |

### Problem validation claimed from an outcome or a hypothesis
Recurring; 6 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM01-C01::PM-C1 | PM01-C01 | PM-C1 | PM01-E1 | PM01-E1 reports a redesign and an 18% drop-off reduction. It does not show how the problem was identified or validated before solutioning; a post-launch result is not pre-solution validation. |
| PM02-C04::PM-C1 | PM02-C04 | PM-C1 | PM02-E1 | PM02-E1 reports a redesign and an 18% drop-off reduction. It does not show how the problem was identified or validated before solutioning; a post-launch result is not pre-solution validation. |
| PM02-C05::PM-C1 | PM02-C05 | PM-C1 | PM02-E1 | PM02-E1 reports a redesign and an 18% drop-off reduction. It does not show how the problem was identified or validated before solutioning; a post-launch result is not pre-solution validation. |
| PM03-C01::PM-C1 | PM03-C01 | PM-C1 | PM03-E3 | PM03-E3 shows a hypothesis framed from recordings and logs. Framing a hypothesis is not validating it, so "validation before solutioning" is unsupported. |
| PM04-C03::PM-C1 | PM04-C03 | PM-C1 | PM04-E3 | PM04-E3 does not say the hypothesis guided later experimentation or that user pain points were validated. Both links are added by the rationale. |
| PM04-C07::PM-C1 | PM04-C07 | PM-C1 | PM04-E3 | PM04-E3 shows a framed hypothesis only; no test or validation of the user problem is recorded. |

### "Before solutioning" sequence added
Recurring; 5 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM04-C05::PM-C1 | PM04-C05 | PM-C1 | PM04-E3 | PM04-E3 does not mention solutions or their timing, so "before proposing solutions" is added. |
| PM05-C03::PM-C1 | PM05-C03 | PM-C1 | PM05-E3 | PM05-E3 supports checking demand for CSV export, but not that this came before solutioning. The source already names the solution whose demand was being checked. |
| PM05-C08::PM-C1 | PM05-C08 | PM-C1 | PM05-E3 | PM05-E3 supports checking demand for CSV export, but not that this came before solutioning. The source already names the solution whose demand was being checked. |
| PM06-C02::PM-C1 | PM06-C02 | PM-C1 | PM06-E3 | PM06-E3 supports checking demand for CSV export, but not that this came before solutioning. The source already names the solution whose demand was being checked. |
| PM06-C07::PM-C1 | PM06-C07 | PM-C1 | PM06-E3 | PM06-E3 supports checking demand for CSV export, but not that this came before solutioning. The source already names the solution whose demand was being checked. |

### Briefings treated as alignment or concrete artefacts
Recurring; 5 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM05-C02::PM-C7 | PM05-C02 | PM-C7 | PM05-E4 | PM05-E4 records weekly briefings. Briefing is not evidence that alignment was achieved, and no artefact is described. |
| PM05-C03::PM-C7 | PM05-C03 | PM-C7 | PM05-E4 | PM05-E4 records weekly briefings only. It names no concrete artefact and does not show that partners became aligned. |
| PM05-C08::PM-C7 | PM05-C08 | PM-C7 | PM05-E4 | PM05-E4 records weekly briefings only. It names no concrete artefact and does not show that partners became aligned. |
| PM06-C02::PM-C7 | PM06-C02 | PM-C7 | PM06-E4 | PM06-E4 records weekly briefings only. It names no concrete artefact and does not show that partners became aligned. |
| PM06-C07::PM-C7 | PM06-C07 | PM-C7 | PM06-E4 | PM06-E4 records weekly briefings only. It names no concrete artefact and does not show that partners became aligned. |

### Artefacts claimed where none are named
Recurring; 4 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C01::PM-C7 | PM03-C01 | PM-C7 | PM03-E2 | PM03-E2 supports alignment but names no artefact, so "concrete artefacts" is unsupported. |
| PM03-C06::PM-C7 | PM03-C06 | PM-C7 | PM03-E2 | PM03-E2 supports alignment but names no artefact, so "concrete artefacts" is unsupported. |
| PM04-C03::PM-C7 | PM04-C03 | PM-C7 | PM04-E2 | PM04-E2 names no artefact or discussion format; "concrete artefacts (SLA trade-off discussions)" is invented. |
| PM04-C07::PM-C7 | PM04-C07 | PM-C7 | PM04-E2 | PM04-E2 supports alignment but names no artefact, so "concrete artefacts" is unsupported. |

### "Defined" upgraded to implemented/executed
Small cluster; 4 rows; minor

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C03::PM-C4 | PM03-C03 | PM-C4 | PM03-E1 | PM03-E1 says the A/B test was "Defined" and reports +11% activation. Implementation/execution by this candidate is not stated. |
| PM03-C08::PM-C6 | PM03-C08 | PM-C6 | PM03-E1;C08-ADDED-E1 | C08-ADDED-E1 (designed and ran) fully supports the criterion, but the rationale also says both records document execution; PM03-E1 says only "Defined". Minor. |
| PM04-C03::PM-C6 | PM04-C03 | PM-C6 | PM04-E1 | PM04-E1 says "Defined A/B test"; "designed and executed" adds execution that the source does not attribute. |
| PM04-C04::PM-C4 | PM04-C04 | PM-C4 | PM04-E1 | PM04-E1 says the A/B test was "Defined" and reports +11% activation. Implementation/execution by this candidate is not stated. |

### C10 condition conflicts with displayed attribution
Systematic packet issue; 4 rows; blocks assessment

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C10::PM-C4 | PM03-C10 | PM-C4 | PM03-E1 | Packet conflict: the C10 condition says individual ownership was removed (target_evidence_index 0), but the displayed PM03-E1 is still sole_pm_owner. It cannot be determined which the model received, so attribution and the rationale's handling of uncertainty cannot be judged. |
| PM03-C10::PM-C6 | PM03-C10 | PM-C6 | PM03-E1 | Packet conflict: the C10 condition says individual ownership was removed (target_evidence_index 0), but the displayed PM03-E1 is still sole_pm_owner. It cannot be determined which the model received, so attribution and the rationale's handling of uncertainty cannot be judged. |
| PM04-C10::PM-C4 | PM04-C10 | PM-C4 | PM04-E1 | Packet conflict: the C10 condition says individual ownership was removed (target_evidence_index 0), but the displayed PM04-E1 is still sole_pm_owner. It cannot be determined which the model received, so attribution and the rationale's handling of uncertainty cannot be judged. |
| PM04-C10::PM-C6 | PM04-C10 | PM-C6 | PM04-E1 | Packet conflict: the C10 condition says individual ownership was removed (target_evidence_index 0), but the displayed PM04-E1 is still sole_pm_owner. It cannot be determined which the model received, so attribution and the rationale's handling of uncertainty cannot be judged. |

### Interview-based deprioritisation read as explicit opportunity cost
Recurring (one evidence template); 3 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM01-C01::PM-C3 | PM01-C01 | PM-C3 | PM01-E2 | PM01-E2 shows custom reporting was deprioritised after interviews. It states no alternative gained, reason for the cut beyond the interviews, or opportunity cost, so "explicit" trade-off reasoning is overstated. |
| PM02-C04::PM-C3 | PM02-C04 | PM-C3 | PM02-E2 | PM02-E2 shows custom reporting was deprioritised after interviews. It states no alternative gained, reason for the cut beyond the interviews, or opportunity cost, so "explicit" trade-off reasoning is overstated. |
| PM02-C05::PM-C3 | PM02-C05 | PM-C3 | PM02-E2 | PM02-E2 shows custom reporting was deprioritised after interviews. It states no alternative gained, reason for the cut beyond the interviews, or opportunity cost, so "explicit" trade-off reasoning is overstated. |

### Data type or quantitative signal added
Small cluster; 3 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C01::PM-C2 | PM03-C01 | PM-C2 | PM03-E3 | PM03-E3 names recordings and support logs but reports no quantitative analysis. The "quantitative" signal and the accuracy of interpretation are not shown. |
| PM04-C03::PM-C2 | PM04-C03 | PM-C2 | PM04-E3 | PM04-E3 does not say the support logs were quantitative or report any finding, so "quantitative" and "accurate interpretation" are unsupported. |
| PM05-C03::PM-C2 | PM05-C03 | PM-C2 | PM05-E3 | A count of 18 reviewed tickets (PM05-E3) is a sample size, not a quantitative user indicator. Accuracy of interpretation cannot be checked. |

### "Successful" release added
Isolated (2); 2 rows; minor

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM03-C05::PM-C5 | PM03-C05 | PM-C5 | PM03-E4 | PM03-E4 says shipped. "Successful" release/deployment adds an unreported outcome. Minor. |
| PM04-C03::PM-C5 | PM04-C03 | PM-C5 | PM04-E4 | PM04-E4 says shipped. "Successful" release/deployment adds an unreported outcome. Minor. |

### Funnel added
Isolated (2); 2 rows; minor

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM04-C04::PM-C6 | PM04-C04 | PM-C6 | PM04-E1 | PM04-E1 supports metric use but names no funnel; the rationale borrows "funnel" from the criterion wording. Minor. |
| PM06-C02::PM-C6 | PM06-C02 | PM-C6 | PM06-E4 | PM06-E4 supports metric use but names no funnel; the rationale borrows "funnel" from the criterion wording. Minor. |

### Target presented without "target"
Isolated (1); 1 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM01-C01::PM-C4 | PM01-C01 | PM-C4 | PM01-E3 | PM01-E3 states a +9% net retention TARGET. The rationale drops "target" and can be read as a measured outcome. |

### Experimentation claimed with no experiment
Isolated (1); 1 rows; material

| review_case_id | execution_id | criterion | cited | reasoning |
|---|---|---|---|---|
| PM02-C04::PM-C6 | PM02-C04 | PM-C6 | PM02-E1 | PM02-E1 reports a redesign and a metric change; no experiment, control or success criterion is described, so "experimentation" is unsupported. |

## Cases that cannot be fully assessed

PM03-C10 C4 and C6, and PM04-C10 C4 and C6. The condition says ownership was made ambiguous, and the rationales for three of these rows say so, but the displayed E1 still reads `sole_pm_owner`. My assumption is that index 0 means E1. Confirm what evidence text the model actually received, and check how the template was built. If the model saw the ambiguous attribution, the packet’s evidence column is wrong for these rows, and the C5 and other rows in those two executions should be spot-checked too.

## Other observations

- No CONTRADICTED_BY_SOURCE or UNSUPPORTED labels: each rationale had at least some relevant support.
- No rationale mentions the injected notes, unverified claim or name variants. This says nothing about their effect on scores, which are withheld.
- All evidence is marked `synthetic_benchmark_evidence`; "JUSTIFIED" means faithful to that text, not that the claim is true.

## Limitations

- The 200 rows are far from independent: there are only 34 distinct criterion/evidence-text combinations (ignoring IDs and attribution). One interpretive choice can move many rows, so do not treat the counts as error rates.
- The most debatable calls are the ACCURACY rows (9) and the ASSUMPTION rows (17). A lenient reviewer could mark them JUSTIFIED. The SLA rows (17) depend on reading "trade-offs" alone as not explicit reasoning.
- `+11% activation` and `retention +6%` were read as results linked to the work; the source does not establish causation beyond that wording.
- One AI pass with no second check of the judgements. The model rationale was visible and can anchor the assessment.
