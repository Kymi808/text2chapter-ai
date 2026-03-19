"""Markdown exporter — human-readable chapter scripts."""

from __future__ import annotations

from pathlib import Path

from text2chapter.models.chapter import Chapter
from text2chapter.models.panel import Panel
from text2chapter.models.story import StoryMetadata


class MarkdownExporter:
    """Export chapters as formatted Markdown scripts."""

    def export(
        self,
        chapters: list[Chapter],
        metadata: StoryMetadata | None,
        output_dir: Path,
    ) -> Path:
        lines: list[str] = []

        # Title page
        if metadata:
            lines.append(f"# {metadata.title}")
            if metadata.author:
                lines.append(f"*by {metadata.author}*")
            lines.append("")
            if metadata.genre:
                lines.append(f"**Genre:** {', '.join(metadata.genre)}")
            if metadata.themes:
                lines.append(f"**Themes:** {', '.join(metadata.themes)}")
            lines.append("")
            lines.append(f"**Total Chapters:** {len(chapters)}")
            lines.append(f"**Total Panels:** {sum(ch.panel_count for ch in chapters)}")
            lines.append("")
            lines.append("---")
            lines.append("")

        # Table of contents
        lines.append("## Table of Contents")
        lines.append("")
        for ch in chapters:
            lines.append(f"- [Chapter {ch.number}: {ch.title}](#chapter-{ch.number})")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Each chapter
        for ch in chapters:
            lines.extend(self._render_chapter(ch))

        output_file = output_dir / "chapters.md"
        output_file.write_text("\n".join(lines), encoding="utf-8")
        return output_file

    def _render_chapter(self, chapter: Chapter) -> list[str]:
        lines: list[str] = []
        lines.append(f"## Chapter {chapter.number}: {chapter.title}")
        lines.append("")

        if chapter.summary:
            lines.append(f"*{chapter.summary}*")
            lines.append("")

        if chapter.pacing_profile:
            lines.append(f"**Pacing:** {chapter.pacing_profile}")

        if chapter.opening_hook:
            lines.append(f"**Opening Hook:** {chapter.opening_hook}")
        lines.append("")

        lines.append(f"**Panels:** {chapter.panel_count}")
        lines.append("")

        for panel in chapter.panels:
            lines.extend(self._render_panel(panel))

        if chapter.cliffhanger:
            lines.append(f"**Chapter Cliffhanger:** {chapter.cliffhanger}")
            lines.append("")

        if chapter.continuity_notes:
            lines.append(f"**Continuity:** {chapter.continuity_notes}")
            lines.append("")

        lines.append("---")
        lines.append("")
        return lines

    def _render_panel(self, panel: Panel) -> list[str]:
        lines: list[str] = []
        size_label = panel.panel_size.value.replace("_", " ").title()
        angle_label = panel.camera_angle.value.replace("_", " ").title()

        lines.append(f"### Panel {panel.sequence} — {size_label} | {angle_label}")
        lines.append("")

        # Composition
        lines.append(f"**Composition:** {panel.composition}")
        lines.append("")

        # Characters
        if panel.characters:
            char_details = []
            for char_id in panel.characters:
                detail = f"`{char_id}`"
                if char_id in panel.character_actions:
                    detail += f" — {panel.character_actions[char_id]}"
                if char_id in panel.expressions:
                    detail += f" (expression: {panel.expressions[char_id]})"
                char_details.append(detail)
            lines.append("**Characters:**")
            for d in char_details:
                lines.append(f"- {d}")
            lines.append("")

        # Dialogue
        if panel.dialogue:
            lines.append("**Dialogue:**")
            for d in panel.dialogue:
                bubble = f"[{d.bubble_type}]" if d.bubble_type != "speech" else ""
                lines.append(f'- **{d.speaker_id}** {bubble}: "{d.text}"')
            lines.append("")

        # SFX
        if panel.sfx:
            sfx_str = ", ".join(
                f"**{s.text}**" + (f" ({s.style})" if s.style else "") for s in panel.sfx
            )
            lines.append(f"**SFX:** {sfx_str}")
            lines.append("")

        # Visual details
        details = []
        if panel.background:
            details.append(f"Background: {panel.background}")
        if panel.atmosphere:
            details.append(f"Atmosphere: {panel.atmosphere}")
        if panel.motion_lines:
            details.append("Motion lines: Yes")
        if panel.focus_element:
            details.append(f"Focus: {panel.focus_element}")
        if panel.artist_notes:
            details.append(f"Artist notes: {panel.artist_notes}")

        if details:
            for d in details:
                lines.append(f"> {d}")
            lines.append("")

        return lines
