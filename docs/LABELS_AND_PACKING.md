# Labels and Packing

## Label types

The system generates two types of labels:

### Meal labels (one per meal per order)
Affixed to each individual meal container. Contains:
- Customer name (full name or initials, based on privacy setting)
- Order ID
- Meal name
- Calorie size
- Macro notes (if requested)
- Sauce and spice notes
- Substitutions
- Allergen/dietary flags
- Delivery or pickup day
- Storage and reheating notes (if enabled)
- Cooked batch lot number (when available)

### Packing labels (one per order)
Affixed to the outside of the delivery bag or pickup bag. Contains:
- Customer full name
- Order ID
- Delivery or Pickup indicator
- Delivery day
- Total meal count
- Bag count
- Sauce count
- Any important delivery or pickup notes
- Payment status (for internal reference)

## Generating labels

**From the dashboard:** Labels page → "Generate Meal Labels" or "Generate Packing Label"

**Labels are generated for:**
- Orders in APPROVED, PAID, SCHEDULED, COOKING, COOKED, or PACKING status
- All order items on that order

**Label status flow:**
```
DRAFT → READY → PRINTED → (NEEDS_REPRINT if order changes) → VOID
```

## Privacy setting

Set `LABEL_CUSTOMER_PRIVACY` in `.env`:
- `full_name` — "Jane Smith" on meal labels
- `initials` — "J.S." on meal labels (default)

Packing labels always show the full name.

## Label sizes

Set `LABEL_SIZE` in `.env`:
- `avery_5163` — 2" x 4" shipping labels, 10 per sheet (recommended for meal labels)
- `avery_5160` — 1" x 2-5/8" address labels, 30 per sheet (for small containers)
- `4x6` — thermal label printer format
- `custom` — define your own dimensions

## Printing labels

**Option 1: CSV export + Word/Google Docs mail merge**
1. Click "Export to CSV" on the Labels page
2. Open the CSV in Excel/Google Sheets
3. Use mail merge with your label template

**Option 2: PDF export** (Phase 4 — requires reportlab)
1. Click "Export to PDF" → choose delivery day or order
2. Print directly from the PDF

## Reprint workflow

If an order changes after labels are printed:
1. Labels are automatically flagged as NEEDS_REPRINT
2. The Labels page shows a reprint alert
3. Regenerate the affected labels
4. Print only the reprinted labels
5. Void the old labels (mark them VOID in the dashboard)

The `order_change_history` table tracks which fields triggered the reprint need.

## Packing records

A packing record is calculated for each order when it moves to PACKING status. It includes:
- Meal count (total across all order items)
- Bags needed (1 bag per 5 meals, minimum 1)
- Containers needed (1 per order item)
- Sauce cups needed (1 per sauce option per order item)
- Labels needed (meal count + 1 for packing label)

**Supply totals:** The Packing dashboard page shows totals across all orders for a delivery day, so you know how many bags, containers, and sauce cups to pull from inventory.

## Label version tracking

Each time a label is regenerated, `version_number` increments. This lets you verify that the label you're reading is the current version for the order.

## Storage notes on labels

Set `LABEL_INCLUDE_STORAGE_NOTES=true` in `.env` to include storage and reheating instructions on meal labels. These come from `recipe.storage_notes` and `recipe.reheating_notes`.

Useful for customers who are new to meal prep services.
