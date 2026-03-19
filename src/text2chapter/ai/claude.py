"""Claude/Anthropic AI provider implementation."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import anthropic
import structlog
from pydantic import BaseModel

from text2chapter.ai.token_counter import MODEL_COSTS, estimate_tokens

logger = structlog.get_logger("ai.claude")


class ClaudeProvider:
    """AI provider using Anthropic's Claude API with structured output via tool-use."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
    ):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
        self._costs = MODEL_COSTS.get(model, (0.003, 0.015))

    @property
    def name(self) -> str:
        return f"claude:{self.model}"

    @property
    def cost_per_1k_input(self) -> float:
        return self._costs[0]

    @property
    def cost_per_1k_output(self) -> float:
        return self._costs[1]

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens / 1000) * self._costs[0] + (output_tokens / 1000) * self._costs[1]

    def count_tokens(self, text: str) -> int:
        return estimate_tokens(text)

    async def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        response_model: type[BaseModel] | None = None,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send a completion request.

        If response_model is provided, uses tool-use pattern for structured output.
        """
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }

        if response_model is not None:
            # Use tool-use for structured output
            tool_schema = response_model.model_json_schema()
            tool_name = response_model.__name__.lower()
            kwargs["tools"] = [
                {
                    "name": tool_name,
                    "description": f"Output structured data as {response_model.__name__}",
                    "input_schema": tool_schema,
                }
            ]
            kwargs["tool_choice"] = {"type": "tool", "name": tool_name}

        response = await self.client.messages.create(**kwargs)

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = self.estimate_cost(input_tokens, output_tokens)

        logger.debug(
            "claude_completion",
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=f"${cost:.4f}",
        )

        result: dict[str, Any] = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        }

        if response_model is not None:
            # Extract tool call result
            for block in response.content:
                if block.type == "tool_use":
                    result["data"] = block.input
                    break
            else:
                raise ValueError("No tool use block in response")
        else:
            # Extract text response
            text_parts = []
            for block in response.content:
                if block.type == "text":
                    text_parts.append(block.text)
            result["text"] = "\n".join(text_parts)

        return result

    async def complete_parsed(
        self,
        system: str,
        messages: list[dict[str, Any]],
        response_model: type[BaseModel],
        max_tokens: int = 4096,
        retry_on_validation: int = 2,
    ) -> tuple[BaseModel, dict[str, Any]]:
        """Complete and parse into a Pydantic model, retrying on validation errors."""
        last_error: Exception | None = None

        for attempt in range(retry_on_validation + 1):
            result = await self.complete(
                system=system,
                messages=messages if attempt == 0 else messages + [
                    {
                        "role": "user",
                        "content": (
                            f"Your previous response had a validation error: {last_error}. "
                            "Please fix it and try again."
                        ),
                    }
                ],
                response_model=response_model,
                max_tokens=max_tokens,
            )

            try:
                parsed = response_model.model_validate(result["data"])
                return parsed, result
            except Exception as e:
                last_error = e
                logger.warning(
                    "validation_retry",
                    attempt=attempt + 1,
                    error=str(e),
                )

        raise ValueError(
            f"Failed to parse response after {retry_on_validation + 1} attempts: {last_error}"
        )

    async def stream(
        self,
        system: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Stream a completion response, yielding text chunks."""
        async with self.client.messages.stream(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text
