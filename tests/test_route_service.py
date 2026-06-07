"""Tests for route_service."""
import pytest
from datetime import date

from loaded_plate_ops.app.db.models import (
    ApprovalStatus,
    Customer,
    DeliveryRoute,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
    RouteStatus,
    RouteStop,
    StopStatus,
)
from loaded_plate_ops.app.services.route_service import (
    group_orders_for_route,
    create_route,
    approve_route,
    complete_stop,
)

ROUTE_DATE = date(2026, 6, 10)


def _make_approved_delivery_order(
    session,
    website_id="WO-ROUTE-001",
    county="Cobb",
    delivery_date=ROUTE_DATE,
):
    customer = Customer(
        name="Route Customer",
        email=f"route{website_id}@test.com",
        phone="555-900-1234",
        customer_status="ACTIVE",
    )
    session.add(customer)
    session.flush()

    order = Order(
        customer_id=customer.customer_id,
        website_order_id=website_id,
        delivery_or_pickup="DELIVERY",
        delivery_address="100 Route Lane, Marietta, GA 30060",
        county=county,
        requested_delivery_date=delivery_date,
        order_status=OrderStatus.APPROVED.value,
        payment_status=PaymentStatus.PAID.value,
    )
    session.add(order)
    session.flush()

    item = OrderItem(order_id=order.order_id, meal_name="Test Meal", quantity=2)
    session.add(item)
    session.flush()

    return order


def test_group_orders_for_route(session):
    """Groups approved delivery orders by county."""
    order1 = _make_approved_delivery_order(session, website_id="WO-ROUTE-001", county="Cobb")
    order2 = _make_approved_delivery_order(session, website_id="WO-ROUTE-002", county="Cobb")
    order3 = _make_approved_delivery_order(session, website_id="WO-ROUTE-003", county="Fulton")

    groups = group_orders_for_route(session, delivery_date=ROUTE_DATE)
    assert len(groups) >= 2

    county_names = {g["county"] for g in groups}
    assert "Cobb" in county_names
    assert "Fulton" in county_names

    cobb_group = next(g for g in groups if g["county"] == "Cobb")
    assert cobb_group["order_count"] == 2


def test_create_route(session):
    """Creates a DeliveryRoute with correct stops."""
    order1 = _make_approved_delivery_order(session, website_id="WO-ROUTE-010")
    order2 = _make_approved_delivery_order(session, website_id="WO-ROUTE-011")

    route = create_route(
        session,
        route_date=ROUTE_DATE,
        driver_name="Test Driver",
        order_ids=[order1.order_id, order2.order_id],
    )
    assert route.route_id is not None
    assert route.driver_name == "Test Driver"
    assert route.route_status == RouteStatus.PROPOSED

    # Refresh stops
    session.refresh(route)
    assert len(route.stops) == 2
    stop_numbers = {s.stop_number for s in route.stops}
    assert 1 in stop_numbers
    assert 2 in stop_numbers


def test_approve_route(session):
    """Approving a route moves it to APPROVED status."""
    order = _make_approved_delivery_order(session, website_id="WO-ROUTE-020")
    route = create_route(
        session,
        route_date=ROUTE_DATE,
        driver_name="Driver",
        order_ids=[order.order_id],
    )

    approved = approve_route(session, route.route_id)
    assert approved.approval_status == ApprovalStatus.APPROVED
    assert approved.route_status == RouteStatus.APPROVED
    assert approved.approved_at is not None


def test_complete_stop(session):
    """complete_stop moves stop to COMPLETED."""
    order = _make_approved_delivery_order(session, website_id="WO-ROUTE-030")
    route = create_route(
        session,
        route_date=ROUTE_DATE,
        driver_name="Driver",
        order_ids=[order.order_id],
    )
    session.refresh(route)
    stop = route.stops[0]

    completed = complete_stop(session, stop.route_stop_id, proof_notes="Delivered to door")
    assert completed.stop_status == StopStatus.COMPLETED
    assert completed.completed_at is not None
    assert completed.proof_or_notes == "Delivered to door"
