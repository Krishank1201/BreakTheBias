# Research-Lead Acceptance Package

## Acceptance is pending

No human acceptance is entered by this package. The controlling acceptance form remains blank, and this document is not a substitute signature or approval.

Before deciding, the accountable research lead must review the source inventory and hashes, the frozen Reviewer 4 submission and verification evidence, the source-grounded PM03 decision, all 101 issue decisions and 34 execution decisions, the eligible-data and historical-preservation record, the research report and limitations register, and each provenance exception.

## Exact artifact binding

The builder records `acceptance_snapshot_sha256` in `PHASE_5_FINAL_COMPLETION_MANIFEST.json`. A final acceptance submission must quote that exact lowercase SHA-256 in `accepted_artifact_sha256`, select the existing lead vocabulary (`ACCEPT`, `ACCEPT_WITH_LIMITATIONS`, `REJECT`, `DEFER`), state scope and limitations, identify the accountable lead and qualification reference, provide an approval reference, and use an explicit UTC timestamp. Any change to a source file or relevant prior decision submission changes the snapshot; regenerate and review the new snapshot before acceptance.

## Required human record

Use the existing `docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md` and the machine-readable intake record together. Record the exact reviewed hash, scope, limitations, decision, identity, qualification, rationale, date, and approval reference. Do not edit historical manifests to make hashes match.

Even a valid `ACCEPT` or `ACCEPT_WITH_LIMITATIONS` record does not cause this package to close Phase 5. The accountable owner must separately follow the existing closure governance and validate the resulting tracker update. Phase 5 remains `OPEN` until that authorized process is completed.
