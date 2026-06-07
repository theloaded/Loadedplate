"""Tests for inventory_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    Ingredient,
    InventoryItem,
    InventoryLot,
)
from loaded_plate_ops.app.services.inventory_service import (
    check_shortage,
    adjust_inventory,
    create_lot,
)


def _make_ingredient(session, name="Test Ingredient"):
    ing = Ingredient(
        ingredient_name=name,
        inventory_unit="lb",
        purchase_unit="lb",
        estimated_unit_cost=2.00,
    )
    session.add(ing)
    session.flush()
    return ing


def _make_inventory(session, ingredient, quantity=10.0, unit="lb"):
    inv = InventoryItem(
        ingredient_id=ingredient.ingredient_id,
        current_quantity=quantity,
        unit=unit,
    )
    session.add(inv)
    session.flush()
    return inv


def test_check_shortage_no_shortage(session):
    """on_hand > needed returns shortage=0."""
    ing = _make_ingredient(session, "No Shortage Ingredient")
    _make_inventory(session, ing, quantity=10.0, unit="lb")

    result = check_shortage(session, ing.ingredient_id, needed_quantity=5.0, unit="lb")
    assert result["shortage"] == 0.0
    assert result["needs_review"] is False
    assert result["on_hand"] == 10.0


def test_check_shortage_detected(session):
    """on_hand < needed returns positive shortage."""
    ing = _make_ingredient(session, "Low Stock Ingredient")
    _make_inventory(session, ing, quantity=2.0, unit="lb")

    result = check_shortage(session, ing.ingredient_id, needed_quantity=5.0, unit="lb")
    assert result["shortage"] == pytest.approx(3.0)
    assert result["needs_review"] is True


def test_adjust_inventory_blocked_safe_mode(session):
    """adjust_inventory raises PermissionError in safe mode."""
    ing = _make_ingredient(session, "Safe Mode Ingredient")
    _make_inventory(session, ing, quantity=5.0, unit="lb")

    with pytest.raises(PermissionError, match="SAFE MODE"):
        adjust_inventory(session, ing.ingredient_id, delta=2.0, unit="lb", reason="Test add")


def test_create_lot(session):
    """create_lot creates an InventoryLot record."""
    ing = _make_ingredient(session, "Lot Ingredient")
    lot = create_lot(
        session,
        ingredient_id=ing.ingredient_id,
        lot_number="LOT-001",
        quantity_received=10.0,
        unit="lb",
        vendor="Costco",
    )
    assert lot.lot_id is not None
    assert lot.ingredient_id == ing.ingredient_id
    assert lot.lot_number == "LOT-001"
    assert lot.quantity_received == 10.0
    assert lot.vendor == "Costco"
