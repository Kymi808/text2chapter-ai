"""Retry logic with exponential backoff and provider fallback."""

from __future__ import annotations

import asyncio
import random
from typing import Any, Callable, TypeVar

import structlog

from text2chapter.ai.provider import AIProvider

logger = structlog.get_logger("ai.retry")

T = TypeVar("T")

# Retryable HTTP status codes / exception types
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 529}


class RetryExhaustedError(Exception):
    """All retry attempts and fallbacks exhausted."""

    def __init__(self, last_error: Exception, attempts: int):
        self.last_error = last_error
        self.attempts = attempts
        super().__init__(f"All {attempts} retry attempts exhausted: {last_error}")


async def retry_with_backoff(
    func: Callable[..., Any],
    *args: Any,
    max_retries: int = 3,
    backoff_base: float = 2.0,
    max_backoff: float = 60.0,
    fallback_func: Callable[..., Any] | None = None,
    **kwargs: Any,
) -> Any:
    """Execute an async function with exponential backoff retry.

    Args:
        func: The async function to call.
        max_retries: Maximum number of retry attempts.
        backoff_base: Base for exponential backoff calculation.
        max_backoff: Maximum backoff time in seconds.
        fallback_func: Optional fallback function to try after all retries fail.
    """
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            # Check if this is a retryable error
            is_retryable = (
                "rate_limit" in error_str
                or "overloaded" in error_str
                or "server_error" in error_str
                or "connection" in error_str
                or any(str(code) in error_str for code in RETRYABLE_STATUS_CODES)
            )

            if not is_retryable:
                raise

            if attempt < max_retries:
                backoff = min(backoff_base ** attempt + random.uniform(0, 1), max_backoff)
                logger.warning(
                    "retrying_after_error",
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    backoff_seconds=round(backoff, 1),
                    error=str(e),
                )
                await asyncio.sleep(backoff)

    # All retries exhausted — try fallback
    if fallback_func is not None:
        logger.warning("falling_back_to_secondary_provider", error=str(last_error))
        try:
            return await fallback_func(*args, **kwargs)
        except Exception as fallback_error:
            raise RetryExhaustedError(fallback_error, max_retries + 2) from fallback_error

    raise RetryExhaustedError(last_error, max_retries + 1)  # type: ignore[arg-type]
