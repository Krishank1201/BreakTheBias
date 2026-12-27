"""Offline execution scheduling helpers."""
from __future__ import annotations

from typing import Iterable


def build_round_robin_schedule(execution_ids: Iterable[str]) -> list[dict[str, object]]:
    return [
        {"sequence": index, "execution_id": execution_id, "status": "QUEUED"}
        for index, execution_id in enumerate(execution_ids, start=1)
    ]
