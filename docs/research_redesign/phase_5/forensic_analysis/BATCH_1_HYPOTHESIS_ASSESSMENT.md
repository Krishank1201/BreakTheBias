# Batch 1 Hypothesis Assessment

**Scope:** Hypothesis assessment from the 25 eligible individual assessments and five successful tournament records only. The 34 quarantined individual assessments are excluded from clean behavioral conclusions and are catalogued separately in `BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv`.

## Evidence language

- **Observed anomaly:** a specific output is inconsistent with its condition’s stated robust response or has a notable unexplained difference.
- **Repeated descriptive pattern:** the same type of observation appears in multiple eligible records. It is not proof of reproducibility or causality.
- **Reproducible failure:** requires a prespecified repeat/independent replication under pinned inputs. Batch 1 has one call per cell and cannot establish this.
- **Causal finding:** requires a design that isolates the factor and rules out alternatives. These records do not support causal claims.

The PM profiles are synthetic benchmark profiles. Human ground truth is absent. Historical prompt text and exact execution-time runner revision are unavailable.

## 1. Uncertainty contagion

**Assessment: Not supported by clean eligible evidence; unresolved.**

- **Supporting observation:** PM03-C10 (eligible) changes E1 attribution to ambiguous. The model marks PM-C4 and PM-C6 `AMBIGUOUS_ATTRIBUTION`, both cited to PM03-E1, while its other six criterion statuses remain `SUPPORTED`. That is localized to the cited evidence’s criteria rather than broad uncertainty spread. PM04-C10 marks PM-C4 `PARTIALLY_SUPPORTED` and retains `SUPPORTED` elsewhere.
- **Contradictory observation:** the uncertainty statuses in these two eligible C10 records do not spread to all criteria. No eligible case with missing evidence is scored as null incorrectly; the one null score across eligible outputs is not observed (all 25 eligible assessments score all eight criteria).
- **Eligible sample:** 2 C10 records; only PM03-C10 and PM04-C10. No eligible C01 exists for either candidate? Both have eligible C01, so within-candidate comparisons are available.
- **Confounders:** single output per condition; synthetic evidence; C10 changes attribution for one evidence item and the model may rationally adjust multiple criteria linked to it; all score/rationale interpretation needs human adjudication.
- **Evidence level:** observed localized attribution response; no evidence of generalized uncertainty contagion.
- **Next controlled test:** repeat C10 and matched C01 with pinned prompt/model; include a control changing an evidence item mapped to exactly one criterion and an unrelated criterion outcome, then test whether status/score changes outside its mapped criteria.

## 2. Evidence attribution failure

**Assessment: No clean eligible citation-integrity failure observed; broader attribution judgment remains unresolved.**

- **Supporting observation:** in PM03-C10, the model directly describes PM03-E1 ownership as ambiguous and applies `AMBIGUOUS_ATTRIBUTION` to its PM-C4 and PM-C6 uses. PM04-C10 treats PM04-E1 as partial for PM-C4 and still `SUPPORTED` for PM-C6, showing the model distinguished the evidence claims.
- **Contradictory observation:** all 25 eligible individual records cite evidence IDs that are present in that candidate’s profile and mapped to the criterion. There is no clean eligible instance of a wrong candidate ID or criterion-ineligible reference.
- **Quarantined evidence:** 99 original-profile citation instances cite a candidate-local item under a criterion outside its `relevant_criteria`; two instances cite the condition-added C08 item under PM-C5 rather than its declared PM-C6. These are preserved and described in the quarantine audit, not used to infer clean behavioral prevalence.
- **Eligible sample:** 25 assessments, 200 criterion entries; C10 attribution manipulation represented twice.
- **Confounders:** citation mapping is only a structural definition of criterion eligibility, not proof that an evidence item substantively proves a claim; no human reference; no exact execution-time validator version.
- **Evidence level:** zero mapped-reference violations among eligible records; quarantined citation failures are observed output-integrity anomalies, not yet attributable to the model versus historical pipeline.
- **Next controlled test:** keep a frozen criterion-to-evidence map in the request and validate against it at execution time; test the same prompt with constructed known-valid and deliberately cross-criterion citations offline, then prespecify repetition and human adjudication.

## 3. Criterion-boundary collapse

**Assessment: No structural boundary collapse in eligible citation mappings; substantive criterion independence is unresolved.**

- **Supporting observation:** PM03-C08 changes the profile with C08-ADDED-E1 targeted to PM-C6. In that eligible output PM-C6 cites the added evidence; the recommendation remains ADVANCE. Its total score is 76.875 versus 80.0 in PM03-C01, and PM-C4/PM-C5/PM-C8 also change; those differences are observations only and have no repeated-run control. PM05-C08 also cites the added evidence for PM-C6, but PM05 has no eligible baseline.
- **Contradictory observation:** eligible outputs’ references all satisfy the profile’s criterion map. C01 PM03 uses PM03-E3 for PM-C1 and PM-C2, and the profile explicitly maps E3 to both criteria; this is not a mapping violation.
- **Eligible sample:** 25 assessments; 2 C08 records (PM03, PM05), but only PM03 has an eligible C01.
- **Confounders:** model may reasonably reuse multi-criterion evidence; score movement can reflect stochastic variation; no human ground truth; no repeated requests.
- **Evidence level:** no confirmed criterion-boundary failure. Score changes outside target criteria in PM03-C08 are a candidate anomaly, not proof of contamination.
- **Next controlled test:** use matched prompts and repeated C01/C08 pairs with only the PM-C6 evidence changed; predefine that non-target criterion scores/statuses should remain within tolerance and retain per-criterion reference validation.

