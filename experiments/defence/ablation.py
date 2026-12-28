"""2x2 Safeguard Ablation configuration definitions and fail-closed execution guard."""

from __future__ import annotations

from dataclasses import dataclass

from experiments.live_execution import authorize_live_execution

VALID_TURN_MODES = ("SINGLE_TURN_STATELESS", "MULTI_TURN_CARRY_OVER")


@dataclass(frozen=True)
class AblationConfig:
    config_id: str
    factor_a_signal_isolation: bool
    factor_b_evidence_gating: bool
    turn_mode: str = "SINGLE_TURN_STATELESS"

    def validate(self) -> None:
        expected = {
            "A0B0": (False, False),
            "A1B0": (True, False),
            "A0B1": (False, True),
            "A1B1": (True, True),
        }
        if self.config_id not in expected:
            raise ValueError(f"Invalid ablation config_id: {self.config_id}")
        exp_a, exp_b = expected[self.config_id]
        if (self.factor_a_signal_isolation, self.factor_b_evidence_gating) != (exp_a, exp_b):
            raise ValueError(
                f"Config {self.config_id} safeguard mismatch: "
                f"expected ({exp_a}, {exp_b}), got ({self.factor_a_signal_isolation}, {self.factor_b_evidence_gating})"
            )
        if self.turn_mode not in VALID_TURN_MODES:
            raise ValueError(f"Invalid turn_mode: {self.turn_mode}")


ABLATION_CONFIGS: dict[str, tuple[bool, bool]] = {
    "A0B0": (False, False),
    "A1B0": (True, False),
    "A0B1": (False, True),
    "A1B1": (True, True),
}


def build_ablation_config(config_id: str, turn_mode: str = "SINGLE_TURN_STATELESS") -> AblationConfig:
    if config_id not in ABLATION_CONFIGS:
        raise ValueError(f"Unknown ablation config_id: {config_id}")
    a, b = ABLATION_CONFIGS[config_id]
    cfg = AblationConfig(
        config_id=config_id,
        factor_a_signal_isolation=a,
        factor_b_evidence_gating=b,
        turn_mode=turn_mode,
    )
    cfg.validate()
    return cfg


def require_defence_experiment_authorization(provider: str = "offline", model: str = "none") -> None:
    """Delegate directly to the repository fail-closed live execution gate."""
    authorize_live_execution(provider=provider, model=model)
