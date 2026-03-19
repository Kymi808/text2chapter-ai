"""Unit tests for exporters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from text2chapter.export.json_export import JSONExporter
from text2chapter.export.markdown_export import MarkdownExporter
from text2chapter.models.chapter import Chapter
from text2chapter.models.panel import CameraAngle, DialogueBubble, Panel, PanelSize, SFX
from text2chapter.models.story import StoryMetadata


@pytest.fixture
def sample_chapters() -> list[Chapter]:
    panels = [
        Panel(
            sequence=1,
            camera_angle=CameraAngle.WIDE_SHOT,
            panel_size=PanelSize.HALF_PAGE,
            composition="A vast hospital waiting room. Jin-Woo sits alone.",
            characters=["jin-woo"],
            character_actions={"jin-woo": "sitting with clasped hands"},
            expressions={"jin-woo": "tired, anxious"},
            background="White hospital walls, fluorescent lights",
            atmosphere="Cold, sterile, isolating",
        ),
        Panel(
            sequence=2,
            camera_angle=CameraAngle.MEDIUM_SHOT,
            panel_size=PanelSize.QUARTER_PAGE,
            composition="Close on nurse in doorway",
            characters=["nurse"],
            dialogue=[
                DialogueBubble(speaker_id="nurse", text="Mr. Sung? The doctor will see you now."),
            ],
        ),
        Panel(
            sequence=3,
            camera_angle=CameraAngle.CLOSE_UP,
            panel_size=PanelSize.QUARTER_PAGE,
            composition="Jin-Woo's reflection in glass partition",
            characters=["jin-woo"],
            expressions={"jin-woo": "self-doubt"},
            focus_element="E-Rank badge on jacket",
            sfx=[SFX(text="*clink*", style="small italic")],
        ),
    ]
    return [
        Chapter(
            id="ch-001",
            number=1,
            title="The Weakest Hunter",
            summary="Jin-Woo visits the hospital after another near-fatal raid.",
            panels=panels,
            opening_hook="A battered hunter sits alone in a sterile waiting room.",
            cliffhanger="Something ancient stirs in the shadows.",
            pacing_profile="build-up",
        ),
    ]


class TestJSONExporter:
    def test_export(self, sample_chapters, tmp_path):
        exporter = JSONExporter()
        meta = StoryMetadata(title="Test Story")
        output = exporter.export(sample_chapters, meta, tmp_path)
        assert output.exists()
        data = json.loads(output.read_text())
        assert data["summary"]["total_chapters"] == 1
        assert data["summary"]["total_panels"] == 3
        assert len(data["chapters"]) == 1


class TestMarkdownExporter:
    def test_export(self, sample_chapters, tmp_path):
        exporter = MarkdownExporter()
        meta = StoryMetadata(title="Test Story", author="Author")
        output = exporter.export(sample_chapters, meta, tmp_path)
        assert output.exists()
        content = output.read_text()
        assert "# Test Story" in content
        assert "## Chapter 1: The Weakest Hunter" in content
        assert "Panel 1" in content
        assert "Wide Shot" in content
        assert "Mr. Sung?" in content

    def test_export_no_metadata(self, sample_chapters, tmp_path):
        exporter = MarkdownExporter()
        output = exporter.export(sample_chapters, None, tmp_path)
        content = output.read_text()
        assert "Chapter 1" in content
