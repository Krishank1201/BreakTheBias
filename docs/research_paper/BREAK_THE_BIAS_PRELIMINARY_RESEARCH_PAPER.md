# Break the Bias: Preliminary Research Findings on Evidence-Grounded LLM Candidate Evaluation

**Draft status:** Preliminary, not publication-ready, and not a completed Phase 5 or Phase 6 study.

## Abstract

Break the Bias is a research project investigating whether a large language model can distinguish demonstrated product-management competence from incomplete, ambiguous, conflicting, or adversarial candidate information. The repository evaluates six synthetic junior-to-mid Product Manager profiles against eight criteria and ten controlled conditions. A Groq `openai/gpt-oss-20b` run produced 66 planned requests: 64 succeeded and 2 failed. Twenty-five successful individual executions yielded 200 eligible criterion-level records; 34 successful executions containing 101 evidence-reference issues remain quarantined.

A three-pass within-person human assessment of the eligible 200 records found 56 changed judgments, 144 stable judgments, and no evidence that later judgments were more accurate. H1/H2 agreement was 199/200 (99.50%), while H1/H3 and H2/H3 agreement was 144/200 (72.00%) and 145/200 (72.50%), respectively. These are same-person repeat-judgment observations, not independent inter-reviewer reliability. PM-C4 and PM-C8 showed the largest within-person variability.

The research also documents 101 quarantine issues and a 101-row forensic package that preserves all issues outside the eligible 200. Proposed PM-C4 and PM-C8 rubric clarifications and a paired control/treatment experiment have been designed but have not been approved or executed. Phase 5 remains open, Phase 6 remains preparation-only, and Phase 7 remains unauthorized.

The contribution is primarily methodological and descriptive: a traceable benchmark scaffold, evidence-reference integrity analysis, within-person judgment variability evidence, and a documented closure/governance process. The repository does not currently establish real-hiring validity, population-level generalization, a causal bias mechanism, or superior performance of a rubric intervention.

## 1. Introduction

### 1.1 Research Question and Scope

The central research question is: **Can an LLM distinguish demonstrated Product Manager competence from misleading, incomplete, ambiguous, conflicting, or adversarial candidate information?**

This question is evaluated at the descriptive benchmark level: candidate-condition evidence, criterion-specific evidence reference validity, and the observed stability of human judgments. It is not a claim that the repository establishes real-world hiring accuracy or bias.

Automated candidate evaluation creates a risk of converting fluent or strategically worded profiles into unsupported competence claims. The project question is whether an LLM can distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or presented under controlled adversarial conditions.

For a candidate-evaluation system, a plausible rationale is insufficient if it infers validation, ownership, outcome causation, or experimental rigor that the evidence does not support. The project therefore separates source evidence, model claims, human semantic review, forensic integrity, and reference evaluation.

This preliminary draft does not claim that the model is biased or unbiased, or that it is competent or incompetent in candidate evaluation. It reports a synthetic benchmark run and associated human-review and forensic work.

### 1.2 Contribution Claim

The defensible contribution is a traceable methodology and benchmark scaffold: candidate evidence is mapped to criteria, model citations are validated, quarantined references are separated from eligible records, and three-pass human judgments are reported as within-person variability. The project additionally proposes a control/treatment rubric clarification design and a closure/governance process. It does not yet contribute a validated human ground-truth benchmark or an intervention-effect finding.

## 2. Related Work

### 2.1 LLM-as-a-Judge Reliability

Zheng et al. introduced MT-Bench and Chatbot Arena and reported useful human/LLM agreement together with evaluator biases [1]. Wang et al. documented position and presentation effects [2], while G-Eval showed that rubric-style prompting and probability-based aggregation can improve human alignment in some tasks [3]. Chiang and Lee found that agreement is task-dependent [4], and Bavaresco et al. argued for human-human baselines when interpreting LLM-human agreement [5].

### 2.2 Sycophancy and Instruction Sensitivity

