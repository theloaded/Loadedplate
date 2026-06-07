"""Parser for Gmail notification dicts produced by GmailClient.

Extracts order-reference hints from raw notification messages so the
sync pipeline can cross-reference incoming Gmail alerts with sheet rows
and local order records.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Patterns
# ─────────────────────────────────────────────────────────────

# Matches "New Order - John Doe" or "Order - Jane Smith" in subject
_SUBJECT_ORDER_NAME_RE = re.compile(
    r"(?:new\s+)?order\s*[-–—:]\s*(.+)",
    re.IGNORECASE,
)

# Matches things like "row_3", "row 3", "#3", "row: 3" in snippet/subject
_SHEET_ROW_RE = re.compile(
    r"row[\s_:#-]*(\d+)",
    re.IGNORECASE,
)

# Matches "WO-20250110-001" style website order IDs
_WEBSITE_ORDER_ID_RE = re.compile(r"\bWO-\d{8}-\w+\b", re.IGNORECASE)


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

def parse_notification(message: dict) -> dict:
    """Extract order reference hints from a Gmail notification dict.

    Args:
        message: A dict as returned by GmailClient — expected keys:
                 message_id, subject, from, snippet, received_at.
                 Unknown / missing keys are handled gracefully.

    Returns:
        A dict with:
            subject         – original subject string
            received_at     – original received_at timestamp (str | None)
            sheet_row_hint  – extracted sheet row string, e.g. "row_3" (str | None)
            order_name_hint – customer name extracted from the subject (str | None)
            website_order_id_hint – WO-… id found in subject/snippet (str | None)
            message_id      – original message_id (str | None)
    """
    subject: str = (message.get("subject") or "").strip()
    snippet: str = (message.get("snippet") or "").strip()
    received_at = message.get("received_at")
    message_id = message.get("message_id")

    # ── Order name hint from subject ──────────────────────────
    order_name_hint: str | None = None
    name_match = _SUBJECT_ORDER_NAME_RE.search(subject)
    if name_match:
        raw_name = name_match.group(1).strip()
        # Drop trailing noise like " (10 meals)"
        raw_name = re.sub(r"\s*\(.*\)$", "", raw_name).strip()
        order_name_hint = raw_name if raw_name else None

    # ── Sheet row hint — search subject then snippet ──────────
    sheet_row_hint: str | None = None
    combined_text = f"{subject} {snippet}"
    row_match = _SHEET_ROW_RE.search(combined_text)
    if row_match:
        sheet_row_hint = f"row_{row_match.group(1)}"

    # ── Website order ID hint ─────────────────────────────────
    website_order_id_hint: str | None = None
    wo_match = _WEBSITE_ORDER_ID_RE.search(combined_text)
    if wo_match:
        website_order_id_hint = wo_match.group(0).upper()

    result = {
        "message_id": message_id,
        "subject": subject,
        "received_at": received_at,
        "sheet_row_hint": sheet_row_hint,
        "order_name_hint": order_name_hint,
        "website_order_id_hint": website_order_id_hint,
    }

    logger.debug("parse_notification → %s", result)
    return result
