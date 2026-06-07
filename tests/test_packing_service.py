"""Tests for packing_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    Customer,
    Order,
    OrderItem,
    PackingRecord,
    OrderStatus,
    PaymentStatus,
)
from loaded_plate_ops.app.services.packing_service import (
    create_packing_record,
    mark_packed,
    calculate_total_supplies_needed,
)


def _make_order_with_items(session, website_id="WO-PACK-001", quantities=None):
    if quantities is None:
        quantities = [3, 2]  # default: two items

    customer = Customer(
        name="Pack Test",
        email=f"pack{website_id}@test.com",
        customer_status="ACTIVE",
    )
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_id,
        delivery_or_pickup="DELIVERY",
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.PAID.value,
    )
    session.add(order)
    session.flush()

    for i, qty in enumerate(quantities):
        item = OrderItem(
            order_id=order.order_id,
            meal_name=f"Meal {i+1}",
            quantity=qty,
        )
        session.add(item)
    session.flush()

    return order


def test_create_packing_record(session):
    """Calculates correct meal_count and bags_needed."""
    # 3 + 2 = 5 meals, ceil(5/5) = 1 bag
    order = _make_order_with_items(session, website_id="WO-PACK-001", quantities=[3, 2])
    record = create_packing_record(session, order.order_id)

    assert record.packing_id is not None
    assert record.meal_count == 5
    assert record.bags_needed == 1  # ceil(5/5) = 1
    assert record.containers_needed == 5
    assert record.packing_status == "PENDING"


def test_mark_packed(session):
    """packing_status moves to PACKED after mark_packed."""
    order = _make_order_with_items(session, website_id="WO-PACK-002", quantities=[5])
    record = create_packing_record(session, order.order_id)

    packed = mark_packed(session, record.packing_id, packed_by="owner")
    assert packed.packing_status == "PACKED"
    assert packed.packed_at is not None
    assert packed.packed_by == "owner"


def test_calculate_total_supplies(session):
    """calculate_total_supplies_needed sums across multiple orders."""
    order1 = _make_order_with_items(session, website_id="WO-PACK-003", quantities=[5, 5])  # 10 meals
    order2 = _make_order_with_items(session, website_id="WO-PACK-004", quantities=[3])      # 3 meals

    create_packing_record(session, order1.order_id)
    create_packing_record(session, order2.order_id)

    totals = calculate_total_supplies_needed(session, [order1.order_id, order2.order_id])

    assert totals["bags"] >= 2  # at least 2 bags across both orders
    assert totals["containers"] == 13  # 10 + 3
    assert totals["labels"] == 15  # (10+1) + (3+1) = 15
