"""Prompt templates for the text2chapter pipeline stages."""

from text2chapter.ai.prompts.text_analysis import build_text_analysis_prompt
from text2chapter.ai.prompts.panel_generation import build_panel_generation_prompt
from text2chapter.ai.prompts.chapter_partition import build_chapter_partition_prompt

__all__ = [
    "build_text_analysis_prompt",
    "build_panel_generation_prompt",
    "build_chapter_partition_prompt",
]
