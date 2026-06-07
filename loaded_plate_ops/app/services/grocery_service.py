"""Grocery run generation, approval, and retrieval."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    GroceryItem,
    GroceryRun,
    GroceryRunStatus,
    Ingredient,
    InventoryItem,
    Order,
    OrderStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.grocery_service")


def generate_grocery_run(
    session: Session,
    week_start_date: date,
    order_ids: Optional[list[int]] = None,
) -> GroceryRun:
    """Calculate ingredient shortages from orders and create a GroceryRun in DRAFT status.

    If order_ids is not provided, all approved/scheduled/cooking orders that
    have a requested_delivery_date in the week starting on week_start_date are
    included.
    """
    from loaded_plate_ops.app.services.recipe_service import calculate_order_ingredient_needs
    from loaded_plate_ops.app.services.inventory_service import calculate_shortages

    # ── 1. Collect relevant orders ────────────────────────────────────────────
    if order_ids:
        orders = [
            session.get(Order, oid)
            for oid in order_ids
            if session.get(Order, oid) is not None
        ]
    else:
        from datetime import timedelta

        week_end = week_start_date + timedelta(days=6)
        active_statuses = [
            OrderStatus.APPROVED,
            OrderStatus.SCHEDULED,
            OrderStatus.COOKING,
            OrderStatus.PAYMENT_PENDING,
            OrderStatus.PAID,
        ]
        stmt = select(Order).where(
            Order.requested_delivery_date >= week_start_date,
            Order.requested_delivery_date <= week_end,
            Order.order_status.in_(active_statuses),
        )
        orders = list(session.scalars(stmt).all())

    logger.info(
        "generate_grocery_run: processing %d orders for week of %s",
        len(orders),
        week_start_date,
    )

    # ── 2. Aggregate ingredient needs across all orders ───────────────────────
    from collections import defaultdict

    combined: dict[str, dict] = defaultdict(
        lambda: {
            "ingredient_id": None,
            "ingredient_name": None,
            "total_amount": 0.0,
            "unit": None,
            "needs_review": False,
            "review_reason": None,
        }
    )

    for order in orders:
        try:
            needs = calculate_order_ingredient_needs(session, order.order_id)
        except Exception as exc:
            logger.warning(
                "generate_grocery_run: skipping order %s — %s",
                order.order_id,
                exc,
            )
            continue

        for need in needs:
            name = need["ingredient_name"]
            entry = combined[name]
            entry["ingredient_name"] = name
            entry["total_amount"] += need.get("total_amount", 0.0)
            if entry["unit"] is None:
                entry["unit"] = need.get("unit")
            if need.get("needs_review"):
                entry["needs_review"] = True
                reasons = [r for r in [entry["review_reason"], need.get("review_reason")] if r]
                entry["review_reason"] = "; ".join(reasons) if reasons else None

            # Try to populate ingredient_id from the DB if we don't have it yet.
            if entry["ingredient_id"] is None:
                ingredient = session.scalar(
                    select(Ingredient).where(Ingredient.ingredient_name == name)
                )
                if ingredient:
                    entry["ingredient_id"] = ingredient.ingredient_id

    # ── 3. Calculate shortages ────────────────────────────────────────────────
    need_list = list(combined.values())
    shortages = calculate_shortages(session, need_list)

    # ── 4. Create GroceryRun ──────────────────────────────────────────────────
    run = GroceryRun(
        week_start_date=week_start_date,
        status=GroceryRunStatus.DRAFT,
    )
    session.add(run)
    session.flush()  # get run id

    # ── 5. Create GroceryItems ────────────────────────────────────────────────
    estimated_total = 0.0
    shortage_map = {s.get("ingredient_id"): s for s in shortages if s.get("ingredient_id")}

    for entry in need_list:
        ingredient_id = entry.get("ingredient_id")
        shortage_info = shortage_map.get(ingredient_id, {}) if ingredient_id else {}

        shortage_qty = shortage_info.get("shortage", entry["total_amount"])
        on_hand = shortage_info.get("on_hand", 0.0)

        # Estimate cost if ingredient has a unit cost.
        estimated_unit_cost: float | None = None
        estimated_total_cost: float | None = None
        preferred_store: str | None = None
        purchase_unit: str | None = None
        category: str | None = None

        if ingredient_id:
            ingredient = session.get(Ingredient, ingredient_id)
            if ingredient:
                estimated_unit_cost = ingredient.estimated_unit_cost
                preferred_store = ingredient.preferred_store
                purchase_unit = ingredient.purchase_unit
                category = ingredient.category
                if estimated_unit_cost and shortage_qty:
                    estimated_total_cost = round(estimated_unit_cost * shortage_qty, 4)
                    estimated_total += estimated_total_cost

        gi = GroceryItem(
            grocery_run_id=run.grocery_run_id,
            ingredient_id=ingredient_id,
            category=category,
            needed_quantity=entry["total_amount"],
            on_hand_quantity=on_hand,
            shortage_quantity=shortage_qty,
            suggested_buy_quantity=shortage_qty,
            purchase_unit=purchase_unit or entry.get("unit"),
            estimated_unit_cost=estimated_unit_cost,
            estimated_total_cost=estimated_total_cost,
            preferred_store=preferred_store,
            urgency="HIGH" if shortage_qty > 0 else "LOW",
            status="NEEDED" if shortage_qty > 0 else "ON_HAND",
            notes=(
                shortage_info.get("review_reason") or entry.get("review_reason")
                if shortage_info.get("needs_review") or entry.get("needs_review")
                else None
            ),
        )
        session.add(gi)

    run.estimated_total = round(estimated_total, 2) if estimated_total else None
    session.commit()
    session.refresh(run)

    logger.info(
        "generate_grocery_run: run %s created for week %s (%d items, est. total $%.2f)",
        run.grocery_run_id,
        week_start_date,
        len(need_list),
        run.estimated_total or 0.0,
    )
    return run


def approve_grocery_run(
    session: Session, grocery_run_id: int, approved_by: str = "owner"
) -> GroceryRun:
    """Move a grocery run from DRAFT/NEEDS_REVIEW → APPROVED."""
    run = _require_run(session, grocery_run_id)
    run.status = GroceryRunStatus.APPROVED
    run.approved_at = datetime.utcnow()
    run.notes = (
        f"{run.notes}\nApproved by {approved_by} at {datetime.utcnow().isoformat()}"
        if run.notes
        else f"Approved by {approved_by} at {datetime.utcnow().isoformat()}"
    )
    session.commit()
    session.refresh(run)
    logger.info(
        "approve_grocery_run: run %s approved by %s", grocery_run_id, approved_by
    )
    return run


def get_grocery_run(session: Session, grocery_run_id: int) -> GroceryRun | None:
    """Return a single GroceryRun by primary key or None."""
    return session.get(GroceryRun, grocery_run_id)


def get_active_grocery_runs(session: Session) -> list[GroceryRun]:
    """Return all grocery runs in DRAFT, NEEDS_REVIEW, APPROVED, or SHOPPING status."""
    active_statuses = [
        GroceryRunStatus.DRAFT,
        GroceryRunStatus.NEEDS_REVIEW,
        GroceryRunStatus.APPROVED,
        GroceryRunStatus.SHOPPING,
    ]
    stmt = (
        select(GroceryRun)
        .where(GroceryRun.status.in_(active_statuses))
        .order_by(GroceryRun.week_start_date.desc())
    )
    return list(session.scalars(stmt).all())


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _require_run(session: Session, grocery_run_id: int) -> GroceryRun:
    run = session.get(GroceryRun, grocery_run_id)
    if run is None:
        raise ValueError(f"GroceryRun {grocery_run_id} not found")
    return run
