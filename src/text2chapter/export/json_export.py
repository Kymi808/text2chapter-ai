"""JSON exporter — machine-readable chapter output."""

from __future__ import annotations

import json
from pathlib import Path

from text2chapter.models.chapter import Chapter
from text2chapter.models.story import StoryMetadata


class JSONExporter:
    """Export chapters as structured JSON."""

    def export(
        self,
        chapters: list[Chapter],
        metadata: StoryMetadata | None,
        output_dir: Path,
    ) -> Path:
        output = {
            "metadata": metadata.model_dump() if metadata else None,
            "chapters": [ch.model_dump() for ch in chapters],
            "summary": {
                "total_chapters": len(chapters),
                "total_panels": sum(ch.panel_count for ch in chapters),
            },
        }

        output_file = output_dir / "chapters.json"
        output_file.write_text(
            json.dumps(output, indent=2, default=str),
            encoding="utf-8",
        )
        return output_file
