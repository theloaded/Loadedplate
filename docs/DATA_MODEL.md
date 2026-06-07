# Data Model Reference

All tables are in the SQLite database at `data/loaded_plate.db`. Models are defined in `loaded_plate_ops/app/db/models.py`.

## Core entities

### customers
Primary source of customer identity. Created from order imports; updated as new info arrives.
- `customer_id` PK
- `name`, `email`, `phone` — contact info (PII, redacted from logs)
- `default_delivery_address`, `delivery_notes` — delivery preferences
- `dietary_notes`, `allergies` — always reviewed on first order
- `customer_status` — ACTIVE | INACTIVE

### orders
Operational source of truth for each order. One order per website submission.
- `order_id` PK
- `website_order_id` — deduplicated against Google Sheet
- `customer_id` FK → customers
- `order_status` — see status flow in OPERATING_MANUAL.md
- `payment_status` — UNPAID | PENDING | PAID | PARTIAL | REFUNDED | COMPED
- `order_locked` — prevents changes after production milestone
- `needs_review_reason` — human-readable flags for dashboard

### order_items
One row per meal per order. Supports custom calorie size, macro, sauce, spice, subs, allergens.
- `order_id` FK → orders
- `recipe_id` FK → recipes (nullable — must match manually if order text is ambiguous)

## Recipe and ingredient tables

### recipes
One recipe per menu item. Includes prep/cook/assembly/storage/reheating notes.
- `menu_week` — ISO week string (e.g., "2025-W03")
- `supported_calorie_sizes` — comma-separated list

### recipe_ingredients
Join table: recipe ↔ ingredient with amounts.
- `raw_amount_per_serving` / `raw_unit` — used for shopping and cook planning
- `cooked_amount_per_serving` / `cooked_unit` — used for assembly planning
- Missing conversion factor → flagged as NEEDS_REVIEW (never guessed)

### ingredients
Master ingredient list. Used for recipe scaling, inventory, and grocery lists.
- `conversion_factor` — how many inventory_units per purchase_unit (e.g., 128 oz per bottle)
- `estimated_unit_cost` — used for profitability estimates (not confirmed costs)

## Inventory tables

### inventory
Current on-hand quantities. Never reduced without an adjustment record.
- One row per ingredient
- `par_level` — target quantity
- `reorder_threshold` — triggers grocery list item

### inventory_lots
Tracks individual purchase lots for food safety and cost traceability.
- `lot_number` — from package label when available
- `pending_lot_number` — owner-assigned until official lot # found
- `photo_path`, `package_photo_path` — stored in data/photos/ (gitignored)

### cooked_batches
Tracks what was cooked each cook day. Links source lots → cooked output.
- `generated_lot_number` — created when batch is recorded

## Financial tables

### receipts / receipt_items
Real purchase receipts. Only source of confirmed cost data.
- `estimated_or_confirmed` = "CONFIRMED" on cost_entries created from receipts

### cost_entries
All business expenses. Estimated entries come from grocery lists; confirmed from receipts.
- `estimated_or_confirmed` — ESTIMATED | CONFIRMED (never mix for tax reporting)

### tax_cashflow
Quarterly tax and cash-flow summaries for owner/accountant review.
- All values are estimates until an accountant confirms

## Operations tables

### delivery_routes / route_stops
Delivery route per day. One stop per order.
- `route_status` — PROPOSED → APPROVED → IN_PROGRESS → COMPLETED
- `approval_status` — route must be approved before mileage is created

### mileage_entries
Tax-deductible business mileage.
- `estimated_miles` vs `actual_miles` — always kept separate
- `confirmation_status` — PROPOSED → APPROVED → CONFIRMED
- `mileage_rate` — IRS rate at time of entry (set in .env)

### cook_plan_tasks / assembly_plan_tasks
Generated task lists for cooking and assembly days. Grouped by recipe and delivery day.

## Label and packing tables

### labels / label_batches
One label per order item (meal label) plus one per order (packing label).
- `label_status` — DRAFT → READY → PRINTED → NEEDS_REPRINT → VOID
- `version_number` — increments on reprint

### packing_records
Packing supply calculations per order. Auto-calculated when order is approved.

## Exception and audit tables

### order_change_history
Every change to an order field with old/new values, who changed it, and downstream impacts.

### processing_errors
Import and sync errors. Surfaced on Processing Errors dashboard page.

### linear_links / linear_sync_log / linear_issue_rules
Linear exception tracking. Disabled by default; enabled per-rule in Settings.

### backups / sync_queue
System operations tables. Used by backup_service and sync_service.

## Relationships summary

```
Customer → Orders (1:many)
Order → OrderItems (1:many)
Order → Payments (1:many)
Order → CustomerCommunications (1:many)
Order → OrderChangeHistory (1:many)
Order → PackingRecord (1:1)
Recipe → RecipeIngredients → Ingredients
Recipe → WebsiteMenu
Recipe → MenuCapacity
Recipe → MealProfitability
InventoryLot → CookedBatch (source lots)
Receipt → ReceiptItems → InventoryLots
GroceryRun → GroceryItems → Ingredients
DeliveryRoute → RouteStops → Orders
DeliveryRoute → MileageEntries
LabelBatch → Labels → OrderItems
```
