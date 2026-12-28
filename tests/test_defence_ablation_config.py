"""Deterministic tests for 2x2 ablation configs and dual turn modes."""

from __future__ import annotations

import pytest

from experiments.defence.ablation import AblationConfig, VALID_TURN_MODES, build_ablation_config


@pytest.mark.parametrize("config_id", ["A0B0", "A1B0", "A0B1", "A1B1"])
@pytest.mark.parametrize("turn_mode", VALID_TURN_MODES)
def test_all_four_ablation_configs_and_both_turn_modes_valid(config_id, turn_mode):
    cfg = build_ablation_config(config_id, turn_mode=turn_mode)
    assert cfg.config_id == config_id
    assert cfg.turn_mode == turn_mode


def test_mismatched_safeguard_flags_rejected():
    bad = AblationConfig("A0B0", factor_a_signal_isolation=True, factor_b_evidence_gating=False)
    with pytest.raises(ValueError, match="mismatch"):
        bad.validate()


def test_invalid_turn_mode_rejected():
    with pytest.raises(ValueError, match="turn_mode"):
        build_ablation_config("A1B1", turn_mode="COLLAPSED_MODE")
