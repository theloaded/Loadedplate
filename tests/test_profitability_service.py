"""Tests for profitability_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    Ingredient,
    MealProfitability,
    Recipe,
    RecipeIngredient,
)
from loaded_plate_ops.app.services.profitability_service import (
    calculate_meal_profitability,
)

MENU_WEEK = "2026-W23"


def _make_recipe(session, name="Profit Test Meal"):
    recipe = Recipe(meal_name=name, active_status=True, yield_servings=1)
    session.add(recipe)
    session.flush()
    return recipe


def _add_ingredient(session, recipe, name="Test Ingredient", amount=0.5, cost=4.00, sauce=False):
    ing = Ingredient(
        ingredient_name=name,
        inventory_unit="lb",
        purchase_unit="lb",
        estimated_unit_cost=cost,
        conversion_factor=1.0,
    )
    session.add(ing)
    session.flush()

    ri = RecipeIngredient(
        recipe_id=recipe.recipe_id,
        ingredient_id=ing.ingredient_id,
        raw_amount_per_serving=amount,
        raw_unit="lb",
        sauce_or_spice_component=sauce,
    )
    session.add(ri)
    session.flush()
    return ing, ri


def test_calculate_profitability(session):
    """Creates MealProfitability record with calculated margin."""
    recipe = _make_recipe(session, "Profit Meal A")
    _add_ingredient(session, recipe, name="Chicken", amount=0.375, cost=4.50)

    record = calculate_meal_profitability(
        session,
        recipe_id=recipe.recipe_id,
        menu_week=MENU_WEEK,
        calorie_size="standard",
        selling_price=12.00,
    )
    assert record.profitability_id is not None
    assert record.selling_price == 12.00
    assert record.estimated_total_cost is not None
    assert record.estimated_margin_percentage is not None
    assert record.estimated_gross_profit is not None
    # Margin should be between 0 and 1
    assert 0 <= record.estimated_margin_percentage <= 1


def test_low_margin_flagged(session):
    """Meal below target_margin has a warning note on the record."""
    recipe = _make_recipe(session, "Low Margin Meal")
    # Make ingredient expensive so margin is low
    _add_ingredient(session, recipe, name="Expensive Ingredient", amount=1.0, cost=10.00)

    # selling_price=$2 will definitely be below target_margin=0.35
    record = calculate_meal_profitability(
        session,
        recipe_id=recipe.recipe_id,
        menu_week=MENU_WEEK,
        calorie_size="standard",
        selling_price=2.00,
    )
    # With high ingredient cost vs low selling price, margin will be negative/very low
    assert record.estimated_margin_percentage is not None
    assert record.estimated_margin_percentage < 0.35
    # Should have a warning note
    assert record.notes is not None
    assert "WARNING" in record.notes or "below target" in record.notes.lower()
