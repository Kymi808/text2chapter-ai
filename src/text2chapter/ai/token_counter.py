"""Token counting and cost estimation utilities."""

from __future__ import annotations

# Approximate costs per 1K tokens (USD) — updated for current pricing
MODEL_COSTS: dict[str, tuple[float, float]] = {
    # (input_cost_per_1k, output_cost_per_1k)
    "claude-sonnet-4-20250514": (0.003, 0.015),
    "claude-opus-4-20250514": (0.015, 0.075),
    "claude-haiku-4-5-20251001": (0.001, 0.005),
    "gpt-4o": (0.0025, 0.01),
    "gpt-4o-mini": (0.00015, 0.0006),
}


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token for English text."""
    return max(1, len(text) // 4)


def estimate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Estimate the cost of an API call in USD."""
    costs = MODEL_COSTS.get(model, (0.003, 0.015))  # default to sonnet pricing
    input_cost = (input_tokens / 1000) * costs[0]
    output_cost = (output_tokens / 1000) * costs[1]
    return round(input_cost + output_cost, 6)


def format_cost(cost_usd: float) -> str:
    """Format a cost value for display."""
    if cost_usd < 0.01:
        return f"${cost_usd:.4f}"
    return f"${cost_usd:.2f}"


def format_tokens(count: int) -> str:
    """Format token count for display."""
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)
