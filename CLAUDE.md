# CLAUDE.md — Loaded Plate Ops

## What this project is

A local-first Python operations system for The Loaded Plate meal prep business. It turns website orders into a full weekly operating plan: payments, labels, packing, cook schedule, delivery routes, mileage, costs, and customer communications. All external actions require human approval.

## Critical rules (never violate)

1. **SAFE MODE** (`SAFE_MODE=true` in `.env`) blocks all external writes — emails, Linear issues, mileage sync, inventory updates, tax record finalization. Never bypass safe mode unless the user explicitly turns it off.
2. **DRY RUN** (`DRY_RUN=true`) simulates all external API calls. Always use dry_run in tests and development.
3. **Never delete records.** Use status fields (CANCELLED, VOID, etc.) instead.
4. **Never guess** unit conversions, lot numbers, allergens, or payment confirmations. Flag them as NEEDS_REVIEW.
5. **Keep estimated and confirmed values separate** everywhere (costs, mileage, taxes).
6. **Never commit** `.env`, `*.db`, logs, customer data, receipt photos, or OAuth tokens.
7. **Every external write needs a human approval step.** The system proposes; the owner approves.

## Project layout

```
loaded_plate_ops/
  app/
    config.py           ← All settings loaded from .env via pydantic-settings
    main.py             ← CLI entry point (click)
    gmail_client.py     ← Gmail integration stub (safe/dry-run mode)
    sheets_client.py    ← Google Sheets integration stub
    linear_client.py    ← Linear integration stub
    parsers/            ← Raw row → structured dict parsers
    services/           ← All business logic (no direct API calls)
    routing/            ← Route provider abstraction
    db/
      models.py         ← SQLAlchemy ORM (all 30+ tables)
      database.py       ← Engine, session factory, init_db()
      schemas.py        ← Pydantic v2 schemas
      seed.py           ← Demo data seeder
    dashboard/
      streamlit_app.py  ← Streamlit multi-page dashboard
    utils/              ← dates, units, logging, validation, file_storage
  data_templates/       ← Sample CSV files for every entity
  tests/                ← pytest suite
  docs/                 ← Operating manual, setup guides, data model docs
data/
  loaded_plate.db       ← SQLite database (gitignored)
  backups/              ← Backup files (gitignored)
  photos/               ← Receipt/package photos (gitignored)
  labels/               ← Exported label files (gitignored)
```

## How to run

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and configure .env
cp .env.example .env
# Edit .env — keep SAFE_MODE=true and DRY_RUN=true until ready for live data

# Initialize database and seed demo data
python -m loaded_plate_ops.app.main setup

# Start the Streamlit dashboard
streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py

# Run the test suite
pytest tests/ -v
```

## Adding a new service

1. Create `loaded_plate_ops/app/services/my_service.py`
2. Accept a SQLAlchemy `Session` as first parameter — do not create sessions inside services
3. For any external write: call `get_settings().assert_not_safe_mode("operation name")` before the write
4. Import models from `loaded_plate_ops.app.db.models`
5. Use `get_logger(__name__)` from `loaded_plate_ops.app.utils.logging`
6. Write tests in `tests/test_my_service.py`

## Database migrations

The project uses SQLAlchemy `Base.metadata.create_all()` for MVP (no Alembic migrations yet). To add a column, update the model and run `python -m loaded_plate_ops.app.main setup` on a fresh database. For production, Alembic is planned in Phase 15.

## External integrations (all stubbed in MVP)

| Integration | Status | What's needed |
|-------------|--------|---------------|
| Google Sheets | Stub | Service account JSON + Sheet IDs |
| Gmail | Stub | OAuth client secret + token |
| Google Maps | Stub | Maps Routes API key |
| OpenRouteService | Stub | API key |
| Linear | Stub | API key + team ID |

Set credentials in `.env`. Integration code lives in `app/*_client.py`. All clients check `settings.dry_run` and return demo data when not configured.

## Safe mode behavior

When `SAFE_MODE=true`:
- `settings.assert_not_safe_mode()` raises `PermissionError`
- External API calls log what would happen instead of executing
- Order status can still advance through all local stages
- No emails, no Linear issues, no Google Sheets writes, no mileage sync

## Data model principles

- Every table has `created_at` / `updated_at`
- Soft-delete only — status fields, never DELETE
- Audit trail for every order change (`order_change_history`)
- Estimated and confirmed values stored in separate columns
- Customer PII is redacted from logs by `utils/logging.py`

## Testing

Run tests with `pytest tests/ -v`. Tests use an in-memory SQLite database (`sqlite:///:memory:`). No real API calls are made. Seed data is loaded fresh for each test.

Key test files:
- `tests/test_database.py` — table creation
- `tests/test_models.py` — pydantic schema validation
- `tests/test_order_service.py` — order import, deduplication, status transitions
- `tests/test_recipe_service.py` — ingredient scaling, unit conversion
- `tests/test_inventory_service.py` — shortage calculation
- `tests/test_label_service.py` — label generation, reprint flags
- `tests/test_backup_service.py` — backup creation, safe mode
- `tests/test_linear_service.py` — dry-run, deduplication

## What's next

See `docs/ROADMAP.md` for the full 15-phase roadmap. MVP is Phase 0. Real Google Sheets integration is Phase 1.