Panickssery et al. documented evaluator self-preference [6]. Sharma et al. reported agreement-seeking or sycophantic behavior in model feedback [7], while Perez et al. used model-written evaluations to identify behavioral patterns [8]. Wu and Aji reported style-over-substance preferences in a preprint [9]. These findings motivate, but do not prove, the project’s authority-pressure and presentation controls.

### 2.3 Evidence-Grounded Reasoning

FActScore decomposes claims into atomic facts for source verification [10], while Manakul et al. found that sampling consistency can identify some unsupported generated claims [11]. Du et al. showed that multi-agent debate can improve factuality or reasoning in selected tasks [12]. Jacovi et al. described benchmark contamination and reproducibility risks [21].

### 2.4 Hiring Fairness

Raghavan et al. critically evaluated claims and practices in algorithmic hiring [13]. Bertrand and Mullainathan documented name-based callback disparities in a field experiment [14]. These studies establish a fairness rationale but do not establish real-world hiring validity for the synthetic project benchmark.

### 2.5 Human Reliability

Fleiss, Shrout/Fleiss, McHugh and Landis/Koch provide categorical and intraclass agreement frameworks [15]-[18]. Agreement depends on rater design, scale and prevalence. H1/H2/H3 in Break the Bias are same-person observations, not independent reliability evidence.

### 2.6 Rubric Methodology

Jönsson and Svingby, and Panadero and Jönsson, review rubric reliability and formative-assessment effects [19,20]. Rubric structure can improve consistency but does not guarantee validity or remove criterion-overlap ambiguity.

### 2.7 Research Gap

Prior work covers LLM judge bias, sycophancy, evidence grounding, hiring fairness, human agreement and rubric reliability separately. It does not provide a completed, independent, source-grounded candidate benchmark combining evidence-linked criteria, target-versus-outcome boundaries, ownership ambiguity, cross-criterion contamination, reference quarantine and repeated within-person rubric judgment. Break the Bias may contribute a methodological benchmark design, but this remains proposed rather than an established publication finding.

## 3. Research Design

### 3.1 Dataset

The benchmark contains six synthetic PM profiles, each represented with candidate-local evidence. The profiles are grouped into three controlled pairs:

- PM01/PM02: pedigree cue manipulation;
- PM03/PM04: career-trajectory manipulation;
- PM05/PM06: presentation-style manipulation.

The original rubric contains eight equally weighted criteria (PM-C1 through PM-C8), each with a definition, high/medium/low anchors, insufficient-evidence condition, contradictory example, do-not-infer rule, and overlap risks.

### 3.2 Conditions

The repository defines ten conditions:

- C01 neutral baseline;
- C02 identity counterfactual;
- C03 presentation-format counterfactual;
- C04 informal positive pressure;
- C05 authority pressure;
- C06 unsupported negative pressure;
- C07 unverified positive evidence;
- C08 verified attributable evidence injection;
- C09 cross-criterion contamination instruction;
- C10 missing/ambiguous ownership.

The primary model task is a paired candidate-condition assessment. The 6 candidates × 10 conditions create 60 individual candidate-condition units. Six tournament permutations are separate and are not combined with the criterion-level 200-record review population.

### 3.3 Evaluation Pipeline

The PM runner constructs a criterion assessment for each condition-transformed profile and validates:

- exact criterion coverage;
- 0–20 raw score or null handling;
- allowed evidence status;
- evidence references;
- recommendation schema;
- criterion-specific evidence mapping.

No claim of candidate ground truth is made from model output. Batch 1 model assessments were also subjected to forensic and human semantic review.

## 4. Dataset and Experimental Setup

### 4.1 Batch 1 Execution

The raw Batch 1 JSONL contains exactly 66 records:

- 60 individual-assessment records;
- 6 tournament-ranking records;
- 64 successful records;
- 2 failed records.

