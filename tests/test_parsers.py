"""Tests for parsers — order_parser and gmail_notification_parser."""
import pytest

from loaded_plate_ops.app.parsers.order_parser import (
    parse_order_row,
    parse_meals_selected,
)
from loaded_plate_ops.app.parsers.gmail_notification_parser import parse_notification


def test_parse_order_row_normalizes_delivery():
    """'delivery' value becomes 'DELIVERY'."""
    row = {
        "customer_name": "Test User",
        "email": "test@example.com",
        "delivery_or_pickup": "delivery",
        "payment_type": "Venmo",
    }
    result = parse_order_row(row)
    assert result["delivery_or_pickup"] == "DELIVERY"


def test_parse_order_row_normalizes_pickup():
    """'pickup' value becomes 'PICKUP'."""
    row = {
        "customer_name": "Test User",
        "email": "test@example.com",
        "delivery_or_pickup": "pickup",
        "payment_type": "Cash",
    }
    result = parse_order_row(row)
    assert result["delivery_or_pickup"] == "PICKUP"


def test_parse_order_row_generates_website_id():
    """Missing website_order_id is auto-generated."""
    row = {
        "customer_name": "Jane Doe",
        "email": "jane@example.com",
        "delivery_or_pickup": "DELIVERY",
        "website_order_id": "",  # Empty — should be generated
    }
    result = parse_order_row(row)
    assert result["website_order_id"]
    assert result["website_order_id"].startswith("WO-")


def test_parse_order_row_preserves_existing_website_id():
    """If website_order_id is already set, it is preserved."""
    row = {
        "customer_name": "John Smith",
        "email": "john@example.com",
        "delivery_or_pickup": "DELIVERY",
        "website_order_id": "WO-EXISTING-001",
    }
    result = parse_order_row(row)
    assert result["website_order_id"] == "WO-EXISTING-001"


def test_parse_meals_selected_with_quantities():
    """'Chicken Rice x3' parses to meal_name='Chicken Rice', quantity=3."""
    result = parse_meals_selected("Chicken Rice x3")
    assert len(result) == 1
    assert result[0]["meal_name"] == "Chicken Rice"
    assert result[0]["quantity"] == 3


def test_parse_meals_selected_multiple_entries():
    """Multiple comma-separated meals are each parsed correctly."""
    result = parse_meals_selected("Chicken Bowl x2, Salmon Bowl x1")
    assert len(result) == 2
    names = {r["meal_name"] for r in result}
    assert "Chicken Bowl" in names
    assert "Salmon Bowl" in names


def test_parse_meals_selected_with_calorie_size():
    """Calorie size in parentheses is extracted."""
    result = parse_meals_selected("BBQ Beef x2 (large)")
    assert len(result) == 1
    assert result[0]["calorie_size"] == "large"
    assert result[0]["quantity"] == 2
    assert "BBQ Beef" in result[0]["meal_name"]


def test_parse_meals_selected_empty_string():
    """Empty string returns empty list."""
    result = parse_meals_selected("")
    assert result == []


def test_parse_gmail_notification():
    """parse_notification extracts name hint from subject."""
    message = {
        "message_id": "abc123",
        "subject": "New Order - John Doe",
        "from": "customer@example.com",
        "snippet": "Order received for John Doe",
        "received_at": "2026-06-07T10:00:00Z",
    }
    result = parse_notification(message)
    assert result["order_name_hint"] == "John Doe"
    assert result["subject"] == "New Order - John Doe"
    assert result["message_id"] == "abc123"
    assert result["received_at"] == "2026-06-07T10:00:00Z"


def test_parse_gmail_notification_extracts_sheet_row():
    """parse_notification extracts sheet row hint."""
    message = {
        "message_id": "msg-002",
        "subject": "Order Submitted - row_5",
        "snippet": "New order on row 5",
        "received_at": None,
    }
    result = parse_notification(message)
    assert result["sheet_row_hint"] == "row_5"


def test_parse_gmail_notification_extracts_website_order_id():
    """parse_notification extracts WO-... website order ID."""
    message = {
        "message_id": "msg-003",
        "subject": "Order WO-20260607-ABCD1234 submitted",
        "snippet": "",
        "received_at": None,
    }
    result = parse_notification(message)
    assert result["website_order_id_hint"] == "WO-20260607-ABCD1234"
