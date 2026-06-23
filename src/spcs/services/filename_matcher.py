"""Shared filename matching for document scan and import sanity checks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from spcs.services.mount_validator import (
    DEFAULT_FOLDERS,
    PLACEHOLDER_FILENAME,
    ScanDepth,
)
from spcs.services.student_number import normalize_student_number

_CANONICAL_TEMPLATES: dict[str, str] = {
    "picture": "{num}.jpg",
    "academic": "AC{num}.pdf",
    "eca": "ECA{num}.pdf",
    "reference": "R{num}.pdf",
    "testimonial": "T{num}.pdf",
    "transcript": "TR{num}.pdf",
}


@dataclass(frozen=True)
class MatchResult:
    """Outcome of matching a filename against a document type pattern."""

    student_number: str
    document_type_code: str
    source_path: Path | None = None
    relative_path: str | None = None
    document_type_id: int | None = None


class DocumentTypeLike(Protocol):
    """Minimal document type shape for student_has_matching_file."""

    code: str
    folder_name: str
    filename_pattern: str
    scan_depth: str


def compile_pattern(raw: str) -> re.Pattern[str]:
    """Compile a DB filename_pattern with case-insensitive matching (LINK-03)."""
    return re.compile(raw, re.IGNORECASE)


def match_filename(
    pattern: re.Pattern[str],
    basename: str,
    *,
    document_type_code: str | None = None,
    document_type_id: int | None = None,
    source_path: Path | None = None,
    data_root: Path | None = None,
) -> MatchResult | None:
    """Match basename against pattern; return None for non-conforming names (D-12)."""
    matched = pattern.fullmatch(basename)
    if matched is None:
        return None

    try:
        student_number = normalize_student_number(matched.group("num"))
    except ValueError:
        return None

    relative_path: str | None = None
    if source_path is not None and data_root is not None:
        relative_path = normalize_relative_path(data_root, source_path)

    return MatchResult(
        student_number=student_number,
        document_type_code=document_type_code or "",
        document_type_id=document_type_id,
        source_path=source_path,
        relative_path=relative_path,
    )


def canonical_basename(document_type_code: str, student_number: str) -> str:
    """Return expected canonical basename for duplicate tie-break (D-01/D-03)."""
    template = _CANONICAL_TEMPLATES[document_type_code]
    return template.format(num=student_number)


def normalize_relative_path(data_root: Path, file_path: Path) -> str:
    """Return DATA_ROOT-relative path with lowercase extension only (D-11)."""
    relative = file_path.relative_to(data_root).as_posix()
    stem, dot, suffix = relative.rpartition(".")
    if not dot:
        return relative
    return f"{stem}.{suffix.lower()}"


def iter_scannable_files(folder_path: Path, scan_depth: ScanDepth) -> list[Path]:
    """Walk folder at configured scan depth, skipping placeholder files."""
    if scan_depth is ScanDepth.RECURSIVE:
        files = [path for path in folder_path.rglob("*") if path.is_file()]
    else:
        files = [path for path in folder_path.iterdir() if path.is_file()]

    return [path for path in files if path.name != PLACEHOLDER_FILENAME]


def pick_canonical_match(candidates: list[Path], canonical_name: str) -> Path | None:
    """Pick the file whose basename equals canonical case-insensitively (D-01)."""
    if not candidates:
        return None

    canonical_lower = canonical_name.lower()
    matches = [path for path in candidates if path.name.lower() == canonical_lower]
    if not matches:
        return None

    for path in matches:
        if path.name == canonical_name:
            return path

    if canonical_name.lower().endswith(".jpg"):
        jpg_matches = [path for path in matches if path.suffix.lower() == ".jpg"]
        if jpg_matches:
            return sorted(jpg_matches, key=lambda item: item.name)[0]
        jpeg_matches = [path for path in matches if path.suffix.lower() == ".jpeg"]
        if jpeg_matches:
            return sorted(jpeg_matches, key=lambda item: item.name)[0]

    return sorted(matches, key=lambda item: item.name)[0]


def student_has_matching_file(
    data_root: Path,
    student_number: str,
    document_types: list[DocumentTypeLike],
) -> bool:
    """Return True when any document folder contains a matching file for the student."""
    types_by_folder = {doc_type.folder_name: doc_type for doc_type in document_types}

    for folder in DEFAULT_FOLDERS:
        doc_type = types_by_folder.get(folder.name)
        if doc_type is None:
            continue

        folder_path = data_root / folder.name
        if not folder_path.is_dir():
            continue

        scan_depth = ScanDepth(doc_type.scan_depth)
        pattern = compile_pattern(doc_type.filename_pattern)
        canonical = canonical_basename(doc_type.code, student_number)

        matching_paths: list[Path] = []
        for file_path in iter_scannable_files(folder_path, scan_depth):
            result = match_filename(
                pattern,
                file_path.name,
                document_type_code=doc_type.code,
            )
            if result is not None and result.student_number == student_number:
                matching_paths.append(file_path)

        if pick_canonical_match(matching_paths, canonical) is not None:
            return True

    return False
