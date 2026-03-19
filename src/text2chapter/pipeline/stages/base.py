"""Abstract pipeline stage base class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from text2chapter.pipeline.context import PipelineContext


class PipelineStage(ABC):
    """Base class for pipeline processing stages."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable stage name."""
        ...

    @abstractmethod
    async def execute(self, context: PipelineContext) -> None:
        """Execute this pipeline stage, modifying the context in place."""
        ...

    @abstractmethod
    def estimate_cost(self, context: PipelineContext) -> dict[str, Any]:
        """Estimate the cost of running this stage.

        Returns dict with keys: estimated_input_tokens, estimated_output_tokens, estimated_cost_usd
        """
        ...
