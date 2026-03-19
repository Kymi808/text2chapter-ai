"""Prompts for Stage 3: Chapter Partitioning — AI refinement of chapter boundaries."""

from __future__ import annotations

from text2chapter.models.panel import Panel
from text2chapter.models.story import StoryMetadata


SYSTEM_PROMPT = """\
You are a professional manhwa series editor responsible for chapter pacing and structure. \
Your job is to review proposed chapter boundaries and refine them for optimal reader engagement.

## Chapter Structure Goals
- Each chapter should have a clear narrative arc (setup → development → hook)
- End chapters on cliffhangers, revelations, or emotional peaks
- Open chapters with hooks that pull readers in
- Balance action-heavy and dialogue-heavy chapters
- Maintain approximately 20 panels per chapter (flexible: 12-28)

## Pacing Profiles
- **action-heavy**: Dominated by fight scenes, chases, or physical conflict
- **dialogue-focused**: Character interactions, negotiations, emotional exchanges
- **build-up**: Rising tension, mysteries, gradual reveals
- **climax**: Major confrontations, revelations, emotional peaks
- **denouement**: Resolution, aftermath, quiet reflection
- **mixed**: Balanced blend of elements
"""


def build_chapter_refinement_prompt(
    metadata: StoryMetadata,
    chapter_panels: list[list[Panel]],
    chapter_number_start: int = 1,
) -> tuple[str, list[dict]]:
    """Build prompt for AI to refine chapter boundaries and generate metadata.

    Args:
        metadata: Story metadata for context.
        chapter_panels: List of panel groups (each group = proposed chapter).
        chapter_number_start: Starting chapter number.

    Returns (system_prompt, messages).
    """
    system = SYSTEM_PROMPT

    user_content = f"## Story: {metadata.title}\n\n"
    user_content += "I've algorithmically divided the panels into chapters. "
    user_content += "Please review each chapter and provide:\n"
    user_content += "1. A compelling chapter title\n"
    user_content += "2. A brief summary (1-2 sentences)\n"
    user_content += "3. The opening hook description\n"
    user_content += "4. The cliffhanger/ending hook description\n"
    user_content += "5. The pacing profile\n"
    user_content += "6. Any boundary adjustment suggestions (should panels move between chapters?)\n"
    user_content += "7. Continuity notes (what carries over from/to adjacent chapters)\n\n"

    for i, panels in enumerate(chapter_panels):
        ch_num = chapter_number_start + i
        user_content += f"### Chapter {ch_num} ({len(panels)} panels)\n\n"

        for p in panels:
            dialogue_preview = ""
            if p.dialogue:
                dialogue_preview = f' — "{p.dialogue[0].text[:50]}..."'
            user_content += (
                f"  Panel {p.sequence}: [{p.camera_angle.value}] {p.panel_size.value} | "
                f"{p.composition[:80]}...{dialogue_preview}\n"
            )
        user_content += "\n"

    messages = [{"role": "user", "content": user_content}]
    return system, messages


def build_chapter_partition_prompt(
    metadata: StoryMetadata,
    panels: list[Panel],
) -> tuple[str, list[dict]]:
    """Convenience wrapper — not used directly but exported for consistency."""
    # This stage primarily uses the DP algorithm; this prompt is for refinement
    return build_chapter_refinement_prompt(metadata, [panels])
