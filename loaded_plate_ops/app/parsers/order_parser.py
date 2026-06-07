"""Parsers for raw Google Sheets order rows.

These functions clean and normalise raw input from the Sheets client so that
the rest of the application always works with consistent, typed data.
"""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import date
from typing import Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────

_DELIVERY_ALIASES = {"delivery", "deliver", "ship", "shipped"}
_PICKUP_ALIASES = {"pickup", "pick up", "pick-up", "collection", "collect"}

_PAID_ALIASES = {"paid", "complete", "completed", "confirmed", "yes"}
_UNPAID_ALIASES = {"unpaid", "not paid", "no", ""}
_PENDING_ALIASES = {"pending", "pending payment", "awaiting", "invoice sent"}


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def _strip(value) -> str:
    """Return stripped string; coerce None/non-string to empty string."""
    if value is None:
        return ""
    return str(value).strip()


def _normalise_delivery_or_pickup(raw: str) -> str:
    """Return 'DELIVERY' or 'PICKUP'.  Defaults to 'DELIVERY' on unknown input."""
    cleaned = raw.strip().lower()
    if cleaned in _PICKUP_ALIASES:
        return "PICKUP"
    if cleaned in _DELIVERY_ALIASES:
        return "DELIVERY"
    # Partial match fallback
    if "pickup" in cleaned or "pick" in cleaned:
        return "PICKUP"
    logger.debug("Unknown delivery_or_pickup value %r — defaulting to DELIVERY", raw)
    return "DELIVERY"


def _normalise_payment_status(raw: str) -> str:
    """Return 'PAID', 'UNPAID', or 'PENDING'.  Defaults to 'UNPAID' on unknown."""
    cleaned = raw.strip().lower()
    if cleaned in _PAID_ALIASES:
        return "PAID"
    if cleaned in _PENDING_ALIASES:
        return "PENDING"
    if cleaned in _UNPAID_ALIASES:
        return "UNPAID"
    # Partial match fallback
    if "paid" in cleaned:
        return "PAID"
    if "pending" in cleaned or "await" in cleaned:
        return "PENDING"
    logger.debug("Unknown payment_status value %r — defaulting to UNPAID", raw)
    return "UNPAID"


def _generate_order_id(name: str, email: str, extra: str = "") -> str:
    """Generate a stable website_order_id from customer name + email + extra."""
    raw = f"{name.lower().strip()}|{email.lower().strip()}|{extra}"
    digest = hashlib.md5(raw.encode()).hexdigest()[:8].upper()
    today = date.today().strftime("%Y%m%d")
    return f"WO-{today}-{digest}"


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

def parse_order_row(raw_row: dict) -> dict:
    """Clean and normalise a raw Google Sheets order row.

    Args:
        raw_row: A dict whose keys match the Sheets column names (case-flexible,
                 with or without whitespace).

    Returns:
        A cleaned dict with all standard order fields present and typed.
    """
    # Strip all string values
    cleaned: dict = {k: _strip(v) for k, v in raw_row.items()}

    customer_name = cleaned.get("customer_name", "")
    email = cleaned.get("email", "")
    delivery_raw = cleaned.get("delivery_or_pickup", "Delivery")
    payment_status_raw = cleaned.get("payment_status", "")

    # Normalise delivery/pickup
    delivery_or_pickup = _normalise_delivery_or_pickup(delivery_raw)

    # Normalise payment status
    payment_status = _normalise_payment_status(payment_status_raw)

    # Generate website_order_id if missing
    website_order_id = cleaned.get("website_order_id", "")
    if not website_order_id:
        google_sheet_row_id = cleaned.get("google_sheet_row_id", "")
        website_order_id = _generate_order_id(customer_name, email, google_sheet_row_id)
        logger.debug(
            "Generated website_order_id=%s for customer=%s", website_order_id, customer_name
        )

    return {
        "customer_name": customer_name,
        "email": email,
        "phone": cleaned.get("phone", ""),
        "delivery_or_pickup": delivery_or_pickup,
        "delivery_address": cleaned.get("delivery_address", ""),
        "county": cleaned.get("county", ""),
        "delivery_day": cleaned.get("delivery_day", ""),
        "meals_selected": cleaned.get("meals_selected", ""),
        "order_size": cleaned.get("order_size", ""),
        "calorie_size": cleaned.get("calorie_size", ""),
        "macro_requests": cleaned.get("macro_requests", ""),
        "sauces": cleaned.get("sauces", ""),
        "spice_level": cleaned.get("spice_level", ""),
        "substitutions": cleaned.get("substitutions", ""),
        "allergies": cleaned.get("allergies", ""),
        "customer_notes": cleaned.get("customer_notes", ""),
        "payment_type": cleaned.get("payment_type", ""),
        "payment_status": payment_status,
        "website_order_id": website_order_id,
        "google_sheet_row_id": cleaned.get("google_sheet_row_id", ""),
    }


def parse_meals_selected(meals_str: str) -> list[dict]:
    """Parse a free-text meal selection string into structured meal dicts.

    Supports:
        - Comma-separated entries: "Chicken & Rice x2 (large), Salmon Bowl x1"
        - Newline-separated entries
        - Optional quantity suffix: "x2", "x 2", " x2", "×2"
        - Optional calorie size in parentheses: "(large)", "(standard)", "(small)"

    Returns:
        A list of dicts: [{"meal_name": str, "quantity": int, "calorie_size": str}]

    Example:
        >>> parse_meals_selected("Chicken & Rice x2 (large), Salmon Bowl x1")
        [
            {"meal_name": "Chicken & Rice", "quantity": 2, "calorie_size": "large"},
            {"meal_name": "Salmon Bowl", "quantity": 1, "calorie_size": ""},
        ]
    """
    if not meals_str or not meals_str.strip():
        return []

    # Split on commas or newlines
    raw_entries = re.split(r"[,\n]", meals_str)
    results: list[dict] = []

    # Regex for quantity: x2, x 2, ×2, × 2
    qty_pattern = re.compile(r"[×xX]\s*(\d+)", re.IGNORECASE)
    # Regex for calorie size in parentheses
    size_pattern = re.compile(r"\(([^)]+)\)")

    for entry in raw_entries:
        entry = entry.strip()
        if not entry:
            continue

        # Extract calorie size
        size_match = size_pattern.search(entry)
        calorie_size = size_match.group(1).strip().lower() if size_match else ""
        # Remove the parenthesised size from the string
        entry_no_size = size_pattern.sub("", entry).strip()

        # Extract quantity
        qty_match = qty_pattern.search(entry_no_size)
        quantity = int(qty_match.group(1)) if qty_match else 1
        # Remove the quantity token from the string
        meal_name = qty_pattern.sub("", entry_no_size).strip().rstrip(",").strip()

        if meal_name:
            results.append({
                "meal_name": meal_name,
                "quantity": quantity,
                "calorie_size": calorie_size,
            })
        else:
            logger.debug("parse_meals_selected: could not extract meal name from %r", entry)

    return results