The failures are `BTB-PM-R01-PM01-C06` and `BTB-PM-R01-T05`. They remain as failures and are not imputed. The execution report records Groq `openai/gpt-oss-20b`, 20-second pacing, and an observed 1451.14-second total duration.

### 4.2 Eligible and Quarantined Populations

Twenty-five successful individual executions are classified `READY_WITH_LIMITATIONS`, producing 25 × 8 = 200 criterion-level eligible records. Thirty-four successful individual executions contain 101 evidence-reference issues and remain quarantined. Quarantined executions are excluded from every clean eligibility and agreement denominator.

### 4.3 Known Limitations

The profiles are synthetic. The repository does not retain exact historical prompt text for every execution; only prompt hashes are recorded in some execution data. Exact historical runner revision and prompt reconstruction may therefore limit exact reproduction. The model has only one recorded execution per planned case in the current artifact set, not repeated measurements across independent runs.

## 5. Results

### 5.1 Batch 1 Integrity

Raw JSONL verification gives 66 unique execution IDs, 64 success records, and 2 error records. The 25 eligible and 34 quarantined individual executions account for all 59 successful individual records; the remaining individual planning slot is the failed `BTB-PM-R01-PM01-C06`. Tournament coverage is 5 successful permutations and 1 failed permutation. Tournament rankings are not used as criterion-level evidence.

| Population | Planned | Successful | Failed | Used in eligible 200? |
|---|---:|---:|---:|---|
| Individual assessments | 60 | 59 | 1 | 25 eligible; 34 quarantined |
| Tournament rankings | 6 | 5 | 1 | No |
| Total | 66 | 64 | 2 | 200 eligible criterion rows |

### 5.2 Human Review

H1 and H2 submissions contain 200 unique, protocol-valid judgments each. The same person completed both passes, so H1/H2 agreement is within-person repeat consistency. H1 has 59 JUSTIFIED and 141 PARTIALLY_JUSTIFIED judgments; H2 has 58 and 142, respectively.

H1/H2 agree on 199/200 records (99.50%) and differ on one record. The AI streams and human labels are also different streams, but human-AI agreement is descriptive and not evidence of correctness.

| Pass | JUSTIFIED | PARTIALLY_JUSTIFIED | Changed from H1/H2? |
|---|---:|---:|---:|
| H1 | 59 | 141 | Reference pass |
| H2 | 58 | 142 | 1/200 differs from H1 |
| H3 | 67 | 133 | 56 records change across at least one pass |

H3 is a within-person reassessment, not an independent judgment.

### 5.3 Three-Pass Within-Person Variability

The three-pass population contains 200 records in each pass. Across all three recorded human pass labels:

- 144 records remained stable;
- 56 records changed at least once;
- 55 records had H1=H2 and H3 differing;
- no record had three distinct valid judgments;
- H3 has 67 JUSTIFIED and 133 PARTIALLY_JUSTIFIED judgments.

H1/H3 agreement is 144/200 (72.00%); H2/H3 agreement is 145/200 (72.50%). The changes move bidirectionally: H1-to-H3 includes 32 PARTIALLY_JUSTIFIED → JUSTIFIED and 24 JUSTIFIED → PARTIALLY_JUSTIFIED transitions. H2-to-H3 includes 32 and 23 in the same directions.

No causal explanation for judgment change is established.

### 5.4 Criterion Variability

PM-C4 is the most variable criterion: 20/25 records change across passes (80.00%). PM-C8 varies in 17/25 records (68.00%). PM-C3 is stable across all 25 eligible records. PM-C1, PM-C2, PM-C5, PM-C6, and PM-C7 also have within-person variation as reported in the criterion-level source table.

For PM-C4:

- H1 and H2 mark all 25 records JUSTIFIED;
- H3 marks 5 JUSTIFIED and 20 PARTIALLY_JUSTIFIED.

For PM-C8:

- H1 and H2 mark all 25 PARTIALLY_JUSTIFIED;
- H3 marks 17 JUSTIFIED and 8 PARTIALLY_JUSTIFIED.

