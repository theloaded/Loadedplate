"""Payment lifecycle management service."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    Payment,
    PaymentStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.payment_service")

_OVERDUE_DAYS = 3  # Orders unpaid after this many days are considered overdue.


def create_payment_record(
    session: Session,
    order_id: int,
    amount_due: float,
    payment_type: Optional[str] = None,
) -> Payment:
    """Create a new Payment record linked to an order.

    Does not mark the order as paid — that happens when mark_paid() is called.
    """
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    payment = Payment(
        order_id=order_id,
        payment_status=PaymentStatus.UNPAID,
        payment_type=payment_type or order.payment_type,
        amount_due=amount_due,
    )
    session.add(payment)
    session.commit()
    session.refresh(payment)
    logger.info(
        "create_payment_record: payment %s created for order %s (amount_due=%.2f)",
        payment.payment_id,
        order_id,
        amount_due,
    )
    return payment


def mark_paid(
    session: Session,
    payment_id: int,
    amount_paid: float,
    confirmation_source: str,
    confirmation_date: Optional[date] = None,
    approved_by: str = "owner",
) -> Payment:
    """Record a payment as paid and update the parent order's payment_status.

    Requires safe_mode=False because updating a payment is an irreversible
    financial write.
    """
    settings = get_settings()
    settings.assert_not_safe_mode("mark_paid")

    payment = session.get(Payment, payment_id)
    if payment is None:
        raise ValueError(f"Payment {payment_id} not found")

    payment.payment_status = PaymentStatus.PAID
    payment.amount_paid = amount_paid
    payment.confirmation_source = confirmation_source
    payment.confirmation_date = confirmation_date or date.today()
    payment.notes = (
        f"{payment.notes}\nApproved by {approved_by} at {datetime.utcnow().isoformat()}"
        if payment.notes
        else f"Approved by {approved_by} at {datetime.utcnow().isoformat()}"
    )

    # Propagate payment status to the parent order.
    order = session.get(Order, payment.order_id)
    if order is not None:
        order.payment_status = PaymentStatus.PAID

    session.commit()
    session.refresh(payment)
    logger.info(
        "mark_paid: payment %s marked PAID (%.2f) for order %s",
        payment_id,
        amount_paid,
        payment.order_id,
    )
    return payment


def get_overdue_payments(session: Session) -> list[Payment]:
    """Return all unpaid payments whose orders were created more than 3 days ago."""
    cutoff = datetime.utcnow() - timedelta(days=_OVERDUE_DAYS)
    stmt = (
        select(Payment)
        .join(Order, Payment.order_id == Order.order_id)
        .where(Payment.payment_status == PaymentStatus.UNPAID)
        .where(Order.created_at <= cutoff)
    )
    return list(session.scalars(stmt).all())


def generate_payment_link_message(order: Order, customer: Customer) -> str:
    """Return a draft payment-request message string.

    Does NOT send anything — the caller is responsible for review and dispatch.
    """
    total = order.order_total or 0.0
    payment_link = order.payment_link or "[payment link not set]"
    customer_name = customer.name.split()[0] if customer.name else "there"

    lines = [
        f"Hi {customer_name},",
        "",
        "Thank you for your order with The Loaded Plate!",
        "",
        f"Your order total is ${total:.2f}.",
        f"Please use the following link to complete your payment:",
        "",
        f"  {payment_link}",
        "",
        "If you have any questions, feel free to reply to this message.",
        "",
        "Thank you,",
        "The Loaded Plate Team",
    ]
    return "\n".join(lines)
