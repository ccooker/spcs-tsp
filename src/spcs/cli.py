"""Typer CLI for SPCS student transcript operations."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from spcs.services.document_scan import DocumentScanService, ScanResult
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService

app = typer.Typer()
import_app = typer.Typer()
scan_app = typer.Typer()
app.add_typer(import_app, name="import")
app.add_typer(scan_app, name="scan")


def _render_summary(result: ImportResult) -> None:
    console = Console()
    console.print(f"[bold]Import run ID:[/bold] {result.import_id}")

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
    console.print(table)

    if result.header_error and result.expected_headers:
        header_table = Table(title="Header Mismatch")
        header_table.add_column("Expected", style="green")
        header_table.add_column("Actual", style="red")
        header_table.add_row(
            ", ".join(result.expected_headers),
            ", ".join(result.actual_headers),
        )
        console.print(header_table)

    if result.errors:
        error_table = Table(title="Row Errors")
        error_table.add_column("Row", justify="right", style="red")
        error_table.add_column("Message")
        for row_no, message in result.errors:
            error_table.add_row(str(row_no), message)
        console.print(error_table)

    if result.missing_file_count > 0:
        console.print(
            f"[yellow]Warning:[/yellow] {result.missing_file_count} imported student(s) "
            "have no matching files in any document folder."
        )


def _render_scan_summary(result: ScanResult) -> None:
    console = Console()
    console.print(f"[bold]Scan run ID:[/bold] {result.scan_run_id}")

    table = Table(title=f"Document Scan #{result.scan_run_id}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")
    for label, value in [
        ("Files scanned", result.files_scanned),
        ("Files linked", result.files_linked),
        ("Orphans found", result.orphans_found),
        ("Links cleared", result.links_cleared),
        ("Links updated", result.links_updated),
    ]:
        table.add_row(label, str(value))
    console.print(table)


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


@scan_app.command("documents")
def scan_documents() -> None:
    """Scan document folders and link files to student records."""
    console = Console()
    service = DocumentScanService()
    try:
        result = service.run()
    except MountValidationError as exc:
        console.print(f"[red]Mount validation failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    _render_scan_summary(result)
