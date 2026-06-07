# Roadmap — The Loaded Plate Ops

## Current: MVP (Phase 0)

**Status: Complete**

All core workflows implemented locally with demo data. External integrations are stubbed with dry-run mode. Safe mode is on by default.

What works now:
- Order import from CSV and demo data
- Order review, approval, and status workflow
- Customer and payment tracking
- Communication draft system
- Recipe and ingredient scaling
- Inventory shortage detection
- Grocery list generation
- Meal and packing label generation
- Cook plan and assembly schedule
- Delivery route grouping
- Mileage tracking (estimated + confirmed)
- Menu capacity controls
- Refund, credit, and comp records
- Profitability calculations
- Order change history and audit trail
- Backup system
- Linear integration stubs (dry-run)
- Streamlit dashboard (all pages)

---

## Phase 1: Real Google Sheets order import

**Goal:** Connect the live website order sheet.

- Map real Google Sheet columns to the order schema
- Add `google_sheet_row_id` sync state to prevent duplicates
- Handle missing or changed column names gracefully
- Test with real anonymized order rows
- Add row-level sync error handling

**Needs from owner:**
- Google Sheet ID and worksheet name
- Service account JSON credentials
- Sample column mapping

---

## Phase 2: Gmail notification and customer email

**Goal:** Read order notifications from Gmail; send approved emails.

- Connect Gmail API with OAuth
- Parse new-order notification emails
- Link Gmail message IDs to orders
- Send approved payment links, confirmations, and reminders via Gmail
- Keep sending approval-based (no auto-send in MVP+1)

**Needs from owner:**
- Gmail account OAuth credentials
- Email templates for each communication type

---

## Phase 3: Recipe and inventory polish

**Goal:** Load real recipes; improve unit conversion and inventory counting.

- Import real recipe data from CSV or dashboard form
- Add recipe editing in the dashboard
- Resolve all unit conversion review flags
- Add packaging and sauce/spice rules to recipes
- Add inventory count workflow (count sheet → update quantities)
- Add lot tracking for real purchases

---

## Phase 4: Labels and packing exports

**Goal:** Print-ready label PDFs.

- Build real label templates using reportlab
- Export labels to PDF (Avery 5163 format and custom sizes)
- Add batch printing by delivery day, recipe, and order
- Add label reprint workflow with version tracking
- Support kitchen display mode (large text on tablet)

---

## Phase 5: Delivery routing and mileage sync

**Goal:** Real route maps and automated mileage export.

- Connect Google Maps Routes API or OpenRouteService
- Add address geocoding and validation
- Generate optimized routes with map links
- Export confirmed mileage to the mileage Google Sheet
- Add odometer capture via dashboard form

---

## Phase 6: Receipts, costs, and tax/cash-flow tracking

**Goal:** Real cost tracking and accountant-ready reports.

- Connect the real cost/tax tracking spreadsheet
- Add receipt photo upload (stored locally, gitignored)
- Add actual vs estimated cost comparison reports
- Add sales tax collected and expense summaries
- Export quarterly tax estimates for owner/accountant review

---

## Phase 7: Linear production integration

**Goal:** Exception tracking without manual copy-paste.

- Connect Linear API with real credentials
- Enable selected automatic triggers (failed syncs, late changes, backup failures)
- Store Linear issue IDs and URLs back in the local database
- Prevent duplicate issues
- Add Linear issue status sync back to the dashboard

---

## Phase 8: Website menu/capacity integration

**Goal:** Automatically update the website when meals sell out.

- Push menu capacity data to the website's Google Sheet
- Support sold-out status, cutoff dates, and order caps
- Add emergency pause that updates the website immediately
- Notify owner when a meal approaches capacity

---

## Phase 9: Better reporting

**Goal:** Weekly business dashboard for owner.

- Weekly sales summary (revenue, meal count, new vs repeat customers)
- Grocery spend vs sales comparison
- Margin tracking by meal over time
- Popular meals and slow sellers
- Mileage deduction running total
- Waste tracking (unused inventory)

---

## Phase 10: Forecasting improvements

**Goal:** Smarter inventory and demand predictions.

- Move from simple averages to trend-adjusted forecasts
- Flag ingredients that frequently run short
- Predict delivery volume and production load by week
- Suggest par level changes based on actual usage history

---

## Phase 11: Multi-user and roles

**Goal:** Support cook, packer, driver, and bookkeeper roles.

- Owner, cook, packer, driver, bookkeeper role definitions
- Limit tax/financial access by role
- Track completed_by on all tasks
- Add PIN or simple password per role (not full auth system)

---

## Phase 12: Mobile-friendly workflows

**Goal:** Phone/tablet usability for cooking, packing, and delivery.

- Cook plan checklist page optimized for tablet
- Packing checklist page
- Delivery stop tracking with map link launch
- Mileage entry from phone
- Receipt photo capture

---

## Phase 13: Optional SMS integration

**Goal:** Text message reminders for customers.

- Integrate Twilio or similar for SMS
- Payment reminder texts for unpaid orders
- Delivery day reminder texts
- Out-for-delivery texts
- Customer opt-out handling

---

## Phase 14: Customer reorder experience

**Goal:** Make repeat ordering easy.

- Customer order history view
- "Repeat last week's meals" shortcut for returning customers
- Reminder emails based on previous order patterns
- Loyalty notes and repeat customer tracking

---

## Phase 15: Production hardening

**Goal:** Long-term stability and reliability.

- Scheduled backups to Google Drive
- Stronger sync retry handling with alerting
- Database migration system (Alembic)
- Database restore testing and verification
- Monitoring alerts for sync failures
- Audit export for accountant review
- Performance tuning for larger order volumes
