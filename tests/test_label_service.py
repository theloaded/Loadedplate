"""Tests for label_service."""
import os
import tempfile
import pytest
from datetime import datetime, timedelta

from loaded_plate_ops.app.db.models import (
    Customer,
    Label,
    LabelStatus,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.services.label_service import (
    generate_meal_labels,
    generate_packing_label,
    mark_printed,
    flag_reprint,
    export_labels_to_csv,
    check_labels_after_order_change,
)


def _make_order(session, website_id="WO-LBL-001", delivery_day="Tuesday"):
    customer = Customer(
        name="Label Test Customer",
        email=f"label{website_id}@test.com",
        customer_status="ACTIVE",
    )
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_id,
        delivery_or_pickup="DELIVERY",
        delivery_address="100 Label Road, Atlanta, GA 30301",
        delivery_day=delivery_day,
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.PAID.value,
    )
    session.add(order)
    session.flush()

    item1 = OrderItem(order_id=order.order_id, meal_name="Chicken Bowl", quantity=2)
    item2 = OrderItem(order_id=order.order_id, meal_name="Salmon Bowl", quantity=1)
    session.add_all([item1, item2])
    session.flush()

    return order


def test_generate_meal_labels(session):
    """Creates Label records for each order item (one per item, not per quantity)."""
    order = _make_order(session)
    labels = generate_meal_labels(session, order.order_id)
    assert len(labels) == 2  # two OrderItems
    for label in labels:
        assert label.label_type == "MEAL"
        assert label.label_status == LabelStatus.DRAFT
        assert label.order_id == order.order_id


def test_generate_packing_label(session):
    """Creates one packing label per order."""
    order = _make_order(session, website_id="WO-LBL-002")
    label = generate_packing_label(session, order.order_id)
    assert label.label_type == "PACKING"
    assert label.label_status == LabelStatus.DRAFT
    assert label.order_id == order.order_id
    assert "DELIVERY" in label.label_text


def test_mark_printed(session):
    """Labels move to PRINTED status."""
    order = _make_order(session, website_id="WO-LBL-003")
    labels = generate_meal_labels(session, order.order_id)
    label_ids = [l.label_id for l in labels]

    updated = mark_printed(session, label_ids, printed_by="owner")
    for label in updated:
        assert label.label_status == LabelStatus.PRINTED
        assert label.printed_at is not None
        assert label.printed_by == "owner"


def test_flag_reprint(session):
    """Labels move to NEEDS_REPRINT after flag_reprint."""
    order = _make_order(session, website_id="WO-LBL-004")
    labels = generate_meal_labels(session, order.order_id)
    label_ids = [l.label_id for l in labels]

    # First mark printed
    mark_printed(session, label_ids)
    # Then flag for reprint
    flagged = flag_reprint(session, label_ids, reason="Order changed")
    for label in flagged:
        assert label.label_status == LabelStatus.NEEDS_REPRINT
        assert label.reprint_reason == "Order changed"
        assert label.version_number >= 2


def test_export_labels_to_csv(session):
    """CSV file is created with label data."""
    order = _make_order(session, website_id="WO-LBL-005")
    labels = generate_meal_labels(session, order.order_id)
    label_ids = [l.label_id for l in labels]

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        tmp_path = f.name

    try:
        result_path = export_labels_to_csv(session, label_ids, tmp_path)
        assert result_path == tmp_path
        assert os.path.exists(tmp_path)
        with open(tmp_path) as f:
            content = f.read()
        assert "label_id" in content
        assert "MEAL" in content
    finally:
        os.unlink(tmp_path)


def test_labels_flagged_after_order_change(session):
    """Printed labels are marked NEEDS_REPRINT when order's updated_at is newer."""
    order = _make_order(session, website_id="WO-LBL-006")
    labels = generate_meal_labels(session, order.order_id)
    label_ids = [l.label_id for l in labels]

    # Mark labels printed with a timestamp in the past
    mark_printed(session, label_ids)

    # Backdate the printed_at on labels so they appear older than order's updated_at
    old_time = datetime.utcnow() - timedelta(hours=2)
    from sqlalchemy import update
    from loaded_plate_ops.app.db.models import Label as LabelModel
    session.execute(
        update(LabelModel)
        .where(LabelModel.label_id.in_(label_ids))
        .values(printed_at=old_time)
    )
    session.flush()

    # Simulate order update by advancing updated_at
    future_time = datetime.utcnow() + timedelta(seconds=1)
    from loaded_plate_ops.app.db.models import Order as OrderModel
    session.execute(
        update(OrderModel)
        .where(OrderModel.order_id == order.order_id)
        .values(updated_at=future_time)
    )
    session.flush()

    flagged = check_labels_after_order_change(session, order.order_id)
    assert len(flagged) > 0
    for label in flagged:
        assert label.label_status == LabelStatus.NEEDS_REPRINT
        assert label.reprint_reason == "Order changed after printing"
