"""Typer CLI for SPCS student transcript operations."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from sqlalchemy.exc import SQLAlchemyError

from spcs.services.completeness import (
    ChecklistRow,
    CohortRow,
    CompletenessService,
    StudentHeader,
    StudentNotFoundError,
)
from spcs.services.document_scan import DocumentScanService, ScanAlreadyRunningError, ScanResult
from spcs.services.import_scan_workflow import ImportScanWorkflow
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService

app = typer.Typer()
import_app = typer.Typer()
scan_app = typer.Typer()
report_app = typer.Typer()
app.add_typer(import_app, name="import")
app.add_typer(scan_app, name="scan")
app.add_typer(report_app, name="report")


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
    except ScanAlreadyRunningError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    except MountValidationError as exc:
        console.print(f"[red]Mount validation failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    _render_scan_summary(result)


@app.command("import-and-scan")
def import_and_scan(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    """Import student roster from CSV, then scan all document folders."""
    console = Console()
    result = ImportScanWorkflow().run(file)

    _render_summary(result.import_result)

    if result.scan_skipped:
        raise typer.Exit(code=1)

    if result.scan_error:
        console.print(f"[red]Mount validation failed:[/red] {result.scan_error}")
        raise typer.Exit(code=1)

    assert result.scan_result is not None
    _render_scan_summary(result.scan_result)


def _render_student_checklist(header: StudentHeader, rows: list[ChecklistRow]) -> None:
    console = Console()
    console.print(f"[bold]Student:[/bold] {header.student_number}")
    console.print(f"[bold]Name:[/bold] {header.full_name or ''}")
    console.print(f"[bold]Class:[/bold] {header.class_name or ''}")
    console.print(f"[bold]Year:[/bold] {header.year or ''}")
    console.print(f"[bold]Score:[/bold] {header.score}")

    table = Table(title=f"Document Checklist — {header.student_number}")
    table.add_column("Type", style="cyan")
    table.add_column("Status")
    table.add_column("Path")
    for row in rows:
        status_style = "green" if row.status == "Present" else "red"
        table.add_row(
            row.document_type_name,
            f"[{status_style}]{row.status}[/{status_style}]",
            row.path,
        )
    console.print(table)


@report_app.command("student")
def report_student(
    student_number: Annotated[str, typer.Argument(help="Student number to report on")],
) -> None:
    """Show per-student document checklist with present paths and MISSING labels."""
    console = Console()
    service = CompletenessService()
    try:
        header, rows = service.get_checklist(student_number)
    except StudentNotFoundError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    except ValueError as exc:
        console.print(f"[red]Invalid student number:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    except SQLAlchemyError as exc:
        console.print(f"[red]Database error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    _render_student_checklist(header, rows)


def _render_cohort_report(rows: list[CohortRow]) -> None:
    console = Console()
    table = Table(title="Student Document Completeness")
    for col in (
        "student_number",
        "full_name",
        "class_name",
        "year",
        "score",
        "status",
        "missing_types",
    ):
        table.add_column(col.replace("_", " ").title())
    for row in rows:
        table.add_row(
            row.student_number,
            row.full_name or "",
            row.class_name or "",
            row.year or "",
            row.score,
            row.status,
            row.missing_types,
        )
    console.print(table)


@report_app.command("roster")
def report_roster(
    class_name: Annotated[
        str | None,
        typer.Option("--class", help="Filter by class name"),
    ] = None,
    year: Annotated[
        str | None,
        typer.Option("--year", help="Filter by year"),
    ] = None,
) -> None:
    """Show all students sorted by completeness score ascending (lowest first)."""
    console = Console()
    service = CompletenessService()
    try:
        rows = service.get_cohort(class_name, year)
    except SQLAlchemyError as exc:
        console.print(f"[red]Database error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if not rows:
        console.print("No students in roster. Run import first.")
        raise typer.Exit(code=0)

    _render_cohort_report(rows)
