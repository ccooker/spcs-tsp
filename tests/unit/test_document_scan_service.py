"""Unit tests for document scan filesystem walk helpers."""

from __future__ import annotations

from pathlib import Path

from spcs.services.filename_matcher import iter_scannable_files
from spcs.services.mount_validator import DEFAULT_FOLDERS, ScanDepth

FIXTURES_ROOT = Path(__file__).resolve().parent.parent / "fixtures" / "Student"

# Inline scan_depth values from migration 002 seed (alembic/versions/002_seed_document_types.py)
FOLDER_SCAN_DEPTHS: dict[str, ScanDepth] = {
    "Picture": ScanDepth.RECURSIVE,
    "Academic": ScanDepth.FLAT,
    "ECA": ScanDepth.FLAT,
    "Reference": ScanDepth.FLAT,
    "Testimonial": ScanDepth.FLAT,
    "Transcript": ScanDepth.FLAT,
}


def test_iter_scannable_files_recursive() -> None:
    """Recursive walk finds nested and flat picture files."""
    picture_dir = FIXTURES_ROOT / "Picture"
    files = list(iter_scannable_files(picture_dir, ScanDepth.RECURSIVE))
    basenames = {path.name for path in files}
    assert "011018.jpg" in basenames
    assert "011018.jpeg" in basenames
    assert len(files) == 2


def test_iter_scannable_files_flat_only() -> None:
    """Flat Academic folder returns only direct children."""
    academic_dir = FIXTURES_ROOT / "Academic"
    files = list(iter_scannable_files(academic_dir, ScanDepth.FLAT))
    basenames = {path.name for path in files}
    assert "AC001234.pdf" in basenames
    assert "AC001234 (1).pdf" in basenames
    # Case-only variant (ac001234.pdf) collapses with AC001234.pdf on case-insensitive FS.
    assert len(files) >= 2
    assert all(path.parent == academic_dir for path in files)


def test_walk_all_six_folders() -> None:
    """All six DEFAULT_FOLDERS yield at least one scannable file from fixtures."""
    for folder in DEFAULT_FOLDERS:
        folder_path = FIXTURES_ROOT / folder.name
        scan_depth = FOLDER_SCAN_DEPTHS[folder.name]
        files = list(iter_scannable_files(folder_path, scan_depth))
        assert len(files) >= 1, f"Expected files in {folder.name}"
