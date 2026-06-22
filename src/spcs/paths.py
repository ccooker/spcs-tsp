"""Path resolution utilities for student documents."""

from pathlib import Path


def resolve_document_path(data_root: Path, relative_path: str) -> Path:
    """Resolve a stored document path under DATA_ROOT.

    ``relative_path`` is stored without a ``Student/`` prefix (D-15), e.g.
    ``Picture/110018.JPG``. Joins ``data_root`` with ``relative_path`` and
    rejects paths that escape ``data_root`` after resolution.
    """
    root = data_root.resolve()
    full = (root / relative_path).resolve()
    if not full.is_relative_to(root):
        raise ValueError("Path escapes DATA_ROOT")
    return full
