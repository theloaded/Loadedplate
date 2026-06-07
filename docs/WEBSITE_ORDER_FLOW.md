# Website Order Flow

## Overview

```
Customer fills out    Website form sends    Google Sheet          Loaded Plate Ops
website order form →  data to Google Sheet → sends email notif → imports and reviews
```

## Step 1: Customer submits order

The customer fills out a form on the website and submits. The form fields map to the order schema:

| Website field | System field |
|--------------|--------------|
| Name | customer_name |
| Email | email |
| Phone | phone |
| Delivery or Pickup | delivery_or_pickup |
| Delivery Address | delivery_address |
| County | county |
| Delivery Day | delivery_day |
| Meals selected | meals_selected |
| Order size | order_size |
| Calorie size | calorie_size |
| Macro notes | macro_requests |
| Sauce preferences | sauces |
| Spice level | spice_level |
| Substitutions | substitutions |
| Allergies | allergies |
| Special instructions | customer_notes |
| Payment type | payment_type |
| Payment status | payment_status |

## Step 2: Data lands in Google Sheets

The website form writes a new row to a Google Sheet. Each row gets a unique row ID from the sheet.

The system uses `google_sheet_row_id` to deduplicate imports. An order will not be imported twice if the same row ID already exists in the database.

## Step 3: Gmail notification (optional)

When the Google Sheet updates, Gmail may receive a notification email. The system can parse this to detect new orders before the next scheduled Sheets sync.

The `parsers/gmail_notification_parser.py` module extracts:
- Order submitter's name hint
- Sheet row reference
- Submission timestamp

## Step 4: Import to local database

The system imports the order row through these steps:

1. **SheetsClient.get_order_rows()** — reads new rows from the Sheet
2. **parse_order_row()** — normalizes and cleans the raw data
3. **import_order_from_dict()** — 
   - Deduplicates by `website_order_id` and `google_sheet_row_id`
   - Creates or updates the customer record
   - Creates the Order record with status=NEEDS_REVIEW
   - Parses `meals_selected` into individual OrderItem rows
   - Runs `validate_order_fields()` and sets `needs_review_reason` if flags exist

## Step 5: Owner reviews the order

The order appears in the "Orders Needing Review" dashboard page. The owner reviews:

- Customer info completeness (name, email required)
- Delivery address validity (for delivery orders)
- Allergen flags (always require manual review)
- Unclear fields (ambiguous meal names, missing payment type)
- Payment status (is the customer saying they paid, or is payment due?)

The owner either:
- **Approves** the order → status moves to APPROVED
- **Flags for follow-up** → adds internal notes, keeps NEEDS_REVIEW
- **Cancels** the order → status moves to CANCELLED with reason

## Step 6: Payment follow-up

For orders with payment_status=UNPAID:
1. System generates a draft payment message
2. Owner reviews and approves the message
3. Owner sends the message (manually or via Gmail if enabled)
4. When payment is received, owner marks it paid with confirmation source

## Step 7: Order is ready for production

Once an order is APPROVED and PAID, it flows into:
- Ingredient needs calculation
- Grocery list (if ingredients are short)
- Cook plan
- Label generation
- Packing records
- Delivery route (if delivery)

## Deduplication rules

An order will not be imported twice if ANY of these match an existing record:
1. `website_order_id` matches
2. `google_sheet_row_id` matches
3. `gmail_message_id` matches (if set)

If a row is updated in the sheet (customer corrected their address), import it as an order change — not a new order. The change is recorded in `order_change_history`.

## Error handling

If an import row has a problem (malformed data, missing required field):
1. A `ProcessingError` record is created
2. The row is skipped (not imported as an order)
3. The error appears in the Processing Errors dashboard page
4. Owner can manually enter the order if needed

## Demo mode

In demo mode (no Google Sheets configured), use:
```bash
python -m loaded_plate_ops.app.main import_orders
```

This imports the demo orders from `SheetsClient.DEMO_ORDERS`.

You can also import from a CSV file:
```python
import csv
from loaded_plate_ops.app.parsers.order_parser import parse_order_row
from loaded_plate_ops.app.services.order_service import import_order_from_dict
from loaded_plate_ops.app.db.database import get_db

with open("my_orders.csv") as f:
    reader = csv.DictReader(f)
    with get_db() as session:
        for row in reader:
            parsed = parse_order_row(row)
            import_order_from_dict(session, parsed)
```
