"""Menu capacity tracking and management service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    CapacityStatus,
    MenuCapacity,
    Recipe,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.capacity_service")


def _get_or_create_capacity(
    session: Session,
    recipe_id: int,
    menu_week: str,
) -> MenuCapacity:
    """Retrieve existing MenuCapacity row or create a new one."""
    stmt = select(MenuCapacity).where(
        MenuCapacity.recipe_id == recipe_id,
        MenuCapacity.menu_week == menu_week,
    )
    capacity = session.execute(stmt).scalars().first()
    if capacity is None:
        capacity = MenuCapacity(
            recipe_id=recipe_id,
            menu_week=menu_week,
            max_quantity_available=None,
            quantity_sold=0,
            quantity_remaining=None,
            sold_out_status=False,
            capacity_status=CapacityStatus.OPEN,
        )
        session.add(capacity)
        session.flush()
    return capacity


def _update_derived_fields(capacity: MenuCapacity, settings) -> None:
    """Recalculate remaining/status after any mutation."""
    max_qty = capacity.max_quantity_available
    sold = capacity.quantity_sold or 0

    if max_qty is not None:
        remaining = max(0, max_qty - sold)
        capacity.quantity_remaining = remaining

        if remaining == 0:
            capacity.capacity_status = CapacityStatus.SOLD_OUT
            capacity.sold_out_status = True
        elif max_qty > 0 and (sold / max_qty) >= settings.capacity_warning_threshold:
            capacity.capacity_status = CapacityStatus.NEAR_LIMIT
            capacity.sold_out_status = False
        else:
            if capacity.capacity_status not in (CapacityStatus.PAUSED, CapacityStatus.CLOSED):
                capacity.capacity_status = CapacityStatus.OPEN
            capacity.sold_out_status = False
    else:
        # No limit set — always open
        capacity.quantity_remaining = None
        if capacity.capacity_status not in (CapacityStatus.PAUSED, CapacityStatus.CLOSED):
            capacity.capacity_status = CapacityStatus.OPEN
        capacity.sold_out_status = False


def check_capacity(
    session: Session,
    recipe_id: int,
    menu_week: str,
    additional_quantity: int = 1,
) -> dict:
    """Check whether capacity exists to accept more orders.

    Returns:
        {
            "status": "ok" | "warning" | "sold_out" | "paused",
            "remaining": int | None,
            "warning": str | None,
        }
    """
    settings = get_settings()
    capacity = _get_or_create_capacity(session, recipe_id, menu_week)
    _update_derived_fields(capacity, settings)
    session.flush()

    status_val = capacity.capacity_status
    remaining = capacity.quantity_remaining

    if status_val == CapacityStatus.PAUSED:
        return {
            "status": "paused",
            "remaining": remaining,
            "warning": capacity.reason or "This item is temporarily paused.",
        }

    if status_val == CapacityStatus.CLOSED:
        return {
            "status": "sold_out",
            "remaining": 0,
            "warning": "This item is closed.",
        }

    if status_val == CapacityStatus.SOLD_OUT:
        return {
            "status": "sold_out",
            "remaining": 0,
            "warning": "This item is sold out for the week.",
        }

    if remaining is not None and additional_quantity > remaining:
        return {
            "status": "sold_out",
            "remaining": remaining,
            "warning": f"Only {remaining} remaining; requested {additional_quantity}.",
        }

    if status_val == CapacityStatus.NEAR_LIMIT:
        return {
            "status": "warning",
            "remaining": remaining,
            "warning": f"Near capacity — only {remaining} remaining.",
        }

    return {
        "status": "ok",
        "remaining": remaining,
        "warning": None,
    }


def update_capacity(
    session: Session,
    recipe_id: int,
    menu_week: str,
    quantity_sold_delta: int,
) -> MenuCapacity:
    """Add quantity_sold_delta to quantity_sold and recalculate status."""
    settings = get_settings()
    capacity = _get_or_create_capacity(session, recipe_id, menu_week)
    capacity.quantity_sold = (capacity.quantity_sold or 0) + quantity_sold_delta
    _update_derived_fields(capacity, settings)
    session.flush()
    logger.info(
        "update_capacity: recipe=%s week=%s sold=%s remaining=%s status=%s",
        recipe_id,
        menu_week,
        capacity.quantity_sold,
        capacity.quantity_remaining,
        capacity.capacity_status,
    )
    return capacity


def get_capacity_summary(
    session: Session,
    menu_week: str,
) -> list[dict]:
    """Return capacity summary for all recipes in a given menu week."""
    settings = get_settings()
    stmt = select(MenuCapacity).where(MenuCapacity.menu_week == menu_week)
    records = list(session.execute(stmt).scalars().all())

    result = []
    for cap in records:
        _update_derived_fields(cap, settings)
        recipe: Optional[Recipe] = session.get(Recipe, cap.recipe_id) if cap.recipe_id else None
        result.append({
            "capacity_id": cap.capacity_id,
            "recipe_id": cap.recipe_id,
            "recipe_name": recipe.meal_name if recipe else None,
            "menu_week": cap.menu_week,
            "max_quantity_available": cap.max_quantity_available,
            "quantity_sold": cap.quantity_sold,
            "quantity_remaining": cap.quantity_remaining,
            "capacity_status": cap.capacity_status,
            "sold_out_status": cap.sold_out_status,
        })
    session.flush()
    return result


def emergency_pause(
    session: Session,
    recipe_id: int,
    menu_week: str,
    reason: str,
) -> MenuCapacity:
    """Immediately pause a menu item, preventing new orders."""
    capacity = _get_or_create_capacity(session, recipe_id, menu_week)
    capacity.capacity_status = CapacityStatus.PAUSED
    capacity.sold_out_status = False
    capacity.reason = reason
    session.flush()
    logger.warning(
        "emergency_pause: recipe=%s week=%s paused — %s",
        recipe_id,
        menu_week,
        reason,
    )
    return capacity
