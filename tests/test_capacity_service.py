"""Tests for capacity_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    CapacityStatus,
    MenuCapacity,
    Recipe,
)
from loaded_plate_ops.app.services.capacity_service import (
    check_capacity,
    emergency_pause,
    update_capacity,
)

MENU_WEEK = "2026-W23"


def _make_recipe(session, name="Capacity Test Meal"):
    recipe = Recipe(meal_name=name, active_status=True, yield_servings=1)
    session.add(recipe)
    session.flush()
    return recipe


def _make_capacity(session, recipe, max_qty=50, sold=0):
    cap = MenuCapacity(
        recipe_id=recipe.recipe_id,
        menu_week=MENU_WEEK,
        max_quantity_available=max_qty,
        quantity_sold=sold,
        quantity_remaining=max_qty - sold,
        sold_out_status=False,
        capacity_status=CapacityStatus.OPEN.value,
    )
    session.add(cap)
    session.flush()
    return cap


def test_check_capacity_open(session):
    """Capacity available returns status='ok'."""
    recipe = _make_recipe(session, "Open Meal")
    _make_capacity(session, recipe, max_qty=50, sold=10)

    result = check_capacity(session, recipe.recipe_id, MENU_WEEK, additional_quantity=1)
    assert result["status"] == "ok"
    assert result["warning"] is None


def test_check_capacity_near_limit(session):
    """More than 80% filled returns status='warning'."""
    recipe = _make_recipe(session, "Near Limit Meal")
    # 42 sold out of 50 = 84% — above 80% threshold
    _make_capacity(session, recipe, max_qty=50, sold=42)

    result = check_capacity(session, recipe.recipe_id, MENU_WEEK, additional_quantity=1)
    assert result["status"] == "warning"
    assert result["warning"] is not None


def test_emergency_pause(session):
    """emergency_pause sets capacity_status to PAUSED."""
    recipe = _make_recipe(session, "Paused Meal")
    _make_capacity(session, recipe, max_qty=50, sold=5)

    paused = emergency_pause(session, recipe.recipe_id, MENU_WEEK, reason="Supply issue")
    assert paused.capacity_status == CapacityStatus.PAUSED
    assert paused.reason == "Supply issue"

    # check_capacity should return paused
    result = check_capacity(session, recipe.recipe_id, MENU_WEEK)
    assert result["status"] == "paused"


def test_update_capacity_quantity(session):
    """update_capacity correctly increments quantity_sold."""
    recipe = _make_recipe(session, "Update Capacity Meal")
    _make_capacity(session, recipe, max_qty=50, sold=10)

    updated = update_capacity(session, recipe.recipe_id, MENU_WEEK, quantity_sold_delta=5)
    assert updated.quantity_sold == 15
    assert updated.quantity_remaining == 35
