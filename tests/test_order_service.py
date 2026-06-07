"""Tests for order_service."""
import pytest
from datetime import date

from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    OrderItem,
    OrderStatus,
    OrderChangeHistory,
)
from loaded_plate_ops.app.services.order_service import (
    import_order_from_dict,
    approve_order,
    transition_status,
    lock_order,
    unlock_order,
)


def _base_order_data(**overrides):
    data = {
        "customer_name": "Test Customer",
        "email": "testcustomer@example.com",
        "phone": "555-000-1111",
        "delivery_or_pickup": "DELIVERY",
        "delivery_address": "100 Test Street, Atlanta, GA 30301",
        "county": "Fulton",
        "delivery_day": "Wednesday",
        "website_order_id": "WO-TEST-001",
        "payment_type": "Venmo",
        "meals_selected": [{"meal_name": "Chicken Bowl", "quantity": 2}],
    }
    data.update(overrides)
    return data


def test_import_order_deduplication(session):
    """Importing the same order twice returns the same single order."""
    data = _base_order_data()
    order1 = import_order_from_dict(session, data)
    order2 = import_order_from_dict(session, data)
    assert order1.order_id == order2.order_id

    from sqlalchemy import select
    count = session.scalar(
        select(Order).where(Order.website_order_id == "WO-TEST-001")
    )
    assert count is not None


def test_import_order_creates_customer(session):
    """Importing an order auto-creates a customer if one does not exist."""
    from sqlalchemy import select
    data = _base_order_data(
        website_order_id="WO-TEST-002",
        email="newcustomer@test.com",
        customer_name="New Customer",
    )
    order = import_order_from_dict(session, data)
    assert order.customer_id is not None
    customer = session.get(Customer, order.customer_id)
    assert customer is not None
    assert customer.email == "newcustomer@test.com"


def test_import_order_missing_email_flags_review(session):
    """Order without email gets needs_review_reason set."""
    data = _base_order_data(
        website_order_id="WO-TEST-003",
        email="",
        customer_name="No Email Customer",
    )
    order = import_order_from_dict(session, data)
    assert order.needs_review_reason is not None
    assert "email" in order.needs_review_reason.lower()


def test_import_order_allergen_flags_review(session):
    """Order with allergens gets flagged for review."""
    data = _base_order_data(
        website_order_id="WO-TEST-004",
        allergies="peanuts",
    )
    order = import_order_from_dict(session, data)
    assert order.needs_review_reason is not None
    assert "allergen" in order.needs_review_reason.lower()


def test_approve_order(session):
    """Approved order status changes to APPROVED."""
    data = _base_order_data(website_order_id="WO-TEST-005")
    order = import_order_from_dict(session, data)
    approved = approve_order(session, order.order_id)
    assert approved.order_status == OrderStatus.APPROVED
    assert approved.needs_review_reason is None


def test_transition_order_status(session):
    """Status transition is recorded in OrderChangeHistory."""
    data = _base_order_data(website_order_id="WO-TEST-006")
    order = import_order_from_dict(session, data)
    transition_status(session, order.order_id, OrderStatus.COOKING)

    from sqlalchemy import select
    changes = list(session.scalars(
        select(OrderChangeHistory).where(OrderChangeHistory.order_id == order.order_id)
    ).all())
    assert len(changes) >= 1
    statuses = [c.new_value for c in changes]
    assert OrderStatus.COOKING.value in statuses


def test_lock_order(session):
    """Locked order has order_locked=True."""
    data = _base_order_data(website_order_id="WO-TEST-007")
    order = import_order_from_dict(session, data)
    locked = lock_order(session, order.order_id, reason="Cutoff reached")
    assert locked.order_locked is True
    assert locked.locked_reason == "Cutoff reached"
    assert locked.locked_at is not None


def test_unlock_order_requires_reason(session):
    """Unlocking a locked order records an UNLOCK change history entry."""
    data = _base_order_data(website_order_id="WO-TEST-008")
    order = import_order_from_dict(session, data)
    lock_order(session, order.order_id, reason="Test lock")
    unlocked = unlock_order(session, order.order_id, reason="Owner override", override_by="owner")
    assert unlocked.order_locked is False

    from sqlalchemy import select
    unlock_changes = list(session.scalars(
        select(OrderChangeHistory).where(
            OrderChangeHistory.order_id == order.order_id,
            OrderChangeHistory.change_type == "UNLOCK",
        )
    ).all())
    assert len(unlock_changes) == 1
    assert unlock_changes[0].change_reason == "Owner override"
