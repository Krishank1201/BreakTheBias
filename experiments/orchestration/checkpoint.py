"""Checkpoint and recovery state persistence."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_checkpoint(
    workflow_id: str,
    state: str,
    execution_ids: Iterable[str],
    completed_ids: Iterable[str] = (),
    failed_ids: Iterable[str] = (),
    pending_ids: Iterable[str] | None = None,
    partial_outputs: dict | None = None,
    retry_history: dict | None = None,
    provenance: dict | None = None,
) -> dict:
    completed = set(completed_ids)
    failed = set(failed_ids)
    all_ids = set(execution_ids)
    pending = set(pending_ids) if pending_ids is not None else all_ids - completed - failed
    return {
        "workflow_id": workflow_id,
        "state": state,
        "completed_execution_ids": sorted(completed),
        "failed_execution_ids": sorted(failed),
        "pending_execution_ids": sorted(pending),
        "retry_history": retry_history or {},
        "partial_outputs": partial_outputs or {},
        "provenance": provenance or {},
        "updated_at": utc_now(),
    }


def save_checkpoint(path: Path, checkpoint: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(checkpoint, indent=2) + "\n", encoding="utf-8")


def load_checkpoint(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(str(path))
    return json.loads(path.read_text(encoding="utf-8"))
