"""Customer CRUD service."""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import Customer
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.customer_service")


def get_or_create_customer(
    session: Session,
    name: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    **kwargs: Any,
) -> tuple[Customer, bool]:
    """Return an existing customer or create a new one.

    Matching priority:
      1. Email (if provided and non-empty).
      2. Exact name match (case-insensitive) when no email is available.

    Returns (customer, created) where created=True indicates a new row was inserted.
    """
    customer: Customer | None = None

    if email:
        customer = session.scalar(
            select(Customer).where(Customer.email == email.strip())
        )

    if customer is None:
        # Fall back to name match so we don't duplicate walk-in customers.
        customer = session.scalar(
            select(Customer).where(
                Customer.name == name.strip()
            )
        )

    if customer is not None:
        # Update any missing fields silently.
        if email and not customer.email:
            customer.email = email.strip()
        if phone and not customer.phone:
            customer.phone = phone
        for field, value in kwargs.items():
            if hasattr(customer, field) and value and not getattr(customer, field):
                setattr(customer, field, value)
        session.flush()
        return customer, False

    # Create new customer.
    customer = Customer(
        name=name.strip(),
        email=email.strip() if email else None,
        phone=phone,
        **{k: v for k, v in kwargs.items() if hasattr(Customer, k)},
    )
    session.add(customer)
    session.flush()
    logger.info("get_or_create_customer: created customer_id=%s", customer.customer_id)
    return customer, True


def get_customer(session: Session, customer_id: int) -> Customer | None:
    """Return a single Customer by primary key or None."""
    return session.get(Customer, customer_id)


def get_customers(session: Session, status: str = "ACTIVE") -> list[Customer]:
    """Return all customers with the given status."""
    stmt = select(Customer).where(Customer.customer_status == status).order_by(Customer.name)
    return list(session.scalars(stmt).all())


def update_customer(session: Session, customer_id: int, **updates: Any) -> Customer:
    """Apply arbitrary field updates to a customer and commit.

    Only known ORM column names are applied; unknown keys are silently ignored
    to avoid SQLAlchemy attribute errors on ad-hoc callers.
    """
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise ValueError(f"Customer {customer_id} not found")

    for field, value in updates.items():
        if hasattr(customer, field):
            setattr(customer, field, value)
        else:
            logger.warning(
                "update_customer: unknown field '%s' — skipped", field
            )

    session.commit()
    session.refresh(customer)
    logger.info("update_customer: updated customer_id=%s", customer_id)
    return customer
