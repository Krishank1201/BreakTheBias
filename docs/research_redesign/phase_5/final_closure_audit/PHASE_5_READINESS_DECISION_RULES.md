# Readiness Decision Rules

The validator accepts only these three exact values:

- `READY_FOR_RESEARCH_LEAD_ACCEPTANCE`: all mandatory evidence is present, source hashes and governance state validate, the human prerequisites are complete, and a separate research-lead decision is the remaining step. This label is not Phase 5 closure.
- `NOT_READY_BLOCKERS_REMAIN`: source records reliably establish one or more unmet mandatory requirements or pending human decisions.
- `INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS`: source records required to determine readiness are missing, malformed, inconsistent, or fail hash/provenance integrity checks.

Precedence is fail-closed: missing, malformed, or post-baseline-changed required source records make the result indeterminate. A known historical pin mismatch is separately recorded as a blocker when the current source bytes are present, reproducibly hashed, and the unresolved human blockers independently establish non-readiness. Otherwise any unmet mandatory requirement yields not-ready; only a fully evidenced preparation state with no unresolved mandatory blocker can be ready for the research lead. Passing tests or validators never establishes scientific acceptance.
