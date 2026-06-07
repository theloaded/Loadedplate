"""Tests for database initialization and session management."""
import pytest


def test_init_db_creates_tables(engine):
    """init_db() creates all expected tables."""
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected = {
        "customers",
        "orders",
        "recipes",
        "inventory",
        "mileage_entries",
        "backups",
        "order_items",
        "payments",
        "customer_communications",
        "ingredients",
        "recipe_ingredients",
        "grocery_runs",
        "delivery_routes",
        "route_stops",
        "labels",
        "packing_records",
        "linear_links",
        "linear_issue_rules",
        "sync_queue",
        "processing_errors",
        "backups",
    }
    for table in expected:
        assert table in tables, f"Expected table '{table}' not found in DB"


def test_get_db_context_manager(engine):
    """get_db() context manager yields a working session."""
    from loaded_plate_ops.app.db.database import get_db
    from loaded_plate_ops.app.db.models import Customer

    with get_db() as db:
        customer = Customer(
            name="Test User",
            email="test@example.com",
            customer_status="ACTIVE",
        )
        db.add(customer)

    # Verify it is retrievable in a fresh session
    with get_db() as db:
        from sqlalchemy import select
        result = db.scalar(select(Customer).where(Customer.email == "test@example.com"))
        assert result is not None
        assert result.name == "Test User"
