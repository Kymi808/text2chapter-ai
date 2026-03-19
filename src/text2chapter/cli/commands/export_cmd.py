"""t2c export — export chapters to various formats."""

from __future__ import annotations

from pathlib import Path

import typer

from text2chapter.cli.console import console
from text2chapter.storage.project_store import ProjectStore

export_app = typer.Typer(help="Export chapters to various formats")


def _find_project_dir() -> Path:
    current = Path.cwd()
    for d in [current] + list(current.parents):
        if (d / ".t2c").exists():
            return d
    console.print("[error]No project found.[/error]")
    raise typer.Exit(1)


@export_app.callback(invoke_without_command=True)
def export(
    format: str = typer.Option("markdown", "--format", "-f", help="Export format: markdown, json, pdf"),
    output: Path = typer.Option(None, "--output", "-o", help="Output directory"),
    chapters: str = typer.Option(None, "--chapters", "-c", help="Chapter range, e.g. '1-5' or '3'"),
) -> None:
    """Export processed chapters."""
    project_dir = _find_project_dir()
    store = ProjectStore(project_dir)

    chapter_list = store.load_chapters()
    if not chapter_list:
        console.print("[error]No chapters found. Run `t2c process` first.[/error]")
        raise typer.Exit(1)

    metadata = store.load_metadata()

    # Filter chapters if range specified
    if chapters:
        if "-" in chapters:
            start, end = chapters.split("-")
            chapter_list = [c for c in chapter_list if int(start) <= c.number <= int(end)]
        else:
            num = int(chapters)
            chapter_list = [c for c in chapter_list if c.number == num]

    output_dir = output or store.output_dir
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if format == "markdown":
        from text2chapter.export.markdown_export import MarkdownExporter
        exporter = MarkdownExporter()
    elif format == "json":
        from text2chapter.export.json_export import JSONExporter
        exporter = JSONExporter()
    elif format == "pdf":
        from text2chapter.export.pdf_export import PDFExporter
        exporter = PDFExporter()
    else:
        console.print(f"[error]Unknown format: {format}. Use markdown, json, or pdf.[/error]")
        raise typer.Exit(1)

    output_file = exporter.export(chapter_list, metadata, output_dir)

    console.print(f"[success]Exported {len(chapter_list)} chapters to:[/success]")
    console.print(f"  {output_file}")
