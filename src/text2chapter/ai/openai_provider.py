"""OpenAI fallback provider implementation."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

import structlog
from pydantic import BaseModel

from text2chapter.ai.token_counter import MODEL_COSTS, estimate_tokens

logger = structlog.get_logger("ai.openai")


class OpenAIProvider:
    """Fallback AI provider using OpenAI's API."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        import openai

        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.model = model
        self._costs = MODEL_COSTS.get(model, (0.0025, 0.01))

    @property
    def name(self) -> str:
        return f"openai:{self.model}"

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
        """Send a completion request using OpenAI's API."""
        oai_messages = [{"role": "system", "content": system}]
        oai_messages.extend(messages)

        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": oai_messages,
        }

        if response_model is not None:
            kwargs["response_format"] = {"type": "json_object"}
            # Append JSON schema instruction
            schema = response_model.model_json_schema()
            oai_messages[-1]["content"] += (
                f"\n\nRespond with valid JSON matching this schema:\n{json.dumps(schema, indent=2)}"
            )

        response = await self.client.chat.completions.create(**kwargs)

        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        cost = self.estimate_cost(input_tokens, output_tokens)

        logger.debug(
            "openai_completion",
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

        content = response.choices[0].message.content or ""

        if response_model is not None:
            result["data"] = json.loads(content)
        else:
            result["text"] = content

        return result

    async def stream(
        self,
        system: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Stream a completion response."""
        oai_messages = [{"role": "system", "content": system}]
        oai_messages.extend(messages)

        stream = await self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=oai_messages,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
