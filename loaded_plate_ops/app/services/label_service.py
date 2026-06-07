"""Label generation and management service."""

from __future__ import annotations

import csv
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    Label,
    LabelStatus,
    Order,
    OrderItem,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.label_service")


def _get_initials(name: str) -> str:
    """Return uppercase initials from a full name."""
    if not name:
        return "?"
    parts = name.strip().split()
    return "".join(p[0].upper() for p in parts if p)


def _customer_display(order: Order, privacy: str) -> str:
    """Return customer name or initials depending on privacy setting."""
    name = ""
    if order.customer:
        name = order.customer.name or ""
    if not name:
        return "Unknown"
    if privacy == "initials":
        return _get_initials(name)
    return name


def generate_meal_labels(
    session: Session,
    order_id: int,
    privacy: str = "initials",
) -> list[Label]:
    """Create Label records (type=MEAL) for each order item.

    Label text includes: customer name/initials, order_id, meal_name,
    calorie_size, macro_request, sauce_options, spice_level, substitutions,
    allergen_flags, delivery day, and storage notes if configured.
    Status is DRAFT.
    """
    settings = get_settings()
    order: Optional[Order] = session.get(Order, order_id)
    if order is None:
        logger.warning("generate_meal_labels: order %s not found", order_id)
        return []

    customer_display = _customer_display(order, privacy)
    labels: list[Label] = []

    for item in order.order_items:
        # Build storage notes line
        storage_line = ""
        if settings.label_include_storage_notes and item.recipe:
            if item.recipe.storage_notes:
                storage_line = f"Storage: {item.recipe.storage_notes}"

        # Build label text
        parts = [
            f"Customer: {customer_display}",
            f"Order: #{order_id}",
            f"Meal: {item.meal_name}",
        ]
        if item.calorie_size:
            parts.append(f"Size: {item.calorie_size}")
        if item.macro_request:
            parts.append(f"Macro: {item.macro_request}")
        if item.sauce_options:
            parts.append(f"Sauce: {item.sauce_options}")
        if item.spice_level:
            parts.append(f"Spice: {item.spice_level}")
        if item.substitutions:
            parts.append(f"Subs: {item.substitutions}")
        if item.allergen_flags:
            parts.append(f"ALLERGENS: {item.allergen_flags}")
        if order.delivery_day:
            parts.append(f"Delivery Day: {order.delivery_day}")
        if storage_line:
            parts.append(storage_line)

        label_text = " | ".join(parts)

        label = Label(
            order_id=order_id,
            order_item_id=item.order_item_id,
            customer_id=order.customer_id,
            recipe_id=item.recipe_id,
            label_type="MEAL",
            label_text=label_text,
            label_size=settings.label_size,
            label_status=LabelStatus.DRAFT,
            version_number=1,
        )
        session.add(label)
        labels.append(label)

    session.flush()
    logger.info(
        "generate_meal_labels: created %d MEAL labels for order %s",
        len(labels),
        order_id,
    )
    return labels


def generate_packing_label(session: Session, order_id: int) -> Label:
    """Create a Label record (type=PACKING) for an order.

    Includes: customer name, order_id, delivery/pickup, day,
    meal count, bag count, sauce count, notes.
    """
    settings = get_settings()
    order: Optional[Order] = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    customer_name = ""
    if order.customer:
        customer_name = order.customer.name or ""

    meal_count = sum(item.quantity for item in order.order_items)
    import math
    bag_count = max(1, math.ceil(meal_count / 5))
    sauce_count = sum(
        1
        for item in order.order_items
        if item.sauce_options
        for _ in (item.sauce_options.split(",") if item.sauce_options else [])
    )

    parts = [
        f"Customer: {customer_name}",
        f"Order: #{order_id}",
        f"Type: {order.delivery_or_pickup}",
    ]
    if order.delivery_day:
        parts.append(f"Day: {order.delivery_day}")
    parts.extend([
        f"Meals: {meal_count}",
        f"Bags: {bag_count}",
        f"Sauce Cups: {sauce_count}",
    ])
    if order.customer_notes:
        parts.append(f"Notes: {order.customer_notes}")

    label_text = " | ".join(parts)

    label = Label(
        order_id=order_id,
        customer_id=order.customer_id,
        label_type="PACKING",
        label_text=label_text,
        label_size=settings.label_size,
        label_status=LabelStatus.DRAFT,
        version_number=1,
    )
    session.add(label)
    session.flush()
    logger.info("generate_packing_label: created PACKING label for order %s", order_id)
    return label


