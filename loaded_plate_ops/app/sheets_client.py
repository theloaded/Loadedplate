"""Google Sheets integration client for Loaded Plate Ops.

Works in stub/demo mode when credentials are missing.
All write operations are no-ops when dry_run=True.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Demo data
# ─────────────────────────────────────────────────────────────

DEMO_ORDERS: list[dict] = [
    # Order 1 — Delivery customer, fully paid, standard setup
    {
        "customer_name": "Jane Smith",
        "email": "jane@example.com",
        "phone": "555-111-2222",
        "delivery_or_pickup": "Delivery",
        "delivery_address": "123 Maple Street, Marietta, GA 30060",
        "county": "Cobb",
        "delivery_day": "Tuesday",
        "meals_selected": "Grilled Chicken & Rice x5 (large), Salmon Power Bowl x5 (standard)",
        "order_size": "10",
        "calorie_size": "Mixed",
        "macro_requests": "High protein, lower carbs on the rice bowl",
        "sauces": "Teriyaki on chicken, lemon herb on salmon",
        "spice_level": "Mild",
        "substitutions": "",
        "allergies": "",
        "customer_notes": "Please leave at front door if no answer",
        "payment_type": "Venmo",
        "payment_status": "Paid",
        "website_order_id": "WO-20250110-001",
        "google_sheet_row_id": "row_2",
    },
    # Order 2 — Pickup customer, nut allergy, unpaid
    {
        "customer_name": "Marcus Johnson",
        "email": "marcus@example.com",
        "phone": "555-333-4444",
        "delivery_or_pickup": "Pickup",
        "delivery_address": "",
        "county": "",
        "delivery_day": "Wednesday",
        "meals_selected": "Turkey Meatball Pasta x5 (standard)",
        "order_size": "5",
        "calorie_size": "Standard",
        "macro_requests": "",
        "sauces": "Marinara on the side",
        "spice_level": "Medium",
        "substitutions": "No pine nuts in pasta",
        "allergies": "Tree nuts — severe, please avoid all cross-contamination",
        "customer_notes": "Will pick up between 10am–12pm",
        "payment_type": "Cash App",
        "payment_status": "Unpaid",
        "website_order_id": "WO-20250110-002",
        "google_sheet_row_id": "row_3",
    },
    # Order 3 — Delivery customer, gluten-free, paid
    {
        "customer_name": "Priya Patel",
        "email": "priya@example.com",
        "phone": "555-555-6666",
        "delivery_or_pickup": "Delivery",
        "delivery_address": "789 Oak Lane, Smyrna, GA 30080",
        "county": "Cobb",
        "delivery_day": "Friday",
        "meals_selected": "BBQ Beef & Sweet Potato x4 (large), Grilled Chicken & Rice x4 (standard)",
        "order_size": "8",
        "calorie_size": "Mixed",
        "macro_requests": "Gluten-free everything — very important",
        "sauces": "BBQ sauce on the side, plain olive oil on chicken",
        "spice_level": "Mild",
        "substitutions": "Swap brown rice for cauliflower rice on chicken meals",
        "allergies": "Gluten — celiac disease, strict cross-contamination required",
        "customer_notes": "Gate code: #1234. Ring doorbell.",
        "payment_type": "Zelle",
        "payment_status": "Paid",
        "website_order_id": "WO-20250110-003",
        "google_sheet_row_id": "row_4",
    },
]


# ─────────────────────────────────────────────────────────────
# Client
# ─────────────────────────────────────────────────────────────

class SheetsClient:
    """Thin wrapper around Google Sheets API with demo/dry-run fallback."""

    def __init__(self, settings) -> None:
        self.settings = settings
        self.configured: bool = bool(
            settings.google_credentials_configured and settings.orders_sheet_id
        )
        if self.configured:
            logger.info("SheetsClient: credentials found — live mode available.")
        else:
            logger.info("SheetsClient: no credentials — running in demo/dry-run mode.")

    # ── Read ──────────────────────────────────────────────────

    def get_order_rows(self, dry_run: bool = True) -> list[dict]:
        """Fetch all order rows from the Orders worksheet.

        Returns DEMO_ORDERS when not configured or dry_run=True.
        Raises NotImplementedError when credentials are present but the live
        read logic has not been implemented yet.
        """
        if not self.configured or dry_run:
            logger.info(
                "[DEMO] SheetsClient.get_order_rows → returning %d demo orders",
                len(DEMO_ORDERS),
            )
            return list(DEMO_ORDERS)

        raise NotImplementedError(
            "Google Sheets API not yet connected — provide credentials and sheet IDs"
        )

    def get_raw_orders_sheet(self, dry_run: bool = True) -> list[dict]:
        """Alias for get_order_rows — returns the raw sheet data as-is."""
        return self.get_order_rows(dry_run=dry_run)

    # ── Write ─────────────────────────────────────────────────

    def mark_row_synced(self, row_id: str, dry_run: bool = True) -> bool:
        """Mark a sheet row as synced (e.g. stamp a 'Synced' column).

        In dry-run mode: logs only, returns True.
        In live mode: raises NotImplementedError until implemented.
        """
        if dry_run or not self.configured:
            logger.info(
                "[DRY RUN] SheetsClient.mark_row_synced → row_id=%s (no write performed)",
                row_id,
            )
            return True

        raise NotImplementedError(
            "Google Sheets write not yet connected — provide credentials"
        )

    def append_mileage_row(self, row_data: dict, dry_run: bool = True) -> bool:
        """Append a row to the Mileage worksheet.

        In dry-run mode: logs the row data, returns True.
        In live mode: raises NotImplementedError until implemented.
        """
        if dry_run or not self.configured:
            logger.info(
                "[DRY RUN] SheetsClient.append_mileage_row → %s (no write performed)",
                row_data,
            )
            return True

        raise NotImplementedError(
            "Google Sheets write not yet connected — provide credentials"
        )
