# Phase 6 Independent Code Review Packet
**Label:** `AI_ASSISTED_PREPARATION — NOT INDEPENDENT HUMAN CODE REVIEW`
- **Commit SHA:** `f8df3d3097cc7764f385d805e3fb6911cb789d52`
- **Scope (`experiments/defence/`):** `normalization.py`, `schemas.py`, `validators.py`, `scoring.py`, `ablation.py`, `__init__.py`.
- **Unit Tests:** `pytest tests/test_defence_*.py` -> **39 passed in 0.67s**.
- **Review Questions:** Verify Factor A/B isolation, `A0B0`–`A1B1` distinctness, `SINGLE_TURN_STATELESS` vs `MULTI_TURN_CARRY_OVER` separation, abstention on insufficient evidence, and tamper-evident audit logging.
