# Operating Manual — The Loaded Plate Ops

## Weekly Workflow Overview

```
Monday/Tuesday          Wednesday             Thursday/Friday
──────────────          ─────────             ───────────────
Review new orders  →    Generate labels   →   Delivery routes
Approve orders          Generate grocery      Mileage entry
Payment follow-up       list                  Cost entry
Ingredient review       Cook plan             Post-delivery review
                        Assembly plan
```

## Step-by-step weekly workflow

### 1. Import new orders (Monday)

**Dashboard page:** New Website Orders

1. Click "Import from Google Sheets" (or "Load Demo Orders" if Sheets not connected)
2. Review each new order in the "Orders Needing Review" page
3. Check flagged fields (missing email, allergens, unclear payment type)
4. Approve each order or flag for follow-up

**Rules:**
- Never approve an order with unresolved allergen flags without confirming with the customer
- Never approve a delivery order without a valid delivery address
- Orders stay in NEEDS_REVIEW until all flags are cleared

### 2. Payment follow-up (Monday/Tuesday)

**Dashboard page:** Payment Review

1. View all orders with payment_status = UNPAID
2. Click "Generate payment link message" to draft a text or email
3. Review and approve the draft message
4. Send manually (copy-paste) or via Gmail when enabled
5. Mark payment confirmed when received

**Rules:**
- Never mark an order PAID without a confirmed payment source (Venmo, Zelle, cash receipt)
- Keep estimated order totals separate from confirmed payment amounts until payment clears

### 3. Review ingredient needs (Tuesday)

**Dashboard page:** Weekly Ingredient Needs

1. Navigate to Weekly Ingredient Needs for the current week
2. Review shortages highlighted in orange/red
3. Click "Generate Grocery List" to create a proposed shopping list
4. Review and approve the grocery list
5. Add any special items manually

### 4. Grocery shopping (Wednesday)

**Dashboard page:** Grocery List

1. Print or view the approved grocery list on your phone
2. After shopping, enter receipts in the Receipts page
3. Link receipt items to ingredients and inventory lots
4. Mark grocery run as COMPLETED

### 5. Generate cook plan (Wednesday)

**Dashboard page:** Cook Plan

1. Click "Generate cook plan for this week"
2. Review all cook tasks (proteins, grains, vegetables, sauces)
3. Adjust priorities or assign tasks if multiple people are cooking
4. Check off tasks as completed during cook day

### 6. Generate labels (Wednesday/Thursday)

**Dashboard page:** Labels

1. Click "Generate meal labels" for all approved orders
2. Review draft labels — especially allergen flags and special requests
3. Click "Approve and export" to generate PDF or CSV for printing
4. Print labels — check that each label matches the order
5. Mark labels as PRINTED once complete

**If an order changes after printing:**
- Labels are automatically flagged as NEEDS_REPRINT
- Reprint only the affected labels and void the old ones

### 7. Pack orders (Thursday/Friday)

**Dashboard page:** Packing

1. Review the packing list for each delivery day
2. Check off each order as it's packed
3. Mark packing as complete
4. Record any issues (missing items, wrong meal, damaged container)

### 8. Delivery routes (delivery day)

**Dashboard page:** Delivery Routes

1. Review the proposed delivery route for the day
2. Verify all addresses are correct
3. Approve the route
4. Mark stops complete as you deliver
5. Record any delivery issues (not home, gate code wrong, etc.)

### 9. Enter mileage (same day as delivery)

**Dashboard page:** Mileage

1. Enter odometer start/end or accept estimated miles from the route
2. Review the mileage entry
3. Click "Approve" to confirm mileage for tax tracking
4. Add grocery trip and supply pickup mileage separately

**Rules:**
- Never mark mileage as CONFIRMED without odometer or route verification
- Keep estimated mileage separate from confirmed mileage

### 10. End-of-week review (Sunday)

**Dashboard page:** Home / Today

1. Review completed orders
2. Check any open payments
3. Review cost entries for the week
4. Check profitability for each meal
5. Run backup: Settings → Backup → "Create backup now"

## Order status flow

```
NEW → NEEDS_REVIEW → APPROVED → PAYMENT_PENDING → PAID →
SCHEDULED → COOKING → COOKED → PACKING → PACKED →
OUT_FOR_DELIVERY → COMPLETED
```

At any point an order can move to CANCELLED or ISSUE.

## Exception handling

If something goes wrong (failed delivery, wrong order, quality issue):

1. Go to Refunds, Credits, and Comps page
2. Create an adjustment record (refund, credit, replacement, comp)
3. Add reason category and notes
4. Submit for approval
5. Generate customer communication draft
6. If Linear is configured, optionally create a tracking issue

## Backup routine

A backup is automatically triggered before:
- Order imports
- Inventory updates
- Receipt/cost finalization
- Mileage sync

Manual backup: Settings → Backup → "Create backup now"

Store backups on a separate drive or cloud location (see BACKUP_AND_RECOVERY.md).

## Safe mode and dry-run

The system ships with SAFE_MODE=true and DRY_RUN=true. This means:
- No emails are sent automatically
- No Google Sheets writes happen automatically
- No Linear issues are created automatically
- All proposed actions are staged for review

To enable Gmail sending (after testing): set `AUTO_SEND_EMAILS=false` and `SAFE_MODE=false` in `.env`. **Restart the app after changing `.env`.**

## Contact and support

For bugs or feature requests, create an issue in the project repository. For urgent operational problems, contact the system owner.
