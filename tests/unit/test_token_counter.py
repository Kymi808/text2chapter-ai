"""Unit tests for token counter and cost estimation."""

from text2chapter.ai.token_counter import estimate_cost, estimate_tokens, format_cost, format_tokens


def test_estimate_tokens():
    assert estimate_tokens("hello world!") == 3  # 12 chars / 4
    assert estimate_tokens("") == 1  # minimum 1 token
    assert estimate_tokens("a") == 1  # minimum 1


def test_estimate_cost():
    cost = estimate_cost("claude-sonnet-4-20250514", 1000, 500)
    # 1000 * 0.003/1000 + 500 * 0.015/1000 = 0.003 + 0.0075 = 0.0105
    assert abs(cost - 0.0105) < 0.001


def test_format_cost():
    assert format_cost(0.001) == "$0.0010"
    assert format_cost(1.50) == "$1.50"


def test_format_tokens():
    assert format_tokens(500) == "500"
    assert format_tokens(1500) == "1.5K"
    assert format_tokens(1500000) == "1.5M"
