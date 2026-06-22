"""Unit tests for mount validation at startup (INFR-03)."""

from pathlib import Path

import pytest

from spcs.services.mount_validator import (
    DEFAULT_FOLDERS,
    MountValidationError,
    MountValidator,
)


def _create_valid_tree(root: Path) -> None:
    """Create all six subfolders with at least one real file each."""
    for folder in DEFAULT_FOLDERS:
        folder_path = root / folder.name
        folder_path.mkdir(parents=True)
        (folder_path / "sample.txt").write_text("data", encoding="utf-8")


def test_all_subfolders_with_files_succeeds(tmp_path: Path) -> None:
    _create_valid_tree(tmp_path)
    result = MountValidator(tmp_path).validate()

    assert result.success is True
    assert result.errors == []
    assert len(result.per_folder_counts) == 6
    for folder in DEFAULT_FOLDERS:
        assert result.per_folder_counts[folder.name] >= 1


def test_missing_academic_subfolder_fails(tmp_path: Path) -> None:
    for folder in DEFAULT_FOLDERS:
        if folder.name == "Academic":
            continue
        folder_path = tmp_path / folder.name
        folder_path.mkdir(parents=True)
        (folder_path / "sample.txt").write_text("data", encoding="utf-8")

    result = MountValidator(tmp_path).validate()

    assert result.success is False
    assert any("Academic" in error for error in result.errors)


def test_empty_eca_folder_warns_but_succeeds(tmp_path: Path) -> None:
    _create_valid_tree(tmp_path)
    for item in (tmp_path / "ECA").iterdir():
        if item.is_file():
            item.unlink()

    result = MountValidator(tmp_path).validate()

    assert result.success is True
    assert any("ECA" in warning and "empty" in warning.lower() for warning in result.warnings)


def test_file_not_exist_placeholder_warns(tmp_path: Path) -> None:
    _create_valid_tree(tmp_path)
    eca = tmp_path / "ECA"
    for item in eca.iterdir():
        if item.is_file():
            item.unlink()
    (eca / "FileNotExist.txt").write_text("placeholder", encoding="utf-8")

    result = MountValidator(tmp_path).validate()

    assert result.success is True
    assert any("FileNotExist.txt" in warning for warning in result.warnings)
    assert result.per_folder_counts["ECA"] == 0


def test_missing_data_root_fails(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    result = MountValidator(missing).validate()

    assert result.success is False
    assert result.errors


def test_picture_nested_files_avoid_empty_warning(tmp_path: Path) -> None:
    _create_valid_tree(tmp_path)
    picture = tmp_path / "Picture"
    for item in picture.iterdir():
        if item.is_file():
            item.unlink()
    nested = picture / "Archive" / "2024"
    nested.mkdir(parents=True)
    (nested / "photo.jpg").write_text("image", encoding="utf-8")

    result = MountValidator(tmp_path).validate()

    assert result.success is True
    assert result.per_folder_counts["Picture"] == 1
    assert not any("Picture" in warning and "empty" in warning.lower() for warning in result.warnings)


def test_academic_flat_depth_warns_when_only_nested_files(tmp_path: Path) -> None:
    _create_valid_tree(tmp_path)
    academic = tmp_path / "Academic"
    for item in academic.iterdir():
        if item.is_file():
            item.unlink()
    nested = academic / "nested"
    nested.mkdir()
    (nested / "AC123.pdf").write_text("pdf", encoding="utf-8")

    result = MountValidator(tmp_path).validate()

    assert result.success is True
    assert result.per_folder_counts["Academic"] == 0
    assert any("Academic" in warning and "empty" in warning.lower() for warning in result.warnings)


def test_validate_or_raise_raises_on_failure(tmp_path: Path) -> None:
    with pytest.raises(MountValidationError):
        MountValidator(tmp_path / "missing").validate_or_raise()
