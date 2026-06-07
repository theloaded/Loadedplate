"""Recipe retrieval and ingredient-scaling logic."""

from __future__ import annotations

from collections import defaultdict
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    Order,
    OrderItem,
    Recipe,
    RecipeIngredient,
)
from loaded_plate_ops.app.utils.logging import get_logger
from loaded_plate_ops.app.utils.units import ScaledIngredient, UnitConversionRequired, scale_ingredient

logger = get_logger("loaded_plate_ops.services.recipe_service")


def get_recipes(session: Session, active_only: bool = True) -> list[Recipe]:
    """Return all recipes, optionally limited to active ones."""
    stmt = select(Recipe)
    if active_only:
        stmt = stmt.where(Recipe.active_status.is_(True))
    stmt = stmt.order_by(Recipe.meal_name)
    return list(session.scalars(stmt).all())


def get_recipe(session: Session, recipe_id: int) -> Recipe | None:
    """Return a single Recipe by primary key or None."""
    return session.get(Recipe, recipe_id)


def calculate_ingredient_needs(
    session: Session, recipe_id: int, servings: int
) -> list[ScaledIngredient]:
    """Scale all recipe ingredients for the given number of servings.

    Uses utils.units.scale_ingredient for each RecipeIngredient row.
    If a conversion factor is needed but missing the ScaledIngredient will
    have needs_review=True.
    """
    recipe = session.get(Recipe, recipe_id)
    if recipe is None:
        raise ValueError(f"Recipe {recipe_id} not found")

    results: list[ScaledIngredient] = []

    for ri in recipe.recipe_ingredients:
        ingredient_name = (
            ri.ingredient.ingredient_name if ri.ingredient else f"ingredient_{ri.ingredient_id}"
        )

        # Prefer raw amount; fall back to cooked amount.
        amount = ri.raw_amount_per_serving
        unit = ri.raw_unit
        custom_factor: float | None = None

        if amount is None:
            amount = ri.cooked_amount_per_serving
            unit = ri.cooked_unit

        if amount is None:
            results.append(
                ScaledIngredient(
                    ingredient_name=ingredient_name,
                    scaled_amount=0.0,
                    unit=unit or "unknown",
                    needs_review=True,
                    review_reason="No amount per serving defined on recipe ingredient",
                )
            )
            continue

        # Retrieve ingredient-level conversion factor if available.
        if ri.ingredient and ri.ingredient.conversion_factor:
            custom_factor = ri.ingredient.conversion_factor

        try:
            scaled = scale_ingredient(
                ingredient_name=ingredient_name,
                amount_per_serving=amount,
                unit=unit or "unit",
                servings=servings,
                custom_factor=custom_factor,
            )
        except UnitConversionRequired as exc:
            scaled = ScaledIngredient(
                ingredient_name=ingredient_name,
                scaled_amount=0.0,
                unit=unit or "unknown",
                needs_review=True,
                review_reason=str(exc),
            )

        results.append(scaled)

    return results


def calculate_order_ingredient_needs(session: Session, order_id: int) -> list[dict]:
    """Aggregate ingredient needs across all items in an order.

    For each OrderItem that has an associated recipe, calls
    calculate_ingredient_needs for item.quantity servings and merges
    results by ingredient name.

    Returns a list of dicts:
        {ingredient_name, total_amount, unit, needs_review, review_reason}
    """
    order = session.get(Order, order_id)
    if order is None:
        raise ValueError(f"Order {order_id} not found")

    # Accumulate: key = (ingredient_name, unit)
    totals: dict[tuple[str, str], dict] = defaultdict(
        lambda: {"total_amount": 0.0, "needs_review": False, "review_reasons": []}
    )

    for item in order.order_items:
        if item.recipe_id is None:
            logger.debug(
                "calculate_order_ingredient_needs: order_item %s has no recipe — skipping",
                item.order_item_id,
            )
            continue

        try:
            scaled_list = calculate_ingredient_needs(
                session, item.recipe_id, item.quantity or 1
            )
        except ValueError as exc:
            logger.warning(
                "calculate_order_ingredient_needs: skipping item %s — %s",
                item.order_item_id,
                exc,
            )
            continue

        for scaled in scaled_list:
            key = (scaled.ingredient_name, scaled.unit)
            totals[key]["total_amount"] += scaled.scaled_amount
            if scaled.needs_review:
                totals[key]["needs_review"] = True
                totals[key]["review_reasons"].append(scaled.review_reason)

    output: list[dict] = []
    for (ingredient_name, unit), agg in totals.items():
        reasons = "; ".join(r for r in agg["review_reasons"] if r)
        output.append(
            {
                "ingredient_name": ingredient_name,
                "total_amount": round(agg["total_amount"], 4),
                "unit": unit,
                "needs_review": agg["needs_review"],
                "review_reason": reasons if reasons else None,
            }
        )

    return output
