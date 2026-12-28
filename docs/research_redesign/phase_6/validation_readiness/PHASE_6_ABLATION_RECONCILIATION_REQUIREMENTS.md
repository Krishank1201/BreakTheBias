# Phase 6 Ablation Specification Reconciliation Requirements

**Status:** **`UNVERIFIED` — Historical equivalence not established.**

- **Observed repository fact**: A tracked-file `git grep` outside `docs/research_redesign/phase_6/defence_protocol/` returned **zero** pre-existing definitions for `A0B0`/`A1B0`/`A0B1`/`A1B1`, `2×2`, or `MULTI_TURN_CARRY_OVER`.
- **Current offline implementation (`experiments/defence/ablation.py`)**:
  - `A0B0`: `(False, False)` | `A1B0`: `(True, False)` | `A0B1`: `(False, True)` | `A1B1`: `(True, True)`.
  - Turn modes: `SINGLE_TURN_STATELESS` and `MULTI_TURN_CARRY_OVER` (frozen & validated).
- **Required Research-Lead Action (`PRQ-F`)**: Either (a) supply the original external `2×2` ablation specification for exact comparison, or (b) formally sign off adopting the Prompt 5/6 definition as the canonical Phase 6 baseline.
