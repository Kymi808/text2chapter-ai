"""Stage 2: Panel Generation — convert story beats into visual panel descriptions."""

from __future__ import annotations

from typing import Any

import structlog
from pydantic import BaseModel, Field

from text2chapter.ai.claude import ClaudeProvider
from text2chapter.ai.prompts.panel_generation import build_panel_generation_prompt
from text2chapter.ai.retry import retry_with_backoff
from text2chapter.models.panel import CameraAngle, DialogueBubble, Panel, PanelSize, SFX
from text2chapter.pipeline.context import PipelineContext
from text2chapter.pipeline.stages.base import PipelineStage

logger = structlog.get_logger("pipeline.panel_generation")


# Response models for structured output
class DialogueResponse(BaseModel):
    speaker_id: str
    text: str
    bubble_type: str = "speech"


class SFXResponse(BaseModel):
    text: str
    style: str = ""
    position: str = ""


class PanelResponse(BaseModel):
    camera_angle: str
    panel_size: str
    composition: str
    characters: list[str] = []
    character_actions: dict[str, str] = {}
    expressions: dict[str, str] = {}
    dialogue: list[DialogueResponse] = []
    sfx: list[SFXResponse] = []
    background: str = ""
    atmosphere: str = ""
    motion_lines: bool = False
    focus_element: str = ""
    artist_notes: str = ""


class PanelListResponse(BaseModel):
    panels: list[PanelResponse] = []


class PanelGenerationStage(PipelineStage):
    """Stage 2: Generate visual panel descriptions from story beats."""

    def __init__(self, provider: ClaudeProvider):
        self.provider = provider

    @property
    def name(self) -> str:
        return "Panel Generation"

    async def execute(self, context: PipelineContext) -> None:
        logger.info("panel_generation_start", scenes=len(context.scenes))

        all_panels: list[Panel] = []
        panel_sequence = 0

        for scene_idx, scene in enumerate(context.scenes):
            # Skip already-completed scenes (resume support)
            if scene.id in context.completed_scene_ids:
                logger.debug("skipping_completed_scene", scene_id=scene.id)
                continue

            logger.info(
                "generating_panels_for_scene",
                scene=scene_idx + 1,
                total=len(context.scenes),
                title=scene.title,
                beats=scene.beat_count,
            )

            system, messages = build_panel_generation_prompt(
                metadata=context.metadata,
                scene=scene,
                previous_panels=all_panels[-3:] if all_panels else None,
            )

            result = await retry_with_backoff(
                self.provider.complete,
                system=system,
                messages=messages,
                response_model=PanelListResponse,
                max_tokens=8192,
            )

            context.record_cost(
                result["input_tokens"], result["output_tokens"], result["cost"]
            )

            panel_list = PanelListResponse.model_validate(result["data"])

            # Convert response to domain models
            for panel_resp in panel_list.panels:
                panel_sequence += 1

                try:
                    camera = CameraAngle(panel_resp.camera_angle)
                except ValueError:
                    camera = CameraAngle.MEDIUM_SHOT

                try:
                    size = PanelSize(panel_resp.panel_size)
                except ValueError:
                    size = PanelSize.QUARTER_PAGE

                dialogue = [
                    DialogueBubble(
                        speaker_id=d.speaker_id,
                        text=d.text,
                        bubble_type=d.bubble_type,
                    )
                    for d in panel_resp.dialogue
                ]

                sfx = [
                    SFX(text=s.text, style=s.style, position=s.position)
                    for s in panel_resp.sfx
                ]

                panel = Panel(
                    sequence=panel_sequence,
                    source_beat_ids=[b.id for b in scene.beats],
                    camera_angle=camera,
                    panel_size=size,
                    composition=panel_resp.composition,
                    characters=panel_resp.characters,
                    character_actions=panel_resp.character_actions,
                    expressions=panel_resp.expressions,
                    dialogue=dialogue,
                    sfx=sfx,
                    background=panel_resp.background,
                    atmosphere=panel_resp.atmosphere,
                    motion_lines=panel_resp.motion_lines,
                    focus_element=panel_resp.focus_element,
                    artist_notes=panel_resp.artist_notes,
                    scene_id=scene.id,
                )
                all_panels.append(panel)

            context.completed_scene_ids.add(scene.id)

        # Post-process: validate variety
        all_panels = self._validate_panel_variety(all_panels)
        context.panels = all_panels

        logger.info("panel_generation_complete", total_panels=len(all_panels))

    def _validate_panel_variety(self, panels: list[Panel]) -> list[Panel]:
        """Check and fix camera angle repetition."""
        for i in range(3, len(panels)):
            angles = [panels[j].camera_angle for j in range(i - 3, i + 1)]
            if len(set(angles)) == 1:
                # 4 consecutive same angles — vary the middle ones
                alternatives = [a for a in CameraAngle if a != angles[0]]
                if alternatives:
                    panels[i - 1].camera_angle = alternatives[0]
                    logger.debug(
                        "fixed_camera_repetition",
                        panel=panels[i - 1].sequence,
                        from_angle=angles[0].value,
                        to_angle=alternatives[0].value,
                    )
        return panels

    def estimate_cost(self, context: PipelineContext) -> dict[str, Any]:
        scene_count = len(context.scenes) if context.scenes else max(1, len(context.source_text) // 2000)
        # Estimate ~2000 tokens input per scene, ~1500 output
        input_est = scene_count * 2000
        output_est = scene_count * 1500
        cost = self.provider.estimate_cost(input_est, output_est)
        return {
            "estimated_input_tokens": input_est,
            "estimated_output_tokens": output_est,
            "estimated_cost_usd": cost,
            "scenes": scene_count,
        }
