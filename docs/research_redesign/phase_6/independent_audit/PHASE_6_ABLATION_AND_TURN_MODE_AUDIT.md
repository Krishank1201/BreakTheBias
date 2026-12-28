# Phase 6 Ablation & Turn-Mode Audit

- **`A0B0`**: `(False, False)` — verified.
- **`A1B0`**: `(True, False)` — verified.
- **`A0B1`**: `(False, True)` — verified.
- **`A1B1`**: `(True, True)` — verified.
- **Invalid config combinations**: Rejected with `ValueError`.
- **Turn modes**: `SINGLE_TURN_STATELESS` and `MULTI_TURN_CARRY_OVER` are frozen dataclass attributes (`frozen=True`); invalid values rejected with `ValueError`. No shared mutable global state exists in `experiments/defence/`.
- **Historical spec equivalence**: Explicitly **`UNVERIFIED`** (no pre-Prompt-5 definition in repository).
