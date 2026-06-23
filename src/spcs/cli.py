"""Typer CLI for SPCS student transcript operations."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from spcs.services.student_import import ImportResult, StudentImportService

app = typer.Typer()
import_app = typer.Typer()
app.add_typer(import_app, name="import")


def _render_summary(result: ImportResult) -> None:
    table = Table(title=f"Import #{result.import_id} — {result.source_filename}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")
    for label, value in [
        ("Accepted", result.accepted),
        ("Created", result.created),
        ("Updated", result.updated),
        ("Rejected", result.rejected),
    ]:
        table.add_row(label, str(value))
    Console().print(table)

    if result.errors:
        error_table = Table(title="Row Errors")
        error_table.add_column("Row", justify="right", style="red")
        error_table.add_column("Message")
        for row_no, message in result.errors:
            error_table.add_row(str(row_no), message)
        Console().print(error_table)


@import_app.command("students")
def import_students(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    """Import student roster from a canonical-template CSV file."""
    service = StudentImportService()
    result = service.run(file)
    _render_summary(result)
    if result.rejected > 0 or result.header_error:
        raise typer.Exit(code=1)
