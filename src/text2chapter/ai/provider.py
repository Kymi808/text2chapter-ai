"""Abstract AI provider protocol."""

from __future__ import annotations

from typing import Any, AsyncIterator, Protocol, runtime_checkable

from pydantic import BaseModel


@runtime_checkable
class AIProvider(Protocol):
    """Protocol for AI providers (Claude, OpenAI, etc.)."""

    async def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        response_model: type[BaseModel] | None = None,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send a completion request and return structured or raw response.

        If response_model is provided, the response will be validated against it
        and returned as a dict matching the model's schema.
        """
        ...

    async def stream(
        self,
        system: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Stream a completion response, yielding text chunks."""
        ...

    def count_tokens(self, text: str) -> int:
        """Estimate the token count for the given text."""
        ...

    @property
    def name(self) -> str:
        """Provider name for logging."""
        ...

    @property
    def cost_per_1k_input(self) -> float:
        """Cost in USD per 1,000 input tokens."""
        ...

    @property
    def cost_per_1k_output(self) -> float:
        """Cost in USD per 1,000 output tokens."""
        ...

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for a call."""
        ...
