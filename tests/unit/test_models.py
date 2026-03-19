"""Unit tests for Pydantic models."""

from __future__ import annotations

import json

import pytest

from text2chapter.models.story import Character, Gender, Location, StoryMetadata, ArtStyle
from text2chapter.models.text import BeatType, Scene, StoryBeat
from text2chapter.models.panel import CameraAngle, DialogueBubble, Panel, PanelSize, SFX
from text2chapter.models.chapter import Chapter, Manuscript
from text2chapter.models.project import Checkpoint, CostTracker, ProcessingStatus, ProjectState


class TestCharacter:
    def test_create_character(self):
        char = Character(
            id="test-char",
            name="Test Character",
            appearance="Tall with dark hair",
        )
        assert char.id == "test-char"
        assert char.gender == Gender.UNKNOWN
        assert char.aliases == []

    def test_character_full(self):
        char = Character(
            id="hero",
            name="Hero",
            aliases=["The Chosen One"],
            gender=Gender.MALE,
            age="25",
            appearance="Tall, muscular build",
            personality="Brave and kind",
            abilities=["Super Strength", "Flight"],
            relationships={"villain": "arch-nemesis"},
            visual_notes="Glowing eyes when angry",
        )
        data = char.model_dump()
        restored = Character.model_validate(data)
        assert restored.id == char.id
        assert restored.abilities == ["Super Strength", "Flight"]

    def test_character_json_roundtrip(self):
        char = Character(id="x", name="X", appearance="test")
        json_str = char.model_dump_json()
        restored = Character.model_validate_json(json_str)
        assert restored == char


class TestStoryMetadata:
    def test_empty_metadata(self):
        meta = StoryMetadata(title="Test")
        assert meta.title == "Test"
        assert meta.characters == []
        assert meta.art_style.overall == "manhwa"

    def test_get_character(self):
        char = Character(id="hero", name="Hero", appearance="test")
        meta = StoryMetadata(title="Test", characters=[char])
        assert meta.get_character("hero") is not None
        assert meta.get_character("villain") is None

    def test_get_location(self):
        loc = Location(id="castle", name="Castle", description="A big castle")
        meta = StoryMetadata(title="Test", locations=[loc])
        assert meta.get_location("castle") is not None
        assert meta.get_location("forest") is None

    def test_from_fixture(self, sample_metadata):
        assert sample_metadata.title == "The Shadow Sovereign"
        assert len(sample_metadata.characters) == 4
        assert sample_metadata.get_character("jin-woo") is not None
        assert sample_metadata.art_style.overall == "manhwa"


class TestStoryBeat:
    def test_create_beat(self):
        beat = StoryBeat(
            sequence=1,
            beat_type=BeatType.ACTION,
            source_text="He swung his sword.",
            summary="Hero attacks",
        )
        assert beat.beat_type == BeatType.ACTION
        assert beat.importance == 0.5
        assert len(beat.id) == 8

    def test_importance_bounds(self):
        with pytest.raises(Exception):
            StoryBeat(
                sequence=1,
                beat_type=BeatType.ACTION,
                source_text="test",
                summary="test",
                importance=1.5,
            )


class TestScene:
    def test_scene_properties(self):
        beats = [
            StoryBeat(sequence=1, beat_type=BeatType.DIALOGUE, source_text="a", summary="a", importance=0.3),
            StoryBeat(sequence=2, beat_type=BeatType.ACTION, source_text="b", summary="b", importance=0.7),
        ]
        scene = Scene(title="Test Scene", beats=beats)
        assert scene.beat_count == 2
        assert scene.total_importance == pytest.approx(1.0)


class TestPanel:
    def test_create_panel(self):
        panel = Panel(
            sequence=1,
            camera_angle=CameraAngle.WIDE_SHOT,
            panel_size=PanelSize.HALF_PAGE,
            composition="A vast landscape stretches before the hero",
        )
        assert panel.camera_angle == CameraAngle.WIDE_SHOT
        assert panel.dialogue == []
        assert panel.motion_lines is False

    def test_panel_with_dialogue(self):
        panel = Panel(
            sequence=1,
            camera_angle=CameraAngle.MEDIUM_SHOT,
            panel_size=PanelSize.QUARTER_PAGE,
            composition="Two characters face each other",
            dialogue=[
                DialogueBubble(speaker_id="hero", text="I won't let you win!"),
                DialogueBubble(speaker_id="villain", text="You fool.", bubble_type="shout"),
            ],
            sfx=[SFX(text="BOOM", style="large jagged letters")],
        )
        assert len(panel.dialogue) == 2
        assert panel.sfx[0].text == "BOOM"


class TestChapter:
    def test_chapter_panel_count(self):
        panels = [
            Panel(sequence=i, camera_angle=CameraAngle.MEDIUM_SHOT, panel_size=PanelSize.QUARTER_PAGE, composition="test")
            for i in range(5)
        ]
        ch = Chapter(id="ch-001", number=1, title="Test Chapter", panels=panels)
        assert ch.panel_count == 5

    def test_manuscript_stats(self):
        chapters = [
            Chapter(
                id=f"ch-{i}",
                number=i,
                title=f"Chapter {i}",
                panels=[
                    Panel(sequence=j, camera_angle=CameraAngle.MEDIUM_SHOT, panel_size=PanelSize.QUARTER_PAGE, composition="test")
                    for j in range(n)
                ],
            )
            for i, n in enumerate([18, 22, 20], 1)
        ]
        ms = Manuscript(metadata=StoryMetadata(title="Test"), chapters=chapters)
        ms.compute_stats()
        assert ms.total_panels == 60
        assert ms.processing_stats["chapter_count"] == 3
        assert ms.processing_stats["avg_panels_per_chapter"] == 20.0


class TestProjectState:
    def test_create_state(self):
        state = ProjectState(project_id="test", project_dir="/tmp/test")
        assert state.status == ProcessingStatus.PENDING
        assert state.latest_checkpoint is None

    def test_cost_tracker(self):
        tracker = CostTracker()
        tracker.add_call(100, 50, 0.001)
        tracker.add_call(200, 100, 0.003)
        assert tracker.calls_made == 2
        assert tracker.total_input_tokens == 300
        assert tracker.total_cost_usd == pytest.approx(0.004)
