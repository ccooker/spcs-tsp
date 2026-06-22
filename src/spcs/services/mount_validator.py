"""Mount validation for document subfolders at startup (INFR-03)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from spcs.config.settings import Settings

PLACEHOLDER_FILENAME = "FileNotExist.txt"


class ScanDepth(str, Enum):
    """How files are counted within a document subfolder."""

    RECURSIVE = "recursive"
    FLAT = "flat"


@dataclass(frozen=True)
class FolderConfig:
    """One required document subfolder and its scan depth."""

    name: str
    scan_depth: ScanDepth


DEFAULT_FOLDERS: tuple[FolderConfig, ...] = (
    FolderConfig("Picture", ScanDepth.RECURSIVE),
    FolderConfig("Academic", ScanDepth.FLAT),
    FolderConfig("ECA", ScanDepth.FLAT),
    FolderConfig("Reference", ScanDepth.FLAT),
    FolderConfig("Testimonial", ScanDepth.FLAT),
    FolderConfig("Transcript", ScanDepth.FLAT),
)


@dataclass
class MountValidationResult:
    """Outcome of mount validation with per-folder counts."""

    success: bool
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    per_folder_counts: dict[str, int] = field(default_factory=dict)


class MountValidationError(Exception):
    """Raised when mount validation fails fatally."""

    def __init__(self, result: MountValidationResult) -> None:
        self.result = result
        message = "; ".join(result.errors) or "mount validation failed"
        super().__init__(message)


class MountValidator:
    """Validate DATA_ROOT layout before startup or scan commands (D-01–D-05)."""

    def __init__(
        self,
        data_root: Path | Settings,
        folders: tuple[FolderConfig, ...] | list[FolderConfig] | None = None,
    ) -> None:
        if isinstance(data_root, Settings):
            self.data_root = Path(data_root.data_root)
        else:
            self.data_root = Path(data_root)
        self.folders = tuple(folders) if folders is not None else DEFAULT_FOLDERS

    def validate(self) -> MountValidationResult:
        """Run mount validation and return structured result."""
        warnings: list[str] = []
        errors: list[str] = []
        per_folder_counts: dict[str, int] = {}

        if not self.data_root.exists():
            errors.append(f"DATA_ROOT does not exist: {self.data_root}")
            return MountValidationResult(False, warnings, errors, per_folder_counts)

        if not self.data_root.is_dir():
            errors.append(f"DATA_ROOT is not a directory: {self.data_root}")
            return MountValidationResult(False, warnings, errors, per_folder_counts)

        try:
            next(self.data_root.iterdir())
        except OSError as exc:
            errors.append(f"DATA_ROOT is not readable: {exc}")
            return MountValidationResult(False, warnings, errors, per_folder_counts)

        for folder in self.folders:
            folder_path = self.data_root / folder.name
            if not folder_path.exists() or not folder_path.is_dir():
                errors.append(f"Missing required subfolder: {folder.name}")
                continue

            counted_files = _count_files(folder_path, folder.scan_depth)
            real_files = [path for path in counted_files if path.name != PLACEHOLDER_FILENAME]
            per_folder_counts[folder.name] = len(real_files)

            if len(real_files) == 0:
                warnings.append(f"Subfolder '{folder.name}' is empty (zero files at scan depth)")

            if any(path.name == PLACEHOLDER_FILENAME for path in counted_files):
                warnings.append(
                    f"Subfolder '{folder.name}' contains placeholder {PLACEHOLDER_FILENAME}"
                )

        success = len(errors) == 0
        return MountValidationResult(success, warnings, errors, per_folder_counts)

    def validate_or_raise(self) -> MountValidationResult:
        """Validate and raise MountValidationError on fatal failure."""
        result = self.validate()
        if not result.success:
            raise MountValidationError(result)
        return result


def _count_files(folder_path: Path, scan_depth: ScanDepth) -> list[Path]:
    """Return file paths counted for empty/placeholder checks per D-03."""
    if scan_depth is ScanDepth.RECURSIVE:
        return [path for path in folder_path.rglob("*") if path.is_file()]

    return [path for path in folder_path.iterdir() if path.is_file()]