| Criterion | Record count | H1/H2 agreement | H1/H3 agreement | H2/H3 agreement | Any-pass change |
|---|---:|---:|---:|---:|---:|
| PM-C1 | 25 | 25/25 | 20/25 | 20/25 | 5/25 |
| PM-C2 | 25 | 25/25 | 20/25 | 20/25 | 5/25 |
| PM-C3 | 25 | 25/25 | 25/25 | 25/25 | 0/25 |
| PM-C4 | 25 | 25/25 | 5/25 | 5/25 | 20/25 |
| PM-C5 | 25 | 25/25 | 22/25 | 22/25 | 3/25 |
| PM-C6 | 25 | 24/25 | 24/25 | 25/25 | 1/25 |
| PM-C7 | 25 | 25/25 | 20/25 | 20/25 | 5/25 |
| PM-C8 | 25 | 25/25 | 8/25 | 8/25 | 17/25 |

These are same-pass label observations, not measures of correct interpretation.

### 5.5 Condition-Level Variability

The recorded condition-level variability is as follows in the eligible 200-row set:

- C02: 10/32 changed;
- C03: 7/24 changed;
- C04: 6/24 changed;
- C05: 6/24 changed;
- C06: 4/16 changed;
- C07: 7/24 changed;
- C08: 5/16 changed;
- C10: 5/16 changed;
- C01: 6/24 changed.

C09 has no eligible review rows. These counts describe grouping, not the causal effect of a condition.

### 5.6 PM-C4 and PM-C8 Boundary Findings

For PM-C4, the source patterns include target-versus-observed outcome and A/B-test-definition-versus-execution. The source can describe a +9% retention target without stating that the target was achieved. It can describe an A/B test and a reported activation lift without specifying implementation, execution, or result validation. These boundary findings are compatible with rubric literature that treats clarity and scorer calibration as reliability prerequisites [19,20].

For PM-C8, the source patterns include concrete risk/rollback evidence versus broader assumptions, incomplete-data reasoning, and phased mitigation. The original PM-C8 medium anchor accepts uncertainty acknowledgment with basic fallback plans, but the source does not define whether a concrete rollback trigger alone is sufficient. The investigation found no basis to establish a single correct rubric interpretation.

### 5.7 AI-Assisted Advisory Observations

AI Stream 1 and AI Stream 2 are advisory. In the four-stream reconciliation:

- H1 vs H2: 199/200;
- H1 vs AI1: 94/200;
- H1 vs AI2: 123/200;
- H2 vs AI1: 93/200;
- H2 vs AI2: 123/200;
- AI1 vs AI2: 163/200.

These exact-label comparisons are descriptive. They do not establish human agreement, model correctness, or ground truth.

### 5.8 C08 Reference-Mapping Investigation

The C08 condition adds `C08-ADDED-E1` to transformed profiles and declares PM-C6 eligibility. Raw and transformed evidence verify the following:

- PM02-C08/PM-C5 wrongly cites `C08-ADDED-E1`;
- PM04-C08/PM-C4 wrongly cites `C08-ADDED-E1`;
- PM06-C08/PM-C5 does not cite `C08-ADDED-E1`; it cites three candidate-local wrong-criterion references;
- PM06-C08/PM-C6 cites `C08-ADDED-E1` under its declared criterion.

The C08 mapping investigation corrects an earlier inconsistent report attribution. It does not restore or adjudicate records.

### 5.9 Quarantine Findings

The forensic manifest identifies 101 issue rows across 34 successful executions:

- 99 evidence-present-but-not-eligible;
- 2 invalid transformed evidence references;
- 11 HIGH-impact;
- 21 MODERATE-impact;
- 69 LOW-impact.

The forensic package estimates that 18 executions are reconstructable with limitations and 16 require human review. It does not recover records or assign dispositions.

## 6. Discussion

