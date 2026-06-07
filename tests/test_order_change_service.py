"""Tests for order_change_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    OrderChangeHistory,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.services.order_change_service import (
    record_change,
    get_order_history,
)


def _make_order(session, website_id="WO-CHG-001"):
    customer = Customer(
        name="Change Test Customer",
        email=f"change{website_id}@test.com",
        customer_status="ACTIVE",
    )
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_id,
        delivery_or_pickup="DELIVERY",
        delivery_address="100 Change Street, Atlanta, GA 30301",
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.PAID.value,
    )
    session.add(order)
    session.flush()
    return order


def test_record_change_label_reprint_triggered(session):
    """Changing meal_name sets requires_label_reprint=True."""
    order = _make_order(session, website_id="WO-CHG-001")
    change = record_change(
        session,
        order_id=order.order_id,
        changed_field="meal_name",
        old_value="Chicken Bowl",
        new_value="Salmon Bowl",
        change_reason="Customer requested change",
    )
    assert change.change_id is not None
    assert change.requires_label_reprint is True
    assert change.requires_route_review is False


def test_record_change_route_review_triggered(session):
    """Changing delivery_address sets requires_route_review=True."""
    order = _make_order(session, website_id="WO-CHG-002")
    change = record_change(
        session,
        order_id=order.order_id,
        changed_field="delivery_address",
        old_value="100 Old Street, Atlanta, GA 30301",
        new_value="200 New Street, Atlanta, GA 30301",
        change_reason="Customer moved",
    )
    assert change.requires_route_review is True
    assert change.requires_label_reprint is False


def test_get_order_history(session):
    """get_order_history returns all changes for an order."""
    order = _make_order(session, website_id="WO-CHG-003")
    record_change(session, order.order_id, "meal_name", "Old Meal", "New Meal", "Change 1")
    record_change(session, order.order_id, "delivery_address", "Old Addr", "New Addr", "Change 2")
    record_change(session, order.order_id, "quantity", "1", "2", "Change 3")

    history = get_order_history(session, order.order_id)
    assert len(history) == 3
    # Newest first
    fields = [h.changed_field for h in history]
    assert "meal_name" in fields
    assert "delivery_address" in fields
    assert "quantity" in fields
