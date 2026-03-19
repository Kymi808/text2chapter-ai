"""Text utilities for chunking and normalization."""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    """Normalize whitespace and line endings."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    chunk_size: int = 3000,
    overlap: int = 200,
) -> list[tuple[str, int, int]]:
    """Split text into overlapping chunks at paragraph boundaries.

    Returns list of (chunk_text, start_offset, end_offset) tuples.
    """
    if not text:
        return []

    paragraphs = text.split("\n\n")
    chunks: list[tuple[str, int, int]] = []
    current_parts: list[str] = []
    current_size = 0
    chunk_start = 0
    offset = 0

    for para in paragraphs:
        para_len = len(para) + 2  # +2 for \n\n separator

        if current_size + para_len > chunk_size and current_parts:
            chunk_text = "\n\n".join(current_parts)
            chunk_end = offset
            chunks.append((chunk_text, chunk_start, chunk_end))

            # Build overlap from end of current chunk
            overlap_parts: list[str] = []
            overlap_size = 0
            for prev_para in reversed(current_parts):
                if overlap_size + len(prev_para) + 2 > overlap:
                    break
                overlap_parts.insert(0, prev_para)
                overlap_size += len(prev_para) + 2

            current_parts = overlap_parts
            current_size = overlap_size
            chunk_start = chunk_end - overlap_size

        current_parts.append(para)
        current_size += para_len
        offset += para_len

    if current_parts:
        chunk_text = "\n\n".join(current_parts)
        chunks.append((chunk_text, chunk_start, offset))

    return chunks


def estimate_tokens(text: str) -> int:
    """Rough token count estimate (~4 chars per token for English)."""
    return len(text) // 4
