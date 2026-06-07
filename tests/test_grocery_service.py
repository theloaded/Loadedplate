"""Tests for grocery_service."""
import pytest
from datetime import date

from loaded_plate_ops.app.db.models import (
    GroceryRun,
    GroceryRunStatus,
    Recipe,
    Customer,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.services.grocery_service import (
    generate_grocery_run,
    approve_grocery_run,
)


def _make_approved_order(session, delivery_date, website_id="WO-GROC-001"):
    customer = Customer(name="Groc Test", email=f"groc{website_id}@test.com", customer_status="ACTIVE")
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_id,
        delivery_or_pickup="DELIVERY",
        delivery_address="100 Test Rd, Atlanta, GA 30301",
        requested_delivery_date=delivery_date,
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.PAID.value,
    )
    session.add(order)
    session.flush()
    return order


def test_generate_grocery_run_creates_run(session):
    """generate_grocery_run creates a GroceryRun in DRAFT status."""
    week_start = date(2026, 6, 8)
    order = _make_approved_order(session, delivery_date=week_start)

    run = generate_grocery_run(session, week_start_date=week_start, order_ids=[order.order_id])
    assert run.grocery_run_id is not None
    assert run.status == GroceryRunStatus.DRAFT
    assert run.week_start_date == week_start


def test_approve_grocery_run(session):
    """Approving a grocery run moves it to APPROVED."""
    week_start = date(2026, 6, 15)
    run = GroceryRun(week_start_date=week_start, status=GroceryRunStatus.DRAFT.value)
    session.add(run)
    session.flush()

    approved = approve_grocery_run(session, run.grocery_run_id)
    assert approved.status == GroceryRunStatus.APPROVED
    assert approved.approved_at is not None