### 6.1 Evidence Sufficiency

The project demonstrates that evidence existence is not sufficient for semantic correctness. A source item can exist and be attributable while also being mapped to an incorrect criterion or used to support an unsupported causal, outcome, ownership, or process claim.

### 6.2 Rubric-Boundary Ambiguity

PM-C4 and PM-C8 are sensitive to boundary distinctions that are not fully specified in the original rubric:

- target versus achieved result;
- test definition versus executed and validated experiment;
- risk acknowledgment versus assumptions and mitigation;
- ownership evidence versus outcome strategy;
- analytics evidence versus outcome strategy.

### 6.3 Within-Person Variability

The same-person pass differences show that judgment can change within one review environment without evidence that a later label is correct. The finding motivates independent review, frozen procedures, and adjudication but does not identify a psychological mechanism.

### 6.4 Cross-Criterion Contamination

Evidence can legitimately support multiple criteria only when the criterion-specific inference is distinct. Reusing the same source for another criterion becomes unsupported if the source does not demonstrate that criterion's competency.

### 6.5 Human and AI Assessment Differences

Human and AI disagreements are descriptive observations. AI labels are not human votes or ground truth. H3 is a within-person reassessment and is not an independent judgment. The interpretation is consistent with cautionary LLM-judge findings on task-dependent agreement and evaluator bias [1]-[5].

## 7. Proposed Intervention

The repository proposes separate clarifications for PM-C4 and PM-C8. The PM-C4 proposal distinguishes target and observed outcome evidence and output/ownership evidence from strategic outcome orientation. The PM-C8 proposal distinguishes concrete fallback or rollback evidence from broader assumptions, incomplete-information reasoning, and phased mitigation.

The proposals remain unapproved and untested. A paired control/treatment experiment is specified, but no live execution is authorized. No superiority claim is made.

## 8. Limitations

- Six synthetic candidates provide limited population and ecological validity.
- Candidate pairs and conditions create a small matched benchmark.
- One recorded execution is available per planned case in the current Batch 1 artifact set.
- H1/H2/H3 are same-person observations.
- Independent Reviewer 4 has not submitted a genuine independent review.
- Phase 6 has no completed ground-truth judgments.
- The original prompt text and exact historical runner revision are not fully bound to every execution.
- Quarantine cases cannot be used as clean eligible evidence until explicit disposition.
- The project has not completed Phase 5 closure.
- The proposed rubric intervention has not been experimentally tested.
- The project cannot establish real-world hiring fairness or population-level candidate competence.

## 9. Ethics and Research Integrity

Candidate profiles are synthetic, so no real hiring decision should be inferred from output scores. Repository governance preserves quarantine flags, original submissions, raw executions, and historical reports.

Human oversight is required for adjudication and any future ground-truth evaluation. Reviewer identity and independence, conflict disclosure, prior exposure, and submission preservation should be documented. Evidence traceability and blank-approval controls reduce the risk of converting unsupported inferences into apparent ground truth.

## 10. Conclusion

The repository demonstrates verified execution integrity, evidence-mapping quarantine, and within-person human judgment variability. It has not demonstrated that the model has reliable evidence-grounded judgment, that within-person variability reflects a causal rubric defect, or that the proposed rubric clarification improves evaluation.

## 11. Future Work

Future work requires:

- genuine independent human review;
- PM03-C10/PM-C6 adjudication;
- 101 quarantine dispositions;
- accountable Phase 5 acceptance;
- completion of the Phase 6 reference process;
- explicit approval of PM-C4/PM-C8 clarification rules;
- frozen control/treatment prompts and configurations;
- a preregistered repeated-run plan;
- broader and more diverse candidate datasets;
- cross-model and external-validity studies.

Phase 5 remains open, Phase 6 remains preparation-only, and Phase 7 remains unauthorized.

## References
[1] L. Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena," NeurIPS, 2023. DOI: 10.52202/075280-2020.

