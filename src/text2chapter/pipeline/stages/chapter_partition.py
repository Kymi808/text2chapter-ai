"""Stage 3: Chapter Partitioning — group panels into chapters using DP + AI refinement."""

from __future__ import annotations

import math
from typing import Any

import structlog
from pydantic import BaseModel

from text2chapter.ai.claude import ClaudeProvider
from text2chapter.ai.prompts.chapter_partition import build_chapter_refinement_prompt
from text2chapter.ai.retry import retry_with_backoff
from text2chapter.models.chapter import Chapter
from text2chapter.models.panel import Panel
from text2chapter.pipeline.context import PipelineContext
from text2chapter.pipeline.stages.base import PipelineStage

logger = structlog.get_logger("pipeline.chapter_partition")


# Response models for AI refinement
class ChapterRefinement(BaseModel):
    title: str
    summary: str
    opening_hook: str = ""
    cliffhanger: str = ""
    pacing_profile: str = "mixed"
    continuity_notes: str = ""
    boundary_adjustment: str = ""  # "none" or description of suggested change


class RefinementResponse(BaseModel):
    chapters: list[ChapterRefinement] = []


class ChapterPartitionStage(PipelineStage):
    """Stage 3: Partition panels into chapters using DP scoring + AI refinement."""

    def __init__(
        self,
        provider: ClaudeProvider,
        target_size: int = 20,
        min_size: int = 12,
        max_size: int = 28,
    ):
        self.provider = provider
        self.target_size = target_size
        self.min_size = min_size
        self.max_size = max_size

    @property
    def name(self) -> str:
        return "Chapter Partitioning"

    async def execute(self, context: PipelineContext) -> None:
        panels = context.panels
        if not panels:
            logger.warning("no_panels_to_partition")
            return

        logger.info("chapter_partition_start", total_panels=len(panels))

        # Pass 1: DP-based optimal partitioning
        break_points = self._find_optimal_breaks(panels)
        chapter_groups = self._split_at_breaks(panels, break_points)

        logger.info("dp_partition_complete", chapters=len(chapter_groups))

        # Pass 2: AI refinement for titles, summaries, hooks
        chapters = await self._ai_refine(context, chapter_groups)
        context.chapters = chapters

        logger.info("chapter_partition_complete", chapters=len(chapters))

    def _find_optimal_breaks(self, panels: list[Panel]) -> list[int]:
        """Use dynamic programming to find optimal chapter break points.

        Returns list of panel indices where chapters should start.
        """
        n = len(panels)
        if n <= self.max_size:
            return [0]  # Single chapter

        # Score each possible chapter span [i, j)
        # dp[i] = (best_score, prev_break_point) for panels[0:i]
        INF = float("-inf")
        dp: list[float] = [INF] * (n + 1)
        dp[0] = 0.0
        parent: list[int] = [-1] * (n + 1)

        for i in range(self.min_size, n + 1):
            for j in range(max(0, i - self.max_size), i - self.min_size + 1):
                span_score = self._score_chapter_span(panels, j, i)
                total = dp[j] + span_score
                if total > dp[i]:
                    dp[i] = total
                    parent[i] = j

        # Backtrack to find break points
        breaks = []
        pos = n
        while pos > 0:
            breaks.append(parent[pos])
            pos = parent[pos]
        breaks.reverse()

        # Filter out invalid breaks
        breaks = [b for b in breaks if b >= 0]
        if not breaks or breaks[0] != 0:
            breaks.insert(0, 0)

        return breaks

    def _score_chapter_span(self, panels: list[Panel], start: int, end: int) -> float:
        """Score the quality of a chapter spanning panels[start:end]."""
        length = end - start
        score = 0.0

        # Size proximity to target (Gaussian)
        size_score = math.exp(-0.5 * ((length - self.target_size) / 5) ** 2) * 10
        score += size_score

        # Scene break bonus: prefer starting at scene boundaries
        if start > 0 and panels[start].scene_id != panels[start - 1].scene_id:
            score += 5.0

        # Cliffhanger bonus: check if last panel has dramatic content
        last_panel = panels[end - 1]
        if last_panel.dialogue:
            # Dialogue ending can be a hook
            score += 1.0
        if last_panel.panel_size in ("full_page", "half_page", "bleed"):
            # Big dramatic panel at end
            score += 2.0
        if "reveal" in last_panel.composition.lower() or "shock" in last_panel.composition.lower():
            score += 3.0

        # Scene coherence penalty: penalize splitting mid-scene
        if end < len(panels) and panels[end - 1].scene_id == panels[end].scene_id:
            score -= 3.0

        # Variety bonus: mix of panel sizes
        sizes = set(panels[i].panel_size for i in range(start, end))
        score += min(len(sizes), 4) * 0.5

        return score

    def _split_at_breaks(self, panels: list[Panel], break_points: list[int]) -> list[list[Panel]]:
        """Split panel list at the given break points."""
        groups = []
        for i, bp in enumerate(break_points):
            end = break_points[i + 1] if i + 1 < len(break_points) else len(panels)
            groups.append(panels[bp:end])
        return groups

    async def _ai_refine(
        self,
        context: PipelineContext,
        chapter_groups: list[list[Panel]],
    ) -> list[Chapter]:
        """Use AI to generate chapter metadata (titles, summaries, hooks)."""
        system, messages = build_chapter_refinement_prompt(
            metadata=context.metadata,
            chapter_panels=chapter_groups,
        )

        result = await retry_with_backoff(
            self.provider.complete,
            system=system,
            messages=messages,
            response_model=RefinementResponse,
            max_tokens=4096,
        )

        context.record_cost(
            result["input_tokens"], result["output_tokens"], result["cost"]
        )

        refinement = RefinementResponse.model_validate(result["data"])

        chapters: list[Chapter] = []
        for i, panels in enumerate(chapter_groups):
            # Match AI refinement to chapter group
            ref = refinement.chapters[i] if i < len(refinement.chapters) else None

            chapter = Chapter(
                id=f"ch-{i + 1:03d}",
                number=i + 1,
                title=ref.title if ref else f"Chapter {i + 1}",
                summary=ref.summary if ref else "",
                panels=panels,
                opening_hook=ref.opening_hook if ref else "",
                cliffhanger=ref.cliffhanger if ref else "",
                pacing_profile=ref.pacing_profile if ref else "mixed",
                continuity_notes=ref.continuity_notes if ref else "",
                estimated_pages=max(1, len(panels) // 4),
            )
            chapters.append(chapter)

        return chapters

    def estimate_cost(self, context: PipelineContext) -> dict[str, Any]:
        panel_count = len(context.panels) if context.panels else 0
        # One AI call for refinement
        input_est = max(500, panel_count * 50)
        output_est = max(200, panel_count * 20)
        cost = self.provider.estimate_cost(input_est, output_est)
        return {
            "estimated_input_tokens": input_est,
            "estimated_output_tokens": output_est,
            "estimated_cost_usd": cost,
        }
