"""Tests for communication_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    Customer,
    CustomerCommunication,
    CommunicationStatus,
    CommunicationType,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.services.communication_service import (
    draft_communication,
    approve_communication,
    mark_sent,
    mark_failed,
    generate_order_confirmation_draft,
)


def _make_customer(session, name="Comm Test", email="comm@test.com"):
    customer = Customer(name=name, email=email, customer_status="ACTIVE")
    session.add(customer)
    session.flush()
    return customer


def _make_order_with_customer(session, customer):
    order = Order(
        customer_id=customer.customer_id,
        website_order_id="WO-COMM-001",
        delivery_or_pickup="DELIVERY",
        order_status=OrderStatus.NEW.value,
        payment_status=PaymentStatus.UNPAID.value,
    )
    session.add(order)
    session.flush()
    item = OrderItem(order_id=order.order_id, meal_name="Chicken Bowl", quantity=2)
    session.add(item)
    session.flush()
    return order


def test_draft_communication(session):
    """Creates a DRAFT communication."""
    customer = _make_customer(session)
    comm = draft_communication(
        session,
        customer_id=customer.customer_id,
        order_id=None,
        comm_type=CommunicationType.ORDER_RECEIVED,
        subject="Test Subject",
        body="Test Body",
    )
    assert comm.communication_id is not None
    assert comm.status == CommunicationStatus.DRAFT
    assert comm.communication_type == CommunicationType.ORDER_RECEIVED
    assert comm.subject == "Test Subject"


def test_approve_communication(session):
    """Approving a communication moves it to APPROVED."""
    customer = _make_customer(session, email="approve@test.com")
    comm = draft_communication(
        session,
        customer_id=customer.customer_id,
        order_id=None,
        comm_type=CommunicationType.PAYMENT_REMINDER,
        subject="Please Pay",
        body="Payment needed.",
    )
    approved = approve_communication(session, comm.communication_id, approved_by="owner")
    assert approved.status == CommunicationStatus.APPROVED
    assert approved.approved_by == "owner"
    assert approved.approved_at is not None


def test_mark_sent(session):
    """mark_sent moves communication to SENT with timestamp."""
    customer = _make_customer(session, email="sent@test.com")
    comm = draft_communication(
        session,
        customer_id=customer.customer_id,
        order_id=None,
        comm_type=CommunicationType.ORDER_APPROVED,
        subject="Your order is approved",
        body="Great news!",
    )
    sent = mark_sent(session, comm.communication_id, gmail_message_id="msg-001")
    assert sent.status == CommunicationStatus.SENT
    assert sent.sent_at is not None
    assert sent.gmail_message_id == "msg-001"


def test_mark_failed(session):
    """mark_failed moves communication to FAILED with reason."""
    customer = _make_customer(session, email="failed@test.com")
    comm = draft_communication(
        session,
        customer_id=customer.customer_id,
        order_id=None,
        comm_type=CommunicationType.PAYMENT_LINK,
        subject="Pay Here",
        body="Link below.",
    )
    failed = mark_failed(session, comm.communication_id, reason="SMTP error")
    assert failed.status == CommunicationStatus.FAILED
    assert "SMTP" in failed.failure_reason


def test_generate_order_confirmation_draft(session):
    """generate_order_confirmation_draft creates auto-drafted comm for order."""
    customer = _make_customer(session, email="confirm@test.com")
    order = _make_order_with_customer(session, customer)

    comm = generate_order_confirmation_draft(session, order.order_id)
    assert comm.communication_id is not None
    assert comm.status == CommunicationStatus.DRAFT
    assert comm.communication_type == CommunicationType.ORDER_RECEIVED
    assert str(order.order_id) in comm.subject
