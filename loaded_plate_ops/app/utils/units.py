"""Unit conversion helpers.

Rule: NEVER guess a conversion. If a factor is unknown, raise
UnitConversionRequired so the caller can flag the record for human review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


class UnitConversionRequired(Exception):
    """Raised when a conversion factor is missing and cannot be guessed."""


# Known safe conversions (weight)
_WEIGHT_TO_OZ: dict[str, float] = {
    "oz": 1.0,
    "lb": 16.0,
    "lbs": 16.0,
    "g": 0.035274,
    "gram": 0.035274,
    "grams": 0.035274,
    "kg": 35.274,
    "kilogram": 35.274,
    "kilograms": 35.274,
}

# Known safe conversions (volume)
_VOLUME_TO_TBSP: dict[str, float] = {
    "tbsp": 1.0,
    "tablespoon": 1.0,
    "tablespoons": 1.0,
    "tsp": 1 / 3,
    "teaspoon": 1 / 3,
    "teaspoons": 1 / 3,
    "cup": 16.0,
    "cups": 16.0,
    "fl oz": 2.0,
    "fl_oz": 2.0,
    "floz": 2.0,
    "pint": 32.0,
    "pints": 32.0,
    "quart": 64.0,
    "quarts": 64.0,
    "gallon": 256.0,
    "gallons": 256.0,
    "ml": 0.067628,
    "milliliter": 0.067628,
    "milliliters": 0.067628,
    "l": 67.628,
    "liter": 67.628,
    "liters": 67.628,
}


def convert_weight(amount: float, from_unit: str, to_unit: str) -> float:
    fu = from_unit.lower().strip()
    tu = to_unit.lower().strip()
    if fu == tu:
        return amount
    if fu not in _WEIGHT_TO_OZ:
        raise UnitConversionRequired(f"Unknown weight unit '{from_unit}'")
    if tu not in _WEIGHT_TO_OZ:
        raise UnitConversionRequired(f"Unknown weight unit '{to_unit}'")
    oz = amount * _WEIGHT_TO_OZ[fu]
    return oz / _WEIGHT_TO_OZ[tu]


def convert_volume(amount: float, from_unit: str, to_unit: str) -> float:
    fu = from_unit.lower().strip()
    tu = to_unit.lower().strip()
    if fu == tu:
        return amount
    if fu not in _VOLUME_TO_TBSP:
        raise UnitConversionRequired(f"Unknown volume unit '{from_unit}'")
    if tu not in _VOLUME_TO_TBSP:
        raise UnitConversionRequired(f"Unknown volume unit '{to_unit}'")
    tbsp = amount * _VOLUME_TO_TBSP[fu]
    return tbsp / _VOLUME_TO_TBSP[tu]


def convert(amount: float, from_unit: str, to_unit: str,
            custom_factor: Optional[float] = None) -> float:
    """Convert *amount* from *from_unit* to *to_unit*.

    If units are incompatible categories and *custom_factor* is provided,
    apply it (e.g. raw oz → cooked oz with a cook-loss factor).
    Raises UnitConversionRequired when conversion is impossible.
    """
    if from_unit.lower() == to_unit.lower():
        return amount
    try:
        return convert_weight(amount, from_unit, to_unit)
    except UnitConversionRequired:
        pass
    try:
        return convert_volume(amount, from_unit, to_unit)
    except UnitConversionRequired:
        pass
    if custom_factor is not None:
        return amount * custom_factor
    raise UnitConversionRequired(
        f"Cannot convert '{from_unit}' → '{to_unit}'. "
        "Add a custom conversion factor or mark for review."
    )


@dataclass
class ScaledIngredient:
    ingredient_name: str
    scaled_amount: float
    unit: str
    needs_review: bool = False
    review_reason: str = ""


def scale_ingredient(ingredient_name: str, amount_per_serving: float,
                     unit: str, servings: int,
                     custom_factor: Optional[float] = None) -> ScaledIngredient:
    """Scale a single ingredient for *servings* portions."""
    try:
        scaled = amount_per_serving * servings
        if custom_factor:
            scaled = scaled * custom_factor
        return ScaledIngredient(ingredient_name, round(scaled, 4), unit)
    except Exception as exc:
        return ScaledIngredient(ingredient_name, 0.0, unit,
                                needs_review=True, review_reason=str(exc))
