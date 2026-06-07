"""Demand and ingredient usage forecasting service."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.db.models import (
    Forecast,
    ForecastType,
    Ingredient,
    Order,
    OrderItem,
    OrderStatus,
    Recipe,
    RecipeIngredient,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.forecasting_service")


def _week_start(d: date) -> date:
    """Return the Monday of the week containing date d."""
    return d - timedelta(days=d.weekday())


def _approved_orders_for_period(
    session: Session,
    start: date,
    end: date,
) -> list[Order]:
    stmt = select(Order).where(
        Order.order_status == OrderStatus.APPROVED,
        Order.requested_delivery_date >= start,
        Order.requested_delivery_date <= end,
    )
    return list(session.execute(stmt).scalars().all())


def forecast_meal_demand(
    session: Session,
    recipe_id: int,
    weeks_lookback: int = 8,
) -> Forecast:
    """Average weekly order quantity for a recipe over the last N weeks.

    Creates (or replaces) a Forecast record of type MEAL_DEMAND.
    """
    recipe: Optional[Recipe] = session.get(Recipe, recipe_id)
    if recipe is None:
        raise ValueError(f"Recipe {recipe_id} not found")

    today = date.today()
    lookback_start = _week_start(today) - timedelta(weeks=weeks_lookback)
    lookback_end = today - timedelta(days=1)

    # Collect weekly quantities
    weekly_totals: dict[date, int] = {}
    for week_offset in range(weeks_lookback):
        ws = _week_start(today) - timedelta(weeks=(weeks_lookback - week_offset))
        we = ws + timedelta(days=6)
        weekly_totals[ws] = 0
        orders = _approved_orders_for_period(session, ws, we)
        for order in orders:
            for item in order.order_items:
                if item.recipe_id == recipe_id:
                    weekly_totals[ws] += item.quantity

    non_zero = [v for v in weekly_totals.values() if v > 0]
    historical_avg = round(sum(weekly_totals.values()) / max(len(weekly_totals), 1), 2)
    forecast_qty = historical_avg  # simple average as the forecast
    confidence = "LOW" if len(non_zero) < 3 else ("MEDIUM" if len(non_zero) < 6 else "HIGH")

    # Upsert forecast
    stmt = select(Forecast).where(
        Forecast.forecast_type == ForecastType.MEAL_DEMAND,
        Forecast.recipe_id == recipe_id,
    )
    record: Optional[Forecast] = session.execute(stmt).scalars().first()
    if record is None:
        record = Forecast(
            forecast_type=ForecastType.MEAL_DEMAND,
            recipe_id=recipe_id,
        )
        session.add(record)

    record.forecast_period_start = lookback_start
    record.forecast_period_end = lookback_end
    record.historical_average = historical_avg
    record.forecast_quantity = forecast_qty
    record.confidence_level = confidence
    record.suggested_par_level = round(forecast_qty * 1.2, 1)  # 20% buffer
    record.suggested_reorder_quantity = round(forecast_qty, 1)
    record.notes = (
        f"Based on {weeks_lookback} weeks lookback. "
        f"Non-zero weeks: {len(non_zero)}/{weeks_lookback}."
    )
    session.flush()
    logger.info(
        "forecast_meal_demand: recipe=%s avg=%.2f/week confidence=%s",
        recipe_id,
        historical_avg,
        confidence,
    )
    return record


def forecast_ingredient_usage(
    session: Session,
    ingredient_id: int,
    weeks_lookback: int = 8,
) -> Forecast:
    """Forecast weekly ingredient usage based on historical approved orders.

    Estimates usage = sum(recipe_ingredient.raw_amount_per_serving * order_item.quantity)
    for all recipes that include this ingredient, over the lookback period.
    """
    ingredient: Optional[Ingredient] = session.get(Ingredient, ingredient_id)
    if ingredient is None:
        raise ValueError(f"Ingredient {ingredient_id} not found")

    # Get all recipe_ingredient links for this ingredient
    ri_stmt = select(RecipeIngredient).where(RecipeIngredient.ingredient_id == ingredient_id)
    recipe_ingredient_rows = list(session.execute(ri_stmt).scalars().all())
    # Build map recipe_id -> raw_amount_per_serving
    recipe_amounts: dict[int, float] = {
        ri.recipe_id: (ri.raw_amount_per_serving or 0.0)
        for ri in recipe_ingredient_rows
    }

    today = date.today()
    lookback_start = _week_start(today) - timedelta(weeks=weeks_lookback)
    lookback_end = today - timedelta(days=1)

    weekly_usage: dict[date, float] = {}
    for week_offset in range(weeks_lookback):
        ws = _week_start(today) - timedelta(weeks=(weeks_lookback - week_offset))
        we = ws + timedelta(days=6)
        weekly_usage[ws] = 0.0
        orders = _approved_orders_for_period(session, ws, we)
        for order in orders:
            for item in order.order_items:
                if item.recipe_id in recipe_amounts:
                    weekly_usage[ws] += recipe_amounts[item.recipe_id] * item.quantity

    historical_avg = round(sum(weekly_usage.values()) / max(len(weekly_usage), 1), 4)
    non_zero = [v for v in weekly_usage.values() if v > 0]
    confidence = "LOW" if len(non_zero) < 3 else ("MEDIUM" if len(non_zero) < 6 else "HIGH")

    # Upsert
    stmt = select(Forecast).where(
        Forecast.forecast_type == ForecastType.INGREDIENT_USAGE,
        Forecast.ingredient_id == ingredient_id,
    )
    record: Optional[Forecast] = session.execute(stmt).scalars().first()
    if record is None:
        record = Forecast(
            forecast_type=ForecastType.INGREDIENT_USAGE,
            ingredient_id=ingredient_id,
        )
        session.add(record)

    record.forecast_period_start = lookback_start
    record.forecast_period_end = lookback_end
    record.historical_average = historical_avg
    record.forecast_quantity = historical_avg
    record.confidence_level = confidence
    record.suggested_par_level = round(historical_avg * 1.25, 4)
    record.suggested_reorder_quantity = round(historical_avg, 4)
    record.notes = (
        f"Ingredient '{ingredient.ingredient_name}' usage over {weeks_lookback} weeks. "
        f"Unit: {ingredient.inventory_unit or 'unknown'}."
    )
    session.flush()
    logger.info(
        "forecast_ingredient_usage: ingredient=%s avg=%.4f/week confidence=%s",
        ingredient_id,
        historical_avg,
        confidence,
    )
    return record


def get_forecasts(
    session: Session,
    forecast_type: Optional[str] = None,
) -> list[Forecast]:
    """Return all forecasts, optionally filtered by type."""
    stmt = select(Forecast)
    if forecast_type is not None:
        try:
            ft = ForecastType(forecast_type)
            stmt = stmt.where(Forecast.forecast_type == ft)
        except ValueError:
            logger.warning("get_forecasts: unknown forecast_type '%s', ignoring", forecast_type)
    stmt = stmt.order_by(Forecast.forecast_id.desc())
    return list(session.execute(stmt).scalars().all())
