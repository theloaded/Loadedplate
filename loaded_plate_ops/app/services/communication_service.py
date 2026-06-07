"""Customer communication drafting, approval, and status tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    CommunicationStatus,
    CommunicationType,
    Customer,
    CustomerCommunication,
    Order,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.communication_service")


def draft_communication(
    session: Session,
    customer_id: int,
    order_id: Optional[int],
    comm_type: CommunicationType,
    subject: str,
    body: str,
    channel: str = "email",
) -> CustomerCommunication:
    """Create a new communication record in DRAFT status.

    No message is sent at this stage — a human must approve before dispatch.
    """
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise ValueError(f"Customer {customer_id} not found")

    recipient = customer.email or customer.phone or None

    comm = CustomerCommunication(
        customer_id=customer_id,
        order_id=order_id,
        communication_type=comm_type,
        channel=channel,
        recipient=recipient,
        subject=subject,
        message_body=body,
        status=CommunicationStatus.DRAFT,
    )
    session.add(comm)
    session.commit()
    session.refresh(comm)
    logger.info(
        "draft_communication: comm %s (%s) created for customer %s",
        comm.communication_id,
        comm_type.value,
        customer_id,
    )
    return comm


def approve_communication(
    session: Session, comm_id: int, approved_by: str = "owner"
) -> CustomerCommunication:
    """Move a communication from DRAFT → APPROVED, ready to send."""
    comm = _require_comm(session, comm_id)
    comm.status = CommunicationStatus.APPROVED
    comm.approved_by = approved_by
    comm.approved_at = datetime.utcnow()
    session.commit()
    session.refresh(comm)
    logger.info(
        "approve_communication: comm %s approved by %s", comm_id, approved_by
    )
    return comm


def mark_sent(
    session: Session, comm_id: int, gmail_message_id: Optional[str] = None
) -> CustomerCommunication:
    """Record that a communication was successfully sent."""
    comm = _require_comm(session, comm_id)
    comm.status = CommunicationStatus.SENT
    comm.sent_at = datetime.utcnow()
    if gmail_message_id:
        comm.gmail_message_id = gmail_message_id
    session.commit()
    session.refresh(comm)
    logger.info("mark_sent: comm %s marked SENT", comm_id)
    return comm


def mark_failed(session: Session, comm_id: int, reason: str) -> CustomerCommunication:
    """Record that a communication failed to send."""
    comm = _require_comm(session, comm_id)
    comm.status = CommunicationStatus.FAILED
    comm.failure_reason = reason
    session.commit()
    session.refresh(comm)
    logger.warning("mark_failed: comm %s FAILED — %s", comm_id, reason)
    return comm


def get_pending_communications(session: Session) -> list[CustomerCommunication]:
    """Return all communications in APPROVED status (approved but not yet sent)."""
    stmt = (
        select(CustomerCommunication)
        .where(CustomerCommunication.status == CommunicationStatus.APPROVED)
        .order_by(CustomerCommunication.approved_at)
    )
    return list(session.scalars(stmt).all())


def generate_order_confirmation_draft(
    session: Session, order_id: int
) -> CustomerCommunication:
    """Auto-draft an ORDER_RECEIVED communication for the given order.

    The draft is created in DRAFT status and must be approved before sending.
    """
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    customer = session.get(Customer, order.customer_id) if order.customer_id else None
    if customer is None:
        raise ValueError(
            f"Order {order_id} has no associated customer — cannot draft confirmation"
        )

    customer_name = customer.name.split()[0] if customer.name else "there"
    delivery_date = (
        order.requested_delivery_date.strftime("%A, %B %-d")
        if order.requested_delivery_date
        else "your scheduled delivery date"
    )

    # Build a simple meal summary line.
    meal_lines = []
    for item in order.order_items:
        calorie = f" ({item.calorie_size})" if item.calorie_size else ""
        meal_lines.append(f"  - {item.meal_name}{calorie} x{item.quantity}")
    meal_summary = "\n".join(meal_lines) if meal_lines else "  (meals to be confirmed)"

    total = order.order_total or 0.0
    payment_type = order.payment_type or "TBD"

    subject = f"Your Loaded Plate Order Has Been Received! (Order #{order_id})"
    body = "\n".join([
        f"Hi {customer_name},",
        "",
        "We received your order — thank you for choosing The Loaded Plate!",
        "",
        "Here's a summary of what you ordered:",
        meal_summary,
        "",
        f"Estimated Total: ${total:.2f}",
        f"Payment Method: {payment_type}",
        f"Delivery/Pickup Date: {delivery_date}",
        "",
        "We'll be in touch once your order is confirmed and ready.",
        "If you have any questions or need to make changes, just reply to this email.",
        "",
        "Thank you,",
        "The Loaded Plate",
    ])

    return draft_communication(
        session=session,
        customer_id=customer.customer_id,
        order_id=order_id,
        comm_type=CommunicationType.ORDER_RECEIVED,
        subject=subject,
        body=body,
        channel="email",
    )


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _require_comm(session: Session, comm_id: int) -> CustomerCommunication:
    comm = session.get(CustomerCommunication, comm_id)
    if comm is None:
        raise ValueError(f"CustomerCommunication {comm_id} not found")
    return comm
