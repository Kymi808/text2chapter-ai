"""Project state and checkpoint models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    GENERATING_PANELS = "generating_panels"
    PARTITIONING = "partitioning"
    COMPLETE = "complete"
    FAILED = "failed"


class Checkpoint(BaseModel):
    stage: ProcessingStatus
    completed_scenes: list[str] = []
    completed_panels: list[str] = []
    last_processed_offset: int = 0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None


class CostTracker(BaseModel):
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    calls_made: int = 0

    def add_call(self, input_tokens: int, output_tokens: int, cost: float) -> None:
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_cost_usd += cost
        self.calls_made += 1


class ProjectState(BaseModel):
    project_id: str
    project_dir: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: ProcessingStatus = ProcessingStatus.PENDING
    source_texts: list[str] = []
    metadata_file: str | None = None
    checkpoints: list[Checkpoint] = []
    cost_tracker: CostTracker = Field(default_factory=CostTracker)

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)

    @property
    def latest_checkpoint(self) -> Checkpoint | None:
        return self.checkpoints[-1] if self.checkpoints else None

    @property
    def workspace_dir(self) -> Path:
        return Path(self.project_dir) / ".t2c"
