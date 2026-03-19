"""Pipeline orchestrator — coordinates stages, checkpoints, budget, and signals."""

from __future__ import annotations

import asyncio
import signal
from typing import Any, Callable

import structlog

from text2chapter.ai.claude import ClaudeProvider
from text2chapter.ai.token_counter import format_cost, format_tokens
from text2chapter.models.chapter import Manuscript
from text2chapter.models.project import ProcessingStatus, ProjectState
from text2chapter.pipeline.context import PipelineContext
from text2chapter.pipeline.stages.base import PipelineStage
from text2chapter.pipeline.stages.chapter_partition import ChapterPartitionStage
from text2chapter.pipeline.stages.panel_generation import PanelGenerationStage
from text2chapter.pipeline.stages.text_analysis import TextAnalysisStage
from text2chapter.storage.checkpoint import CheckpointManager
from text2chapter.storage.project_store import ProjectStore

logger = structlog.get_logger("pipeline.orchestrator")


class BudgetExceededError(Exception):
    """Raised when processing would exceed the cost budget."""

    def __init__(self, current: float, budget: float):
        self.current = current
        self.budget = budget
        super().__init__(
            f"Budget exceeded: ${current:.4f} spent, budget is ${budget:.2f}. "
            "Use --budget to increase or --resume to continue."
        )


