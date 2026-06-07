"""Assembly plan generation and management service."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    AssemblyPlanTask,
    Order,
    OrderStatus,
    TaskStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.assembly_plan_service")


def _get_week_end(week_start_date: date) -> date:
    return week_start_date + timedelta(days=6)


def generate_assembly_plan(
    session: Session,
    week_start_date: date,
) -> list[AssemblyPlanTask]:
    """Generate one assembly task per order item for approved orders in the week.

    Each task tracks which order item needs assembling, how many containers and
    labels are needed, and carries over packing notes.
    """
    week_end = _get_week_end(week_start_date)

    stmt = select(Order).where(
        Order.order_status == OrderStatus.APPROVED,
        Order.requested_delivery_date >= week_start_date,
        Order.requested_delivery_date <= week_end,
    )
    orders = list(session.execute(stmt).scalars().all())

    if not orders:
        logger.info(
            "generate_assembly_plan: no approved orders found for week %s",
            week_start_date,
        )
        return []

    tasks: list[AssemblyPlanTask] = []
    priority = 1

    # Sort orders by delivery date then order_id for deterministic ordering
    orders_sorted = sorted(
        orders,
        key=lambda o: (o.requested_delivery_date or week_start_date, o.order_id),
    )

    for order in orders_sorted:
        for item in order.order_items:
            containers = item.quantity  # 1 container per meal unit
            labels = item.quantity      # 1 label per container

            notes_parts = []
            if item.packing_notes:
                notes_parts.append(item.packing_notes)
            if item.substitutions:
                notes_parts.append(f"Subs: {item.substitutions}")
            if item.allergen_flags:
                notes_parts.append(f"ALLERGENS: {item.allergen_flags}")

            task = AssemblyPlanTask(
                week_start_date=week_start_date,
                delivery_day=order.delivery_day,
                priority=priority,
                order_id=order.order_id,
                recipe_id=item.recipe_id,
                cooked_quantity_to_assemble=float(item.quantity),
                unit="serving",
                containers_needed=containers,
                labels_needed=labels,
                packing_notes=" | ".join(notes_parts) if notes_parts else None,
                status=TaskStatus.PENDING,
                notes=f"Order #{order.order_id} — {item.meal_name} x{item.quantity}",
            )
            session.add(task)
            tasks.append(task)
            priority += 1

    session.flush()
    logger.info(
        "generate_assembly_plan: created %d tasks for week %s across %d orders",
        len(tasks),
        week_start_date,
        len(orders),
    )
    return tasks


def update_task_status(
    session: Session,
    task_id: int,
    new_status: str,
) -> AssemblyPlanTask:
    """Update the status of an assembly plan task."""
    task: Optional[AssemblyPlanTask] = session.get(AssemblyPlanTask, task_id)
    if task is None:
        raise ValueError(f"AssemblyPlanTask {task_id} not found")

    try:
        task.status = TaskStatus(new_status)
    except ValueError:
        logger.warning(
            "update_task_status: unknown status '%s' for task %s, setting as-is",
            new_status,
            task_id,
        )
        task.status = new_status  # type: ignore[assignment]

    session.flush()
    logger.info("update_task_status: assembly task %s -> %s", task_id, new_status)
    return task


def get_assembly_plan(
    session: Session,
    week_start_date: date,
) -> list[AssemblyPlanTask]:
    """Return all assembly plan tasks for a given week."""
    stmt = (
        select(AssemblyPlanTask)
        .where(AssemblyPlanTask.week_start_date == week_start_date)
        .order_by(AssemblyPlanTask.priority, AssemblyPlanTask.assembly_task_id)
    )
    return list(session.execute(stmt).scalars().all())
