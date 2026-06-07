"""Order CRUD, workflow transitions, and business logic."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    OrderChangeHistory,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger
from loaded_plate_ops.app.utils.validation import validate_order_fields

logger = get_logger("loaded_plate_ops.services.order_service")

_DEFAULT_MEAL_PRICE = 12.0


def import_order_from_dict(session: Session, data: dict) -> Order:
    """Import an order from a raw dict (e.g. from Google Sheets or website webhook).

    - Creates the customer record if one does not already exist (matched by email).
    - Deduplicates by website_order_id or google_sheet_row_id — returns the
      existing order unchanged if already present.
    - Validates fields via validate_order_fields and sets needs_review_reason
      if any flags are raised.
    """
    # ── 1. Deduplicate ───────────────────────────────────────────────────────
    website_order_id = data.get("website_order_id")
    google_sheet_row_id = data.get("google_sheet_row_id")

    existing: Order | None = None
    if website_order_id:
        existing = session.scalar(
            select(Order).where(Order.website_order_id == website_order_id)
        )
    if existing is None and google_sheet_row_id:
        existing = session.scalar(
            select(Order).where(Order.google_sheet_row_id == google_sheet_row_id)
        )
    if existing is not None:
        logger.info(
            "import_order_from_dict: duplicate detected, returning existing order %s",
            existing.order_id,
        )
        return existing

    # ── 2. Customer ──────────────────────────────────────────────────────────
    from loaded_plate_ops.app.services.customer_service import get_or_create_customer

    customer_name = data.get("customer_name") or data.get("name") or "Unknown"
    customer, created = get_or_create_customer(
        session,
        name=customer_name,
        email=data.get("email"),
        phone=data.get("phone"),
        default_delivery_address=data.get("delivery_address"),
        dietary_notes=data.get("dietary_notes"),
        allergies=data.get("allergies"),
    )
    if created:
        logger.info(
            "import_order_from_dict: created new customer '%s'", customer_name
        )

    # ── 3. Validate ──────────────────────────────────────────────────────────
    result = validate_order_fields(data)
    review_reason: str | None = result.review_summary() if result.needs_review else None

    # ── 4. Build Order ───────────────────────────────────────────────────────
    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_order_id,
        google_sheet_row_id=google_sheet_row_id,
        gmail_message_id=data.get("gmail_message_id"),
        order_date=data.get("order_date"),
        requested_delivery_date=data.get("requested_delivery_date"),
        delivery_or_pickup=str(data.get("delivery_or_pickup", "DELIVERY")).upper(),
        delivery_address=data.get("delivery_address"),
        county=data.get("county"),
        delivery_day=data.get("delivery_day"),
        order_status=OrderStatus.NEEDS_REVIEW,
        payment_status=PaymentStatus.UNPAID,
        payment_type=data.get("payment_type"),
        sales_tax_amount=data.get("sales_tax_amount"),
        order_subtotal=data.get("order_subtotal"),
        order_total=data.get("order_total"),
        customer_notes=data.get("customer_notes"),
        internal_notes=data.get("internal_notes"),
        needs_review_reason=review_reason,
    )
    session.add(order)
    session.flush()  # populate order_id before creating items

    # ── 5. Order Items ────────────────────────────────────────────────────────
    from loaded_plate_ops.app.db.models import OrderItem

    meals = data.get("meals_selected") or []
    if isinstance(meals, str):
        # Comma-separated fallback
        meals = [m.strip() for m in meals.split(",") if m.strip()]
    for meal in meals:
        if isinstance(meal, dict):
            item = OrderItem(
                order_id=order.order_id,
                meal_name=meal.get("meal_name", "Unknown Meal"),
                quantity=meal.get("quantity", 1),
                calorie_size=meal.get("calorie_size"),
                macro_request=meal.get("macro_request"),
                sauce_options=meal.get("sauce_options"),
                spice_level=meal.get("spice_level"),
                substitutions=meal.get("substitutions"),
                allergen_flags=meal.get("allergen_flags"),
                label_notes=meal.get("label_notes"),
                packing_notes=meal.get("packing_notes"),
                recipe_id=meal.get("recipe_id"),
            )
        else:
            item = OrderItem(
                order_id=order.order_id,
                meal_name=str(meal),
                quantity=1,
            )
        session.add(item)

    session.commit()
    session.refresh(order)

    logger.info(
        "import_order_from_dict: created order %s for customer %s (needs_review=%s)",
        order.order_id,
        customer.customer_id,
        bool(review_reason),
    )
    return order


def get_orders(
    session: Session,
    status: Optional[OrderStatus] = None,
    limit: int = 100,
) -> list[Order]:
    """Return orders optionally filtered by status."""
    stmt = select(Order).limit(limit)
    if status is not None:
        stmt = stmt.where(Order.order_status == status)
    stmt = stmt.order_by(Order.created_at.desc())
    return list(session.scalars(stmt).all())


def get_order(session: Session, order_id: int) -> Order | None:
    """Return a single Order by primary key or None."""
    return session.get(Order, order_id)


def approve_order(session: Session, order_id: int, approved_by: str = "owner") -> Order:
    """Move an order from NEEDS_REVIEW → APPROVED."""
    order = _require_order(session, order_id)
    old_status = order.order_status
    order.order_status = OrderStatus.APPROVED
    order.needs_review_reason = None
    _record_change(
        session,
        order,
        changed_field="order_status",
        old_value=str(old_status),
        new_value=OrderStatus.APPROVED.value,
        change_type="STATUS_TRANSITION",
        change_reason="Order approved by owner",
        changed_by=approved_by,
    )
    session.commit()
    session.refresh(order)
    logger.info("approve_order: order %s approved by %s", order_id, approved_by)
    return order


def transition_status(
    session: Session,
    order_id: int,
    new_status: OrderStatus,
    changed_by: str = "owner",
) -> Order:
    """Move an order to any new_status and record the transition in OrderChangeHistory."""
    order = _require_order(session, order_id)
    old_status = order.order_status
    order.order_status = new_status
    _record_change(
        session,
        order,
        changed_field="order_status",
        old_value=str(old_status),
        new_value=new_status.value,
        change_type="STATUS_TRANSITION",
        change_reason=f"Status changed from {old_status} to {new_status.value}",
        changed_by=changed_by,
    )
    session.commit()
    session.refresh(order)
    logger.info(
        "transition_status: order %s %s → %s by %s",
        order_id,
        old_status,
        new_status.value,
        changed_by,
    )
    return order


def lock_order(session: Session, order_id: int, reason: str) -> Order:
    """Lock an order to prevent further edits."""
    order = _require_order(session, order_id)
    order.order_locked = True
    order.locked_reason = reason
    order.locked_at = datetime.utcnow()
    _record_change(
        session,
        order,
        changed_field="order_locked",
        old_value="False",
        new_value="True",
        change_type="LOCK",
        change_reason=reason,
        changed_by="system",
    )
    session.commit()
    session.refresh(order)
    logger.info("lock_order: order %s locked — %s", order_id, reason)
    return order


def unlock_order(
    session: Session, order_id: int, reason: str, override_by: str
) -> Order:
    """Unlock a previously locked order (requires explicit override identity)."""
    order = _require_order(session, order_id)
    order.order_locked = False
    order.locked_reason = None
    order.locked_at = None
    _record_change(
        session,
        order,
        changed_field="order_locked",
        old_value="True",
        new_value="False",
        change_type="UNLOCK",
        change_reason=reason,
        changed_by=override_by,
    )
    session.commit()
    session.refresh(order)
    logger.info("unlock_order: order %s unlocked by %s — %s", order_id, override_by, reason)
    return order


def calculate_order_total(session: Session, order_id: int) -> float:
    """Return the total for an order.

    Uses actual order item quantities multiplied by the default meal price ($12)
    when no explicit price is stored on the order or items.
    """
    order = _require_order(session, order_id)
    if order.order_total is not None:
        return order.order_total

    total = sum(
        (item.quantity or 1) * _DEFAULT_MEAL_PRICE
        for item in order.order_items
    )
    return round(total, 2)


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _require_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")
    return order


def _record_change(
    session: Session,
    order: Order,
    changed_field: str,
    old_value: str | None,
    new_value: str | None,
    change_type: str,
    change_reason: str,
    changed_by: str,
) -> OrderChangeHistory:
    change = OrderChangeHistory(
        order_id=order.order_id,
        customer_id=order.customer_id,
        changed_field=changed_field,
        old_value=old_value,
        new_value=new_value,
        change_type=change_type,
        change_reason=change_reason,
        changed_by=changed_by,
        change_source="system",
    )
    session.add(change)
    return change
