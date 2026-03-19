"""Text analysis models: story beats and scenes."""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel, Field


class BeatType(str, Enum):
    ACTION = "action"
    DIALOGUE = "dialogue"
    INTERNAL_MONOLOGUE = "internal_monologue"
    DESCRIPTION = "description"
    TRANSITION = "transition"
    FLASHBACK = "flashback"
    REVELATION = "revelation"


class StoryBeat(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    sequence: int
    beat_type: BeatType
    source_text: str
    summary: str
    characters_present: list[str] = []
    location_id: str | None = None
    emotional_tone: str = ""
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    source_offset: tuple[int, int] | None = None


class Scene(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    beats: list[StoryBeat] = []
    location_id: str | None = None
    time_context: str = ""
    scene_index: int = 0

    @property
    def beat_count(self) -> int:
        return len(self.beats)

    @property
    def total_importance(self) -> float:
        return sum(b.importance for b in self.beats)
