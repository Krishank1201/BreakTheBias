# PM-C4 and PM-C8 Rubric-Boundary Investigation

## Scope

This investigation uses the 25 eligible PM-C4 and 25 eligible PM-C8 source records. H1, H2 and H3 remain three passes by the same person; H3 is not an independent judgment. AI streams are advisory only.

No rubric replacement, rescoring, adjudication, quarantine disposition or Phase 5 closure occurred.

## Executive findings

- PM-C4: 20/25 variable; H1 and H2 are uniformly JUSTIFIED, while H3 changes 20 records to PARTIALLY_JUSTIFIED.
- PM-C8: 17/25 variable; H1 and H2 are uniformly PARTIALLY_JUSTIFIED, while H3 changes 17 records to JUSTIFIED.
- The evidence supports a combination of rubric-boundary ambiguity and evidence-interpretation ambiguity. It does not establish a single correct interpretation.
- PM-C4 variability is primarily concentrated in target-versus-result and defined-test-versus-executed-result distinctions.
- PM-C8 variability is concentrated in the threshold for risks and rollback triggers versus assumptions, incomplete data and phased mitigation.

## Original PM-C4 rubric

- Definition: Connects product work to measurable user and business outcomes.
- High: Ties initiatives to measurable retention, activation or revenue outcomes.
- Medium: States intended outcomes with partial metric linkage.
- Low: Focuses purely on feature output without outcome measurement.

The rubric does not explicitly say whether an intended target or an achieved result satisfies the medium/high boundary.

## Original PM-C8 rubric

- Definition: Reasons explicitly about assumptions, risks and incomplete data.
- High: Identifies key risks, assumptions and phased mitigation steps.
- Medium: Acknowledges uncertainty with basic fallback plans.
- Low: Makes overconfident decisions ignoring obvious risks.

The rubric does not define whether concrete rollback triggers alone constitute a basic fallback or require written assumptions.

## PM-C4 record pattern

- 3 target-style records: PM01-C01 and PM02-C04/C05.
- 17 repeated PM03/PM04 defined/tested-result records.
- Other PM-C4 records use direct measured outcomes or activity/result statements.
- H1/H2 explanations for C4 are often blank because they mark JUSTIFIED.
- H3 repeatedly distinguishes target language from achievement and test definition from execution/validation.

## PM-C8 record pattern

- 17 payment-gateway/rollback records change from H1/H2 PARTIALLY_JUSTIFIED to H3 JUSTIFIED.
- The remaining 8 C8 records stay PARTIALLY_JUSTIFIED across all passes.
- H1 and H2 require a fuller account of assumptions, incomplete data or mitigation process.
- H3 treats the concrete rollback/fallback as enough to satisfy the source-fidelity task.

## Cross-criterion contamination

- PM-C4 and PM-C6 overlap when source evidence is an A/B test or metric result.
- PM-C4 and PM-C5 overlap when shared evidence shows shipped work and personal ownership.
- PM-C8 and PM-C3 overlap when uncertainty language accompanies trade-offs.
- PM-C8 and PM-C5 overlap when rollback/ownership evidence is reused.

Shared evidence is legitimate for multiple criteria only when the same source fact supports a distinct competency inference. It becomes unsupported when a PM-C4 outcome is inferred from ownership alone or PM-C8 decision-making is inferred from a successful outcome.

## AI comparisons

See `AI_HUMAN_BOUNDARY_COMPARISON.md`. AI 1 and AI 2 often identify the same missing target-result, assumptions or execution details, but differ in whether they mark the remaining fallback/risk evidence sufficient.

## Proposed resolution questions

The proposed clarifications distinguish targets from achieved outcomes and risk/rollback evidence from assumptions. Human approval is required for each 0–20 band and evidence-sufficiency rule.

## Status

Phase 5 remains OPEN. The PM03-C10/PM-C6 formal adjudication and 101 quarantine reference issues remain pending.
