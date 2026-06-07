"""Database backup service."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import Backup, BackupStatus
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.backup_service")


def _get_db_path() -> Path:
    """Derive the SQLite file path from settings."""
    from loaded_plate_ops.app.db.database import _get_engine
    settings = get_settings()
    db_url = settings.database_url
    if db_url.startswith("sqlite:///"):
        return Path(db_url.replace("sqlite:///", ""))
    # Fallback: try engine URL
    engine = _get_engine()
    url_str = str(engine.url)
    if url_str.startswith("sqlite:///"):
        return Path(url_str.replace("sqlite:///", ""))
    raise RuntimeError(f"Cannot derive SQLite path from database URL: {db_url}")


def create_backup(
    session: Session,
    backup_type: str = "manual",
    created_by: str = "owner",
    include_exports: bool = False,
) -> Backup:
    """Copy the SQLite .db file to data/backups/ and record the Backup row.

    Sets status=FAILED and raises if the copy fails.
    """
    settings = get_settings()
    backup_dir: Path = settings.backup_dir
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"loaded_plate_{backup_type}_{timestamp}.db"
    backup_path = backup_dir / backup_filename

    # Create the Backup row in IN_PROGRESS state first
    backup_record = Backup(
        backup_type=backup_type,
        backup_status=BackupStatus.IN_PROGRESS,
        backup_file_path=str(backup_path),
        included_database=True,
        included_exports=include_exports,
        created_by=created_by,
    )
    session.add(backup_record)
    session.flush()

    try:
        db_path = _get_db_path()
        if not db_path.exists():
            raise FileNotFoundError(f"Database file not found: {db_path}")

        shutil.copy2(str(db_path), str(backup_path))

        file_size = backup_path.stat().st_size
        backup_record.backup_status = BackupStatus.SUCCESS
        backup_record.file_size = file_size
        session.flush()

        logger.info(
            "create_backup: backup created at %s (%.1f KB)",
            backup_path,
            file_size / 1024,
        )
        return backup_record

    except Exception as exc:
        backup_record.backup_status = BackupStatus.FAILED
        backup_record.error_message = str(exc)
        session.flush()
        logger.error("create_backup: FAILED — %s", exc)
        raise


def list_backups(session: Session) -> list[Backup]:
    """Return all backup records, newest first."""
    stmt = select(Backup).order_by(Backup.backup_id.desc())
    return list(session.execute(stmt).scalars().all())


def get_latest_backup(session: Session) -> Optional[Backup]:
    """Return the most recent successful backup, or None."""
    stmt = (
        select(Backup)
        .where(Backup.backup_status == BackupStatus.SUCCESS)
        .order_by(Backup.backup_id.desc())
        .limit(1)
    )
    return session.execute(stmt).scalars().first()
