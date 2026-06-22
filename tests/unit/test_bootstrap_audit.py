"""Unit tests for audit logging and bootstrap startup orchestration."""

from __future__ import annotations

import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from spcs.models.audit_log import AuditLog
from spcs.services.audit import log_event
from spcs.services.mount_validator import MountValidationResult


def test_log_event_inserts_audit_log_row_with_system_actor() -> None:
    session = MagicMock()
    before = datetime.now(UTC)

    log_event(session, "startup.begin", {"phase": 1})

    session.add.assert_called_once()
    session.commit.assert_called_once()
    record = session.add.call_args[0][0]
    assert isinstance(record, AuditLog)
    assert record.event_type == "startup.begin"
    assert record.actor == "system"
    assert record.details == {"phase": 1}
    assert record.occurred_at >= before
    assert record.occurred_at.tzinfo is not None


@patch("spcs.bootstrap.sys.exit")
@patch("spcs.bootstrap.command.upgrade")
@patch("spcs.bootstrap.SessionLocal")
@patch("spcs.bootstrap.Settings")
def test_run_migrations_success_logs_migration_success(
    mock_settings_cls: MagicMock,
    mock_session_local: MagicMock,
    mock_upgrade: MagicMock,
    mock_exit: MagicMock,
) -> None:
    from spcs.bootstrap import run_migrations

    mock_settings_cls.return_value = MagicMock(data_root=Path("/data/Student"))
    session = MagicMock()
    mock_session_local.return_value = session

    cfg = MagicMock()
    with patch("spcs.bootstrap.ScriptDirectory") as mock_script_dir:
        mock_script_dir.from_config.return_value.get_current_head.return_value = "002"
        run_migrations(session, cfg)

    mock_upgrade.assert_called_once_with(cfg, "head")
    added_records = [call.args[0] for call in session.add.call_args_list]
    migration_events = [r for r in added_records if r.event_type == "migration.success"]
    assert len(migration_events) == 1
    assert migration_events[0].details["revision"] == "002"
    mock_exit.assert_not_called()


@patch("spcs.bootstrap.sys.exit")
@patch("spcs.bootstrap.command.upgrade", side_effect=RuntimeError("migration failed"))
@patch("spcs.bootstrap.SessionLocal")
@patch("spcs.bootstrap.Settings")
def test_run_migrations_failure_logs_error_and_exits(
    mock_settings_cls: MagicMock,
    mock_session_local: MagicMock,
    mock_upgrade: MagicMock,
    mock_exit: MagicMock,
) -> None:
    from spcs.bootstrap import run_migrations

    mock_settings_cls.return_value = MagicMock(data_root=Path("/data/Student"))
    session = MagicMock()

    cfg = MagicMock()
    run_migrations(session, cfg)

    added_records = [call.args[0] for call in session.add.call_args_list]
    error_events = [r for r in added_records if r.event_type == "migration.error"]
    assert len(error_events) == 1
    assert error_events[0].details["error_type"] == "RuntimeError"
    assert "migration failed" in error_events[0].details["message"]
    session.commit.assert_called()
    mock_exit.assert_called_once_with(1)


@patch("spcs.bootstrap.sys.exit")
@patch("spcs.bootstrap.run_migrations")
@patch("spcs.bootstrap.MountValidator")
@patch("spcs.bootstrap.SessionLocal")
@patch("spcs.bootstrap.Settings")
@patch("spcs.bootstrap.Config")
def test_mount_validation_failure_logs_mount_error_and_exits(
    mock_config_cls: MagicMock,
    mock_settings_cls: MagicMock,
    mock_session_local: MagicMock,
    mock_validator_cls: MagicMock,
    mock_run_migrations: MagicMock,
    mock_exit: MagicMock,
) -> None:
    from spcs.bootstrap import main

    mock_settings_cls.return_value = MagicMock(data_root=Path("/data/Student"))
    session = MagicMock()
    mock_session_local.return_value = session
    mock_config_cls.return_value = MagicMock()

    mock_validator_cls.return_value.validate.return_value = MountValidationResult(
        success=False,
        errors=["Missing required subfolder: Academic"],
        per_folder_counts={},
    )

    main()

    added_records = [call.args[0] for call in session.add.call_args_list]
    event_types = [record.event_type for record in added_records]
    assert "startup.begin" in event_types
    assert "mount.error" in event_types
    session.commit.assert_called()
    mock_run_migrations.assert_called_once()
    mock_exit.assert_called_once_with(1)
