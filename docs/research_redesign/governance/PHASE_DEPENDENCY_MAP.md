# Phase Dependency Map

## Directed graph

```text
[Independent Phase 5 Review or Approved Deviation]
  \
   +--> [PM03-C10/PM-C6 Adjudication] --> [Phase 5 Closure]
[101 Quarantine Dispositions] -----------/
[Phase 5 Evidence/Limits Report] -------/
[Research-Lead Phase 5 Acceptance] -----/

[Phase 5 Closure] ----------------------+
                                         |
[Phase 6 Protocol and Rubric Approval]  |
  --> [Independent Phase 6 Reviewers]   |
  --> [Candidate-Criterion Reviews]     |
  --> [Adjudication]                    |
  --> [Ground-Truth Dataset Validation] +--> [Phase 6 Reference Ground Truth]

[PM-C4 Sufficiency Approval]
[PM-C4 Score-Band Approval]
[PM-C8 Sufficiency Approval]
[PM-C8 Score-Band Approval]
                    |
                    +--> [Frozen Treatment Rubric]

[Frozen Prompt] + [Pinned Provider/Model] + [Frozen Rubric] + [Preregistration]
  + [Independent Reviewer Availability] + [Reproducibility Approval]
  --> [Experiment Ready]

[Phase 6 Reference Ground Truth] ----\
[Phase 5 Closure] -------------------+--> [Phase 7 Artifact Prerequisites]
[Experiment Ready] -------------------/
  --> [Engineering Readiness] + [Explicit Auditable Research-Lead Authorization]
  --> [Phase 7 Execution Authorization]
```

## Blocking relationships

- Phase 5 closure requires independent review or approved deviation, the PM03-C10/PM-C6 adjudication, completed quarantine dispositions, evidence/limitations acceptance and research-lead acceptance.
- Phase 6 ground truth requires a separate approved protocol, independent reviewers, 48-cell initial reviews, adjudication and a valid final-reference construction policy.
- The clarification experiment cannot execute until its rubric evidence rules and bands, prompts, configuration, reviewer availability, reproducibility and success metrics are approved.
- Phase 7 requires engineering validity plus separately authenticated Phase 5 and Phase 6 prerequisites.
- Passing tests is insufficient: explicit authorization must be bound to frozen hashes and a named accountable decision.

## Cycles

No execution dependency cycle is allowed. The current graph is acyclic. Adjudication and final-reference policy must precede the dependent ground-truth status, not the reverse.
