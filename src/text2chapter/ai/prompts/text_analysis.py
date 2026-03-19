"""Prompts for Stage 1: Text Analysis — extracting story beats and scenes."""

from __future__ import annotations

from text2chapter.models.story import StoryMetadata


SYSTEM_PROMPT = """\
You are a professional manhwa editor and storyboard analyst. Your job is to break down \
novel text into discrete story beats that can later be adapted into visual panels.

For each segment of text, identify every distinct story beat. A beat is the smallest \
unit of narrative action, dialogue, or description that could correspond to one or more \
visual panels in a manhwa adaptation.

## Beat Types
- **action**: Physical actions, fights, movement, gestures
- **dialogue**: Spoken conversation between characters
- **internal_monologue**: Character thoughts, inner reflections
- **description**: Setting, atmosphere, world-building narration
- **transition**: Time skips, scene changes, establishing moments
- **flashback**: Memory sequences, past events
- **revelation**: Plot twists, discoveries, key information reveals

## Guidelines
- Each beat should be granular enough to visualize as a single panel or small panel sequence.
- Rate importance from 0.0 to 1.0: climactic moments, reveals, and emotional peaks get \
high importance; transitional or atmospheric beats get lower importance.
- Tag all characters present or mentioned by their character ID.
- Identify the emotional tone (e.g., "tense", "comedic", "melancholic", "triumphant").
- Preserve the original text in source_text for reference.
- Group beats into scenes. A new scene starts when there's a location change, significant \
time skip, or clear narrative break.
"""


def build_text_analysis_prompt(
    metadata: StoryMetadata,
    text_chunk: str,
    chunk_index: int,
    total_chunks: int,
    previous_context: str = "",
) -> tuple[str, list[dict]]:
    """Build the system + user messages for text analysis.

    Returns (system_prompt, messages).
    """
    # Build character reference
    char_ref = ""
    if metadata.characters:
        char_ref = "\n## Known Characters\n"
        for c in metadata.characters:
            char_ref += f"- **{c.name}** (id: `{c.id}`): {c.appearance}"
            if c.personality:
                char_ref += f" — {c.personality}"
            char_ref += "\n"

    # Build location reference
    loc_ref = ""
    if metadata.locations:
        loc_ref = "\n## Known Locations\n"
        for loc in metadata.locations:
            loc_ref += f"- **{loc.name}** (id: `{loc.id}`): {loc.description}\n"

    system = SYSTEM_PROMPT + char_ref + loc_ref

    user_content = f"## Text Chunk {chunk_index + 1}/{total_chunks}\n\n"
    if previous_context:
        user_content += f"### Previous Context (for continuity)\n{previous_context}\n\n"
    user_content += f"### Text to Analyze\n\n{text_chunk}\n\n"
    user_content += (
        "Analyze this text and extract all story beats. Group them into scenes. "
        "For each beat, provide: beat_type, source_text (the original text), summary, "
        "characters_present (as IDs), location_id (if identifiable), emotional_tone, "
        "and importance (0.0-1.0).\n\n"
        "For each scene, provide: title, location_id, time_context, and its beats in order."
    )

    messages = [{"role": "user", "content": user_content}]
    return system, messages
