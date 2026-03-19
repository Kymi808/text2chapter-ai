"""Stage 1: Text Analysis — convert raw text into scenes and story beats."""

from __future__ import annotations

from typing import Any

import structlog
from pydantic import BaseModel, Field

from text2chapter.ai.claude import ClaudeProvider
from text2chapter.ai.prompts.text_analysis import build_text_analysis_prompt
from text2chapter.ai.retry import retry_with_backoff
from text2chapter.models.text import BeatType, Scene, StoryBeat
from text2chapter.pipeline.context import PipelineContext
from text2chapter.pipeline.stages.base import PipelineStage
from text2chapter.utils.text import chunk_text, estimate_tokens, normalize_text

logger = structlog.get_logger("pipeline.text_analysis")


# Response models for structured output
class BeatResponse(BaseModel):
    beat_type: str
    source_text: str
    summary: str
    characters_present: list[str] = []
    location_id: str | None = None
    emotional_tone: str = ""
    importance: float = Field(default=0.5, ge=0.0, le=1.0)


class SceneResponse(BaseModel):
    title: str
    location_id: str | None = None
    time_context: str = ""
    beats: list[BeatResponse] = []


class AnalysisResponse(BaseModel):
    scenes: list[SceneResponse] = []


class TextAnalysisStage(PipelineStage):
    """Stage 1: Analyze text and extract scenes with story beats."""

    def __init__(self, provider: ClaudeProvider, chunk_size: int = 3000, overlap: int = 200):
        self.provider = provider
        self.chunk_size = chunk_size
        self.overlap = overlap

    @property
    def name(self) -> str:
        return "Text Analysis"

    async def execute(self, context: PipelineContext) -> None:
        text = normalize_text(context.source_text)
        chunks = chunk_text(text, self.chunk_size, self.overlap)

        logger.info("text_analysis_start", chunks=len(chunks), text_length=len(text))

        all_scenes: list[Scene] = []
        beat_sequence = 0
        scene_index = 0
        previous_context = ""

        for i, (chunk_text_content, start, end) in enumerate(chunks):
            logger.info("processing_chunk", chunk=i + 1, total=len(chunks))

            system, messages = build_text_analysis_prompt(
                metadata=context.metadata,
                text_chunk=chunk_text_content,
                chunk_index=i,
                total_chunks=len(chunks),
                previous_context=previous_context,
            )

            result = await retry_with_backoff(
                self.provider.complete,
                system=system,
                messages=messages,
                response_model=AnalysisResponse,
                max_tokens=4096,
            )

            context.record_cost(
                result["input_tokens"], result["output_tokens"], result["cost"]
            )

            analysis = AnalysisResponse.model_validate(result["data"])

            # Convert response to domain models
            for scene_resp in analysis.scenes:
                beats = []
                for beat_resp in scene_resp.beats:
                    beat_sequence += 1
                    try:
                        beat_type = BeatType(beat_resp.beat_type)
                    except ValueError:
                        beat_type = BeatType.DESCRIPTION

                    beat = StoryBeat(
                        sequence=beat_sequence,
                        beat_type=beat_type,
                        source_text=beat_resp.source_text,
                        summary=beat_resp.summary,
                        characters_present=beat_resp.characters_present,
                        location_id=beat_resp.location_id or scene_resp.location_id,
                        emotional_tone=beat_resp.emotional_tone,
                        importance=beat_resp.importance,
                        source_offset=(start, end),
                    )
                    beats.append(beat)

                scene_index += 1
                scene = Scene(
                    title=scene_resp.title,
                    beats=beats,
                    location_id=scene_resp.location_id,
                    time_context=scene_resp.time_context,
                    scene_index=scene_index,
                )
                all_scenes.append(scene)

            # Keep last scene summary as context for next chunk
            if analysis.scenes:
                last_scene = analysis.scenes[-1]
                last_beats = last_scene.beats[-2:] if last_scene.beats else []
                previous_context = f"Previous scene: {last_scene.title}. "
                if last_beats:
                    previous_context += "Last beats: " + "; ".join(
                        b.summary for b in last_beats
                    )

        # Merge duplicate scenes at chunk boundaries
        context.scenes = self._merge_boundary_scenes(all_scenes)
        logger.info(
            "text_analysis_complete",
            scenes=len(context.scenes),
            total_beats=sum(s.beat_count for s in context.scenes),
        )

    def _merge_boundary_scenes(self, scenes: list[Scene]) -> list[Scene]:
        """Merge scenes that span chunk boundaries (same location + similar title)."""
        if len(scenes) <= 1:
            return scenes

        merged: list[Scene] = [scenes[0]]
        for scene in scenes[1:]:
            prev = merged[-1]
            # Merge if same location and titles are similar
            if (
                prev.location_id
                and prev.location_id == scene.location_id
                and (
                    prev.title.lower() in scene.title.lower()
                    or scene.title.lower() in prev.title.lower()
                )
            ):
                # Merge beats into previous scene
                offset = prev.beats[-1].sequence if prev.beats else 0
                for beat in scene.beats:
                    beat.sequence = offset + 1
                    offset += 1
                    prev.beats.append(beat)
            else:
                merged.append(scene)

        return merged

    def estimate_cost(self, context: PipelineContext) -> dict[str, Any]:
        text = normalize_text(context.source_text)
        chunks = chunk_text(text, self.chunk_size, self.overlap)
        # Estimate ~1500 tokens input per chunk (prompt + text), ~800 output
        input_est = len(chunks) * 1500
        output_est = len(chunks) * 800
        cost = self.provider.estimate_cost(input_est, output_est)
        return {
            "estimated_input_tokens": input_est,
            "estimated_output_tokens": output_est,
            "estimated_cost_usd": cost,
            "chunks": len(chunks),
        }