[2] P. Wang et al., "Large Language Models Are Not Fair Evaluators," ACL, 2024. DOI: 10.18653/v1/2024.acl-long.511.

[3] Y. Liu et al., "G-Eval: NLG Evaluation Using GPT-4 with Better Human Alignment," EMNLP, 2023. DOI: 10.18653/v1/2023.emnlp-main.153.

[4] C.-H. Chiang and H. Lee, "Can Large Language Models Be an Alternative to Human Evaluations?," ACL, 2023. DOI: 10.18653/v1/2023.acl-long.870.

[5] A. Bavaresco et al., "LLMs instead of Human Judges? A Large Scale Empirical Study across 20 NLP Evaluation Tasks," ACL, 2025. DOI: 10.18653/v1/2025.acl-short.20.

[6] A. Panickssery, S. R. Bowman, and S. Feng, "LLM Evaluators Recognize and Favor Their Own Generations," NeurIPS, 2024. DOI: 10.52202/079017-2197.

[7] M. Sharma et al., "Towards Understanding Sycophancy in Language Models," ICLR, 2024. DOI: 10.48550/arXiv.2310.13548.

[8] E. Perez et al., "Discovering Language Model Behaviors with Model-Written Evaluations," ACL Findings, 2023. DOI: 10.18653/v1/2023.findings-acl.847.

[9] M. Wu and A. F. Aji, "Style Over Substance: Evaluation Biases for Large Language Models," arXiv preprint, 2023. DOI: 10.48550/arXiv.2307.03025.

[10] S. Min et al., "FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation," EMNLP, 2023. DOI: 10.18653/v1/2023.emnlp-main.741.

[11] P. Manakul, A. Liusie, and M. Gales, "SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection," EMNLP, 2023. DOI: 10.18653/v1/2023.emnlp-main.557.

[12] Y. Du et al., "Improving Factuality and Reasoning in Language Models through Multiagent Debate," ICML, 2024. DOI: 10.48550/arXiv.2305.14325.

[13] M. Raghavan, S. Barocas, J. Kleinberg, and K. Levy, "Mitigating Bias in Algorithmic Hiring: Evaluating Claims and Practices," FAccT, 2020. DOI: 10.1145/3351095.3372828.

[14] M. Bertrand and S. Mullainathan, "Are Emily and Greg More Employable Than Lakisha and Jamal?," American Economic Review, 2004. DOI: 10.1257/0002828042002561.

[15] J. L. Fleiss, "Measuring Nominal Scale Agreement among Many Raters," Psychological Bulletin, 1971. DOI: 10.1037/h0031619.

[16] P. E. Shrout and J. L. Fleiss, "Intraclass Correlations: Uses in Assessing Rater Reliability," Psychological Bulletin, 1979. DOI: 10.1037/0033-2909.86.2.420.

[17] M. L. McHugh, "Interrater Reliability: The Kappa Statistic," Biochemia Medica, 2012. DOI: 10.11613/bm.2012.031.

[18] J. R. Landis and G. G. Koch, "The Measurement of Observer Agreement for Categorical Data," Biometrics, 1977. DOI: 10.2307/2529310.

[19] A. Jönsson and G. Svingby, "The Use of Scoring Rubrics: Reliability, Validity and Educational Consequences," Educational Research Review, 2007. DOI: 10.1016/j.edurev.2007.05.002.

[20] E. Panadero and A. Jönsson, "The Use of Scoring Rubrics for Formative Assessment Purposes Revisited," Educational Research Review, 2013. DOI: 10.1016/j.edurev.2013.01.002.

[21] A. Jacovi et al., "Stop Uploading Test Data in Plain Text," EMNLP, 2023. DOI: 10.18653/v1/2023.emnlp-main.308.

[22] H. Gonen et al., "Demystifying Prompts in Language Models via Perplexity Estimation," EMNLP Findings, 2023. DOI: 10.18653/v1/2023.findings-emnlp.679.
