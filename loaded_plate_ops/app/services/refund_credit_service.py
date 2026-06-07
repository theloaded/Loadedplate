"""Refund, credit, and order adjustment service."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    AdjustmentType,
    ApprovalStatus,
    OrderAdjustment,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.refund_credit_service")


def create_adjustment(
    session: Session,
    order_id: int,
    customer_id: int,
    adjustment_type: str,
    amount: float,
    reason_category: str,
    reason_notes: str,
    created_by: str = "owner",
) -> OrderAdjustment:
    """Create an OrderAdjustment with PENDING approval status."""
    try:
        adj_type = AdjustmentType(adjustment_type)
    except ValueError:
        raise ValueError(
            f"Invalid adjustment_type '{adjustment_type}'. "
            f"Valid values: {[e.value for e in AdjustmentType]}"
        )

    record = OrderAdjustment(
        order_id=order_id,
        customer_id=customer_id,
        adjustment_type=adj_type,
        amount=amount,
        reason_category=reason_category,
        reason_notes=reason_notes,
        approval_status=ApprovalStatus.PENDING,
        notes=f"Created by {created_by}",
    )
    session.add(record)
    session.flush()
    logger.info(
        "create_adjustment: adjustment %s created for order %s — %s $%.2f (PENDING)",
        record.adjustment_id,
        order_id,
        adjustment_type,
        amount,
    )
    return record


def approve_adjustment(
    session: Session,
    adjustment_id: int,
    approved_by: str = "owner",
) -> OrderAdjustment:
    """Approve a pending OrderAdjustment."""
    record: Optional[OrderAdjustment] = session.get(OrderAdjustment, adjustment_id)
    if record is None:
        raise ValueError(f"OrderAdjustment {adjustment_id} not found")

    if record.approval_status == ApprovalStatus.APPROVED:
        logger.warning(
            "approve_adjustment: adjustment %s is already approved", adjustment_id
        )
        return record

    record.approval_status = ApprovalStatus.APPROVED
    record.approved_by = approved_by
    record.notes = (record.notes or "") + f" | Approved by {approved_by}"
    session.flush()
    logger.info(
        "approve_adjustment: adjustment %s approved by %s", adjustment_id, approved_by
    )
    return record


def get_adjustments(
    session: Session,
    order_id: Optional[int] = None,
) -> list[OrderAdjustment]:
    """Return adjustments, optionally filtered by order_id."""
    stmt = select(OrderAdjustment)
    if order_id is not None:
        stmt = stmt.where(OrderAdjustment.order_id == order_id)
    stmt = stmt.order_by(OrderAdjustment.adjustment_id.desc())
    return list(session.execute(stmt).scalars().all())
