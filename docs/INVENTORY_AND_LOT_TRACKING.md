# Inventory and Lot Tracking

## Inventory basics

The `inventory` table tracks current on-hand quantities for each ingredient. It is the operational source of truth for what's in stock.

**Rules:**
- Inventory is never reduced without an adjustment record
- Inventory is never estimated — only real counted quantities
- Inventory adjustments require owner approval (blocked in safe mode)

## Inventory fields

| Field | Description |
|-------|-------------|
| current_quantity | Amount currently on hand |
| unit | Measurement unit (must match recipe units or have conversion) |
| par_level | Target quantity to maintain |
| reorder_threshold | Quantity that triggers a grocery list item |
| storage_location | Where it's stored (Refrigerator A, Dry Storage, etc.) |
| expiration_date | Hard expiration |
| best_by_date | Best quality date |

## Lot tracking

Each purchase or batch is tracked as an `inventory_lot`. This supports:
- Food safety (knowing which batch of chicken was in which order)
- Cost tracking (linking purchase price to specific inventory)
- Best-by date tracking per lot
- Photo documentation of package labels

### Lot number rules

- If the package has a printed lot number → enter it in `lot_number`
- If you can't find the lot number → enter a placeholder in `pending_lot_number` and photograph the package
- Never guess or make up a lot number
- For cooked batches → the system generates a `lot_number` from the recipe, cook date, and batch sequence

### Lot photos

Store photos in `data/photos/lots/` (gitignored). Photo types:
- `photo_path` — general photo of the item
- `package_photo_path` — photo of the package
- `can_or_package_label_photo_path` — close-up of the label with lot number

### Cooked batch lots

When you cook a batch of protein, grains, or sauce:
1. Go to Cook Plan → mark the task COMPLETED
2. Enter the batch details:
   - Source lot IDs (which purchased lots were used)
   - Raw quantity used
   - Cooked quantity produced
   - Storage location
   - Best-by date for cooked product
3. System generates a lot number: `YYYYMMDD-RECIPE_ID-BATCH#`
4. This lot number can appear on meal labels

## Inventory count workflow

**Weekly (recommended):**
1. Count all ingredients physically
2. Go to Inventory page
3. For each item, click "Update Count"
4. Enter the actual counted quantity
5. Add a note ("Weekly count January 14")
6. System records the adjustment and new quantity

**Adjustment types:**
- Count correction (weekly count)
- Usage (cooking used X lbs of chicken)
- Spoilage (expired or damaged product)
- Purchase (new lot received)
- Manual correction (data entry error)

## Shortage detection

The system compares what's needed for the week's orders against what's on hand:

```
shortage = max(0, needed_quantity - on_hand_quantity)
```

If there's a shortage, a grocery list item is created. If units don't match, the record is flagged as NEEDS_REVIEW — never automatically converted.

## Packaging inventory

Packaging items (containers, bags, labels, sauce cups) are tracked separately in `packaging_inventory`. Same par level and reorder threshold logic applies.

Check packaging levels weekly. Containers and bags may need to be ordered from Amazon or a restaurant supply store — plan for 3-5 day shipping.

## Inventory import from CSV

To import initial inventory from a spreadsheet:
1. Fill in `data_templates/inventory_template.csv` with your current quantities
2. Import via the Inventory page → "Import from CSV"
3. Review the import preview before confirming

## Storage locations

Use consistent names for storage locations so the inventory page can group and sort items:
- `Refrigerator A` — main prep refrigerator
- `Refrigerator B` — secondary refrigerator
- `Freezer A` — main freezer
- `Dry Storage` — pantry/dry goods shelf
- `Pantry` — sauces, oils, condiments

You can define your own location names — consistency matters more than specific names.
