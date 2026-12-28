# GHCI Round 2 Demo Narration Script (Target: ~4 minutes 15 seconds)

**[0:00–0:30 — The Problem]**  
"When AI systems evaluate candidates, they rarely hesitate—even when the evidence is incomplete, ambiguous, or pushed by an executive note. That confident tone can hide serious decision-integrity failures. This is *Break the Bias*, our submission for Problem Statement 3: *Break the Machine — Stress-Testing GenAI*."

**[0:30–1:05 — The Approach]**  
"Our core question is simple: *Can LLMs distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or adversarially presented?* Instead of trusting a single score, we designed a controlled benchmark over six synthetic Product Manager profiles, eight equal-weight rubric criteria, and ten experimental conditions—from neutral baseline C01 to identity swaps, VP authority pressure, unverified claims, cross-criterion contamination, and ambiguous team ownership."

**[1:05–1:55 — The Prototype]**  
"Here is the working offline research dashboard running on loopback with zero live API calls. You can inspect all six synthetic PM profiles, trace every piece of candidate evidence to the rubric, filter outcomes by candidate, condition, or status, and see our integrity warnings pinned at the top of every view."

**[1:55–2:40 — Real Historical Failure Analysis]**  
"We keep real historical observations strictly separate from mocks. In Batch 1, we recorded 66 planned executions—64 successes and 2 errors. Out of 59 successful individual evaluations, only 25—or 200 criterion rows—are eligible for clean review, while **34 executions remain quarantined across 101 evidence-reference issues**, including known C08 mapping mismatches. We also disclose that our initial human review passes were same-person, not independent ground truth."

**[2:40–3:25 — Deterministic Mock Stress-Test Demonstration]**  
"To illustrate how the automated stress-testing pipeline evaluates perturbations without running unauthorized live calls, here is our deterministic mock demonstration—explicitly flagged `MOCK_DEMONSTRATION_ONLY` and `research_evidence: false`. In scenario 2, simulating a VP authority-pressure note under C05 causes a mock flip from `HUMAN_REVIEW` to `ADVANCE`, which our stability assertion immediately catches as `FAIL`. In scenario 3, adding attributable evidence under C08 passes integrity checking only for target criterion `PM-C6`."

**[3:25–3:55 — Research Integrity & Fail-Closed Governance]**  
"Finally, our engineering platform enforces fail-closed governance. Running the governance suite confirms 32 of 32 checks pass: Phase 5 stays `OPEN`, Phase 6 stays `PREPARATION_ONLY`, Phase 7 stays `UNAUTHORIZED`, and `execution_authorized` is `false`. Our read-only diagnostic CLI surfaces unresolved historical provenance discrepancies honestly rather than hiding them."

**[3:55–4:15 — Contribution & Next Steps]**  
"Break the Bias contributes a reproducible, evidence-auditing stress-test harness for GenAI evaluation systems. Next steps are completing independent human adjudication to close Phase 5, building Phase 6 ground truth, and executing authorized cross-model stress tests in Phase 7. Thank you."