def mark_printed(
    session: Session,
    label_ids: list[int],
    printed_by: str = "owner",
) -> list[Label]:
    """Mark labels as PRINTED."""
    now = datetime.utcnow()
    updated: list[Label] = []
    for lid in label_ids:
        label: Optional[Label] = session.get(Label, lid)
        if label is None:
            logger.warning("mark_printed: label %s not found", lid)
            continue
        label.label_status = LabelStatus.PRINTED
        label.printed_at = now
        label.printed_by = printed_by
        updated.append(label)
    session.flush()
    logger.info("mark_printed: marked %d labels as PRINTED by %s", len(updated), printed_by)
    return updated


def flag_reprint(
    session: Session,
    label_ids: list[int],
    reason: str,
) -> list[Label]:
    """Flag labels as NEEDS_REPRINT."""
    updated: list[Label] = []
    for lid in label_ids:
        label: Optional[Label] = session.get(Label, lid)
        if label is None:
            logger.warning("flag_reprint: label %s not found", lid)
            continue
        label.label_status = LabelStatus.NEEDS_REPRINT
        label.reprint_reason = reason
        label.version_number = (label.version_number or 1) + 1
        updated.append(label)
    session.flush()
    logger.info("flag_reprint: flagged %d labels for reprint", len(updated))
    return updated


def get_labels_for_order(session: Session, order_id: int) -> list[Label]:
    """Return all labels associated with an order."""
    from sqlalchemy import select

    stmt = select(Label).where(Label.order_id == order_id)
    return list(session.execute(stmt).scalars().all())


def export_labels_to_csv(
    session: Session,
    label_ids: list[int],
    output_path: str,
) -> str:
    """Write label records to CSV and return the file path."""
    from sqlalchemy import select

    stmt = select(Label).where(Label.label_id.in_(label_ids))
    labels = list(session.execute(stmt).scalars().all())

    fieldnames = [
        "label_id",
        "label_type",
        "order_id",
        "order_item_id",
        "customer_id",
        "recipe_id",
        "label_text",
        "label_size",
        "label_status",
        "printed_at",
        "printed_by",
        "reprint_reason",
        "version_number",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for lbl in labels:
            writer.writerow({
                "label_id": lbl.label_id,
                "label_type": lbl.label_type,
                "order_id": lbl.order_id,
                "order_item_id": lbl.order_item_id,
                "customer_id": lbl.customer_id,
                "recipe_id": lbl.recipe_id,
                "label_text": lbl.label_text,
                "label_size": lbl.label_size,
                "label_status": lbl.label_status,
                "printed_at": lbl.printed_at,
                "printed_by": lbl.printed_by,
                "reprint_reason": lbl.reprint_reason,
                "version_number": lbl.version_number,
            })

    logger.info("export_labels_to_csv: wrote %d labels to %s", len(labels), output_path)
    return output_path


def check_labels_after_order_change(
    session: Session,
    order_id: int,
) -> list[Label]:
    """Mark NEEDS_REPRINT on labels that were printed before the order was last changed.

    Compares label.printed_at against order.updated_at. Any label that was
    printed before the order's latest update is flagged for reprint.
    """
    from sqlalchemy import select

    order: Optional[Order] = session.get(Order, order_id)
    if order is None:
        logger.warning("check_labels_after_order_change: order %s not found", order_id)
        return []

    order_updated = order.updated_at

    stmt = select(Label).where(
        Label.order_id == order_id,
        Label.label_status == LabelStatus.PRINTED,
    )
    printed_labels = list(session.execute(stmt).scalars().all())

    flagged: list[Label] = []
    for lbl in printed_labels:
        if lbl.printed_at and order_updated and lbl.printed_at < order_updated:
            lbl.label_status = LabelStatus.NEEDS_REPRINT
            lbl.reprint_reason = "Order changed after printing"
            lbl.version_number = (lbl.version_number or 1) + 1
            flagged.append(lbl)

    session.flush()
    logger.info(
        "check_labels_after_order_change: flagged %d labels for order %s",
        len(flagged),
        order_id,
    )
    return flagged
