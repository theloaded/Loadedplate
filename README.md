# The Loaded Plate Ops

Local-first operations automation for The Loaded Plate meal prep business.

Turns website orders into a full weekly operating plan: payments, meal labels, packing sheets, cook schedules, delivery routes, mileage logs, grocery lists, receipt tracking, and customer communications — all requiring human approval before any external action is taken.

## Quick start

```bash
# 1. Install Python 3.12+ and dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Open .env and review settings. Safe mode and dry-run are ON by default.

# 3. Initialize database and demo data
python -m loaded_plate_ops.app.main setup

# 4. Launch the dashboard
streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py

# 5. Run tests
pytest tests/ -v
```

## Key features

| Feature | Status |
|---------|--------|
| Order import from CSV / Google Sheets | MVP (CSV local; Sheets stub) |
| Order review and approval workflow | ✅ |
| Payment tracking and reminders | ✅ |
| Customer communication drafts | ✅ |
| Recipe and ingredient scaling | ✅ |
| Inventory tracking and shortage alerts | ✅ |
| Grocery list generation | ✅ |
| Receipt and cost entry | ✅ |
| Meal and packing label generation | ✅ |
| Cook plan and assembly schedule | ✅ |
| Delivery route planning | ✅ |
| Mileage tracking (estimated + confirmed) | ✅ |
| Menu capacity controls | ✅ |
| Refunds, credits, comped meals | ✅ |
| Meal profitability calculations | ✅ |
| Order change history and audit trail | ✅ |
| Backup system | ✅ |
| Linear exception tracking | Stub (dry-run) |
| Gmail send | Stub (safe mode) |
| Google Sheets live sync | Stub (needs credentials) |
| Google Maps routing | Stub (needs API key) |

## Architecture

- **Database:** SQLite via SQLAlchemy (local, no server needed)
- **Dashboard:** Streamlit (browser-based, localhost)
- **Config:** pydantic-settings reading from `.env`
- **Safe mode:** Blocks all external writes — email, Linear, sync
- **Dry-run mode:** Simulates API calls without executing them

## Documentation

- `docs/SETUP_WINDOWS.md` — Windows installation guide
- `docs/OPERATING_MANUAL.md` — Week-by-week operating workflow
- `docs/DATA_MODEL.md` — All database tables and relationships
- `docs/GOOGLE_AUTH_SETUP.md` — Google API credentials setup
- `docs/WEBSITE_ORDER_FLOW.md` — From form submission to approved order
- `docs/RECIPE_FORMAT.md` — How to enter and manage recipes
- `docs/INVENTORY_AND_LOT_TRACKING.md` — Inventory and lot number workflow
- `docs/TAX_AND_CASHFLOW_TRACKING.md` — Cost and tax tracking guide
- `docs/LABELS_AND_PACKING.md` — Label generation and packing workflow
- `docs/DELIVERY_AND_MILEAGE.md` — Route planning and mileage logs
- `docs/CUSTOMER_COMMUNICATIONS.md` — Communication tracking and approval
- `docs/LINEAR_INTEGRATION.md` — Linear exception tracking setup
- `docs/BACKUP_AND_RECOVERY.md` — Backup and restore procedures
- `docs/ROADMAP.md` — Phase-by-phase development roadmap

## Safety rules

1. Safe mode is **ON by default** — no external writes until you turn it off
2. Dry-run mode is **ON by default** — API calls are simulated
3. No records are ever deleted — status fields deactivate them
4. Estimated and confirmed values are always kept separate
5. Customer PII is redacted from all log output
6. Every external action requires owner approval

## Configuration

Copy `.env.example` to `.env` and fill in only what you have. Everything else defaults to demo mode.

The app works fully on demo data without any credentials.

## License

Private — internal operations tool for The Loaded Plate.
