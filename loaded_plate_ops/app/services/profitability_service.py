"""Meal profitability calculation service."""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    MealProfitability,
    Recipe,
    RecipeIngredient,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.profitability_service")

# Rough default assumptions when actuals are unavailable
_DEFAULT_PACKAGING_COST = 0.75   # per meal
_DEFAULT_DELIVERY_ALLOCATION = 0.50  # per meal
_DEFAULT_LABOR_MINUTES = 15.0    # minutes per meal served


def calculate_meal_profitability(
    session: Session,
    recipe_id: int,
    menu_week: str,
    calorie_size: str,
    selling_price: float,
    labor_rate_per_hour: float = 15.0,
) -> MealProfitability:
    """Estimate costs and create/update a MealProfitability record.

    Cost components:
    - ingredient cost: sum of (raw_amount_per_serving * estimated_unit_cost) per ingredient
    - sauce/spice cost: same calculation but only for sauce_or_spice_component=True ingredients
    - packaging cost: flat default
    - labor cost: estimated_labor_minutes / 60 * labor_rate_per_hour
    - delivery allocation: flat default

    Flags if estimated_margin_percentage < settings.target_margin.
    """
    settings = get_settings()

    recipe: Optional[Recipe] = session.get(Recipe, recipe_id)
    if recipe is None:
        raise ValueError(f"Recipe {recipe_id} not found")

    # Pull recipe ingredients
    stmt = select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
    recipe_ingredients = list(session.execute(stmt).scalars().all())

    ingredient_cost = 0.0
    sauce_spice_cost = 0.0
    for ri in recipe_ingredients:
        if ri.ingredient is None:
            continue
        unit_cost = ri.ingredient.estimated_unit_cost or 0.0
        amount = ri.raw_amount_per_serving or 0.0
        line_cost = amount * unit_cost
        if ri.sauce_or_spice_component:
            sauce_spice_cost += line_cost
        else:
            ingredient_cost += line_cost

    packaging_cost = _DEFAULT_PACKAGING_COST
    labor_minutes = _DEFAULT_LABOR_MINUTES
    labor_cost = round((labor_minutes / 60.0) * labor_rate_per_hour, 4)
    delivery_allocation = _DEFAULT_DELIVERY_ALLOCATION

    total_cost = round(
        ingredient_cost + sauce_spice_cost + packaging_cost + labor_cost + delivery_allocation,
        4,
    )
    gross_profit = round(selling_price - total_cost, 4)
    margin_pct = round(gross_profit / selling_price, 4) if selling_price else 0.0

    low_margin = margin_pct < settings.target_margin
    if low_margin:
        logger.warning(
            "calculate_meal_profitability: recipe %s (%s) margin %.1f%% is below target %.1f%%",
            recipe_id,
            recipe.meal_name,
            margin_pct * 100,
            settings.target_margin * 100,
        )

    # Update or create
    existing_stmt = select(MealProfitability).where(
        MealProfitability.recipe_id == recipe_id,
        MealProfitability.menu_week == menu_week,
        MealProfitability.calorie_size == calorie_size,
    )
    record: Optional[MealProfitability] = session.execute(existing_stmt).scalars().first()

    if record is None:
        record = MealProfitability(
            recipe_id=recipe_id,
            menu_week=menu_week,
            calorie_size=calorie_size,
        )
        session.add(record)

    record.selling_price = selling_price
    record.estimated_ingredient_cost = round(ingredient_cost, 4)
    record.estimated_sauce_spice_cost = round(sauce_spice_cost, 4)
    record.estimated_packaging_cost = packaging_cost
    record.estimated_labor_minutes = labor_minutes
    record.estimated_labor_cost = labor_cost
    record.estimated_delivery_allocation = delivery_allocation
    record.estimated_total_cost = total_cost
    record.estimated_gross_profit = gross_profit
    record.estimated_margin_percentage = margin_pct
    record.calculation_date = date.today()
    if low_margin:
        record.notes = (
            f"WARNING: margin {margin_pct * 100:.1f}% is below target "
            f"{settings.target_margin * 100:.1f}%"
        )

    session.flush()
    logger.info(
        "calculate_meal_profitability: recipe=%s week=%s calorie=%s "
        "sell=$%.2f cost=$%.2f margin=%.1f%%",
        recipe_id,
        menu_week,
        calorie_size,
        selling_price,
        total_cost,
        margin_pct * 100,
    )
    return record


def get_profitability_summary(
    session: Session,
    menu_week: Optional[str] = None,
) -> list[dict]:
    """Return profitability summaries, optionally filtered by menu_week."""
    stmt = select(MealProfitability)
    if menu_week is not None:
        stmt = stmt.where(MealProfitability.menu_week == menu_week)
    stmt = stmt.order_by(MealProfitability.menu_week, MealProfitability.recipe_id)
    records = list(session.execute(stmt).scalars().all())

    result = []
    settings = get_settings()
    for r in records:
        recipe: Optional[Recipe] = session.get(Recipe, r.recipe_id) if r.recipe_id else None
        result.append({
            "profitability_id": r.profitability_id,
            "recipe_id": r.recipe_id,
            "recipe_name": recipe.meal_name if recipe else None,
            "menu_week": r.menu_week,
            "calorie_size": r.calorie_size,
            "selling_price": r.selling_price,
            "estimated_total_cost": r.estimated_total_cost,
            "estimated_gross_profit": r.estimated_gross_profit,
            "estimated_margin_percentage": r.estimated_margin_percentage,
            "below_target_margin": (
                (r.estimated_margin_percentage or 0) < settings.target_margin
            ),
            "calculation_date": r.calculation_date,
            "notes": r.notes,
        })
    return result