class PipelineOrchestrator:
    """Orchestrates the 3-stage pipeline with checkpointing and budget control."""

    def __init__(
        self,
        store: ProjectStore,
        provider: ClaudeProvider,
        budget: float = 50.0,
        target_panels: int = 20,
        min_panels: int = 12,
        max_panels: int = 28,
        chunk_size: int = 3000,
        chunk_overlap: int = 200,
        on_progress: Callable[[str, int, int], None] | None = None,
    ):
        self.store = store
        self.provider = provider
        self.budget = budget
        self.on_progress = on_progress
        self._interrupted = False

        self.stages: list[PipelineStage] = [
            TextAnalysisStage(provider, chunk_size=chunk_size, overlap=chunk_overlap),
            PanelGenerationStage(provider),
            ChapterPartitionStage(
                provider,
                target_size=target_panels,
                min_size=min_panels,
                max_size=max_panels,
            ),
        ]
        self.checkpoint_mgr = CheckpointManager(store)

    async def run(self, resume: bool = False) -> Manuscript:
        """Run the full pipeline, optionally resuming from a checkpoint."""
        state = self.store.load_state()
        metadata = self.store.load_metadata()
        if not metadata:
            raise ValueError("No metadata found. Run `t2c ingest metadata` first.")

        source_text = self.store.load_all_source_text()
        if not source_text.strip():
            raise ValueError("No source text found. Run `t2c ingest text` first.")

        context = PipelineContext(
            metadata=metadata,
            source_text=source_text,
            state=state,
        )

        # Load intermediate results if resuming
        start_stage = 0
        if resume:
            start_stage = self._load_resume_state(context, state)

        # Set up signal handler for graceful interruption
        original_handler = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, self._handle_interrupt)

        stage_status_map = [
            ProcessingStatus.ANALYZING,
            ProcessingStatus.GENERATING_PANELS,
            ProcessingStatus.PARTITIONING,
        ]

        try:
            for i, stage in enumerate(self.stages):
                if i < start_stage:
                    continue

                if self._interrupted:
                    logger.info("pipeline_interrupted", stage=stage.name)
                    self._save_progress(context, state, stage_status_map[i])
                    raise KeyboardInterrupt("Pipeline interrupted by user")

                # Budget check
                if context.total_cost >= self.budget:
                    self._save_progress(context, state, stage_status_map[i])
                    raise BudgetExceededError(context.total_cost, self.budget)

                logger.info("stage_start", stage=stage.name, index=i + 1, total=3)
                if self.on_progress:
                    self.on_progress(stage.name, i + 1, 3)

                state.status = stage_status_map[i]
                self.store.save_state(state)

                await stage.execute(context)

                # Save intermediate results
                self._save_stage_output(context, i)

                logger.info(
                    "stage_complete",
                    stage=stage.name,
                    cost=format_cost(context.total_cost),
                )

            # Mark complete
            state.status = ProcessingStatus.COMPLETE
            self.checkpoint_mgr.save(
                state,
                ProcessingStatus.COMPLETE,
                completed_scenes=[s.id for s in context.scenes],
                completed_panels=[p.id for p in context.panels],
            )

        finally:
            signal.signal(signal.SIGINT, original_handler)

        # Build final manuscript
        manuscript = Manuscript(metadata=metadata, chapters=context.chapters)
        manuscript.compute_stats()
        manuscript.processing_stats["total_cost_usd"] = context.total_cost
        manuscript.processing_stats["total_input_tokens"] = context.cost_tracker.total_input_tokens
        manuscript.processing_stats["total_output_tokens"] = context.cost_tracker.total_output_tokens
        manuscript.processing_stats["api_calls"] = context.cost_tracker.calls_made

        # Save chapters
        self.store.save_chapters(context.chapters)

        logger.info(
            "pipeline_complete",
            chapters=len(context.chapters),
            panels=manuscript.total_panels,
            cost=format_cost(context.total_cost),
        )

        return manuscript

    def estimate_total_cost(self) -> dict[str, Any]:
        """Estimate total cost without running the pipeline."""
        state = self.store.load_state()
        metadata = self.store.load_metadata()
        source_text = self.store.load_all_source_text()

        context = PipelineContext(
            metadata=metadata or __import__("text2chapter.models.story", fromlist=["StoryMetadata"]).StoryMetadata(title="estimate"),
            source_text=source_text,
            state=state,
        )

        total_input = 0
        total_output = 0
        total_cost = 0.0
        stage_estimates = []

        for stage in self.stages:
            est = stage.estimate_cost(context)
            total_input += est["estimated_input_tokens"]
            total_output += est["estimated_output_tokens"]
            total_cost += est["estimated_cost_usd"]
            stage_estimates.append({"stage": stage.name, **est})

        return {
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_cost_usd": total_cost,
            "stages": stage_estimates,
            "text_length": len(source_text),
            "estimated_tokens": len(source_text) // 4,
        }

    def _handle_interrupt(self, signum: int, frame: Any) -> None:
        """Handle SIGINT gracefully."""
        logger.warning("interrupt_received", signal=signum)
        self._interrupted = True

    def _save_progress(
        self,
        context: PipelineContext,
        state: ProjectState,
        status: ProcessingStatus,
    ) -> None:
        """Save current progress to checkpoint."""
        if context.scenes:
            self.store.save_scenes(context.scenes)
        if context.panels:
            self.store.save_panels(context.panels)

        self.checkpoint_mgr.save(
            state,
            status,
            completed_scenes=list(context.completed_scene_ids),
            completed_panels=list(context.completed_panel_ids),
        )

    def _save_stage_output(self, context: PipelineContext, stage_index: int) -> None:
        """Save intermediate output after each stage completes."""
        if stage_index == 0 and context.scenes:
            self.store.save_scenes(context.scenes)
        elif stage_index == 1 and context.panels:
            self.store.save_panels(context.panels)
        elif stage_index == 2 and context.chapters:
            self.store.save_chapters(context.chapters)

    def _load_resume_state(self, context: PipelineContext, state: ProjectState) -> int:
        """Load previously computed results and determine which stage to resume from.

        Returns the stage index to start from.
        """
        start_stage = 0

        # Try loading scenes (Stage 1 output)
        scenes = self.store.load_scenes()
        if scenes:
            context.scenes = scenes
            context.completed_scene_ids = {s.id for s in scenes}
            start_stage = 1
            logger.info("resumed_scenes", count=len(scenes))

        # Try loading panels (Stage 2 output)
        panels = self.store.load_panels()
        if panels:
            context.panels = panels
            context.completed_panel_ids = {p.id for p in panels}
            start_stage = 2
            logger.info("resumed_panels", count=len(panels))

        # Try loading chapters (Stage 3 output)
        chapters = self.store.load_chapters()
        if chapters:
            context.chapters = chapters
            start_stage = 3
            logger.info("resumed_chapters", count=len(chapters))

        return start_stage
