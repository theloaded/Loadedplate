"""Mileage entry management service."""

from __future__ import annotations

import csv
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    DeliveryRoute,
    MileageEntry,
    MileageSource,
    MileageStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.mileage_service")


def create_mileage_from_route(session: Session, route_id: int) -> MileageEntry:
    """Create a PROPOSED MileageEntry from a route's estimated_miles."""
    route: Optional[DeliveryRoute] = session.get(DeliveryRoute, route_id)
    if route is None:
        raise ValueError(f"DeliveryRoute {route_id} not found")

    settings = get_settings()
    estimated_miles = route.estimated_miles or 0.0
    estimated_deduction = round(estimated_miles * settings.irs_mileage_rate, 2)

    entry = MileageEntry(
        route_id=route_id,
        trip_date=route.route_date,
        trip_type=route.route_type.value if hasattr(route.route_type, "value") else str(route.route_type),
        business_purpose=f"Delivery route {route_id} on {route.route_date}",
        driver_name=route.driver_name,
        vehicle_name=route.vehicle_name,
        starting_location=route.start_location,
        ending_location=route.end_location,
        estimated_miles=estimated_miles,
        mileage_source=MileageSource.ROUTE_API,
        mileage_rate=settings.irs_mileage_rate,
        estimated_deduction_value=estimated_deduction,
        confirmation_status=MileageStatus.PROPOSED,
        reimbursable_or_tax_tracking="tax_tracking",
    )
    session.add(entry)
    session.flush()
    logger.info(
        "create_mileage_from_route: created mileage entry %s for route %s "
        "(%.2f miles, $%.2f estimated deduction)",
        entry.mileage_id,
        route_id,
        estimated_miles,
        estimated_deduction,
    )
    return entry


def confirm_mileage(
    session: Session,
    mileage_id: int,
    actual_miles: float,
    odometer_start: Optional[float] = None,
    odometer_end: Optional[float] = None,
    approved_by: str = "owner",
) -> MileageEntry:
    """Confirm a mileage entry with actual miles and calculate deduction."""
    entry: Optional[MileageEntry] = session.get(MileageEntry, mileage_id)
    if entry is None:
        raise ValueError(f"MileageEntry {mileage_id} not found")

    settings = get_settings()
    rate = settings.irs_mileage_rate
    confirmed_deduction = round(actual_miles * rate, 2)

    # If odometer values are provided, prefer derived mileage
    if odometer_start is not None and odometer_end is not None:
        derived = odometer_end - odometer_start
        if derived > 0:
            actual_miles = derived
            confirmed_deduction = round(actual_miles * rate, 2)
        entry.odometer_start = odometer_start
        entry.odometer_end = odometer_end
        entry.mileage_source = MileageSource.ODOMETER

    entry.actual_miles = actual_miles
    entry.mileage_rate = rate
    entry.confirmed_deduction_value = confirmed_deduction
    entry.confirmation_status = MileageStatus.CONFIRMED
    entry.notes = (entry.notes or "") + f" | Confirmed by {approved_by}"
    session.flush()
    logger.info(
        "confirm_mileage: entry %s confirmed — %.2f miles, $%.2f deduction",
        mileage_id,
        actual_miles,
        confirmed_deduction,
    )
    return entry


def get_mileage_entries(
    session: Session,
    status_filter: Optional[str] = None,
) -> list[MileageEntry]:
    """Return mileage entries, optionally filtered by status."""
    stmt = select(MileageEntry)
    if status_filter is not None:
        try:
            ms = MileageStatus(status_filter)
            stmt = stmt.where(MileageEntry.confirmation_status == ms)
        except ValueError:
            logger.warning("get_mileage_entries: unknown status '%s', ignoring", status_filter)
    stmt = stmt.order_by(MileageEntry.trip_date.desc(), MileageEntry.mileage_id.desc())
    return list(session.execute(stmt).scalars().all())


def export_mileage_to_csv(
    session: Session,
    output_path: str,
    status: str = "CONFIRMED",
) -> str:
    """Export mileage entries to CSV, filtered by status. Returns the file path."""
    entries = get_mileage_entries(session, status_filter=status)

    fieldnames = [
        "mileage_id",
        "route_id",
        "trip_date",
        "trip_type",
        "business_purpose",
        "driver_name",
        "vehicle_name",
        "starting_location",
        "ending_location",
        "odometer_start",
        "odometer_end",
        "estimated_miles",
        "actual_miles",
        "mileage_source",
        "mileage_rate",
        "estimated_deduction_value",
        "confirmed_deduction_value",
        "confirmation_status",
        "notes",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for e in entries:
            writer.writerow({
                "mileage_id": e.mileage_id,
                "route_id": e.route_id,
                "trip_date": e.trip_date,
                "trip_type": e.trip_type,
                "business_purpose": e.business_purpose,
                "driver_name": e.driver_name,
                "vehicle_name": e.vehicle_name,
                "starting_location": e.starting_location,
                "ending_location": e.ending_location,
                "odometer_start": e.odometer_start,
                "odometer_end": e.odometer_end,
                "estimated_miles": e.estimated_miles,
                "actual_miles": e.actual_miles,
                "mileage_source": e.mileage_source,
                "mileage_rate": e.mileage_rate,
                "estimated_deduction_value": e.estimated_deduction_value,
                "confirmed_deduction_value": e.confirmed_deduction_value,
                "confirmation_status": e.confirmation_status,
                "notes": e.notes,
            })

    logger.info("export_mileage_to_csv: wrote %d entries to %s", len(entries), output_path)
    return output_path
