# Phase 6 Implementation Limitations

1. **No empirical validation**: All tests use deterministic synthetic fixtures; zero LLM calls or research runs have been executed.
2. **Claim extraction is schema-only**: Layer 3 defines `ClaimRecord` for explicit/fixture inputs; no live LLM parser is wired in.
3. **Rule-based contradiction detection**: Layer 7 detects conflicting polarities citing the same `(criterion, evidence_id)`, not free-text semantic contradictions.
4. **Prior `2×2` specification not in repo**: No pre-Prompt-5 `2×2` / `A0B0`–`A1B1` specification was found in tracked Git files; current config implements the Prompt 5 protocol directly.
5. **Not wired into live runner**: `experiments/pm_runner.py` and `workflow_registry.json` were intentionally left untouched pending Phase 5 closure and explicit authorization.
