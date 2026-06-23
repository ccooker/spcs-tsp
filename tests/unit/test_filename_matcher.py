"""Unit tests for filename matcher (LINK-01, LINK-03, D-01, D-10, D-11, D-12)."""

from __future__ import annotations

from pathlib import Path

from spcs.services.filename_matcher import (
    canonical_basename,
    compile_pattern,
    match_filename,
    normalize_relative_path,
    pick_canonical_match,
)
from spcs.services.mount_validator import ScanDepth

FIXTURES_ROOT = Path(__file__).resolve().parent.parent / "fixtures" / "Student"

ACADEMIC_PATTERN = r"^AC(?P<num>\d+)\.pdf$"
PICTURE_PATTERN = r"^(?P<num>\d+)\.(?i:jpg|jpeg)$"


def test_case_insensitive_academic() -> None:
    """ac001234.pdf matches academic type with student_number 001234 (LINK-03)."""
    pattern = compile_pattern(ACADEMIC_PATTERN)
    result = match_filename(
        pattern, "ac001234.pdf", document_type_code="academic"
    )
    assert result is not None
    assert result.student_number == "001234"
    assert result.document_type_code == "academic"


def test_picture_recursive_nested() -> None:
    """Recursive Picture scan finds 011018.jpg under Archive/2024/."""
    from spcs.services.filename_matcher import iter_scannable_files

    picture_dir = FIXTURES_ROOT / "Picture"
    files = list(iter_scannable_files(picture_dir, ScanDepth.RECURSIVE))
    basenames = {path.name for path in files}
    assert "011018.jpg" in basenames
    assert "011018.jpeg" in basenames


def test_picture_accepts_jpeg() -> None:
    """011018.jpeg matches picture pattern per D-10."""
    pattern = compile_pattern(PICTURE_PATTERN)
    result = match_filename(
        pattern, "011018.jpeg", document_type_code="picture"
    )
    assert result is not None
    assert result.student_number == "011018"


def test_duplicate_canonical_tie_break() -> None:
    """AC001234.pdf wins over AC001234 (1).pdf per D-01."""
    candidates = [
        FIXTURES_ROOT / "Academic" / "AC001234 (1).pdf",
        FIXTURES_ROOT / "Academic" / "AC001234.pdf",
        FIXTURES_ROOT / "Academic" / "ac001234.pdf",
    ]
    canonical = canonical_basename("academic", "001234")
    assert canonical == "AC001234.pdf"
    winner = pick_canonical_match(candidates, canonical)
    assert winner is not None
    assert winner.name == "AC001234.pdf"


def test_normalize_relative_path_lowercase_ext() -> None:
    """Stored relative_path uses lowercase extension per D-11."""
    file_path = FIXTURES_ROOT / "Academic" / "ac001234.pdf"
    result = normalize_relative_path(FIXTURES_ROOT, file_path)
    assert result == "Academic/ac001234.pdf"


def test_near_miss_ignored() -> None:
    """Wrong-prefix filenames produce no match per D-12."""
    pattern = compile_pattern(ACADEMIC_PATTERN)
    assert (
        match_filename(pattern, "X001234.pdf", document_type_code="academic")
        is None
    )
    assert (
        match_filename(pattern, "AC001234-extra.pdf", document_type_code="academic")
        is None
    )
