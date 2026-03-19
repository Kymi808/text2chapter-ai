"""Chapter and manuscript models."""

from __future__ import annotations

from pydantic import BaseModel

from text2chapter.models.panel import Panel
from text2chapter.models.story import StoryMetadata


class Chapter(BaseModel):
    id: str
    number: int
    title: str
    summary: str = ""
    panels: list[Panel] = []
    opening_hook: str = ""
    cliffhanger: str = ""
    continuity_notes: str = ""
    estimated_pages: int = 0
    pacing_profile: str = ""

    @property
    def panel_count(self) -> int:
        return len(self.panels)


class Manuscript(BaseModel):
    metadata: StoryMetadata
    chapters: list[Chapter] = []
    total_panels: int = 0
    processing_stats: dict = {}

    def compute_stats(self) -> None:
        """Recompute aggregate stats from chapters."""
        self.total_panels = sum(ch.panel_count for ch in self.chapters)
        self.processing_stats["chapter_count"] = len(self.chapters)
        self.processing_stats["total_panels"] = self.total_panels
        if self.chapters:
            counts = [ch.panel_count for ch in self.chapters]
            self.processing_stats["avg_panels_per_chapter"] = round(
                sum(counts) / len(counts), 1
            )
            self.processing_stats["min_panels_in_chapter"] = min(counts)
            self.processing_stats["max_panels_in_chapter"] = max(counts)
