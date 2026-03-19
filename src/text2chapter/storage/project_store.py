"""Project workspace management — .t2c/ directory operations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import structlog
import tomli_w

from text2chapter.models.project import ProjectState, ProcessingStatus
from text2chapter.models.story import StoryMetadata
from text2chapter.models.text import Scene
from text2chapter.models.panel import Panel
from text2chapter.models.chapter import Chapter

logger = structlog.get_logger("storage")


class ProjectStore:
    """Manages the .t2c/ workspace directory for a project."""

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self.workspace = project_dir / ".t2c"

    @property
    def state_file(self) -> Path:
        return self.workspace / "project.json"

    @property
    def metadata_file(self) -> Path:
        return self.workspace / "metadata.json"

    @property
    def source_dir(self) -> Path:
        return self.workspace / "source"

    @property
    def intermediate_dir(self) -> Path:
        return self.workspace / "intermediate"

    @property
    def output_dir(self) -> Path:
        return self.workspace / "output"

    @property
    def checkpoint_dir(self) -> Path:
        return self.workspace / "checkpoints"

    def init_project(self, project_id: str) -> ProjectState:
        """Initialize a new project workspace."""
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.source_dir.mkdir(exist_ok=True)
        self.intermediate_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        self.checkpoint_dir.mkdir(exist_ok=True)

        # Create default project config
        config_file = self.workspace / "config.toml"
        if not config_file.exists():
            config_file.write_bytes(tomli_w.dumps({"pipeline": {}, "ai": {}}).encode())

        state = ProjectState(
            project_id=project_id,
            project_dir=str(self.project_dir),
        )
        self.save_state(state)
        logger.info("project_initialized", project_id=project_id, path=str(self.workspace))
        return state

    def exists(self) -> bool:
        return self.state_file.exists()

    def load_state(self) -> ProjectState:
        data = json.loads(self.state_file.read_text(encoding="utf-8"))
        return ProjectState.model_validate(data)

    def save_state(self, state: ProjectState) -> None:
        state.touch()
        self.state_file.write_text(
            state.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def save_metadata(self, metadata: StoryMetadata) -> None:
        self.metadata_file.write_text(
            metadata.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def load_metadata(self) -> StoryMetadata | None:
        if not self.metadata_file.exists():
            return None
        data = json.loads(self.metadata_file.read_text(encoding="utf-8"))
        return StoryMetadata.model_validate(data)

    def add_source_text(self, file_path: Path, append: bool = False) -> str:
        """Copy a source text file into the workspace. Returns the stored filename."""
        existing = list(self.source_dir.glob("*.txt"))
        index = len(existing) + 1
        dest_name = f"{index:03d}_{file_path.stem}.txt"
        dest = self.source_dir / dest_name

        if append and existing:
            # Append to the last file
            dest = existing[-1]
            with open(dest, "a", encoding="utf-8") as f:
                f.write("\n\n")
                f.write(file_path.read_text(encoding="utf-8"))
            return dest.name

        dest.write_text(file_path.read_text(encoding="utf-8"), encoding="utf-8")
        return dest_name

    def load_all_source_text(self) -> str:
        """Load and concatenate all source text files in order."""
        texts = []
        for f in sorted(self.source_dir.glob("*.txt")):
            texts.append(f.read_text(encoding="utf-8"))
        return "\n\n".join(texts)

    def save_scenes(self, scenes: list[Scene]) -> None:
        data = [s.model_dump() for s in scenes]
        path = self.intermediate_dir / "scenes.json"
        path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def load_scenes(self) -> list[Scene] | None:
        path = self.intermediate_dir / "scenes.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Scene.model_validate(s) for s in data]

    def save_panels(self, panels: list[Panel]) -> None:
        data = [p.model_dump() for p in panels]
        path = self.intermediate_dir / "panels.json"
        path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def load_panels(self) -> list[Panel] | None:
        path = self.intermediate_dir / "panels.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Panel.model_validate(p) for p in data]

    def save_chapters(self, chapters: list[Chapter]) -> None:
        data = [c.model_dump() for c in chapters]
        path = self.intermediate_dir / "chapters.json"
        path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def load_chapters(self) -> list[Chapter] | None:
        path = self.intermediate_dir / "chapters.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Chapter.model_validate(c) for c in data]
