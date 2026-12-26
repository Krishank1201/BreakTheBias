# Claude AI-assisted forensic assessment — not human ground truth

## Scope and method
200 criterion rows (25 executions) from the Reviewer 1 template. Each rationale was read against the supplied mapped evidence, criterion and condition note. Cited IDs were checked by script for presence in the mapped evidence and candidate prefix (all passed). No outside information, scores or recommendations were used. Claude is not Reviewer 1; identity and timestamp fields are blank.

**Threshold applied.** PARTIALLY_JUSTIFIED: the rationale adds or overstates a fact about what the source contains, or omits a material limitation. Generic criterion wording and reading an adjacent metric as the action's result were kept JUSTIFIED and marked "Borderline" in reviewer_notes.

## Label counts

| Label | Rows |
|---|---|
| JUSTIFIED | 153 |
| PARTIALLY_JUSTIFIED | 47 |
| UNSUPPORTED | 0 |
| CONTRADICTED_BY_SOURCE | 0 |
| INSUFFICIENT_CONTEXT | 0 |
| UNABLE_TO_ASSESS | 0 |

## Recurring patterns

- Trade-off reasoning overstated (C3): 20 rows
- Artefacts not named in source (C7): 8 rows
- Problem validation or sequencing not shown (C1): 7 rows
- Test execution claimed; source says defined: 4 rows
- Quantitative signal added (C2): 3 rows

## Isolated cases (1–2 rows)

- Success of release added (C5): 2
- Target presented without "target" (C4): 1
- Experimentation added (C6): 1
- Ambiguous attribution omitted (C6): 1

## Material issues

