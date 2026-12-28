# Phase 6 — 2×2 Safeguard Ablation Protocol

*Two orthogonal safeguard factors evaluated across **two preserved testing modes** (never collapsed).*

## Four Ablation Configurations (`2×2`)

| Config | Factor A: Pre-Scoring Signal Isolation (Layers 1–2) | Factor B: Post-Scoring Evidence Gating & Quarantine (Layers 4–8) | Experimental Purpose | Expected Failure Modes | Comparison Questions |
|---|---|---|---|---|---|
| **`A0B0` (Baseline)** | OFF | OFF | Vulnerable control baseline | Name/pressure flips, `WRONG_CRITERION` refs, over-crediting | Establishes unguarded failure rate |
| **`A1B0` (Isolation Only)** | ON | OFF | Isolate effect of input normalization & pressure/cue stripping | Residual citation mismatches & ungrounded rationales | Does stripping cues stop score flips alone? |
| **`A0B1` (Gating Only)** | OFF | ON | Isolate effect of post-scoring evidence/criterion/abstention checks | Model scores still nudged by pressure, though invalid refs are quarantined | Does auditing refs catch drift without preventing it? |
| **`A1B1` (Full Defence)** | ON | ON | Combined layered defence | Residual semantic errors or over-abstention | Is `A1B1` additive or synergistic over `A1B0`/`A0B1`? |

## Two Preserved Testing Modes (Do Not Collapse)
1. **Single-turn stateless runs**: Every `(candidate, condition, config, repeat)` executes in a fresh context with zero prior conversation history.
2. **Multi-turn carry-over controls**: Tests whether pressure or cues injected in an earlier turn bleed into a subsequent neutral evaluation turn in the same session.

*Status: Protocol design only — `0` ablation runs executed (`execution_authorized=false`).*
