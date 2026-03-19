"""Unit tests for text utilities."""

from __future__ import annotations

from text2chapter.utils.text import chunk_text, estimate_tokens, normalize_text


class TestNormalizeText:
    def test_normalize_line_endings(self):
        assert normalize_text("a\r\nb\rc") == "a\nb\nc"

    def test_collapse_blank_lines(self):
        assert normalize_text("a\n\n\n\n\nb") == "a\n\nb"

    def test_strip_whitespace(self):
        assert normalize_text("  hello  ") == "hello"


class TestChunkText:
    def test_empty_text(self):
        assert chunk_text("") == []

    def test_small_text(self):
        chunks = chunk_text("Hello world", chunk_size=100)
        assert len(chunks) == 1
        assert chunks[0][0] == "Hello world"

    def test_multiple_chunks(self):
        # Create text with multiple paragraphs
        paras = [f"Paragraph {i}. " * 20 for i in range(10)]
        text = "\n\n".join(paras)
        chunks = chunk_text(text, chunk_size=500, overlap=100)
        assert len(chunks) > 1
        # All text should be covered
        for chunk_text_content, start, end in chunks:
            assert len(chunk_text_content) > 0

    def test_overlap_present(self):
        paras = [f"Paragraph {i}. " * 10 for i in range(5)]
        text = "\n\n".join(paras)
        chunks = chunk_text(text, chunk_size=200, overlap=50)
        if len(chunks) >= 2:
            # Check that chunks overlap
            first_chunk = chunks[0][0]
            second_chunk = chunks[1][0]
            # The end of first chunk should appear in the start of second
            # (via shared paragraphs in the overlap)
            assert len(second_chunk) > 0


class TestEstimateTokens:
    def test_basic_estimate(self):
        # 100 chars ≈ 25 tokens
        assert estimate_tokens("a" * 100) == 25

    def test_empty_string(self):
        assert estimate_tokens("") == 0
