"""Panel models — the core visual output schema."""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel, Field


class CameraAngle(str, Enum):
    WIDE_SHOT = "wide_shot"
    MEDIUM_SHOT = "medium_shot"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    BIRDS_EYE = "birds_eye"
    WORMS_EYE = "worms_eye"
    OVER_SHOULDER = "over_shoulder"
    DUTCH_ANGLE = "dutch_angle"
    POV = "pov"


class PanelSize(str, Enum):
    FULL_PAGE = "full_page"
    HALF_PAGE = "half_page"
    THIRD_PAGE = "third_page"
    QUARTER_PAGE = "quarter_page"
    STRIP = "strip"
    SMALL = "small"
    BLEED = "bleed"


class DialogueBubble(BaseModel):
    speaker_id: str
    text: str
    bubble_type: str = "speech"  # speech, thought, shout, whisper, narration


class SFX(BaseModel):
    text: str
    style: str = ""
    position: str = ""


class Panel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    sequence: int
    source_beat_ids: list[str] = []
    camera_angle: CameraAngle
    panel_size: PanelSize
    composition: str
    characters: list[str] = []
    character_actions: dict[str, str] = {}
    expressions: dict[str, str] = {}
    dialogue: list[DialogueBubble] = []
    sfx: list[SFX] = []
    background: str = ""
    atmosphere: str = ""
    motion_lines: bool = False
    focus_element: str = ""
    artist_notes: str = ""
    scene_id: str | None = None
