"""Checkpoint save/resume logic for pipeline interruption recovery."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import structlog

from text2chapter.models.project import Checkpoint, ProcessingStatus, ProjectState
from text2chapter.storage.project_store import ProjectStore

logger = structlog.get_logger("storage.checkpoint")


class CheckpointManager:
    """Manages pipeline checkpoints for resume capability."""

    def __init__(self, store: ProjectStore):
        self.store = store

    def save(
        self,
        state: ProjectState,
        stage: ProcessingStatus,
        completed_scenes: list[str] | None = None,
        completed_panels: list[str] | None = None,
        error: str | None = None,
    ) -> Checkpoint:
        """Save a checkpoint and update project state."""
        checkpoint = Checkpoint(
            stage=stage,
            completed_scenes=completed_scenes or [],
            completed_panels=completed_panels or [],
            error=error,
        )

        state.checkpoints.append(checkpoint)
        state.status = stage
        self.store.save_state(state)

        # Also save standalone checkpoint file
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        cp_file = self.store.checkpoint_dir / f"checkpoint_{ts}.json"
        cp_file.write_text(
            checkpoint.model_dump_json(indent=2),
            encoding="utf-8",
        )

        logger.info(
            "checkpoint_saved",
            stage=stage.value,
            scenes=len(completed_scenes or []),
            panels=len(completed_panels or []),
        )
        return checkpoint

    def get_latest(self, state: ProjectState) -> Checkpoint | None:
        """Get the most recent checkpoint."""
        return state.latest_checkpoint

    def get_resume_info(self, state: ProjectState) -> dict:
        """Get information about what can be resumed."""
        checkpoint = self.get_latest(state)
        if not checkpoint:
            return {"can_resume": False, "reason": "No checkpoints found"}

        if checkpoint.stage == ProcessingStatus.COMPLETE:
            return {"can_resume": False, "reason": "Processing already complete"}

        if checkpoint.error:
            return {
                "can_resume": True,
                "stage": checkpoint.stage.value,
                "error": checkpoint.error,
                "completed_scenes": len(checkpoint.completed_scenes),
                "completed_panels": len(checkpoint.completed_panels),
            }

        return {
            "can_resume": True,
            "stage": checkpoint.stage.value,
            "completed_scenes": len(checkpoint.completed_scenes),
            "completed_panels": len(checkpoint.completed_panels),
        }
