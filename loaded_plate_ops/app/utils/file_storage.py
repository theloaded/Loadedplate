"""Local file storage helpers for photos, exports, and backups."""

from __future__ import annotations

import shutil
import uuid
from datetime import datetime
from pathlib import Path

_BASE = Path("data")
PHOTO_DIR = _BASE / "photos"
LABEL_DIR = _BASE / "labels"
EXPORT_DIR = _BASE / "exports"
BACKUP_DIR = _BASE / "backups"

for _d in (PHOTO_DIR, LABEL_DIR, EXPORT_DIR, BACKUP_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def store_photo(src: str | Path, category: str, stem: str | None = None) -> Path:
    """Copy *src* into the photos directory under *category/*, return new path."""
    src = Path(src)
    suffix = src.suffix or ".jpg"
    name = f"{stem or uuid.uuid4().hex}_{datetime.now().strftime('%Y%m%d%H%M%S')}{suffix}"
    dest = PHOTO_DIR / category / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest


def label_export_path(delivery_date: str, label_type: str, ext: str = "pdf") -> Path:
    """Return a path for a label batch export file."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"labels_{label_type}_{delivery_date}_{ts}.{ext}"
    return LABEL_DIR / name


def export_path(prefix: str, ext: str = "csv") -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return EXPORT_DIR / f"{prefix}_{ts}.{ext}"


def backup_path(suffix: str = "db") -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return BACKUP_DIR / f"loaded_plate_backup_{ts}.{suffix}"


def safe_file_size(path: str | Path) -> int:
    """Return file size in bytes, 0 if file doesn't exist."""
    try:
        return Path(path).stat().st_size
    except FileNotFoundError:
        return 0
