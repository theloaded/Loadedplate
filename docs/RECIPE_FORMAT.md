# Recipe Format

## Overview

Recipes drive ingredient calculations, grocery lists, cook plans, labels, and profitability. Accurate recipe data is critical for the system to work correctly.

## Recipe fields

| Field | Description | Example |
|-------|-------------|---------|
| meal_name | Display name on labels and website | "Grilled Chicken & Rice" |
| active_status | Is this on the current menu? | true |
| menu_week | ISO week string | "2025-W03" |
| yield_servings | Portions per batch (usually 1 for per-serving data) | 1 |
| default_calorie_size | Default size if not specified | "standard" |
| supported_calorie_sizes | Comma-separated available sizes | "standard,large" |
| allergens | Comma-separated allergen list | "fish,sesame" |
| prep_notes | Prep instructions (not on label) | "Marinate overnight" |
| cook_notes | Cook instructions | "Grill to 165°F internal" |
| assembly_notes | Packing/plating instructions | "Portion rice first" |
| storage_notes | For label and customer | "Refrigerate up to 4 days" |
| reheating_notes | For label and customer | "Microwave 2-3 min" |
| label_notes | Extra text for meal label | "Contains: none" |

## Recipe ingredient fields

Each recipe has one or more ingredient rows with raw and cooked quantities:

| Field | Description | Example |
|-------|-------------|---------|
| raw_amount_per_serving | Amount before cooking (for grocery/cook) | 8 |
| raw_unit | Unit for raw amount | oz |
| cooked_amount_per_serving | Amount after cooking (for assembly) | 6 |
| cooked_unit | Unit for cooked amount | oz |
| unit_conversion_notes | Why raw ≠ cooked | "~25% cook loss" |
| required_or_optional | required or optional | required |
| sauce_or_spice_component | Is this a sauce or spice? | false |
| scaling_rule | How to scale (linear = multiply directly) | linear |
| prep_state | State when used | raw, cooked, steamed, roasted |

## Calorie size scaling

If you offer standard (5 oz chicken) and large (7 oz chicken) sizes, enter both amounts in the recipe. The system uses the order item's `calorie_size` to pick the right amount.

Currently the system uses a single `raw_amount_per_serving` field. To support calorie sizes:
- Add a note in `unit_conversion_notes` with the large multiplier
- Or maintain separate recipe records per calorie size

Full multi-calorie-size support is in the Phase 3 roadmap.

## Raw vs cooked quantities

The system tracks both because:
- **Raw quantities** → used for shopping (you buy raw chicken, not cooked chicken)
- **Cooked quantities** → used for assembly (you portion cooked chicken into containers)

If you don't know the cooked weight, you can leave it blank. The system will flag it as NEEDS_REVIEW when generating assembly plans. Never guess a cook-loss factor.

## Unit conversion rules

The system will NOT guess unit conversions. If ingredients are measured in different units (e.g., recipe uses oz but inventory tracks lb), the system flags the record for review.

Common conversions that are built-in (safe to use):
- oz ↔ lb (16 oz = 1 lb)
- tsp ↔ tbsp ↔ cup ↔ fl oz
- g ↔ kg
- ml ↔ l

Conversions the system CANNOT guess:
- oz raw → oz cooked (depends on cook loss for that specific protein/method)
- count → oz (depends on item size)
- bunch → oz (depends on produce density)

For these, add a `conversion_factor` to the ingredient record or enter a `custom_factor` in the recipe ingredient.

## Entering recipes

**From the dashboard:** Recipes page → "Add Recipe"

**From CSV:** Import via data_templates/recipes_template.csv and recipe_ingredients_template.csv

**From code:**
```python
from loaded_plate_ops.app.db.models import Recipe, RecipeIngredient
from loaded_plate_ops.app.db.database import get_db

with get_db() as session:
    recipe = Recipe(
        meal_name="New Meal",
        active_status=True,
        menu_week="2025-W04",
        yield_servings=1,
        default_calorie_size="standard",
        allergens="none",
        storage_notes="Refrigerate up to 4 days",
        reheating_notes="Microwave 2-3 min"
    )
    session.add(recipe)
```

## Sauce and spice components

Sauces and spices are flagged with `sauce_or_spice_component=True` in the recipe ingredient. This allows:
- Separate sauce/spice cost tracking in profitability calculations
- Separate sauce cup requirements in packing
- Proper inventory tracking (sauces are often purchased differently than proteins)

## Menu week

The `menu_week` field uses ISO week format: `YYYY-WXX`. For example, the week starting January 13, 2025 is `2025-W03`.

Use the current ISO week when adding recipes for the upcoming week. Recipes with `active_status=False` are not shown on the dashboard's active menu pages.
