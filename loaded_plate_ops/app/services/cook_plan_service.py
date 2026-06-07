"""Cook plan generation and management service."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    CookPlanTask,
    Order,
    OrderStatus,
    Recipe,
    TaskStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.cook_plan_service")

# Task types in the order they should be executed, with estimated times (minutes)
_TASK_TYPES = [
    ("protein_prep", "Protein Prep", 45, 1),
    ("grain_prep", "Grain Prep", 30, 2),
    ("vegetable_prep", "Vegetable Prep", 30, 3),
    ("sauce_prep", "Sauce Prep", 20, 4),
    ("assembly_cooling", "Assembly & Cooling", 60, 5),
]


def _get_week_end(week_start_date: date) -> date:
    return week_start_date + timedelta(days=6)


def generate_cook_plan(
    session: Session,
    week_start_date: date,
) -> list[CookPlanTask]:
    """Generate cook plan tasks for all unique recipes in approved orders for the week.

    Creates tasks for: protein prep, grain prep, vegetable prep, sauce prep,
    assembly/cooling — one set per unique recipe.
    """
    week_end = _get_week_end(week_start_date)

    # Find all approved orders for the week
    stmt = select(Order).where(
        Order.order_status == OrderStatus.APPROVED,
        Order.requested_delivery_date >= week_start_date,
        Order.requested_delivery_date <= week_end,
    )
    orders = list(session.execute(stmt).scalars().all())

    # Collect unique recipe_ids and their total quantities
    recipe_quantities: dict[int, int] = {}
    recipe_delivery_days: dict[int, str] = {}
    for order in orders:
        for item in order.order_items:
            if item.recipe_id is not None:
                recipe_quantities[item.recipe_id] = (
                    recipe_quantities.get(item.recipe_id, 0) + item.quantity
                )
                if order.delivery_day:
                    recipe_delivery_days[item.recipe_id] = order.delivery_day

    if not recipe_quantities:
        logger.info(
            "generate_cook_plan: no approved orders with recipes found for week %s",
            week_start_date,
        )
        return []

    tasks: list[CookPlanTask] = []
    for recipe_id, total_qty in recipe_quantities.items():
        recipe: Optional[Recipe] = session.get(Recipe, recipe_id)
        recipe_name = recipe.meal_name if recipe else f"Recipe {recipe_id}"
        delivery_day = recipe_delivery_days.get(recipe_id)

        for task_key, task_label, est_minutes, priority in _TASK_TYPES:
            # Assign task day: day before delivery_day if known, else Monday of week
            task_day: Optional[date] = None
            if delivery_day:
                # Map delivery day name to weekday offset from week_start (Monday=0)
                day_map = {
                    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
                    "friday": 4, "saturday": 5, "sunday": 6,
                }
                offset = day_map.get(delivery_day.lower())
                if offset is not None:
                    # Cook day is day before delivery (or same day for assembly)
                    cook_offset = max(0, offset - 1) if task_key != "assembly_cooling" else offset
                    task_day = week_start_date + timedelta(days=cook_offset)

            notes = f"{recipe_name} — {total_qty} servings needed"
            if recipe and task_key == "protein_prep" and recipe.prep_notes:
                notes += f" | Prep: {recipe.prep_notes}"
            elif recipe and task_key == "assembly_cooling" and recipe.assembly_notes:
                notes += f" | Assembly: {recipe.assembly_notes}"

            task = CookPlanTask(
                week_start_date=week_start_date,
                delivery_day=delivery_day,
                priority=priority,
                task_day=task_day,
                task_type=task_label,
                recipe_id=recipe_id,
                cooked_quantity_needed=float(total_qty),
                estimated_time_minutes=est_minutes,
                status=TaskStatus.PENDING,
                notes=notes,
            )
            session.add(task)
            tasks.append(task)

    session.flush()
    logger.info(
        "generate_cook_plan: created %d tasks for %d recipes for week %s",
        len(tasks),
        len(recipe_quantities),
        week_start_date,
    )
    return tasks


def update_task_status(
    session: Session,
    task_id: int,
    new_status: str,
    actual_time_minutes: Optional[int] = None,
) -> CookPlanTask:
    """Update the status (and optionally actual time) of a cook plan task."""
    task: Optional[CookPlanTask] = session.get(CookPlanTask, task_id)
    if task is None:
        raise ValueError(f"CookPlanTask {task_id} not found")

    try:
        task.status = TaskStatus(new_status)
    except ValueError:
        logger.warning(
            "update_task_status: unknown status '%s' for task %s, setting as-is",
            new_status,
            task_id,
        )
        task.status = new_status  # type: ignore[assignment]

    if actual_time_minutes is not None:
        task.actual_time_minutes = actual_time_minutes

    session.flush()
    logger.info("update_task_status: task %s -> %s", task_id, new_status)
    return task


def get_cook_plan(
    session: Session,
    week_start_date: date,
) -> list[CookPlanTask]:
    """Return all cook plan tasks for a given week."""
    stmt = (
        select(CookPlanTask)
        .where(CookPlanTask.week_start_date == week_start_date)
        .order_by(CookPlanTask.priority, CookPlanTask.task_day, CookPlanTask.cook_task_id)
    )
    return list(session.execute(stmt).scalars().all())
