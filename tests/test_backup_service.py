"""Tests for backup_service."""
import pytest
import os
import tempfile

from loaded_plate_ops.app.db.models import Backup, BackupStatus
from loaded_plate_ops.app.services.backup_service import (
    create_backup,
    list_backups,
)


def test_create_backup(session):
    """create_backup creates backup Backup record.

    Since we use in-memory SQLite, the actual file copy will fail
    (no physical .db file). We verify the record is created and the
    service handles the failure gracefully by marking FAILED.
    """
    # With sqlite:///:memory:, the db path won't resolve to an actual file,
    # so create_backup will raise after marking FAILED.
    with pytest.raises(Exception):
        create_backup(session, backup_type="test", created_by="pytest")

    # A backup record should still be in the DB (marked FAILED)
    backups = list_backups(session)
    assert len(backups) >= 1
    latest = backups[0]
    assert latest.backup_type == "test"
    assert latest.backup_status == BackupStatus.FAILED


def test_list_backups(session):
    """list_backups returns a list of backup records."""
    # Create a backup record manually
    b1 = Backup(backup_type="manual", backup_status=BackupStatus.SUCCESS.value, created_by="pytest")
    b2 = Backup(backup_type="scheduled", backup_status=BackupStatus.SUCCESS.value, created_by="system")
    session.add_all([b1, b2])
    session.flush()

    backups = list_backups(session)
    assert len(backups) >= 2
    types = {b.backup_type for b in backups}
    assert "manual" in types
    assert "scheduled" in types


def test_safe_mode_does_not_block_backup(session):
    """Backup is always allowed — it's a safety feature itself, not blocked by safe mode.

    create_backup does NOT call assert_not_safe_mode. The only failure is if the
    SQLite file does not exist, which is expected for in-memory DBs.
    """
    import inspect
    from loaded_plate_ops.app.services import backup_service

    source = inspect.getsource(backup_service.create_backup)
    assert "assert_not_safe_mode" not in source, (
        "create_backup should NOT call assert_not_safe_mode — "
        "backups are safety features and must always be allowed."
    )
