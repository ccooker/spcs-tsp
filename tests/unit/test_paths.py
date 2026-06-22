"""Unit tests for INFR-04 document path resolution."""

from pathlib import Path

import pytest

from spcs.paths import resolve_document_path


def test_resolve_document_path_under_data_root(tmp_path: Path) -> None:
    """Valid relative_path resolves to a path under data_root."""
    data_root = tmp_path / "Student"
    picture_dir = data_root / "Picture"
    picture_dir.mkdir(parents=True)
    (picture_dir / "110018.JPG").touch()

    result = resolve_document_path(data_root, "Picture/110018.JPG")

    assert result == (data_root / "Picture" / "110018.JPG").resolve()
    assert str(result).startswith(str(data_root.resolve()))


def test_resolve_document_path_blocks_traversal(tmp_path: Path) -> None:
    """Traversal attempts outside data_root raise ValueError."""
    data_root = tmp_path / "Student"
    data_root.mkdir()

    with pytest.raises(ValueError, match="Path escapes DATA_ROOT"):
        resolve_document_path(data_root, "../../../etc/passwd")


def test_relative_path_has_no_student_prefix(tmp_path: Path) -> None:
    """Stored paths omit the Student/ prefix per D-15 (e.g. Picture/110018.JPG)."""
    data_root = tmp_path / "Student"
    picture_dir = data_root / "Picture"
    picture_dir.mkdir(parents=True)

    relative_path = "Picture/110018.JPG"
    assert not relative_path.startswith("Student/")

    result = resolve_document_path(data_root, relative_path)
    assert result.relative_to(data_root.resolve()).as_posix() == "Picture/110018.JPG"
