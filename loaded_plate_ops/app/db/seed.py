"""Demo seed data for Loaded Plate Ops.

Call seed_demo_data(session) from the CLI or a migration script to populate
the database with realistic sample records for development / demo purposes.

The function is idempotent — it checks for existing customers and skips
the insert if data is already present.
"""

from __future__ import annotations

import logging
from datetime import date

from loaded_plate_ops.app.db.models import (
    Customer,
    DeliveryRoute,
    GroceryItem,
    GroceryRun,
    Ingredient,
    InventoryItem,
    LinearIssueRule,
    MenuCapacity,
    Order,
    OrderItem,
    Recipe,
    RecipeIngredient,
    RouteStop,
    GroceryRunStatus,
    OrderStatus,
    PaymentStatus,
    RouteStatus,
    CapacityStatus,
    RouteType,
)
from loaded_plate_ops.app.utils.dates import week_start

logger = logging.getLogger(__name__)


def seed_demo_data(session) -> None:
    """Insert demo records into the database.

    Skips silently if customers already exist (idempotent).
    Rolls back on any error and re-raises so the caller can decide how to
    handle it.
    """
    try:
        # ── Guard: skip if data already exists ───────────────
        existing = session.query(Customer).first()
        if existing is not None:
            logger.info("seed_demo_data: customers already exist — skipping seed.")
            return

        logger.info("seed_demo_data: seeding demo data…")

        current_week = week_start().isoformat()

        # ── Customers ────────────────────────────────────────
        jane = Customer(
            name="Jane Smith",
            email="jane@example.com",
            phone="555-111-2222",
            default_delivery_address="123 Maple Street, Marietta, GA 30060",
            delivery_notes="Please leave at front door if no answer",
            pickup_preference=None,
            dietary_notes="High protein, lower carbs preferred",
            allergies=None,
            customer_status="ACTIVE",
        )
        marcus = Customer(
            name="Marcus Johnson",
            email="marcus@example.com",
            phone="555-333-4444",
            default_delivery_address=None,
            delivery_notes=None,
            pickup_preference="Pickup — available 10am–12pm",
            dietary_notes=None,
            allergies="Tree nuts — severe, please avoid all cross-contamination",
            customer_status="ACTIVE",
        )
        priya = Customer(
            name="Priya Patel",
            email="priya@example.com",
            phone="555-555-6666",
            default_delivery_address="789 Oak Lane, Smyrna, GA 30080",
            delivery_notes="Gate code: #1234. Ring doorbell.",
            pickup_preference=None,
            dietary_notes="Gluten-free — celiac disease, strict cross-contamination required",
            allergies="Gluten — celiac disease, strict cross-contamination required",
            customer_status="ACTIVE",
        )
        session.add_all([jane, marcus, priya])
        session.flush()  # populate customer_ids

        # ── Recipes ──────────────────────────────────────────
        chicken_rice = Recipe(
            meal_name="Grilled Chicken & Rice",
            active_status=True,
            menu_week=current_week,
            yield_servings=1,
            default_calorie_size="standard",
            supported_calorie_sizes="standard,large",
            allergens=None,
            prep_notes="Season chicken with garlic, olive oil, lemon.",
            cook_notes="Grill at 400°F for 20 min. Rest 5 min before slicing.",
            assembly_notes="Chicken over brown rice. Sauce on side.",
            storage_notes="Refrigerate up to 5 days.",
            reheating_notes="Microwave 2–3 min covered.",
            label_notes="GF-friendly if using GF soy sauce.",
        )
        salmon_bowl = Recipe(
            meal_name="Salmon Power Bowl",
            active_status=True,
            menu_week=current_week,
            yield_servings=1,
            default_calorie_size="standard",
            supported_calorie_sizes="standard,large",
            allergens="fish",
            prep_notes="Season salmon with lemon herb blend.",
            cook_notes="Bake at 375°F for 15–18 min.",
            assembly_notes="Salmon over mixed veg and rice. Drizzle with sauce.",
            storage_notes="Refrigerate up to 4 days.",
            reheating_notes="Microwave 1.5–2 min or eat cold.",
            label_notes="Contains fish.",
        )
        turkey_pasta = Recipe(
            meal_name="Turkey Meatball Pasta",
            active_status=True,
            menu_week=current_week,
            yield_servings=1,
            default_calorie_size="standard",
            supported_calorie_sizes="standard,large",
            allergens="gluten,egg",
            prep_notes="Mix turkey with egg, breadcrumbs, seasoning. Roll into 1.5-inch balls.",
            cook_notes="Bake meatballs at 400°F for 20 min. Simmer in marinara.",
            assembly_notes="Pasta + meatballs + sauce. Sauce extra on side per request.",
            storage_notes="Refrigerate up to 5 days.",
            reheating_notes="Microwave 2–3 min covered.",
            label_notes="Contains gluten and egg. NOT gluten-free.",
        )
        bbq_beef = Recipe(
            meal_name="BBQ Beef & Sweet Potato",
            active_status=True,
            menu_week=current_week,
            yield_servings=1,
            default_calorie_size="standard",
            supported_calorie_sizes="standard,large",
            allergens=None,
            prep_notes="Season beef with dry rub. Cube sweet potatoes.",
            cook_notes="Slow cook beef 6–8 hr. Roast sweet potatoes at 425°F for 25 min.",
            assembly_notes="Shredded beef over sweet potato. BBQ sauce on side.",
            storage_notes="Refrigerate up to 5 days.",
            reheating_notes="Microwave 2–3 min covered.",
            label_notes="Naturally gluten-free. Verify BBQ sauce brand.",
        )
        session.add_all([chicken_rice, salmon_bowl, turkey_pasta, bbq_beef])
        session.flush()

        # ── Ingredients ──────────────────────────────────────
        ing_chicken = Ingredient(
            ingredient_name="Chicken Breast",
            category="protein",
            inventory_unit="lb",
            purchase_unit="lb",
            conversion_factor=1.0,
            preferred_store="Costco",
            estimated_unit_cost=4.50,
            allergen_flag=None,
            notes="Buy boneless/skinless. Freeze extras.",
        )
        ing_salmon = Ingredient(
            ingredient_name="Salmon Fillet",
            category="protein",
            inventory_unit="lb",
            purchase_unit="lb",
            conversion_factor=1.0,
            preferred_store="Costco",
            estimated_unit_cost=8.00,
            allergen_flag="fish",
            notes="Atlantic or sockeye. Keep separate from other proteins.",
        )
        ing_rice = Ingredient(
            ingredient_name="Brown Rice",
            category="grain",
            inventory_unit="lb",
            purchase_unit="lb",
            conversion_factor=1.0,
            preferred_store="Sam's Club",
            estimated_unit_cost=0.80,
            allergen_flag=None,
            notes="Whole grain brown rice. 50 lb bag from Sam's Club.",
        )
        ing_veg = Ingredient(
            ingredient_name="Mixed Vegetables",
            category="produce",
            inventory_unit="lb",
            purchase_unit="lb",
            conversion_factor=1.0,
            preferred_store="Walmart",
            estimated_unit_cost=1.50,
            allergen_flag=None,
            notes="Frozen or fresh mix — broccoli, bell pepper, zucchini.",
        )
        ing_olive_oil = Ingredient(
            ingredient_name="Olive Oil",
            category="pantry",
            inventory_unit="oz",
            purchase_unit="oz",
            conversion_factor=1.0,
            preferred_store="Walmart",
            estimated_unit_cost=0.25,
            allergen_flag=None,
            notes="Extra virgin. Use for cooking and finishing.",
        )
        ing_pasta = Ingredient(
            ingredient_name="Pasta",
            category="grain",
            inventory_unit="lb",
            purchase_unit="lb",
            conversion_factor=1.0,
            preferred_store="Walmart",
            estimated_unit_cost=0.90,
            allergen_flag="gluten",
            notes="Penne or rotini. Contains gluten — keep separate.",
        )
        session.add_all([
            ing_chicken, ing_salmon, ing_rice, ing_veg, ing_olive_oil, ing_pasta
        ])
        session.flush()

        # ── Recipe Ingredients ───────────────────────────────
        # Grilled Chicken & Rice
        session.add_all([
            RecipeIngredient(
                recipe_id=chicken_rice.recipe_id,
                ingredient_id=ing_chicken.ingredient_id,
                raw_amount_per_serving=0.375,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=chicken_rice.recipe_id,
                ingredient_id=ing_rice.ingredient_id,
                raw_amount_per_serving=0.25,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=chicken_rice.recipe_id,
                ingredient_id=ing_veg.ingredient_id,
                raw_amount_per_serving=0.20,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=chicken_rice.recipe_id,
                ingredient_id=ing_olive_oil.ingredient_id,
                raw_amount_per_serving=0.5,
                raw_unit="oz",
                required_or_optional="required",
                sauce_or_spice_component=True,
            ),
        ])

        # Salmon Power Bowl
        session.add_all([
            RecipeIngredient(
                recipe_id=salmon_bowl.recipe_id,
                ingredient_id=ing_salmon.ingredient_id,
                raw_amount_per_serving=0.375,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=salmon_bowl.recipe_id,
                ingredient_id=ing_rice.ingredient_id,
                raw_amount_per_serving=0.20,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=salmon_bowl.recipe_id,
                ingredient_id=ing_veg.ingredient_id,
                raw_amount_per_serving=0.30,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=salmon_bowl.recipe_id,
                ingredient_id=ing_olive_oil.ingredient_id,
                raw_amount_per_serving=0.5,
                raw_unit="oz",
                required_or_optional="required",
                sauce_or_spice_component=True,
            ),
        ])

        # Turkey Meatball Pasta
        session.add_all([
            RecipeIngredient(
                recipe_id=turkey_pasta.recipe_id,
                ingredient_id=ing_pasta.ingredient_id,
                raw_amount_per_serving=0.25,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=turkey_pasta.recipe_id,
                ingredient_id=ing_veg.ingredient_id,
                raw_amount_per_serving=0.10,
                raw_unit="lb",
                required_or_optional="optional",
            ),
            RecipeIngredient(
                recipe_id=turkey_pasta.recipe_id,
                ingredient_id=ing_olive_oil.ingredient_id,
                raw_amount_per_serving=0.25,
                raw_unit="oz",
                required_or_optional="required",
                sauce_or_spice_component=True,
            ),
        ])

        # BBQ Beef & Sweet Potato
        session.add_all([
            RecipeIngredient(
                recipe_id=bbq_beef.recipe_id,
                ingredient_id=ing_veg.ingredient_id,
                raw_amount_per_serving=0.30,
                raw_unit="lb",
                required_or_optional="required",
            ),
            RecipeIngredient(
                recipe_id=bbq_beef.recipe_id,
                ingredient_id=ing_olive_oil.ingredient_id,
                raw_amount_per_serving=0.25,
                raw_unit="oz",
                required_or_optional="required",
                sauce_or_spice_component=True,
            ),
        ])
        session.flush()

        # ── Inventory ────────────────────────────────────────
        today = date.today()
        session.add_all([
            InventoryItem(
                ingredient_id=ing_chicken.ingredient_id,
                current_quantity=12.0,
                unit="lb",
                par_level=10.0,
                reorder_threshold=4.0,
                storage_location="Freezer A",
            ),
            InventoryItem(
                ingredient_id=ing_salmon.ingredient_id,
                current_quantity=6.0,
                unit="lb",
                par_level=5.0,
                reorder_threshold=2.0,
                storage_location="Freezer A",
            ),
            InventoryItem(
                ingredient_id=ing_rice.ingredient_id,
                current_quantity=20.0,
                unit="lb",
                par_level=15.0,
                reorder_threshold=5.0,
                storage_location="Dry Storage",
            ),
            InventoryItem(
                ingredient_id=ing_veg.ingredient_id,
                current_quantity=8.0,
                unit="lb",
                par_level=8.0,
                reorder_threshold=3.0,
                storage_location="Freezer B",
            ),
            InventoryItem(
                ingredient_id=ing_olive_oil.ingredient_id,
                current_quantity=64.0,
                unit="oz",
                par_level=32.0,
                reorder_threshold=16.0,
                storage_location="Dry Storage",
            ),
            InventoryItem(
                ingredient_id=ing_pasta.ingredient_id,
                current_quantity=5.0,
                unit="lb",
                par_level=4.0,
                reorder_threshold=2.0,
                storage_location="Dry Storage",
            ),
        ])
        session.flush()

        # ── Orders ───────────────────────────────────────────
        ws = week_start()
        # Tuesday of current week
        tuesday = ws.replace(day=ws.day + (1 - ws.weekday()) % 7)
        # Wednesday
        wednesday = ws.replace(day=ws.day + (2 - ws.weekday()) % 7)
        # Friday
        friday = ws.replace(day=ws.day + (4 - ws.weekday()) % 7)

        order1 = Order(
            website_order_id="WO-SEED-001",
            google_sheet_row_id="row_2",
            customer_id=jane.customer_id,
            order_date=today,
            requested_delivery_date=tuesday,
            delivery_or_pickup="DELIVERY",
            delivery_address="123 Maple Street, Marietta, GA 30060",
            county="Cobb",
            delivery_day="Tuesday",
            order_status=OrderStatus.APPROVED.value,
            payment_status=PaymentStatus.PAID.value,
            payment_type="Venmo",
            customer_notes="Please leave at front door if no answer",
            internal_notes="Demo order 1 — Jane Smith",
        )
        order2 = Order(
            website_order_id="WO-SEED-002",
            google_sheet_row_id="row_3",
            customer_id=marcus.customer_id,
            order_date=today,
            requested_delivery_date=wednesday,
            delivery_or_pickup="PICKUP",
            delivery_address=None,
            county=None,
            delivery_day="Wednesday",
            order_status=OrderStatus.NEEDS_REVIEW.value,
            payment_status=PaymentStatus.UNPAID.value,
            payment_type="Cash App",
            customer_notes="Will pick up between 10am–12pm",
            internal_notes="Demo order 2 — Marcus Johnson. NUT ALLERGY — flag for kitchen.",
            needs_review_reason="Payment not yet received. Verify nut-free prep.",
        )
        order3 = Order(
            website_order_id="WO-SEED-003",
            google_sheet_row_id="row_4",
            customer_id=priya.customer_id,
            order_date=today,
            requested_delivery_date=friday,
            delivery_or_pickup="DELIVERY",
            delivery_address="789 Oak Lane, Smyrna, GA 30080",
            county="Cobb",
            delivery_day="Friday",
            order_status=OrderStatus.APPROVED.value,
            payment_status=PaymentStatus.PAID.value,
            payment_type="Zelle",
            customer_notes="Gate code: #1234. Ring doorbell.",
            internal_notes="Demo order 3 — Priya Patel. CELIAC — strict GF required.",
        )
        session.add_all([order1, order2, order3])
        session.flush()

        # ── Order Items ──────────────────────────────────────
        # Order 1: 5x Chicken Rice (large) + 5x Salmon Bowl (standard)
        session.add_all([
            OrderItem(
                order_id=order1.order_id,
                recipe_id=chicken_rice.recipe_id,
                meal_name="Grilled Chicken & Rice",
                quantity=5,
                calorie_size="large",
                macro_request="High protein, lower carbs on the rice bowl",
                sauce_options="Teriyaki on chicken",
                spice_level="Mild",
            ),
            OrderItem(
                order_id=order1.order_id,
                recipe_id=salmon_bowl.recipe_id,
                meal_name="Salmon Power Bowl",
                quantity=5,
                calorie_size="standard",
                sauce_options="Lemon herb on salmon",
                spice_level="Mild",
            ),
        ])

        # Order 2: 5x Turkey Meatball Pasta (standard)
        session.add_all([
            OrderItem(
                order_id=order2.order_id,
                recipe_id=turkey_pasta.recipe_id,
                meal_name="Turkey Meatball Pasta",
                quantity=5,
                calorie_size="standard",
                sauce_options="Marinara on the side",
                spice_level="Medium",
                substitutions="No pine nuts in pasta",
                allergen_flags="Tree nuts — severe",
            ),
        ])

        # Order 3: 4x BBQ Beef (large) + 4x Chicken Rice (standard)
        session.add_all([
            OrderItem(
                order_id=order3.order_id,
                recipe_id=bbq_beef.recipe_id,
                meal_name="BBQ Beef & Sweet Potato",
                quantity=4,
                calorie_size="large",
                sauce_options="BBQ sauce on the side",
                spice_level="Mild",
                allergen_flags="Gluten — celiac, verify GF BBQ sauce",
            ),
            OrderItem(
                order_id=order3.order_id,
                recipe_id=chicken_rice.recipe_id,
                meal_name="Grilled Chicken & Rice",
                quantity=4,
                calorie_size="standard",
                macro_request="Gluten-free everything — very important",
                sauce_options="Plain olive oil on chicken",
                spice_level="Mild",
                substitutions="Swap brown rice for cauliflower rice",
                allergen_flags="Gluten — celiac, use dedicated GF equipment",
            ),
        ])
        session.flush()

        # ── Menu Capacity ─────────────────────────────────────
        for recipe, max_qty, sold in [
            (chicken_rice, 40, 9),   # 5 (order1) + 4 (order3)
            (salmon_bowl, 30, 5),
            (turkey_pasta, 25, 5),
            (bbq_beef, 25, 4),
        ]:
            session.add(MenuCapacity(
                menu_week=current_week,
                recipe_id=recipe.recipe_id,
                max_quantity_available=max_qty,
                quantity_sold=sold,
                quantity_remaining=max_qty - sold,
                sold_out_status=False,
                capacity_status=CapacityStatus.OPEN.value,
                notes="Demo capacity record",
            ))
        session.flush()

        # ── Grocery Run ───────────────────────────────────────
        grocery_run = GroceryRun(
            week_start_date=ws,
            status=GroceryRunStatus.DRAFT.value,
            estimated_total=87.50,
            notes="Demo grocery run — needs approval before shopping.",
        )
        session.add(grocery_run)
        session.flush()

        session.add_all([
            GroceryItem(
                grocery_run_id=grocery_run.grocery_run_id,
                ingredient_id=ing_chicken.ingredient_id,
                category="protein",
                needed_quantity=8.0,
                on_hand_quantity=12.0,
                shortage_quantity=0.0,
                suggested_buy_quantity=0.0,
                purchase_unit="lb",
                estimated_unit_cost=4.50,
                estimated_total_cost=0.0,
                preferred_store="Costco",
                urgency="low",
                status="SUFFICIENT",
                notes="Enough on hand for this week",
            ),
            GroceryItem(
                grocery_run_id=grocery_run.grocery_run_id,
                ingredient_id=ing_salmon.ingredient_id,
                category="protein",
                needed_quantity=6.0,
                on_hand_quantity=6.0,
                shortage_quantity=0.0,
                suggested_buy_quantity=4.0,
                purchase_unit="lb",
                estimated_unit_cost=8.00,
                estimated_total_cost=32.00,
                preferred_store="Costco",
                urgency="medium",
                status="NEEDED",
                notes="Buy extra to maintain par",
            ),
            GroceryItem(
                grocery_run_id=grocery_run.grocery_run_id,
                ingredient_id=ing_veg.ingredient_id,
                category="produce",
                needed_quantity=5.0,
                on_hand_quantity=8.0,
                shortage_quantity=0.0,
                suggested_buy_quantity=5.0,
                purchase_unit="lb",
                estimated_unit_cost=1.50,
                estimated_total_cost=7.50,
                preferred_store="Walmart",
                urgency="low",
                status="NEEDED",
                notes="Restock to par",
            ),
            GroceryItem(
                grocery_run_id=grocery_run.grocery_run_id,
                ingredient_id=ing_pasta.ingredient_id,
                category="grain",
                needed_quantity=2.0,
                on_hand_quantity=5.0,
                shortage_quantity=0.0,
                suggested_buy_quantity=0.0,
                purchase_unit="lb",
                estimated_unit_cost=0.90,
                estimated_total_cost=0.0,
                preferred_store="Walmart",
                urgency="low",
                status="SUFFICIENT",
                notes="Adequate stock",
            ),
        ])
        session.flush()

        # ── Delivery Route ────────────────────────────────────
        route = DeliveryRoute(
            route_date=tuesday,
            route_type=RouteType.DELIVERY.value,
            delivery_day="Tuesday",
            county_or_zone="Cobb",
            start_location="Home Kitchen, Atlanta, GA",
            end_location="Home Kitchen, Atlanta, GA",
            route_status=RouteStatus.PROPOSED.value,
            estimated_miles=13.5,
            estimated_drive_time_minutes=36,
            route_provider="manual",
            optimized_by_provider=False,
            map_link=(
                "https://www.google.com/maps/dir/"
                "Home+Kitchen+Atlanta+GA/"
                "123+Maple+Street+Marietta+GA+30060/"
                "789+Oak+Lane+Smyrna+GA+30080/"
                "Home+Kitchen+Atlanta+GA"
            ),
            notes="Demo delivery route — Tuesday Cobb County drops",
        )
        session.add(route)
        session.flush()

        session.add_all([
            RouteStop(
                route_id=route.route_id,
                stop_number=1,
                order_id=order1.order_id,
                customer_id=jane.customer_id,
                customer_name="Jane Smith",
                address="123 Maple Street, Marietta, GA 30060",
                phone="555-111-2222",
                delivery_or_pickup="DELIVERY",
                order_size="10",
                bags_needed=2,
                delivery_notes="Leave at front door if no answer",
            ),
            RouteStop(
                route_id=route.route_id,
                stop_number=2,
                order_id=order3.order_id,
                customer_id=priya.customer_id,
                customer_name="Priya Patel",
                address="789 Oak Lane, Smyrna, GA 30080",
                phone="555-555-6666",
                delivery_or_pickup="DELIVERY",
                order_size="8",
                bags_needed=2,
                delivery_notes="Gate code: #1234. Ring doorbell.",
                gate_code_or_access_notes="#1234",
            ),
        ])
        session.flush()

        # ── Linear Issue Rules ────────────────────────────────
        session.add_all([
            LinearIssueRule(
                rule_name="payment_overdue",
                trigger_type="payment_overdue",
                enabled=False,
                priority=2,
                title_template="[Payment Overdue] {customer_name} — Order #{order_id}",
                description_template=(
                    "Order #{order_id} for {customer_name} is unpaid and past due.\n"
                    "Payment type: {payment_type}\nAmount due: {order_total}"
                ),
                notes="Fires when an order passes the payment deadline unpaid.",
            ),
            LinearIssueRule(
                rule_name="backup_failed",
                trigger_type="backup_failed",
                enabled=False,
                priority=1,
                title_template="[Backup Failed] {backup_date}",
                description_template=(
                    "Scheduled database backup failed on {backup_date}.\n"
                    "Error: {error_message}"
                ),
                notes="Fires when the automated backup does not complete successfully.",
            ),
            LinearIssueRule(
                rule_name="capacity_near_limit",
                trigger_type="capacity_near_limit",
                enabled=False,
                priority=3,
                title_template="[Capacity Warning] {meal_name} — {percent_full}% full",
                description_template=(
                    "{meal_name} is at {percent_full}% capacity for week {menu_week}.\n"
                    "Sold: {quantity_sold} / Max: {max_quantity_available}"
                ),
                notes="Fires when a recipe's sold quantity exceeds the warning threshold.",
            ),
            LinearIssueRule(
                rule_name="label_reprint_needed",
                trigger_type="label_reprint_needed",
                enabled=False,
                priority=3,
                title_template="[Label Reprint] Order #{order_id} — {customer_name}",
                description_template=(
                    "Labels for order #{order_id} ({customer_name}) need reprinting.\n"
                    "Reason: {reprint_reason}"
                ),
                notes="Fires when an order's labels are marked NEEDS_REPRINT.",
            ),
            LinearIssueRule(
                rule_name="order_change_after_cutoff",
                trigger_type="order_change_after_cutoff",
                enabled=False,
                priority=2,
                title_template="[Post-Cutoff Change] Order #{order_id} — {customer_name}",
                description_template=(
                    "Order #{order_id} for {customer_name} was modified after the cutoff date.\n"
                    "Changed field: {changed_field}\n"
                    "Old value: {old_value}\n"
                    "New value: {new_value}"
                ),
                notes="Fires when any field on a locked order is changed.",
            ),
        ])
        session.flush()

        session.commit()
        logger.info(
            "seed_demo_data: complete — 3 customers, 4 recipes, 6 ingredients, "
            "3 orders, 1 grocery run, 1 delivery route, 5 Linear rules inserted."
        )

    except Exception as exc:  # noqa: BLE001
        session.rollback()
        logger.error("seed_demo_data: error during seed — rolling back. %s", exc)
        raise
