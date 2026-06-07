"""Tests for payment_service."""
import pytest
from datetime import datetime, timedelta

from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    Payment,
    PaymentStatus,
    OrderStatus,
)
from loaded_plate_ops.app.services.payment_service import (
    create_payment_record,
    generate_payment_link_message,
    mark_paid,
    get_overdue_payments,
)


def _make_order_and_customer(session, email="pay@test.com", website_order_id="WO-PAY-001"):
    customer = Customer(name="Pay Test", email=email, customer_status="ACTIVE")
    session.add(customer)
    session.flush()
    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_order_id,
        delivery_or_pickup="DELIVERY",
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.UNPAID.value,
        order_total=120.00,
        payment_link="https://pay.example.com/abc123",
    )
    session.add(order)
    session.flush()
    return customer, order


def test_create_payment_record(session):
    """Creates Payment with UNPAID status and correct amount_due."""
    customer, order = _make_order_and_customer(session)
    payment = create_payment_record(session, order.order_id, amount_due=120.00)
    assert payment.payment_id is not None
    assert payment.payment_status == PaymentStatus.UNPAID
    assert payment.amount_due == 120.00
    assert payment.order_id == order.order_id


def test_generate_payment_message(session):
    """Returns non-empty string message, does not send anything."""
    customer, order = _make_order_and_customer(session, email="msg@test.com", website_order_id="WO-PAY-002")
    message = generate_payment_link_message(order, customer)
    assert isinstance(message, str)
    assert len(message) > 0
    assert "120.00" in message
    assert "Pay Test" in message or "Pay" in message


def test_mark_paid_blocked_in_safe_mode(session):
    """mark_paid raises PermissionError when SAFE_MODE=true."""
    customer, order = _make_order_and_customer(session, email="safe@test.com", website_order_id="WO-PAY-003")
    payment = create_payment_record(session, order.order_id, amount_due=120.00)
    with pytest.raises(PermissionError, match="SAFE MODE"):
        mark_paid(session, payment.payment_id, amount_paid=120.00, confirmation_source="Venmo")


def test_get_overdue_payments(session):
    """Returns orders unpaid for more than 3 days."""
    customer = Customer(name="Overdue Customer", email="overdue@test.com", customer_status="ACTIVE")
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id="WO-PAY-004",
        delivery_or_pickup="DELIVERY",
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.UNPAID.value,
        order_total=60.00,
    )
    session.add(order)
    session.flush()

    # Manually backdate the order's created_at to simulate 4 days ago
    from sqlalchemy import update
    from loaded_plate_ops.app.db.models import Order as OrderModel
    old_time = datetime.utcnow() - timedelta(days=4)
    session.execute(
        update(OrderModel)
        .where(OrderModel.order_id == order.order_id)
        .values(created_at=old_time)
    )
    session.flush()

    payment = create_payment_record(session, order.order_id, amount_due=60.00)

    overdue = get_overdue_payments(session)
    overdue_ids = [p.payment_id for p in overdue]
    assert payment.payment_id in overdue_ids
