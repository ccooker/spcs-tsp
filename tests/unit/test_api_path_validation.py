"""Unit tests for import path validation (API-03, D-01–D-03)."""

from pathlib import Path

import pytest
from fastapi import HTTPException

import spcs.api.deps as deps
from spcs.api.deps import resolve_import_path


def test_resolve_import_path_default_students_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Omitting path resolves to students.csv under templates root (D-03)."""
    templates = tmp_path / "templates"
    templates.mkdir()
    (templates / "students.csv").write_text("student_number,full_name\n", encoding="utf-8")
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)

    result = resolve_import_path(None)

    assert result == (templates / "students.csv").resolve()
    assert result.is_file()


def test_resolve_import_path_valid_subpath(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Relative subpath under templates root resolves successfully."""
    templates = tmp_path / "templates"
    subdir = templates / "imports"
    subdir.mkdir(parents=True)
    csv_file = subdir / "batch.csv"
    csv_file.write_text("student_number,full_name\n", encoding="utf-8")
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)

    result = resolve_import_path("imports/batch.csv")

    assert result == csv_file.resolve()


def test_resolve_import_path_blocks_traversal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Traversal outside templates root raises HTTP 400 (D-02)."""
    templates = tmp_path / "templates"
    templates.mkdir()
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)

    with pytest.raises(HTTPException) as exc_info:
        resolve_import_path("../../../etc/passwd")

    assert exc_info.value.status_code == 400
    assert "templates" in exc_info.value.detail.lower()


def test_resolve_import_path_missing_file_404(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nonexistent file under templates root raises HTTP 404."""
    templates = tmp_path / "templates"
    templates.mkdir()
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)

    with pytest.raises(HTTPException) as exc_info:
        resolve_import_path("missing.csv")

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail.lower()
