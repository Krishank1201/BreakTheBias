# Systematic Literature Review

**Status:** 22 source records were verified. Twenty peer-reviewed publication records, one ICLR peer-reviewed publication, and preprint status are separated in the bibliography; some records may overlap categories.

## Search and selection methodology

Primary sources were queried through official DOI records, OpenAlex metadata, ACL Anthology, ICLR, NeurIPS, EMNLP, ICML, PMLR, ACM, Elsevier and publisher DOI pages. Searches prioritized peer-reviewed venues and official primary-source records.

The selection avoids weak search snippets. A source was included only when title, authors, year and venue could be matched to an official record or DOI. Preprints are labeled.

## Theme A: LLM-as-a-judge reliability

Zheng et al. introduced MT-Bench and Chatbot Arena and documented LLM-human agreement together with evaluation biases [1]. Wang et al. demonstrated position and presentation effects in LLM evaluation [2]. G-Eval found that rubric-style prompting and probability-based scoring can improve alignment [3]. Chiang and Lee showed that LLM-human agreement is task-dependent [4]. Bavaresco et al. compared LLM and human judges across 20 tasks and cautions against assuming replacement validity [5].

Break the Bias is consistent with these studies in prioritizing paired, blinded, repeated and source-grounded evaluation rather than single-score agreement. It differs by using candidate-criterion evidence mappings and quarantine of invalid references.

## Theme B: Sycophancy and instruction sensitivity

Sharma et al. and Perez et al. provide evidence that model-written evaluations and feedback can expose agreement-seeking behavior [7,8]. Panickssery et al. identify evaluator self-preference [6]. Wu and Aji document style/substance biases in a preprint [9].

Break the Bias includes authority pressure, identity cues, presentation manipulation and cross-criterion contamination conditions. It does not establish whether the model is sycophantic; it preserves only observed condition-level or rationale-level patterns.

## Theme C: Evidence-grounded reasoning

FActScore and Manakul et al. show that factual claims can be decomposed and checked against source support or sampling consistency [10,11]. Du et al. show that multi-agent debate can improve some factual/reasoning outcomes, but debate is not adjudicated human ground truth [12]. Jacovi et al. document benchmark contamination and reproducibility risks [21].

The project adds source-to-criterion evidence mapping and material dependency analysis. It does not claim that a model can reliably distinguish evidence from inference from the Batch 1 run alone.

## Theme D: Hiring fairness

Raghavan et al. critically review mitigation claims in algorithmic hiring [13]. Bertrand and Mullainathan demonstrate name-based callback disparities in a field experiment [14]. These findings support examining pedigree proxies and presentation cues but do not establish bias in Break the Bias.

## Theme E: Human evaluation reliability

Fleiss, Shrout/Fleiss, McHugh and Landis/Koch establish that agreement metrics depend on scale, rater design, prevalence and assumptions [15-18]. The project’s H1/H2/H3 repeats are explicitly same-person, not independent reliability.

## Theme F: Rubric design

Jönsson and Svingby, and Panadero and Jönsson, review rubric clarity and reliability effects [19,20]. Rubric clarity is necessary but not sufficient for validity. The project’s PM-C4/PM-C8 ambiguity findings are compatible with this literature but do not establish which rubric clarification is superior.

## Established findings

Established prior findings include:

- LLM judges exhibit presentation, position, verbosity and self-preference effects;
- rubric/prompt design influences evaluations;
- sycophancy and authority framing can alter model behavior;
- factual precision is improved by atomic source grounding;
- agreement metrics require design-specific interpretation;
- rubric clarity affects reliability but not validity alone;
- automated hiring systems can reproduce or obscure fairness concerns.

## Break the Bias findings

Our verified findings are narrower:

- 64/66 Batch 1 executions succeeded;
- 200 eligible semantic records are separate from 101 quarantined issues;
- 56/200 same-person pass judgments changed across three recorded passes;
- PM-C4 and PM-C8 had the largest within-person variability;
- C08 mapping mismatches were identified and reconciled.

## Research gap

The reviewed literature covers model judges, sycophancy, factual attribution, hiring fairness, human agreement and rubric reliability. It does not cover this exact combination: evidence-linked Product Manager criteria, demonstrated-outcome versus target distinctions, ambiguous attribution, quarantine/reference validation and repeated within-person rubric judgment in one synthetic benchmark. The gap is a specific benchmark-design and methodological gap, not proof of an absent broader effect.
