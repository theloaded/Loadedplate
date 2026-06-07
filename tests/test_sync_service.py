"""Tests for sync_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    ProcessingError,
    SyncQueueItem,
    SyncStatus,
)
from loaded_plate_ops.app.services.sync_service import (
    enqueue_sync,
    log_processing_error,
)


def test_enqueue_sync(session):
    """enqueue_sync creates a SyncQueueItem in PENDING status."""
    item = enqueue_sync(
        session,
        sync_type="google_sheets",
        source_record_type="order",
        source_record_id="42",
    )
    assert item.sync_id is not None
    assert item.sync_status == SyncStatus.PENDING
    assert item.sync_type == "google_sheets"
    assert item.source_record_type == "order"
    assert item.source_record_id == "42"
    assert item.attempts == 0


def test_log_processing_error(session):
    """log_processing_error creates a ProcessingError record."""
    error = log_processing_error(
        session,
        source="sheets_importer",
        record_id="row_5",
        error_type="ParseError",
        message="Could not parse date field",
    )
    assert error.error_id is not None
    assert error.source == "sheets_importer"
    assert error.record_id == "row_5"
    assert error.error_type == "ParseError"
    assert error.message == "Could not parse date field"
    assert error.status == "OPEN"
