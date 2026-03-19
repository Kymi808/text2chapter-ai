"""Main CLI application — t2c command."""

from __future__ import annotations

import typer

from text2chapter.cli.commands.init_project import init_app
from text2chapter.cli.commands.ingest import ingest_app
from text2chapter.cli.commands.process import process_app
from text2chapter.cli.commands.estimate import estimate_app
from text2chapter.cli.commands.status import status_app
from text2chapter.cli.commands.export_cmd import export_app

app = typer.Typer(
    name="t2c",
    help="text2chapter — Convert novels into manhwa-style chapter breakdowns",
    no_args_is_help=True,
)

app.add_typer(init_app, name="init")
app.add_typer(ingest_app, name="ingest")
app.add_typer(process_app, name="process")
app.add_typer(estimate_app, name="estimate")
app.add_typer(status_app, name="status")
app.add_typer(export_app, name="export")


if __name__ == "__main__":
    app()
