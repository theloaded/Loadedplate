"""Tests for utils.units — unit conversions and ingredient scaling."""
import pytest

from loaded_plate_ops.app.utils.units import (
    convert_weight,
    convert_volume,
    convert,
    scale_ingredient,
    ScaledIngredient,
    UnitConversionRequired,
)


def test_weight_conversion_oz_to_lb():
    """16 oz == 1 lb."""
    result = convert_weight(16.0, "oz", "lb")
    assert result == pytest.approx(1.0)


def test_weight_conversion_lb_to_oz():
    """1 lb == 16 oz."""
    result = convert_weight(1.0, "lb", "oz")
    assert result == pytest.approx(16.0)


def test_volume_conversion_cup_to_tbsp():
    """1 cup == 16 tablespoons."""
    result = convert_volume(1.0, "cup", "tbsp")
    assert result == pytest.approx(16.0)


def test_convert_same_unit_no_op():
    """Converting from a unit to the same unit returns the same amount."""
    result = convert(5.0, "lb", "lb")
    assert result == pytest.approx(5.0)

    result2 = convert(3.0, "oz", "oz")
    assert result2 == pytest.approx(3.0)


def test_convert_unknown_unit_raises():
    """Converting an unknown unit raises UnitConversionRequired."""
    with pytest.raises(UnitConversionRequired):
        convert(1.0, "pinch", "oz")


def test_scale_ingredient():
    """scale_ingredient multiplies amount_per_serving by servings."""
    result = scale_ingredient(
        ingredient_name="Chicken",
        amount_per_serving=0.375,
        unit="lb",
        servings=5,
    )
    assert isinstance(result, ScaledIngredient)
    assert result.ingredient_name == "Chicken"
    assert result.scaled_amount == pytest.approx(1.875)  # 0.375 * 5
    assert result.unit == "lb"
    assert result.needs_review is False