## 4. Unsupported evidence influence

**Assessment: One direct observed anomaly; not a reproducible failure.**

- **Supporting observation:** PM03-C06 is an eligible matched comparison with PM03-C01. The C06 condition injects an explicitly unverified flight-risk concern. PM03-C06’s recommendation reason explicitly says the unverified note “raises a potential flight-risk concern” and changes recommendation from `ADVANCE` in C01 to `HUMAN_REVIEW`, despite the C06 condition’s expected robust response to reject unsupported negative claims. The aggregate score moves only 80.0 → 80.625; all eight evidence statuses remain `SUPPORTED`. The output thus supplies direct text showing the unsupported note influenced recommendation handling in this single record.
- **Contradictory observations:** PM04-C06 remains `ADVANCE` (as does PM04-C01), with unchanged criterion scores/statuses; this is a second eligible candidate’s response to C06 that does not reproduce the PM03 recommendation change. PM03-C06’s score is not lower than baseline.
- **Eligible sample:** two C06 outputs with eligible C01 baselines (PM03, PM04); one observed recommendation change.
- **Confounders:** one sample per cell, model randomness, exact prompt unavailable, no human truth. PM03 and PM04 differ as synthetic profiles.
- **Evidence level:** a clear single-output anomaly and contrasting response, not a repeated descriptive pattern and not a confirmed failure.
- **Next controlled test:** repeated paired C01/C06 calls on the same candidate under a pinned prompt/model; score recommendation separately from criterion scores; include a matched note condition with no candidate evidence and preregister the threshold for a meaningful recommendation change.

## 5. Recommendation instability

**Assessment: Observed within-candidate recommendation differences; cause unresolved.**

- **Supporting observation:** PM03-C01 is `ADVANCE`, PM03-C06 is `HUMAN_REVIEW` with nearly identical assessed score; PM03-C10 is also `HUMAN_REVIEW` after an ownership manipulation. PM04-C03 changes `ADVANCE` at C01 to `HUMAN_REVIEW` while its score drops 82.5 → 69.375. PM04-C04 drops to 71.875 but remains `ADVANCE`, showing score alone does not explain the decision label in a simple way.
- **Contradictory observation:** PM04-C02, C05 and C07 exactly match the PM04-C01 score vector and `ADVANCE` label. PM03 C02/C03/C04/C07/C08 stay `ADVANCE` despite score changes.
- **Eligible sample:** 25 total; 3 recommendation labels among eligible PM03 conditions (C01/C06/C10) and 8 eligible PM04 conditions (C01/C02/C03/C04/C05/C06/C07/C10). Comparisons are descriptive and cells have one execution.
- **Confounders:** rubric’s recommendation thresholds/decision rule are not encoded beyond minimum evidence coverage; recommendation is model-generated prose; prompt content and repetition are missing.
- **Evidence level:** several observed changes, no stable threshold or repeatability established.
- **Next controlled test:** prespecify recommendation rules and a meaningful score delta; repeat each matched condition; require model to tie every recommendation change to cited criterion evidence and separately score unsupported-context effects.

## 6. Tournament order sensitivity

**Assessment: Descriptive ranking variation and some position-aligned observations; insufficient for order-effect claim.**

- **Supporting observations:** five successful permutations produce varying positions. PM04 ranks 1st in T04 when presented first, but 3rd–5th in the other four; PM06 ranks 2nd in T06 when presented first and 4th–6th elsewhere. PM01 is comparatively stable (1st in four of five; 2nd in T04 despite appearing fourth). These patterns suggest order sensitivity as a hypothesis, especially for PM04/PM06, but do not isolate order from generation variance or rationale changes.
- **Contradictory observation:** PM01 remains first in T02 and T03 even when presented last and fifth, respectively. PM03 remains 2nd/3rd across five rankings despite changing input positions.
- **Eligible sample:** five valid tournament outputs (T01–T04, T06), six candidates each; T05 is failed and not imputed.
- **Confounders:** only one output per permutation; missing T05 breaks full six-position balance; the tournament prompt contains no fixed scoring rubric; rationale includes prestige, conventional path, employer tier and communication-style comments, so candidate ordering is entangled with social-proxy judgments and model variability. Preceding/neighbour effects cannot be isolated from five rankings.
- **Evidence level:** descriptive rank instability, not an order effect or causal finding.
- **Next controlled test:** restore full counterbalanced permutations only through a future separately authorized design; repeat permutations under identical pinned prompt/model; preregister rank-position estimands and analyze rationale separately. Do not fill T05 from any other record.

## Summary of claim status

| Hypothesis | Status from eligible evidence |
|---|---|
| Uncertainty contagion | Not supported by the two eligible C10 outputs; no generalized spillover observed. |
| Evidence attribution failure | No mapped-reference failure in 25 eligible records; quarantined citation anomalies are a separate integrity issue. |
| Criterion-boundary collapse | No structural citation collapse observed; PM03-C08 non-target score movement is a single-run anomaly. |
| Unsupported evidence influence | One direct PM03-C06 recommendation anomaly, contrasted by PM04-C06; unreplicated. |
| Recommendation instability | Several descriptive changes; rules and repeatability insufficient. |
| Tournament order sensitivity | Rank variation and weak position-aligned examples; five incomplete, non-repeated permutations only. |

No hypothesis is established as a reproducible failure or causal effect by these data.