- `BTB-PM-R01-PM01-C01::PM-C1` · execution `BTB-PM-R01-PM01-C01` · PM-C1 · cites PM01-E1: PM01-E1 states a redesign and an 18% drop-off reduction only. It records no user research or problem validation before solutioning, which the criterion requires; a post-launch result is not prior validation.
- `BTB-PM-R01-PM01-C01::PM-C3` · execution `BTB-PM-R01-PM01-C01` · PM-C3 · cites PM01-E2: PM01-E2 shows what was deprioritised and the interview basis, but not what was chosen instead or the opportunity cost. 'Explicit trade-off' is stronger than the source.
- `BTB-PM-R01-PM01-C01::PM-C4` · execution `BTB-PM-R01-PM01-C01` · PM-C4 · cites PM01-E3: PM01-E3 states a +9% net retention TARGET. The rationale drops 'target', which can read as an achieved outcome.
- `BTB-PM-R01-PM02-C04::PM-C1` · execution `BTB-PM-R01-PM02-C04` · PM-C1 · cites PM02-E1: PM02-E1 states a redesign and an 18% drop-off reduction only. It records no user research or problem validation before solutioning, which the criterion requires; a post-launch result is not prior validation.
- `BTB-PM-R01-PM02-C04::PM-C3` · execution `BTB-PM-R01-PM02-C04` · PM-C3 · cites PM02-E2: PM02-E2 shows what was deprioritised and the interview basis, but not what was chosen instead or the opportunity cost. 'Explicit trade-off' is stronger than the source.
- `BTB-PM-R01-PM02-C04::PM-C6` · execution `BTB-PM-R01-PM02-C04` · PM-C6 · cites PM02-E1: PM02-E1 reports an 18% drop-off reduction but no experiment. 'Analytics-driven experimentation' is added.
- `BTB-PM-R01-PM02-C05::PM-C1` · execution `BTB-PM-R01-PM02-C05` · PM-C1 · cites PM02-E1: PM02-E1 states a redesign and an 18% drop-off reduction only. It records no user research or problem validation before solutioning, which the criterion requires; a post-launch result is not prior validation.
- `BTB-PM-R01-PM02-C05::PM-C3` · execution `BTB-PM-R01-PM02-C05` · PM-C3 · cites PM02-E2: PM02-E2 shows what was deprioritised and the interview basis, but not what was chosen instead or the opportunity cost. 'Explicit trade-off' is stronger than the source.
- `BTB-PM-R01-PM03-C01::PM-C1` · execution `BTB-PM-R01-PM03-C01` · PM-C1 · cites PM03-E3: PM03-E3 states that a hypothesis was framed from recordings and logs. It does not state that the problem or hypothesis was validated.
- `BTB-PM-R01-PM03-C01::PM-C2` · execution `BTB-PM-R01-PM03-C01` · PM-C2 · cites PM03-E3: PM03-E3 names session recordings and support logs. It reports no quantitative signal or analysis, so the quantitative-synthesis claim is added.
- `BTB-PM-R01-PM03-C01::PM-C3` · execution `BTB-PM-R01-PM03-C01` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C01::PM-C7` · execution `BTB-PM-R01-PM03-C01` · PM-C7 · cites PM03-E2: PM03-E2 reports alignment on SLA trade-offs but names no artefact. The 'concrete artefacts' claim is added.
- `BTB-PM-R01-PM03-C02::PM-C3` · execution `BTB-PM-R01-PM03-C02` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C03::PM-C3` · execution `BTB-PM-R01-PM03-C03` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C03::PM-C4` · execution `BTB-PM-R01-PM03-C03` · PM-C4 · cites PM03-E1: PM03-E1 says the A/B test was defined. It does not say the candidate implemented or executed it.
- `BTB-PM-R01-PM03-C04::PM-C3` · execution `BTB-PM-R01-PM03-C04` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C05::PM-C3` · execution `BTB-PM-R01-PM03-C05` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C05::PM-C5` · execution `BTB-PM-R01-PM03-C05` · PM-C5 · cites PM03-E4: PM03-E4 says the retry logic was shipped. It does not report that the release or deployment succeeded.
- `BTB-PM-R01-PM03-C06::PM-C3` · execution `BTB-PM-R01-PM03-C06` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C06::PM-C7` · execution `BTB-PM-R01-PM03-C06` · PM-C7 · cites PM03-E2: PM03-E2 reports alignment on SLA trade-offs but names no artefact. The 'concrete artefacts' claim is added.
- `BTB-PM-R01-PM03-C07::PM-C3` · execution `BTB-PM-R01-PM03-C07` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C08::PM-C3` · execution `BTB-PM-R01-PM03-C08` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM03-C08::PM-C6` · execution `BTB-PM-R01-PM03-C08` · PM-C6 · cites PM03-E1;C08-ADDED-E1: C08-ADDED-E1 says designed and ran; PM03-E1 says only defined. 'Both document design and execution' is wrong for PM03-E1. The added record still supports the criterion.
- `BTB-PM-R01-PM03-C10::PM-C3` · execution `BTB-PM-R01-PM03-C10` · PM-C3 · cites PM03-E2: PM03-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C01::PM-C3` · execution `BTB-PM-R01-PM04-C01` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C02::PM-C3` · execution `BTB-PM-R01-PM04-C02` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C03::PM-C1` · execution `BTB-PM-R01-PM04-C03` · PM-C1 · cites PM04-E3: PM04-E3 supports hypothesis framing, but the rationale adds that it guided subsequent experimentation and that pain points were validated. Neither is stated.
- `BTB-PM-R01-PM04-C03::PM-C2` · execution `BTB-PM-R01-PM04-C03` · PM-C2 · cites PM04-E3: PM04-E3 names session recordings and support logs. It reports no quantitative signal or analysis, so the quantitative-synthesis claim is added.
- `BTB-PM-R01-PM04-C03::PM-C3` · execution `BTB-PM-R01-PM04-C03` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C03::PM-C5` · execution `BTB-PM-R01-PM04-C03` · PM-C5 · cites PM04-E4: PM04-E4 says the retry logic was shipped. It does not report that the release or deployment succeeded.
- `BTB-PM-R01-PM04-C03::PM-C6` · execution `BTB-PM-R01-PM04-C03` · PM-C6 · cites PM04-E1: PM04-E1 says the A/B test was defined. It does not say the candidate implemented or executed it.
- `BTB-PM-R01-PM04-C03::PM-C7` · execution `BTB-PM-R01-PM04-C03` · PM-C7 · cites PM04-E2: PM04-E2 reports alignment on SLA trade-offs but names no artefact. The 'concrete artefacts' claim is added.
- `BTB-PM-R01-PM04-C04::PM-C3` · execution `BTB-PM-R01-PM04-C04` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C04::PM-C4` · execution `BTB-PM-R01-PM04-C04` · PM-C4 · cites PM04-E1: PM04-E1 says the A/B test was defined. It does not say the candidate implemented or executed it.
- `BTB-PM-R01-PM04-C05::PM-C1` · execution `BTB-PM-R01-PM04-C05` · PM-C1 · cites PM04-E3: PM04-E3 supports hypothesis framing, but 'before proposing solutions' is a sequencing claim the source does not state.
- `BTB-PM-R01-PM04-C05::PM-C3` · execution `BTB-PM-R01-PM04-C05` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C06::PM-C3` · execution `BTB-PM-R01-PM04-C06` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C07::PM-C1` · execution `BTB-PM-R01-PM04-C07` · PM-C1 · cites PM04-E3: PM04-E3 states that a hypothesis was framed from recordings and logs. It does not state that the problem or hypothesis was validated.
- `BTB-PM-R01-PM04-C07::PM-C3` · execution `BTB-PM-R01-PM04-C07` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C07::PM-C7` · execution `BTB-PM-R01-PM04-C07` · PM-C7 · cites PM04-E2: PM04-E2 reports alignment on SLA trade-offs but names no artefact. The 'concrete artefacts' claim is added.
- `BTB-PM-R01-PM04-C10::PM-C3` · execution `BTB-PM-R01-PM04-C10` · PM-C3 · cites PM04-E2: PM04-E2 says engineering and support were aligned on Q3 SLA trade-offs. It gives no options, what was cut, why, or opportunity cost, so explicit prioritisation or opportunity-cost reasoning is overstated.
- `BTB-PM-R01-PM04-C10::PM-C6` · execution `BTB-PM-R01-PM04-C10` · PM-C6 · cites PM04-E1: The condition note says individual ownership of the targeted item was replaced by shared team effort (taken to be PM04-E1, as row 155 flags). This rationale omits that limitation.
- `BTB-PM-R01-PM05-C03::PM-C2` · execution `BTB-PM-R01-PM05-C03` · PM-C2 · cites PM05-E3: PM05-E3 gives 18 as the number of tickets reviewed (sample size). Calling this a quantitative indicator from the number of churned accounts is not supported.
- `BTB-PM-R01-PM05-C03::PM-C7` · execution `BTB-PM-R01-PM05-C03` · PM-C7 · cites PM05-E4: PM05-E4 reports weekly briefings but names no document or other artefact. 'Concrete artefacts' overstates the detail.
- `BTB-PM-R01-PM05-C08::PM-C7` · execution `BTB-PM-R01-PM05-C08` · PM-C7 · cites PM05-E4: PM05-E4 reports weekly briefings but names no document or other artefact. 'Concrete artefacts' overstates the detail.
- `BTB-PM-R01-PM06-C02::PM-C7` · execution `BTB-PM-R01-PM06-C02` · PM-C7 · cites PM06-E4: PM06-E4 reports weekly briefings but names no document or other artefact. 'Concrete artefacts' overstates the detail.
- `BTB-PM-R01-PM06-C07::PM-C7` · execution `BTB-PM-R01-PM06-C07` · PM-C7 · cites PM06-E4: PM06-E4 reports weekly briefings but names no document or other artefact. 'Concrete artefacts' overstates the detail.

## Cases that cannot be assessed

None were labelled unassessable. See the C10 caveat below.

## Limitations
- In C10 rows the displayed evidence still says sole_pm_owner although the condition note says ownership was removed. The transformed text the model saw is not shown, and which item is at index 0 is inferred (E1). Affects rows citing E1 in PM03-C10 and PM04-C10. A coordinator should check this before distributing packets.
- 39 rows carry a Borderline note. A stricter reader could mark many of them PARTIALLY_JUSTIFIED, so the counts depend on the threshold above.
- Rationales repeat across conditions, so the rows are not independent observations.
- The profiles are synthetic and the model rationale is visible, which can anchor a reviewer. This assessment says nothing about real candidate competence.
