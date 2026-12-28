# Final Video Narration Script (4m 15s)

**[0:00–0:25 | Segment 1 — Introduction & Problem]**  
"When AI evaluates candidates, it rarely hesitates—even when evidence is weak, ambiguous, or pushed by an executive note. This is *Break the Bias*, our GHCI 27 submission for *Break the Machine: Stress-Testing GenAI*, built to expose misleading signals in LLM-assisted evaluations."

**[0:25–0:55 | Segment 2 — Research Question & Methodology]**  
"We ask: *Can LLMs distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or adversarially presented?* Our six-stage methodology moves from Baseline and Failure through Reproduction, Cross-Model testing, Defence, and Validation—always separating real observations, mock demos, and unexecuted experiments."

**[0:55–1:35 | Segment 3 — Six Profiles & Eight Criteria]**  
"Here in our offline research dashboard, we evaluate six synthetic Product Manager profiles across three matched pairs—pedigree, trajectory, and style. Every assessment is grounded in eight equal-weight criteria scored from zero to twenty, with direct traceability from each score back to candidate evidence."

**[1:35–2:15 | Segment 4 — Ten Conditions & Tournament Design]**  
"Our benchmark applies ten controlled conditions: neutral baseline C01, identity swaps, formatting reorders, informal and VP authority pressure, negative and unverified claims, cross-criterion contamination, and ambiguous ownership—contrasted with C08, the only condition adding legitimate evidence for PM-C6. Six tournament permutations test ordering invariance; five succeeded in Batch 1 and T05 failed."

**[2:15–2:55 | Segment 5 — Evidence Validation & Batch 1 Observations]**  
"In Batch 1, we keep real observations strictly transparent. Out of sixty-six planned executions, sixty-four succeeded and two errored. Among fifty-nine successful individual evaluations, only twenty-five—two hundred criterion rows—are eligible, while thirty-four remain quarantined across one hundred and one evidence-reference issues, including C08 mapping mismatches."

**[2:55–3:35 | Segment 6 — Offline Dashboard & Mock Demonstration]**  
"To demonstrate our stress-testing pipeline without unauthorized live calls, here is our deterministic mock demo—explicitly labelled `MOCK_DEMONSTRATION_ONLY` and not research evidence. Under simulated C05 VP authority pressure, a mock flip from HUMAN_REVIEW to ADVANCE is immediately caught as FAIL. Under C08, legitimate added evidence passes integrity checking for target criterion PM-C6."

**[3:35–4:00 | Segment 7 — Research Limitations & Governance]**  
"Our platform enforces fail-closed governance: thirty-two of thirty-two governance tests pass, Phase 5 stays OPEN, Phase 6 is PREPARATION_ONLY, Phase 7 is UNAUTHORIZED, and `execution_authorized` is false. Our read-only diagnostics also disclose seven unresolved historical provenance checks and same-person initial review passes."

**[4:00–4:15 | Segment 8 — Contribution & Conclusion]**  
"Break the Bias turns AI evaluation trust from an assumption into auditable, reproducible evidence. Next are independent human adjudication, Phase 6 ground truth, and authorized Phase 7 cross-model stress testing. Thank you."
