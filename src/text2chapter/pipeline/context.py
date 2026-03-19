"""Pipeline context — shared state across pipeline stages."""

from __future__ import annotations

from text2chapter.models.chapter import Chapter
from text2chapter.models.panel import Panel
from text2chapter.models.project import CostTracker, ProjectState
from text2chapter.models.story import StoryMetadata
from text2chapter.models.text import Scene


class PipelineContext:
    """Shared mutable state passed through all pipeline stages."""

    def __init__(
        self,
        metadata: StoryMetadata,
        source_text: str,
        state: ProjectState,
    ):
        self.metadata = metadata
        self.source_text = source_text
        self.state = state
        self.cost_tracker = state.cost_tracker

        # Stage outputs
        self.scenes: list[Scene] = []
        self.panels: list[Panel] = []
        self.chapters: list[Chapter] = []

        # Resume tracking
        self.completed_scene_ids: set[str] = set()
        self.completed_panel_ids: set[str] = set()

    def record_cost(self, input_tokens: int, output_tokens: int, cost: float) -> None:
        self.cost_tracker.add_call(input_tokens, output_tokens, cost)

    @property
    def total_cost(self) -> float:
        return self.cost_tracker.total_cost_usd
