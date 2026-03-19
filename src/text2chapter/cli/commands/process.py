"""t2c process — run the AI pipeline."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

from text2chapter.cli.console import console
from text2chapter.config.settings import Settings
from text2chapter.storage.project_store import ProjectStore
from text2chapter.utils.logging import setup_logging

process_app = typer.Typer(help="Run the processing pipeline")


def _find_project_dir() -> Path:
    current = Path.cwd()
    for d in [current] + list(current.parents):
        if (d / ".t2c").exists():
            return d
    console.print("[error]No project found. Run `t2c init <name>` first.[/error]")
    raise typer.Exit(1)


@process_app.callback(invoke_without_command=True)
def process(
    budget: float = typer.Option(None, "--budget", "-b", help="Max budget in USD"),
    resume: bool = typer.Option(False, "--resume", "-r", help="Resume from last checkpoint"),
) -> None:
    """Run the full processing pipeline (text analysis → panels → chapters)."""
    project_dir = _find_project_dir()
    settings = Settings.load(project_dir)
    setup_logging(settings.log_level, settings.log_file)

    store = ProjectStore(project_dir)
    state = store.load_state()

    # Check prerequisites
    metadata = store.load_metadata()
    if not metadata:
        console.print("[error]No metadata found. Run `t2c ingest metadata <file>` first.[/error]")
        raise typer.Exit(1)

    source_text = store.load_all_source_text()
    if not source_text.strip():
        console.print("[error]No source text found. Run `t2c ingest text <file>` first.[/error]")
        raise typer.Exit(1)

    # Get API key
    api_key = settings.anthropic_api_key.get_secret_value()
    if not api_key:
        import os
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        console.print(
            "[error]No API key found. Set ANTHROPIC_API_KEY env var or T2C_ANTHROPIC_API_KEY.[/error]"
        )
        raise typer.Exit(1)

    from text2chapter.ai.claude import ClaudeProvider
    from text2chapter.pipeline.orchestrator import PipelineOrchestrator

    provider = ClaudeProvider(api_key=api_key, model=settings.claude_model_analysis)
    effective_budget = budget or settings.max_budget_usd

    with Progress(
        SpinnerColumn(),
        TextColumn("[stage]{task.description}[/stage]"),
        BarColumn(),
        TextColumn("[info]{task.fields[detail]}[/info]"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Initializing...", total=3, detail="")

        def on_progress(stage_name: str, current: int, total: int) -> None:
            progress.update(task, completed=current - 1, description=stage_name, detail=f"Stage {current}/{total}")

        orchestrator = PipelineOrchestrator(
            store=store,
            provider=provider,
            budget=effective_budget,
            target_panels=settings.target_panels_per_chapter,
            min_panels=settings.min_panels_per_chapter,
            max_panels=settings.max_panels_per_chapter,
            chunk_size=settings.text_chunk_size,
            chunk_overlap=settings.text_chunk_overlap,
            on_progress=on_progress,
        )

        try:
            manuscript = asyncio.run(orchestrator.run(resume=resume))
            progress.update(task, completed=3, description="Complete!", detail="")
        except KeyboardInterrupt:
            console.print("\n[warning]Pipeline interrupted. Use `t2c process --resume` to continue.[/warning]")
            raise typer.Exit(1)
        except Exception as e:
            console.print(f"\n[error]Pipeline failed: {e}[/error]")
            console.print("[info]Use `t2c process --resume` to retry from last checkpoint.[/info]")
            raise typer.Exit(1)

    # Summary
    console.print()
    console.print("[success]Processing complete![/success]")
    console.print(f"  Chapters: {len(manuscript.chapters)}")
    console.print(f"  Total panels: {manuscript.total_panels}")
    stats = manuscript.processing_stats
    if "avg_panels_per_chapter" in stats:
        console.print(f"  Avg panels/chapter: {stats['avg_panels_per_chapter']}")
    if "total_cost_usd" in stats:
        console.print(f"  Total cost: [cost]${stats['total_cost_usd']:.4f}[/cost]")
    if "api_calls" in stats:
        console.print(f"  API calls: {stats['api_calls']}")
    console.print()
    console.print("Run [info]t2c export[/info] to generate output files.")
