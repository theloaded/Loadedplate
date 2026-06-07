# Tax and Cash Flow Tracking

## Overview

The Loaded Plate Ops tracks business finances in two ways:
1. **Estimated costs** — from grocery lists and recipe ingredient costs
2. **Confirmed costs** — from entered receipts only

**Critical rule: Never use estimated costs for tax filing. Only confirmed receipt-based costs count.**

## Cost entry types

| Type | Source | Use for |
|------|--------|---------|
| ESTIMATED | Grocery list, recipe cost calculation | Planning and profitability estimates |
| CONFIRMED | Manual receipt entry | Tax deductions, bookkeeping |

Estimated and confirmed values are stored in separate columns and never mixed in reports.

## Receipt entry workflow

1. Keep all receipts from grocery trips and supply purchases
2. Enter receipts in the Receipts & Costs page
3. For each receipt, add individual line items:
   - Link each item to an ingredient (for food) or packaging item
   - Enter item cost and sales tax separately
   - Note the tax category (food ingredients usually tax-exempt; packaging is taxable in most states)
4. Mark the receipt as CONFIRMED
5. System creates a corresponding cost_entry record with `estimated_or_confirmed=CONFIRMED`

## Sales tax

Track sales tax paid on your purchases separately from item cost. Food ingredients are typically exempt from sales tax; packaging materials, labels, and supplies are taxable.

Set your state's sales tax rate in `.env`:
```
SALES_TAX_RATE=0.08
```

This is used for purchase tax estimates. Always confirm actual tax from receipts.

## Quarterly tax records

The `tax_cashflow` table stores quarterly summaries for owner/accountant review:

| Field | What it means |
|-------|---------------|
| sales_total | Total revenue from orders in the period |
| sales_tax_collected | Sales tax collected (if applicable in your state) |
| sales_tax_due_estimate | Estimated sales tax owed to state |
| federal_income_tax_estimate | Estimated quarterly federal tax (25-30% of profit) |
| quarterly_tax_estimate | Total estimated quarterly payment |
| confirmed_expenses | Sum of confirmed cost entries |
| estimated_expenses | Sum of estimated cost entries |

These are estimates only. Your accountant should review and adjust before filing.

## Mileage deductions

Confirmed mileage automatically calculates:
```
deduction = actual_miles × IRS_MILEAGE_RATE
```

Export confirmed mileage for your accountant or tax software at year-end.

## Profitability tracking

The system estimates meal-level profitability:
```
gross_profit = selling_price - (ingredients + sauces + packaging + labor + delivery_allocation)
margin = gross_profit / selling_price
```

This uses `estimated_unit_cost` from the ingredients table — not confirmed receipt costs. It's useful for pricing decisions but should not be used for tax reporting.

## Important disclaimers

- The system is NOT a replacement for accounting software or a licensed accountant
- All tax estimates in this system are for planning purposes only
- Food sales tax rules vary by state — consult your accountant
- Home kitchen vs commercial kitchen rules vary by state
- Quarterly estimated tax payments (Form 1040-ES) have deadlines — set reminders
- Keep all physical receipts for 7 years

## What to give your accountant

At tax time, export:
1. **Confirmed cost entries** — Costs → "Export Confirmed Expenses to CSV"
2. **Confirmed mileage log** — Mileage → "Export Confirmed Mileage to CSV"
3. **Sales summary** — Home → "Export Revenue Summary"
4. **Quarterly tax cashflow records** — Tax & Cash Flow page

Do NOT give your accountant estimated values — clearly label everything as CONFIRMED or ESTIMATED.
