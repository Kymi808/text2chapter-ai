"""t2c ingest — import metadata and text files."""

from __future__ import annotations

import json
from pathlib import Path

import tomli
import typer

from text2chapter.cli.console import console
from text2chapter.models.story import StoryMetadata
from text2chapter.storage.project_store import ProjectStore

ingest_app = typer.Typer(help="Import metadata and text into the project")


def _find_project_dir() -> Path:
    """Find the project directory by looking for .t2c/ in current or parent dirs."""
    current = Path.cwd()
    for d in [current] + list(current.parents):
        if (d / ".t2c").exists():
            return d
    console.print("[error]No project found. Run `t2c init <name>` first.[/error]")
    raise typer.Exit(1)


@ingest_app.command("metadata")
def ingest_metadata(
    file: Path = typer.Argument(..., help="Path to metadata file (TOML or JSON)"),
) -> None:
    """Import story metadata (characters, settings, themes) from a TOML or JSON file."""
    project_dir = _find_project_dir()
    store = ProjectStore(project_dir)

    if not file.exists():
        console.print(f"[error]File not found: {file}[/error]")
        raise typer.Exit(1)

    # Parse based on extension
    if file.suffix in (".toml", ".tml"):
        with open(file, "rb") as f:
            data = tomli.load(f)
    elif file.suffix == ".json":
        data = json.loads(file.read_text(encoding="utf-8"))
    else:
        console.print("[error]Unsupported format. Use .toml or .json[/error]")
        raise typer.Exit(1)

    metadata = StoryMetadata.model_validate(data)
    store.save_metadata(metadata)

    # Update project state
    state = store.load_state()
    state.metadata_file = str(file)
    store.save_state(state)

    console.print(f"[success]Metadata imported:[/success]")
    console.print(f"  Title: {metadata.title}")
    console.print(f"  Characters: {len(metadata.characters)}")
    console.print(f"  Locations: {len(metadata.locations)}")
    console.print(f"  Themes: {', '.join(metadata.themes) or 'none'}")
    if metadata.art_style.reference_works:
        console.print(f"  Art references: {', '.join(metadata.art_style.reference_works)}")


@ingest_app.command("text")
def ingest_text(
    file: Path = typer.Argument(..., help="Path to text file"),
    append: bool = typer.Option(False, "--append", "-a", help="Append to existing text"),
) -> None:
    """Import novel/story text from a file."""
    project_dir = _find_project_dir()
    store = ProjectStore(project_dir)

    if not file.exists():
        console.print(f"[error]File not found: {file}[/error]")
        raise typer.Exit(1)

    stored_name = store.add_source_text(file, append=append)

    # Update project state
    state = store.load_state()
    if stored_name not in state.source_texts:
        state.source_texts.append(stored_name)
    store.save_state(state)

    text = file.read_text(encoding="utf-8")
    word_count = len(text.split())
    char_count = len(text)

    action = "Appended" if append else "Imported"
    console.print(f"[success]{action} text:[/success]")
    console.print(f"  File: {stored_name}")
    console.print(f"  Words: {word_count:,}")
    console.print(f"  Characters: {char_count:,}")
    console.print(f"  Est. tokens: ~{char_count // 4:,}")
