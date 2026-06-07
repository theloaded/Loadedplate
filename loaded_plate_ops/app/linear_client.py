"""Linear project-management integration client for Loaded Plate Ops.

Works in stub/demo mode when credentials are missing.
All operations return demo dicts when dry_run=True or not configured.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class LinearClient:
    """Thin wrapper around the Linear API with demo/dry-run fallback."""

    def __init__(self, settings) -> None:
        self.settings = settings
        self.configured: bool = settings.linear_configured
        if self.configured:
            logger.info("LinearClient: API key found — live mode available.")
        else:
            logger.info("LinearClient: no API key — running in demo/dry-run mode.")

    # ── Create ────────────────────────────────────────────────

    def create_issue(
        self,
        title: str,
        description: str,
        team_id: str,
        priority: int = 3,
        dry_run: bool = True,
    ) -> dict:
        """Create a Linear issue.

        Returns a demo dict when dry_run=True or not configured.
        Raises NotImplementedError when credentials are present but the live
        GraphQL call has not been implemented yet.
        """
        if dry_run or not self.configured:
            demo_id = hash(title) % 1000
            logger.info(
                "[DRY RUN] LinearClient.create_issue → title=%r (would create DEMO-%d)",
                title,
                demo_id,
            )
            return {
                "id": f"DEMO-{demo_id}",
                "url": "https://linear.app/demo/issue/DEMO-1",
                "dry_run": True,
            }

        raise NotImplementedError(
            "Linear API not yet connected — provide LINEAR_API_KEY in .env"
        )

    # ── Read ──────────────────────────────────────────────────

    def get_issue(self, issue_id: str) -> dict:
        """Fetch a Linear issue by ID.

        Stub — returns a placeholder dict until live API is wired up.
        """
        logger.debug("LinearClient.get_issue called with issue_id=%s (stub)", issue_id)
        return {
            "id": issue_id,
            "title": "(stub — not fetched)",
            "description": "",
            "status": "unknown",
            "url": f"https://linear.app/demo/issue/{issue_id}",
        }

    # ── Update ────────────────────────────────────────────────

    def update_issue(self, issue_id: str, **updates) -> dict:
        """Update fields on a Linear issue.

        Stub — logs the update and returns a placeholder dict.
        """
        logger.debug(
            "LinearClient.update_issue called: issue_id=%s updates=%s (stub)",
            issue_id,
            updates,
        )
        return {
            "id": issue_id,
            "updated": False,
            "stub": True,
            **updates,
        }

    # ── Duplicate check ───────────────────────────────────────

    def check_duplicate(self, title: str, team_id: str) -> bool:
        """Return True if an open issue with this title already exists.

        Always returns False in demo mode — no live search performed.
        """
        logger.debug(
            "LinearClient.check_duplicate: title=%r team_id=%s → False (demo)",
            title,
            team_id,
        )
        return False
