"""Startup orchestration: migrate, validate mount, write audit events."""

from __future__ import annotations

import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
from spcs.services.audit import log_event
from spcs.services.mount_validator import MountValidator


def run_migrations(session, cfg: Config) -> None:
    """Run Alembic upgrade head with audited success/failure (D-18/D-21)."""
    try:
        command.upgrade(cfg, "head")
        head = ScriptDirectory.from_config(cfg).get_current_head()
        log_event(session, "migration.success", {"revision": head})
    except Exception as exc:
        log_event(
            session,
            "migration.error",
            {"error_type": type(exc).__name__, "message": str(exc)},
        )
        session.commit()
        sys.exit(1)


def main() -> None:
    """Migrate database, validate mount, and record startup audit trail."""
    settings = Settings()
    session = SessionLocal()
    log_event(session, "startup.begin", {"data_root": str(settings.data_root)})

    cfg = Config(str(Path("alembic.ini")))
    run_migrations(session, cfg)

    result = MountValidator(settings).validate()
    if not result.success:
        log_event(session, "mount.error", {"errors": result.errors})
        session.commit()
        sys.exit(1)

    log_event(
        session,
        "mount.validation",
        {
            "per_folder_counts": result.per_folder_counts,
            "warnings": result.warnings,
        },
    )
    log_event(session, "startup.complete", {})


if __name__ == "__main__":
    main()
