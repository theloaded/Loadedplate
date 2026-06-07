"""Tests for mileage_service."""
import os
import tempfile
import pytest
from datetime import date

from loaded_plate_ops.app.db.models import (
    DeliveryRoute,
    MileageEntry,
    MileageStatus,
    RouteStatus,
    RouteType,
    ApprovalStatus,
)
from loaded_plate_ops.app.services.mileage_service import (
    create_mileage_from_route,
    confirm_mileage,
    export_mileage_to_csv,
)

TRIP_DATE = date(2026, 6, 10)


def _make_route(session, estimated_miles=20.0):
    route = DeliveryRoute(
        route_date=TRIP_DATE,
        route_type=RouteType.DELIVERY.value,
        driver_name="Test Driver",
        route_status=RouteStatus.APPROVED.value,
        approval_status=ApprovalStatus.APPROVED.value,
        estimated_miles=estimated_miles,
        start_location="Home Base",
        end_location="Home Base",
    )
    session.add(route)
    session.flush()
    return route


def test_create_mileage_from_route(session):
    """Creates a PROPOSED MileageEntry from a route's estimated_miles."""
    route = _make_route(session, estimated_miles=25.0)
    entry = create_mileage_from_route(session, route.route_id)

    assert entry.mileage_id is not None
    assert entry.confirmation_status == MileageStatus.PROPOSED
    assert entry.estimated_miles == 25.0
    assert entry.route_id == route.route_id
    # Estimated deduction: 25 * 0.67 = 16.75 (IRS default rate)
    assert entry.estimated_deduction_value is not None
    assert entry.estimated_deduction_value > 0


def test_confirm_mileage(session):
    """confirm_mileage moves entry to CONFIRMED and calculates deduction value."""
    route = _make_route(session, estimated_miles=20.0)
    entry = create_mileage_from_route(session, route.route_id)

    confirmed = confirm_mileage(
        session,
        mileage_id=entry.mileage_id,
        actual_miles=22.5,
        approved_by="owner",
    )
    assert confirmed.confirmation_status == MileageStatus.CONFIRMED
    assert confirmed.actual_miles == 22.5
    assert confirmed.confirmed_deduction_value is not None
    # At $0.67/mile: 22.5 * 0.67 = 15.075 rounded to 15.08
    assert confirmed.confirmed_deduction_value == pytest.approx(22.5 * 0.67, rel=0.01)


def test_export_mileage_csv(session):
    """CSV file is created with mileage data."""
    route = _make_route(session, estimated_miles=15.0)
    entry = create_mileage_from_route(session, route.route_id)
    # Confirm it so we can export CONFIRMED entries
    confirm_mileage(session, entry.mileage_id, actual_miles=15.0)

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        tmp_path = f.name

    try:
        result_path = export_mileage_to_csv(session, tmp_path, status="CONFIRMED")
        assert result_path == tmp_path
        assert os.path.exists(tmp_path)
        with open(tmp_path) as f:
            content = f.read()
        assert "mileage_id" in content
        assert str(entry.mileage_id) in content
    finally:
        os.unlink(tmp_path)
