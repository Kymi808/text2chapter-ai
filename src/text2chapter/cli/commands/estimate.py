"""t2c estimate — show cost and token estimation."""

from __future__ import annotations

import os
from pathlib import Path

import typer
from rich.table import Table

from text2chapter.ai.token_counter import format_cost, format_tokens
from text2chapter.cli.console import console
from text2chapter.config.settings import Settings
from text2chapter.storage.project_store import ProjectStore

estimate_app = typer.Typer(help="Estimate processing cost")


def _find_project_dir() -> Path:
    current = Path.cwd()
    for d in [current] + list(current.parents):
        if (d / ".t2c").exists():
            return d
    console.print("[error]No project found.[/error]")
    raise typer.Exit(1)


@estimate_app.callback(invoke_without_command=True)
def estimate() -> None:
    """Estimate token usage and cost before processing."""
    project_dir = _find_project_dir()
    settings = Settings.load(project_dir)
    store = ProjectStore(project_dir)

    source_text = store.load_all_source_text()
    if not source_text.strip():
        console.print("[error]No source text found. Run `t2c ingest text <file>` first.[/error]")
        raise typer.Exit(1)

    api_key = settings.anthropic_api_key.get_secret_value() or os.environ.get("ANTHROPIC_API_KEY", "dummy")

    from text2chapter.ai.claude import ClaudeProvider
    from text2chapter.pipeline.orchestrator import PipelineOrchestrator

    provider = ClaudeProvider(api_key=api_key, model=settings.claude_model_analysis)
    orchestrator = PipelineOrchestrator(store=store, provider=provider)

    estimates = orchestrator.estimate_total_cost()

    # Display
    console.print()
    table = Table(title="Cost Estimate", show_header=True)
    table.add_column("Stage", style="stage")
    table.add_column("Input Tokens", justify="right")
    table.add_column("Output Tokens", justify="right")
    table.add_column("Est. Cost", justify="right", style="cost")

    for stage_est in estimates["stages"]:
        table.add_row(
            stage_est["stage"],
            format_tokens(stage_est["estimated_input_tokens"]),
            format_tokens(stage_est["estimated_output_tokens"]),
            format_cost(stage_est["estimated_cost_usd"]),
        )

    table.add_section()
    table.add_row(
        "TOTAL",
        format_tokens(estimates["total_input_tokens"]),
        format_tokens(estimates["total_output_tokens"]),
        format_cost(estimates["total_cost_usd"]),
        style="bold",
    )
    console.print(table)

    console.print()
    console.print(f"  Source text: {estimates['text_length']:,} characters (~{estimates['estimated_tokens']:,} tokens)")
    console.print(f"  Model: {settings.claude_model_analysis}")
    console.print(f"  Budget: {format_cost(settings.max_budget_usd)}")
    console.print()
