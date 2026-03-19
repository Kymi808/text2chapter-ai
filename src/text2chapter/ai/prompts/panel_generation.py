"""Prompts for Stage 2: Panel Generation — converting story beats to visual panels."""

from __future__ import annotations

from text2chapter.models.panel import Panel
from text2chapter.models.story import StoryMetadata
from text2chapter.models.text import Scene


SYSTEM_PROMPT = """\
You are a professional manhwa storyboard artist and panel layout designer. Your job is to \
convert narrative story beats into detailed visual panel descriptions for a manhwa adaptation.

## Your Expertise
- Manhwa panel composition and visual storytelling
- Camera angles and shot selection for dramatic impact
- Character expression and body language
- Visual pacing — knowing when to use splash pages vs. small panels
- Dialogue bubble placement and SFX integration
- Cliffhanger and page-turn reveals

## Panel Description Guidelines

### Camera Angles
- **wide_shot**: Establish location, show full scene, group shots
- **medium_shot**: Waist-up, standard conversation framing
- **close_up**: Face/upper body, emotional emphasis
- **extreme_close_up**: Eyes, hands, objects — maximum dramatic focus
- **birds_eye**: Overhead view, show scale or spatial relationships
- **worms_eye**: Low angle looking up, convey power or intimidation
- **over_shoulder**: Conversation framing, create depth
- **dutch_angle**: Tilted frame, unease or dynamic action
- **pov**: First-person perspective, reader immersion

### Panel Sizes
- **full_page**: Splash page for maximum impact (use sparingly — max 1-2 per chapter)
- **half_page**: Major moments, reveals, dramatic action
- **third_page**: Important scenes, dynamic compositions
- **quarter_page**: Standard narrative panels
- **strip**: Thin horizontal panels for pacing, transitions
- **small**: Quick beats, reactions, dialogue exchanges
- **bleed**: Panel extends to page edge for immersive effect

### Beat-to-Panel Mapping Rules
- Not every beat maps 1:1 to a panel. Use your judgment:
  - Compress: Brief descriptions + entering dialogue → single panel
  - Expand: Fight sequences, emotional climaxes → 3-5 panels
  - High-importance beats (>0.7) deserve larger panels or multiple panels
  - Low-importance beats (<0.3) can be compressed or shown as small panels
- Vary camera angles — avoid more than 3 consecutive same-angle panels
- Mix panel sizes for visual rhythm
- End scenes with a strong visual beat

### Composition Notes
- Describe what the reader SEES, not what they read in the novel
- Include specific character poses, expressions, and positions
- Note lighting, atmosphere, and environmental details
- Describe motion lines, speed lines, impact effects where appropriate
"""


def build_panel_generation_prompt(
    metadata: StoryMetadata,
    scene: Scene,
    previous_panels: list[Panel] | None = None,
) -> tuple[str, list[dict]]:
    """Build the system + user messages for panel generation.

    Returns (system_prompt, messages).
    """
    # Character visual reference
    char_ref = "\n## Character Visual Reference\n"
    scene_char_ids = set()
    for beat in scene.beats:
        scene_char_ids.update(beat.characters_present)

    for char_id in scene_char_ids:
        char = metadata.get_character(char_id)
        if char:
            char_ref += f"- **{char.name}** (`{char.id}`): {char.appearance}"
            if char.visual_notes:
                char_ref += f" | Art notes: {char.visual_notes}"
            char_ref += "\n"

    # Location reference
    loc_ref = ""
    if scene.location_id:
        loc = metadata.get_location(scene.location_id)
        if loc:
            loc_ref = f"\n## Location: {loc.name}\n{loc.description}\n"
            if loc.visual_reference:
                loc_ref += f"Visual reference: {loc.visual_reference}\n"

    # Art style
    style_ref = ""
    if metadata.art_style:
        style = metadata.art_style
        style_ref = f"\n## Art Style: {style.overall}\n"
        if style.color_palette:
            style_ref += f"Color palette: {style.color_palette}\n"
        if style.reference_works:
            style_ref += f"Reference works: {', '.join(style.reference_works)}\n"
        if style.notes:
            style_ref += f"Notes: {style.notes}\n"

    system = SYSTEM_PROMPT + char_ref + loc_ref + style_ref

    # User message with beats and continuity
    user_content = f"## Scene: {scene.title}\n"
    if scene.time_context:
        user_content += f"Time context: {scene.time_context}\n"
    user_content += "\n### Story Beats to Adapt\n\n"

    for i, beat in enumerate(scene.beats):
        user_content += (
            f"**Beat {i + 1}** [{beat.beat_type.value}] "
            f"(importance: {beat.importance})\n"
            f"Characters: {', '.join(beat.characters_present) or 'none specified'}\n"
            f"Tone: {beat.emotional_tone}\n"
            f"Text: {beat.source_text}\n\n"
        )

    # Continuity from previous panels
    if previous_panels:
        user_content += "### Previous Panels (for visual continuity)\n"
        for p in previous_panels[-3:]:
            user_content += (
                f"- Panel {p.sequence}: {p.camera_angle.value}, {p.panel_size.value} — "
                f"{p.composition[:100]}...\n"
            )
        user_content += "\n"

    user_content += (
        "Generate panels for this scene. For each panel provide: camera_angle, panel_size, "
        "composition (detailed visual description), characters (IDs), character_actions, "
        "expressions, dialogue (with speaker_id, text, bubble_type), sfx, background, "
        "atmosphere, motion_lines, focus_element, and artist_notes.\n\n"
        "Remember: adapt beat-to-panel ratio based on importance. This is a manhwa — "
        "think vertically scrollable, dramatic compositions, expressive characters."
    )

    messages = [{"role": "user", "content": user_content}]
    return system, messages
