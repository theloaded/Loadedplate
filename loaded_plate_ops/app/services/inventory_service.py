"""Inventory management: shortage checks, adjustments, and lot tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    Ingredient,
    InventoryItem,
    InventoryLot,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.inventory_service")


def get_inventory(session: Session) -> list[InventoryItem]:
    """Return all inventory items."""
    stmt = select(InventoryItem).order_by(InventoryItem.ingredient_id)
    return list(session.scalars(stmt).all())


def check_shortage(
    session: Session,
    ingredient_id: int,
    needed_quantity: float,
    unit: str,
) -> dict:
    """Check whether an ingredient has a shortage.

    Returns a dict with keys:
        ingredient_id, on_hand, needed, shortage, needs_review

    needs_review is True when:
    - The InventoryItem row does not exist (unknown on-hand stock).
    - The inventory unit differs from the needed unit (unit mismatch).
    - There is an actual shortage (shortage > 0).
    """
    inv_item: InventoryItem | None = session.scalar(
        select(InventoryItem).where(InventoryItem.ingredient_id == ingredient_id)
    )

    if inv_item is None:
        return {
            "ingredient_id": ingredient_id,
            "on_hand": 0.0,
            "needed": needed_quantity,
            "shortage": needed_quantity,
            "needs_review": True,
            "review_reason": "No inventory record found for this ingredient",
        }

    on_hand = inv_item.current_quantity or 0.0
    inv_unit = (inv_item.unit or "").lower().strip()
    req_unit = unit.lower().strip()

    if inv_unit and req_unit and inv_unit != req_unit:
        return {
            "ingredient_id": ingredient_id,
            "on_hand": on_hand,
            "needed": needed_quantity,
            "shortage": max(0.0, needed_quantity - on_hand),
            "needs_review": True,
            "review_reason": (
                f"Unit mismatch: inventory is in '{inv_unit}' "
                f"but need is expressed in '{req_unit}'"
            ),
        }

    shortage = max(0.0, needed_quantity - on_hand)
    return {
        "ingredient_id": ingredient_id,
        "on_hand": on_hand,
        "needed": needed_quantity,
        "shortage": shortage,
        "needs_review": shortage > 0,
        "review_reason": (
            f"Shortage of {shortage:.4f} {req_unit}" if shortage > 0 else None
        ),
    }


def calculate_shortages(
    session: Session, ingredient_needs: list[dict]
) -> list[dict]:
    """Run check_shortage for every entry in ingredient_needs.

    Each entry in ingredient_needs should have keys:
        ingredient_id (or ingredient_name for lookup), total_amount, unit

    Returns a list of shortage dicts (same shape as check_shortage output),
    skipping entries without an ingredient_id.
    """
    results: list[dict] = []
    for need in ingredient_needs:
        ingredient_id = need.get("ingredient_id")

        # If no id provided, attempt lookup by name.
        if ingredient_id is None:
            name = need.get("ingredient_name")
            if name:
                ingredient = session.scalar(
                    select(Ingredient).where(Ingredient.ingredient_name == name)
                )
                if ingredient:
                    ingredient_id = ingredient.ingredient_id

        if ingredient_id is None:
            logger.debug(
                "calculate_shortages: no ingredient_id for need entry — skipping: %s",
                need,
            )
            continue

        shortage = check_shortage(
            session,
            ingredient_id=ingredient_id,
            needed_quantity=need.get("total_amount", 0.0),
            unit=need.get("unit", ""),
        )
        # Carry forward the ingredient_name for readability if available.
        if "ingredient_name" in need:
            shortage["ingredient_name"] = need["ingredient_name"]
        results.append(shortage)

    return results


def adjust_inventory(
    session: Session,
    ingredient_id: int,
    delta: float,
    unit: str,
    reason: str,
    changed_by: str = "owner",
) -> InventoryItem:
    """Apply a signed delta to an inventory item's current_quantity.

    Requires safe_mode=False (inventory adjustments are real-world writes).
    The adjustment reason is appended to the inventory item's notes.
    """
    settings = get_settings()
    settings.assert_not_safe_mode("adjust_inventory")

    inv_item: InventoryItem | None = session.scalar(
        select(InventoryItem).where(InventoryItem.ingredient_id == ingredient_id)
    )
    if inv_item is None:
        raise ValueError(
            f"No inventory record for ingredient_id={ingredient_id}. "
            "Create one before adjusting."
        )

    inv_unit = (inv_item.unit or "").lower().strip()
    req_unit = unit.lower().strip()
    if inv_unit and req_unit and inv_unit != req_unit:
        raise ValueError(
            f"Unit mismatch: inventory tracked in '{inv_unit}' "
            f"but adjustment supplied in '{req_unit}'. Convert before adjusting."
        )

    old_qty = inv_item.current_quantity or 0.0
    new_qty = old_qty + delta
    inv_item.current_quantity = new_qty
    inv_item.last_updated_at = datetime.utcnow()

    note_line = (
        f"{datetime.utcnow().isoformat()} | {changed_by} | "
        f"delta={delta:+.4f} {unit} | {reason}"
    )
    inv_item.notes = (
        f"{inv_item.notes}\n{note_line}" if inv_item.notes else note_line
    )

    session.commit()
    session.refresh(inv_item)
    logger.info(
        "adjust_inventory: ingredient %s qty %.4f → %.4f (%s)",
        ingredient_id,
        old_qty,
        new_qty,
        reason,
    )
    return inv_item


def create_lot(
    session: Session, ingredient_id: int, **lot_data: Any
) -> InventoryLot:
    """Create a new InventoryLot for the given ingredient."""
    ingredient = session.get(Ingredient, ingredient_id)
    if ingredient is None:
        raise ValueError(f"Ingredient {ingredient_id} not found")

    lot = InventoryLot(
        ingredient_id=ingredient_id,
        **{k: v for k, v in lot_data.items() if hasattr(InventoryLot, k)},
    )
    session.add(lot)
    session.commit()
    session.refresh(lot)
    logger.info(
        "create_lot: lot %s created for ingredient %s", lot.lot_id, ingredient_id
    )
    return lot
