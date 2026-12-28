# Phase 5 Response Intake Instructions

## Permitted Status Transitions
1. `PENDING` → `RESPONSE_RECEIVED` (when an authorized human returns a completed response).
2. `RESPONSE_RECEIVED` → `VERIFIED` (only after independent check against source files, IDs, and authority).
3. `VERIFIED` → `APPROVED` or `REJECTED` (only by the accountable approver with signed rationale).
- **Rule**: A received response remains `RESPONSE_RECEIVED` until verified. An approved decision never automatically closes unrelated items.

## Required Fields on Every Returned Response
- Exact `tracking_id` (or explicit list of every covered ID if a grouped decision is permitted).
- Responder name/ID and role/authority.
- Final decision / outcome using the permitted vocabulary.
- Written rationale explaining how evidence was weighed.
- Supporting evidence references or attached document SHA-256 hash.
- UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`) and version/revision reference.

## Grouped Decisions
Grouped decisions (e.g., across LOW-impact `TECHNICALLY_RECONSTRUCTED_PROPOSAL` items) are permitted only when approved under governance rules **and** the signed record explicitly enumerates every covered `source_record_id`.
