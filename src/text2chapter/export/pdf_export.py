"""PDF exporter — script-format PDF output (uses markdown as intermediate)."""

from __future__ import annotations

from pathlib import Path

from text2chapter.export.markdown_export import MarkdownExporter
from text2chapter.models.chapter import Chapter
from text2chapter.models.story import StoryMetadata


class PDFExporter:
    """Export chapters as a PDF script.

    Falls back to plain text if PDF libraries aren't available.
    """

    def export(
        self,
        chapters: list[Chapter],
        metadata: StoryMetadata | None,
        output_dir: Path,
    ) -> Path:
        # Generate markdown first, then try to convert
        md_exporter = MarkdownExporter()
        md_file = md_exporter.export(chapters, metadata, output_dir)

        # Try to use a simple text-based PDF approach
        try:
            return self._generate_pdf(md_file, output_dir)
        except ImportError:
            # Fall back to .txt script format
            return self._generate_txt_script(chapters, metadata, output_dir)

    def _generate_pdf(self, md_file: Path, output_dir: Path) -> Path:
        """Try to generate PDF (requires optional dependency)."""
        # This would use a library like fpdf2 or weasyprint
        # For now, raise ImportError to fall back
        raise ImportError("PDF generation requires optional dependencies")

    def _generate_txt_script(
        self,
        chapters: list[Chapter],
        metadata: StoryMetadata | None,
        output_dir: Path,
    ) -> Path:
        """Generate a plain text script format as fallback."""
        lines: list[str] = []

        if metadata:
            lines.append(f"{'=' * 60}")
            lines.append(f"  {metadata.title.upper()}")
            lines.append(f"  Manhwa Script")
            if metadata.author:
                lines.append(f"  Based on work by {metadata.author}")
            lines.append(f"{'=' * 60}")
            lines.append("")

        for ch in chapters:
            lines.append(f"{'=' * 60}")
            lines.append(f"CHAPTER {ch.number}: {ch.title.upper()}")
            lines.append(f"{'=' * 60}")
            if ch.summary:
                lines.append(f"Summary: {ch.summary}")
            lines.append(f"Panels: {ch.panel_count}")
            lines.append("")

            for panel in ch.panels:
                lines.append(f"--- PANEL {panel.sequence} ---")
                lines.append(f"Shot: {panel.camera_angle.value} | Size: {panel.panel_size.value}")
                lines.append(f"Description: {panel.composition}")

                if panel.characters:
                    lines.append(f"Characters: {', '.join(panel.characters)}")

                for char_id, action in panel.character_actions.items():
                    expr = panel.expressions.get(char_id, "")
                    lines.append(f"  {char_id}: {action}" + (f" ({expr})" if expr else ""))

                for d in panel.dialogue:
                    prefix = f"[{d.bubble_type}] " if d.bubble_type != "speech" else ""
                    lines.append(f'  {d.speaker_id}: {prefix}"{d.text}"')

                for s in panel.sfx:
                    lines.append(f"  SFX: {s.text}" + (f" ({s.style})" if s.style else ""))

                if panel.background:
                    lines.append(f"  BG: {panel.background}")
                if panel.atmosphere:
                    lines.append(f"  Atmosphere: {panel.atmosphere}")
                if panel.artist_notes:
                    lines.append(f"  NOTE: {panel.artist_notes}")
                lines.append("")

            if ch.cliffhanger:
                lines.append(f"CLIFFHANGER: {ch.cliffhanger}")
            lines.append("")

        output_file = output_dir / "script.txt"
        output_file.write_text("\n".join(lines), encoding="utf-8")
        return output_file
