"""Sync queue management and processing service."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    ProcessingError,
    SyncQueueItem,
    SyncStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.sync_service")

_MAX_ATTEMPTS = 3
_BASE_BACKOFF_SECONDS = 60  # base for exponential backoff


def enqueue_sync(
    session: Session,
    sync_type: str,
    source_record_type: str,
    source_record_id: str,
) -> SyncQueueItem:
    """Add a new item to the sync queue with PENDING status."""
    item = SyncQueueItem(
        sync_type=sync_type,
        source_record_type=source_record_type,
        source_record_id=str(source_record_id),
        sync_status=SyncStatus.PENDING,
        attempts=0,
    )
    session.add(item)
    session.flush()
    logger.info(
        "enqueue_sync: queued %s for %s/%s (sync_id=%s)",
        sync_type,
        source_record_type,
        source_record_id,
        item.sync_id,
    )
    return item


def process_queue(session: Session, limit: int = 10) -> list[dict]:
    """Process up to `limit` PENDING sync queue items.

    Skips items whose next_retry_at is in the future.
    After _MAX_ATTEMPTS failures, marks the item FAILED permanently.
    Uses exponential backoff: base * 2^(attempt-1) seconds.

    Returns a list of result dicts per processed item.
    """
    now = datetime.utcnow()

    stmt = (
        select(SyncQueueItem)
        .where(
            SyncQueueItem.sync_status == SyncStatus.PENDING,
        )
        .order_by(SyncQueueItem.sync_id)
        .limit(limit * 3)  # fetch extra so we can filter by next_retry_at
    )
    candidates = list(session.execute(stmt).scalars().all())

    # Filter: skip if next_retry_at is in the future
    eligible = [
        item for item in candidates
        if item.next_retry_at is None or item.next_retry_at <= now
    ][:limit]

    results: list[dict] = []

    for item in eligible:
        item.sync_status = SyncStatus.IN_PROGRESS
        item.attempts = (item.attempts or 0) + 1
        item.last_attempt_at = now
        session.flush()

        try:
            _dispatch_sync(session, item)

            item.sync_status = SyncStatus.SUCCESS
            item.error_message = None
            session.flush()

            results.append({
                "sync_id": item.sync_id,
                "sync_type": item.sync_type,
                "source_record_type": item.source_record_type,
                "source_record_id": item.source_record_id,
                "status": "success",
                "attempts": item.attempts,
                "error": None,
            })
            logger.info(
                "process_queue: sync_id=%s succeeded (%s/%s)",
                item.sync_id,
                item.source_record_type,
                item.source_record_id,
            )

        except Exception as exc:
            error_msg = str(exc)
            if item.attempts >= _MAX_ATTEMPTS:
                item.sync_status = SyncStatus.FAILED
                item.error_message = error_msg
                logger.error(
                    "process_queue: sync_id=%s permanently FAILED after %d attempts — %s",
                    item.sync_id,
                    item.attempts,
                    error_msg,
                )
            else:
                # Back to PENDING with exponential backoff
                backoff_secs = _BASE_BACKOFF_SECONDS * math.pow(2, item.attempts - 1)
                item.sync_status = SyncStatus.PENDING
                item.error_message = error_msg
                item.next_retry_at = now + timedelta(seconds=backoff_secs)
                logger.warning(
                    "process_queue: sync_id=%s failed (attempt %d/%d), retry in %.0fs — %s",
                    item.sync_id,
                    item.attempts,
                    _MAX_ATTEMPTS,
                    backoff_secs,
                    error_msg,
                )
            session.flush()

            results.append({
                "sync_id": item.sync_id,
                "sync_type": item.sync_type,
                "source_record_type": item.source_record_type,
                "source_record_id": item.source_record_id,
                "status": "failed" if item.sync_status == SyncStatus.FAILED else "retry",
                "attempts": item.attempts,
                "error": error_msg,
            })

    return results


def _dispatch_sync(session: Session, item: SyncQueueItem) -> None:
    """Dispatch a sync item to the appropriate handler.

    Currently a no-op stub that raises NotImplementedError for unknown types,
    allowing graceful failure tracking. Extend with actual handlers as integrations
    are built out.
    """
    sync_type = item.sync_type or ""

    if sync_type == "google_sheets":
        # Google Sheets sync — not yet wired; log and skip gracefully
        logger.info(
            "_dispatch_sync: google_sheets sync for %s/%s — no handler configured, skipping",
            item.source_record_type,
            item.source_record_id,
        )
        return

    if sync_type == "linear":
        # Linear sync — handled by linear_service; skip here
        logger.info(
            "_dispatch_sync: linear sync for %s/%s — delegate to linear_service",
            item.source_record_type,
            item.source_record_id,
        )
        return

    # Unknown sync type — raise so the caller records a failure
    raise NotImplementedError(f"No handler for sync_type='{sync_type}'")


def get_pending_syncs(session: Session) -> list[SyncQueueItem]:
    """Return all PENDING sync queue items."""
    stmt = (
        select(SyncQueueItem)
        .where(SyncQueueItem.sync_status == SyncStatus.PENDING)
        .order_by(SyncQueueItem.sync_id)
    )
    return list(session.execute(stmt).scalars().all())


def log_processing_error(
    session: Session,
    source: str,
    record_id: str,
    error_type: str,
    message: str,
) -> ProcessingError:
    """Record a processing error to the processing_errors table."""
    error = ProcessingError(
        source=source,
        record_id=str(record_id),
        error_type=error_type,
        message=message,
        status="OPEN",
    )
    session.add(error)
    session.flush()
    logger.error(
        "log_processing_error: source=%s record=%s type=%s — %s",
        source,
        record_id,
        error_type,
        message,
    )
    return error
