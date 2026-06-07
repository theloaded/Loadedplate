"""Receipt entry and cost record creation."""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import CostEntry, Receipt, ReceiptItem
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger(__name__)


def create_receipt(
    session: Session,
    vendor: str,
    purchase_date: date,
    payment_method: str,
    entered_by: str = "owner",
    notes: str | None = None,
) -> Receipt:
    receipt = Receipt(
        vendor=vendor,
        purchase_date=purchase_date,
        payment_method=payment_method,
        entered_by=entered_by,
        status="DRAFT",
        notes=notes,
    )
    session.add(receipt)
    session.flush()
    logger.info("Created receipt %d from %s", receipt.receipt_id, vendor)
    return receipt


def add_receipt_item(
    session: Session,
    receipt_id: int,
    item_description: str,
    quantity: float,
    unit: str,
    item_cost: float,
    sales_tax: float = 0.0,
    tax_category: str = "food",
    ingredient_id: int | None = None,
    packaging_id: int | None = None,
    notes: str | None = None,
) -> ReceiptItem:
    item = ReceiptItem(
        receipt_id=receipt_id,
        ingredient_id=ingredient_id,
        packaging_id=packaging_id,
        item_description=item_description,
        quantity=quantity,
        unit=unit,
        item_cost=item_cost,
        sales_tax=sales_tax,
        tax_category=tax_category,
        notes=notes,
    )
    session.add(item)
    session.flush()
    return item


def confirm_receipt(
    session: Session,
    receipt_id: int,
    create_cost_entries: bool = True,
) -> Receipt:
    """Confirm a receipt and optionally create CONFIRMED cost entries from its items."""
    receipt = session.get(Receipt, receipt_id)
    if not receipt:
        raise ValueError(f"Receipt {receipt_id} not found")

    receipt.status = "CONFIRMED"
    receipt.receipt_total = sum(
        (i.item_cost or 0) + (i.sales_tax or 0) for i in receipt.receipt_items
    )
    receipt.sales_tax_paid = sum(i.sales_tax or 0 for i in receipt.receipt_items)

    if create_cost_entries:
        for item in receipt.receipt_items:
            entry = CostEntry(
                date=receipt.purchase_date,
                vendor=receipt.vendor,
                category="ingredient" if item.ingredient_id else "packaging",
                item_description=item.item_description,
                amount=item.item_cost,
                sales_tax=item.sales_tax,
                payment_method=receipt.payment_method,
                receipt_id=receipt_id,
                tax_category=item.tax_category,
                estimated_or_confirmed="CONFIRMED",
            )
            session.add(entry)
            logger.debug("Created CONFIRMED cost entry for %s", item.item_description)

    session.flush()
    logger.info("Receipt %d confirmed, %d items", receipt_id, len(receipt.receipt_items))
    return receipt


def get_receipts(session: Session, status: str | None = None) -> list[Receipt]:
    from sqlalchemy import select

    q = select(Receipt)
    if status:
        q = q.where(Receipt.status == status)
    q = q.order_by(Receipt.purchase_date.desc())
    return list(session.execute(q).scalars().all())


def get_cost_entries(
    session: Session,
    estimated_or_confirmed: str | None = None,
) -> list[CostEntry]:
    from sqlalchemy import select

    q = select(CostEntry)
    if estimated_or_confirmed:
        q = q.where(CostEntry.estimated_or_confirmed == estimated_or_confirmed)
    q = q.order_by(CostEntry.date.desc())
    return list(session.execute(q).scalars().all())
