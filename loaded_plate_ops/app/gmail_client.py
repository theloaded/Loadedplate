"""Gmail integration client for Loaded Plate Ops.

Works in stub/demo mode when credentials are missing.
All write operations require dry_run=False AND configured=True to proceed.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Demo data
# ─────────────────────────────────────────────────────────────

DEMO_NOTIFICATIONS: list[dict] = [
    {
        "message_id": "msg_001",
        "subject": "New Order - John Doe",
        "from": "sheets-notify@google.com",
        "snippet": "New order submitted via website",
        "received_at": "2025-01-10T09:00:00",
    },
    {
        "message_id": "msg_002",
        "subject": "New Order - Maria Garcia",
        "from": "sheets-notify@google.com",
        "snippet": "New order submitted via website — 10 meals, delivery Friday",
        "received_at": "2025-01-10T11:32:00",
    },
]


# ─────────────────────────────────────────────────────────────
# Client
# ─────────────────────────────────────────────────────────────

class GmailClient:
    """Thin wrapper around Gmail API with demo/dry-run fallback."""

    def __init__(self, settings) -> None:
        self.settings = settings
        # Configured when Google credentials files exist AND a Gmail account is set
        self.configured: bool = bool(
            settings.google_credentials_configured and settings.gmail_account
        )
        if self.configured:
            logger.info("GmailClient: credentials found — live mode available.")
        else:
            logger.info("GmailClient: no credentials — running in demo/dry-run mode.")

    # ── Send ──────────────────────────────────────────────────

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        dry_run: bool = True,
    ) -> dict:
        """Send an email via Gmail.

        Returns a dry_run result dict when not configured, dry_run=True, or
        safe_mode is enabled on settings.  Raises NotImplementedError when
        credentials are present and the OAuth flow has not been wired up yet.
        """
        safe = getattr(self.settings, "safe_mode", True)

        if not self.configured or dry_run or safe:
            logger.info(
                "[DRY RUN] Gmail.send_email → to=%s | subject=%s", to, subject
            )
            logger.debug("[DRY RUN] body:\n%s", body)
            return {
                "status": "dry_run",
                "to": to,
                "subject": subject,
            }

        # Credentials exist, dry_run=False, safe_mode=False
        raise NotImplementedError(
            "Gmail OAuth not yet connected — provide credentials"
        )

    # ── Receive ───────────────────────────────────────────────

    def get_new_notifications(self, dry_run: bool = True) -> list[dict]:
        """Fetch unread Gmail notifications that look like order alerts.

        Returns demo data when not configured or in dry-run mode.
        Raises NotImplementedError when credentials are present but the live
        polling logic has not been implemented yet.
        """
        if not self.configured or dry_run:
            logger.info(
                "[DEMO] GmailClient.get_new_notifications → returning %d demo items",
                len(DEMO_NOTIFICATIONS),
            )
            return list(DEMO_NOTIFICATIONS)

        raise NotImplementedError(
            "Gmail OAuth not yet connected — provide credentials"
        )

    # ── Single message ────────────────────────────────────────

    def get_message(self, message_id: str) -> dict:
        """Fetch a single Gmail message by ID.

        Stub — returns a placeholder dict until live OAuth is wired up.
        """
        logger.debug("GmailClient.get_message called with message_id=%s (stub)", message_id)
        return {
            "message_id": message_id,
            "subject": "(stub — not fetched)",
            "from": "",
            "snippet": "",
            "received_at": None,
            "body": "",
        }
