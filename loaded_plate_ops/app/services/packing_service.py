"""Packing record management service."""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import Order, PackingRecord
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.packing_service")


def _count_sauce_cups(items) -> int:
    """Count total sauce cups needed across all order items."""
    total = 0
    for item in items:
        if item.sauce_options:
            options = [s.strip() for s in item.sauce_options.split(",") if s.strip()]
            total += len(options) * item.quantity
    return total


def create_packing_record(session: Session, order_id: int) -> PackingRecord:
    """Create (or update) a PackingRecord for the given order.

    Calculates:
      - meal_count: sum of item quantities
      - bags_needed: ceil(meal_count / 5), minimum 1
      - containers_needed: 1 per meal item (sum of quantities)
      - sauce_cups_needed: 1 per sauce option per item quantity
      - labels_needed: meal_count + 1 (packing label)
    """
    order: Optional[Order] = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    # If a packing record already exists, update it
    existing: Optional[PackingRecord] = order.packing_record

    meal_count = sum(item.quantity for item in order.order_items)
    bags_needed = max(1, math.ceil(meal_count / 5))
    containers_needed = meal_count  # 1 per meal item (quantity)
    sauce_cups_needed = _count_sauce_cups(order.order_items)
    labels_needed = meal_count + 1  # meal labels + 1 packing label

    if existing:
        existing.meal_count = meal_count
        existing.bags_needed = bags_needed
        existing.containers_needed = containers_needed
        existing.sauce_cups_needed = sauce_cups_needed
        existing.labels_needed = labels_needed
        existing.delivery_or_pickup = order.delivery_or_pickup
        session.flush()
        logger.info("create_packing_record: updated packing record for order %s", order_id)
        return existing

    record = PackingRecord(
        order_id=order_id,
        customer_id=order.customer_id,
        delivery_or_pickup=order.delivery_or_pickup,
        meal_count=meal_count,
        bags_needed=bags_needed,
        containers_needed=containers_needed,
        sauce_cups_needed=sauce_cups_needed,
        labels_needed=labels_needed,
        packing_status="PENDING",
    )
    session.add(record)
    session.flush()
    logger.info(
        "create_packing_record: created packing record for order %s "
        "(meals=%d bags=%d containers=%d sauce_cups=%d)",
        order_id,
        meal_count,
        bags_needed,
        containers_needed,
        sauce_cups_needed,
    )
    return record


def mark_packed(
    session: Session,
    packing_id: int,
    packed_by: str = "owner",
) -> PackingRecord:
    """Mark a packing record as PACKED."""
    record: Optional[PackingRecord] = session.get(PackingRecord, packing_id)
    if record is None:
        raise ValueError(f"PackingRecord {packing_id} not found")
    record.packing_status = "PACKED"
    record.packed_at = datetime.utcnow()
    record.packed_by = packed_by
    session.flush()
    logger.info("mark_packed: packing record %s marked PACKED by %s", packing_id, packed_by)
    return record


def get_packing_records(
    session: Session,
    date_filter: Optional[date] = None,
) -> list[PackingRecord]:
    """Return packing records, optionally filtered by order's delivery date."""
    stmt = select(PackingRecord)
    if date_filter is not None:
        stmt = stmt.join(PackingRecord.order).where(
            Order.requested_delivery_date == date_filter
        )
    return list(session.execute(stmt).scalars().all())


def calculate_total_supplies_needed(
    session: Session,
    order_ids: list[int],
) -> dict:
    """Return total supply counts across multiple orders.

    Returns: {bags, containers, sauce_cups, labels}
    """
    if not order_ids:
        return {"bags": 0, "containers": 0, "sauce_cups": 0, "labels": 0}

    stmt = select(PackingRecord).where(PackingRecord.order_id.in_(order_ids))
    records = list(session.execute(stmt).scalars().all())

    # For orders without an existing packing record, calculate on the fly
    found_order_ids = {r.order_id for r in records}
    missing_ids = [oid for oid in order_ids if oid not in found_order_ids]

    totals = {
        "bags": sum(r.bags_needed for r in records),
        "containers": sum(r.containers_needed for r in records),
        "sauce_cups": sum(r.sauce_cups_needed for r in records),
        "labels": sum(r.labels_needed for r in records),
    }

    for order_id in missing_ids:
        order: Optional[Order] = session.get(Order, order_id)
        if order is None:
            continue
        meal_count = sum(item.quantity for item in order.order_items)
        bags = max(1, math.ceil(meal_count / 5))
        containers = meal_count
        sauce_cups = _count_sauce_cups(order.order_items)
        labels = meal_count + 1
        totals["bags"] += bags
        totals["containers"] += containers
        totals["sauce_cups"] += sauce_cups
        totals["labels"] += labels

    logger.info(
        "calculate_total_supplies_needed: totals for %d orders: %s",
        len(order_ids),
        totals,
    )
    return totals
