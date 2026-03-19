"""t2c status — show project state."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.panel import Panel as RichPanel
from rich.table import Table

from text2chapter.cli.console import console
from text2chapter.storage.checkpoint import CheckpointManager
from text2chapter.storage.project_store import ProjectStore

status_app = typer.Typer(help="Show project status")


def _find_project_dir() -> Path:
    current = Path.cwd()
    for d in [current] + list(current.parents):
        if (d / ".t2c").exists():
            return d
    console.print("[error]No project found.[/error]")
    raise typer.Exit(1)


@status_app.callback(invoke_without_command=True)
def status() -> None:
    """Show current project status."""
    project_dir = _find_project_dir()
    store = ProjectStore(project_dir)
    state = store.load_state()

    status_colors = {
        "pending": "yellow",
        "analyzing": "cyan",
        "generating_panels": "cyan",
        "partitioning": "cyan",
        "complete": "green",
        "failed": "red",
    }
    color = status_colors.get(state.status.value, "white")

    console.print()
    console.print(RichPanel(
        f"Project: [bold]{state.project_id}[/bold]\n"
        f"Status: [{color}]{state.status.value}[/{color}]\n"
        f"Created: {state.created_at.strftime('%Y-%m-%d %H:%M')}\n"
        f"Updated: {state.updated_at.strftime('%Y-%m-%d %H:%M')}\n"
        f"Source files: {len(state.source_texts)}\n"
        f"API calls: {state.cost_tracker.calls_made}\n"
        f"Total cost: ${state.cost_tracker.total_cost_usd:.4f}",
        title="Project Status",
        border_style=color,
    ))

    # Show intermediate results
    table = Table(title="Pipeline Artifacts", show_header=True)
    table.add_column("Artifact")
    table.add_column("Count", justify="right")
    table.add_column("Status")

    scenes = store.load_scenes()
    panels = store.load_panels()
    chapters = store.load_chapters()

    table.add_row("Scenes", str(len(scenes)) if scenes else "-", "[green]Ready" if scenes else "[yellow]Pending")
    table.add_row("Panels", str(len(panels)) if panels else "-", "[green]Ready" if panels else "[yellow]Pending")
    table.add_row("Chapters", str(len(chapters)) if chapters else "-", "[green]Ready" if chapters else "[yellow]Pending")

    console.print(table)

    # Resume info
    cp_mgr = CheckpointManager(store)
    resume_info = cp_mgr.get_resume_info(state)
    if resume_info.get("can_resume"):
        console.print()
        console.print(f"[info]Can resume from: {resume_info['stage']}[/info]")
        if resume_info.get("error"):
            console.print(f"[warning]Last error: {resume_info['error']}[/warning]")
        console.print("[info]Run `t2c process --resume` to continue.[/info]")
    console.print()
