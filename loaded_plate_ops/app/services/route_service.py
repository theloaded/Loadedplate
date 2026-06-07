"""Delivery route management service."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    ApprovalStatus,
    DeliveryRoute,
    Order,
    OrderStatus,
    RouteStatus,
    RouteStop,
    RouteType,
    StopStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.route_service")


def group_orders_for_route(
    session: Session,
    delivery_date: date,
    route_type: str = "DELIVERY",
) -> list[dict]:
    """Group approved orders by county/zone for the given delivery date.

    Returns a list of dicts: {county, orders: [Order], order_count, meal_count}
    """
    stmt = select(Order).where(
        Order.requested_delivery_date == delivery_date,
        Order.order_status == OrderStatus.APPROVED,
        Order.delivery_or_pickup == "DELIVERY",
    )
    orders = list(session.execute(stmt).scalars().all())

    groups: dict[str, list[Order]] = {}
    for order in orders:
        county = order.county or "Unknown"
        groups.setdefault(county, []).append(order)

    result = []
    for county, county_orders in sorted(groups.items()):
        meal_count = sum(
            sum(item.quantity for item in o.order_items)
            for o in county_orders
        )
        result.append({
            "county": county,
            "orders": county_orders,
            "order_count": len(county_orders),
            "meal_count": meal_count,
        })

    logger.info(
        "group_orders_for_route: %d groups for %s (%d total orders)",
        len(result),
        delivery_date,
        len(orders),
    )
    return result


def create_route(
    session: Session,
    route_date: date,
    driver_name: str,
    order_ids: list[int],
    route_type: str = "DELIVERY",
) -> DeliveryRoute:
    """Create a DeliveryRoute with RouteStop records for each order.

    Stops are created in the order of order_ids (stop_number 1-based).
    """
    from loaded_plate_ops.app.config import get_settings
    settings = get_settings()

    # Resolve route type enum
    try:
        rt = RouteType(route_type)
    except ValueError:
        rt = RouteType.DELIVERY

    route = DeliveryRoute(
        route_date=route_date,
        route_type=rt,
        driver_name=driver_name,
        route_status=RouteStatus.PROPOSED,
        approval_status=ApprovalStatus.PENDING,
        start_location=settings.route_default_start_address or None,
        end_location=settings.route_default_end_address or None,
    )
    session.add(route)
    session.flush()  # get route_id

    for stop_number, order_id in enumerate(order_ids, start=1):
        order: Optional[Order] = session.get(Order, order_id)
        if order is None:
            logger.warning("create_route: order %s not found, skipping stop", order_id)
            continue

        customer_name = ""
        customer_phone = ""
        if order.customer:
            customer_name = order.customer.name or ""
            customer_phone = order.customer.phone or ""

        meal_count = sum(item.quantity for item in order.order_items)
        import math
        bags_needed = max(1, math.ceil(meal_count / 5))

        stop = RouteStop(
            route_id=route.route_id,
            stop_number=stop_number,
            order_id=order_id,
            customer_id=order.customer_id,
            customer_name=customer_name,
            address=order.delivery_address,
            phone=customer_phone,
            delivery_or_pickup=order.delivery_or_pickup,
            order_size=str(meal_count),
            bags_needed=bags_needed,
            delivery_notes=order.customer_notes,
            stop_status=StopStatus.PENDING,
        )
        session.add(stop)

    session.flush()
    logger.info(
        "create_route: created route %s for %s with %d stops",
        route.route_id,
        route_date,
        len(order_ids),
    )
    return route


def approve_route(
    session: Session,
    route_id: int,
    approved_by: str = "owner",
) -> DeliveryRoute:
    """Approve a delivery route."""
    route: Optional[DeliveryRoute] = session.get(DeliveryRoute, route_id)
    if route is None:
        raise ValueError(f"DeliveryRoute {route_id} not found")
    route.approval_status = ApprovalStatus.APPROVED
    route.route_status = RouteStatus.APPROVED
    route.approved_at = datetime.utcnow()
    route.notes = (route.notes or "") + f" | Approved by {approved_by}"
    session.flush()
    logger.info("approve_route: route %s approved by %s", route_id, approved_by)
    return route


def complete_stop(
    session: Session,
    stop_id: int,
    proof_notes: str = "",
) -> RouteStop:
    """Mark a route stop as COMPLETED."""
    stop: Optional[RouteStop] = session.get(RouteStop, stop_id)
    if stop is None:
        raise ValueError(f"RouteStop {stop_id} not found")
    stop.stop_status = StopStatus.COMPLETED
    stop.completed_at = datetime.utcnow()
    if proof_notes:
        stop.proof_or_notes = proof_notes
    session.flush()

    # Check if all stops on the route are completed
    route: Optional[DeliveryRoute] = session.get(DeliveryRoute, stop.route_id)
    if route:
        all_done = all(
            s.stop_status in (StopStatus.COMPLETED, StopStatus.SKIPPED, StopStatus.FAILED)
            for s in route.stops
        )
        if all_done and route.route_status != RouteStatus.COMPLETED:
            route.route_status = RouteStatus.COMPLETED
            route.completed_at = datetime.utcnow()
            logger.info("complete_stop: route %s auto-completed", route.route_id)

    logger.info("complete_stop: stop %s completed", stop_id)
    return stop


def get_routes(
    session: Session,
    date_filter: Optional[date] = None,
    status_filter: Optional[str] = None,
) -> list[DeliveryRoute]:
    """Return delivery routes, optionally filtered by date and/or status."""
    stmt = select(DeliveryRoute)
    if date_filter is not None:
        stmt = stmt.where(DeliveryRoute.route_date == date_filter)
    if status_filter is not None:
        try:
            rs = RouteStatus(status_filter)
            stmt = stmt.where(DeliveryRoute.route_status == rs)
        except ValueError:
            logger.warning("get_routes: unknown status_filter '%s', ignoring", status_filter)
    stmt = stmt.order_by(DeliveryRoute.route_date.desc(), DeliveryRoute.route_id.desc())
    return list(session.execute(stmt).scalars().all())
