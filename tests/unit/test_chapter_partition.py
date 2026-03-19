"""Unit tests for the chapter partition DP algorithm."""

from __future__ import annotations

import pytest

from text2chapter.models.panel import CameraAngle, Panel, PanelSize
from text2chapter.pipeline.stages.chapter_partition import ChapterPartitionStage


def make_panels(n: int, scene_ids: list[str] | None = None) -> list[Panel]:
    """Create n test panels with optional scene ID assignment."""
    panels = []
    for i in range(n):
        scene_id = scene_ids[i] if scene_ids else f"scene-{i // 5}"
        panels.append(
            Panel(
                sequence=i + 1,
                camera_angle=CameraAngle.MEDIUM_SHOT,
                panel_size=PanelSize.QUARTER_PAGE,
                composition=f"Test panel {i + 1}",
                scene_id=scene_id,
            )
        )
    return panels


class TestChapterPartitionDP:
    def setup_method(self):
        # Create stage without a real provider (we only test the DP algo)
        self.stage = ChapterPartitionStage.__new__(ChapterPartitionStage)
        self.stage.target_size = 20
        self.stage.min_size = 12
        self.stage.max_size = 28

    def test_single_chapter(self):
        """20 panels should produce a single chapter."""
        panels = make_panels(20)
        breaks = self.stage._find_optimal_breaks(panels)
        assert breaks == [0]

    def test_two_chapters(self):
        """40 panels should produce ~2 chapters."""
        panels = make_panels(40)
        breaks = self.stage._find_optimal_breaks(panels)
        groups = self.stage._split_at_breaks(panels, breaks)
        assert len(groups) == 2
        for group in groups:
            assert self.stage.min_size <= len(group) <= self.stage.max_size

    def test_three_chapters(self):
        """60 panels should produce ~3 chapters."""
        panels = make_panels(60)
        breaks = self.stage._find_optimal_breaks(panels)
        groups = self.stage._split_at_breaks(panels, breaks)
        assert len(groups) == 3

    def test_prefers_scene_boundaries(self):
        """The algorithm should prefer breaking at scene boundaries."""
        # 40 panels, scenes of 20 each
        scene_ids = ["scene-a"] * 20 + ["scene-b"] * 20
        panels = make_panels(40, scene_ids=scene_ids)
        breaks = self.stage._find_optimal_breaks(panels)
        groups = self.stage._split_at_breaks(panels, breaks)
        # Should split exactly at the scene boundary (panel 20)
        assert len(groups) == 2
        assert len(groups[0]) == 20
        assert len(groups[1]) == 20

    def test_respects_min_size(self):
        """No chapter should be smaller than min_size."""
        panels = make_panels(50)
        breaks = self.stage._find_optimal_breaks(panels)
        groups = self.stage._split_at_breaks(panels, breaks)
        for group in groups:
            assert len(group) >= self.stage.min_size

    def test_respects_max_size(self):
        """No chapter should be larger than max_size."""
        panels = make_panels(100)
        breaks = self.stage._find_optimal_breaks(panels)
        groups = self.stage._split_at_breaks(panels, breaks)
        for group in groups:
            assert len(group) <= self.stage.max_size

    def test_score_chapter_span(self):
        """Test the scoring function gives higher scores to target-sized chapters."""
        panels = make_panels(40)
        # Score a 20-panel chapter (target) vs a 12-panel chapter (min)
        score_target = self.stage._score_chapter_span(panels, 0, 20)
        score_min = self.stage._score_chapter_span(panels, 0, 12)
        assert score_target > score_min
