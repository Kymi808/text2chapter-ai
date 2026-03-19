"""t2c init — create a new project workspace."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.panel import Panel

from text2chapter.cli.console import console
from text2chapter.storage.project_store import ProjectStore

init_app = typer.Typer(help="Initialize a new text2chapter project")


@init_app.callback(invoke_without_command=True)
def init_project(
    name: str = typer.Argument(..., help="Project name (used as directory name)"),
    directory: Path = typer.Option(
        ".", "--dir", "-d", help="Parent directory to create project in"
    ),
) -> None:
    """Create a new text2chapter project workspace."""
    project_dir = directory.resolve() / name
    project_dir.mkdir(parents=True, exist_ok=True)

    store = ProjectStore(project_dir)

    if store.exists():
        console.print(f"[warning]Project already exists at {project_dir}[/warning]")
        raise typer.Exit(1)

    state = store.init_project(project_id=name)

    console.print(
        Panel(
            f"[success]Project '{name}' initialized![/success]\n\n"
            f"Workspace: [info]{project_dir / '.t2c'}[/info]\n\n"
            "Next steps:\n"
            f"  cd {project_dir}\n"
            f"  t2c ingest metadata <characters.toml>\n"
            f"  t2c ingest text <novel.txt>\n"
            f"  t2c estimate\n"
            f"  t2c process",
            title="text2chapter",
            border_style="green",
        )
    )
