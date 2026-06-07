"""Order change history and downstream impact tracking service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import Order, OrderChangeHistory
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.order_change_service")

# Fields that require specific downstream actions
_LABEL_REPRINT_FIELDS = {
    "meal_name", "calorie_size", "macro_request", "sauce_options",
    "spice_level", "substitutions", "allergen_flags",
}
_ROUTE_REVIEW_FIELDS = {"delivery_address", "county", "delivery_day", "delivery_or_pickup"}
_RECALCULATION_FIELDS = {"quantity", "order_total", "order_subtotal", "sales_tax_amount"}
_CUSTOMER_CONFIRM_FIELDS = {"requested_delivery_date", "delivery_or_pickup"}


def _determine_impacts(changed_field: str) -> dict:
    """Determine downstream impact flags for a changed field."""
    field_lower = changed_field.lower()
    return {
        "requires_label_reprint": any(f in field_lower for f in _LABEL_REPRINT_FIELDS),
        "requires_route_review": any(f in field_lower for f in _ROUTE_REVIEW_FIELDS),
        "requires_recalculation": any(f in field_lower for f in _RECALCULATION_FIELDS),
        "requires_customer_confirmation": any(
            f in field_lower for f in _CUSTOMER_CONFIRM_FIELDS
        ),
    }


def record_change(
    session: Session,
    order_id: int,
    changed_field: str,
    old_value: str,
    new_value: str,
    change_reason: str,
    changed_by: str = "owner",
    change_source: str = "dashboard",
) -> OrderChangeHistory:
    """Record a change to an order and determine downstream impacts.

    Downstream impacts:
    - label_reprint if meal/calorie/sauce/spice/sub/allergen field changed
    - route_review if address or delivery day changed
    - recalculation if quantity or financial field changed
    - customer_confirmation if delivery date or type changed
    """
    order: Optional[Order] = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    impacts = _determine_impacts(changed_field)

    change = OrderChangeHistory(
        order_id=order_id,
        customer_id=order.customer_id,
        changed_field=changed_field,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
        change_reason=change_reason,
        changed_by=changed_by,
        change_source=change_source,
        requires_recalculation=impacts["requires_recalculation"],
        requires_label_reprint=impacts["requires_label_reprint"],
        requires_route_review=impacts["requires_route_review"],
        requires_customer_confirmation=impacts["requires_customer_confirmation"],
        requires_linear_issue=False,
    )
    session.add(change)
    session.flush()

    logger.info(
        "record_change: order=%s field='%s' '%s' -> '%s' by=%s "
        "(label_reprint=%s route_review=%s recalc=%s)",
        order_id,
        changed_field,
        old_value,
        new_value,
        changed_by,
        impacts["requires_label_reprint"],
        impacts["requires_route_review"],
        impacts["requires_recalculation"],
    )
    return change


def get_order_history(
    session: Session,
    order_id: int,
) -> list[OrderChangeHistory]:
    """Return all change history records for an order, newest first."""
    stmt = (
        select(OrderChangeHistory)
        .where(OrderChangeHistory.order_id == order_id)
        .order_by(OrderChangeHistory.change_id.desc())
    )
    return list(session.execute(stmt).scalars().all())
