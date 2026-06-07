"""Linear integration service — issue creation, link tracking, and sync logging."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.models import (
    LinearIssueRule,
    LinearLink,
    LinearSyncLog,
    SyncStatus,
)
from loaded_plate_ops.app.utils.logging import get_logger

logger = get_logger("loaded_plate_ops.services.linear_service")


def _mock_linear_response(title: str, source_type: str, source_id: str) -> dict:
    """Return a fake Linear API response for dry-run / safe-mode calls."""
    return {
        "dry_run": True,
        "issue_id": f"DRY-{source_type[:3].upper()}-{source_id}",
        "title": title,
        "url": None,
        "status": "skipped",
        "reason": "dry_run or safe_mode active",
    }


def _check_duplicate(
    session: Session,
    source_type: str,
    source_id: str,
) -> Optional[LinearLink]:
    """Return existing LinearLink if one already exists for this source."""
    stmt = select(LinearLink).where(
        LinearLink.source_type == source_type,
        LinearLink.source_id == source_id,
    )
    return session.execute(stmt).scalars().first()


def _record_sync_log(
    session: Session,
    action_type: str,
    source_type: str,
    source_id: str,
    status: SyncStatus,
    linear_issue_id: Optional[str] = None,
    notes: Optional[str] = None,
) -> LinearSyncLog:
    log = LinearSyncLog(
        action_type=action_type,
        source_type=source_type,
        source_id=source_id,
        linear_issue_id=linear_issue_id,
        status=status,
        notes=notes,
    )
    session.add(log)
    session.flush()
    return log


def create_issue_if_allowed(
    session: Session,
    source_type: str,
    source_id: str,
    title: str,
    description: str,
    dry_run: bool = True,
) -> dict:
    """Create a Linear issue if settings and safety checks permit.

    - Checks settings.linear_configured and settings.linear_auto_create_issues.
    - If dry_run=True or safe_mode=True, logs and returns a mock response.
    - Prevents duplicates by checking the LinearLink table.
    - Records a LinearSyncLog entry regardless of outcome.
    """
    settings = get_settings()

    # Check for duplicate
    existing_link = _check_duplicate(session, source_type, source_id)
    if existing_link:
        logger.info(
            "create_issue_if_allowed: duplicate detected for %s/%s — issue %s already exists",
            source_type,
            source_id,
            existing_link.linear_issue_id,
        )
        _record_sync_log(
            session,
            action_type="create_issue",
            source_type=source_type,
            source_id=source_id,
            status=SyncStatus.SKIPPED,
            linear_issue_id=existing_link.linear_issue_id,
            notes="Duplicate: LinearLink already exists",
        )
        return {
            "dry_run": False,
            "issue_id": existing_link.linear_issue_id,
            "title": title,
            "url": existing_link.linear_issue_url,
            "status": "duplicate",
            "reason": "Issue already linked for this source",
        }

    # Safety / config checks
    effective_dry_run = dry_run or settings.safe_mode
    if not settings.linear_configured:
        effective_dry_run = True
    if not settings.linear_auto_create_issues:
        effective_dry_run = True

    if effective_dry_run:
        mock = _mock_linear_response(title, source_type, source_id)
        logger.info(
            "create_issue_if_allowed: dry_run — would create Linear issue '%s' for %s/%s",
            title,
            source_type,
            source_id,
        )
        _record_sync_log(
            session,
            action_type="create_issue",
            source_type=source_type,
            source_id=source_id,
            status=SyncStatus.SKIPPED,
            notes=f"dry_run=True or safe_mode active: {mock['reason']}",
        )
        return mock

    # Live call
    try:
        import httpx  # type: ignore[import]

        headers = {
            "Authorization": settings.linear_api_key,
            "Content-Type": "application/json",
        }
        mutation = """
        mutation IssueCreate($title: String!, $description: String!, $teamId: String!) {
            issueCreate(input: {
                title: $title
                description: $description
                teamId: $teamId
            }) {
                success
                issue { id url }
            }
        }
        """
        variables = {
            "title": title,
            "description": description,
            "teamId": settings.linear_team_id,
        }
        response = httpx.post(
            "https://api.linear.app/graphql",
            json={"query": mutation, "variables": variables},
            headers=headers,
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
        issue_data = data.get("data", {}).get("issueCreate", {})
        issue = issue_data.get("issue") or {}
        linear_issue_id = issue.get("id")
        linear_issue_url = issue.get("url")

        # Record LinearLink
        link = LinearLink(
            source_type=source_type,
            source_id=source_id,
            linear_issue_id=linear_issue_id,
            linear_issue_url=linear_issue_url,
            linear_team_id=settings.linear_team_id,
            linear_project_id=settings.linear_project_id or None,
            synced_at=datetime.utcnow(),
        )
        session.add(link)
        session.flush()

        _record_sync_log(
            session,
            action_type="create_issue",
            source_type=source_type,
            source_id=source_id,
            status=SyncStatus.SUCCESS,
            linear_issue_id=linear_issue_id,
            notes=f"Created: {title}",
        )
        logger.info(
            "create_issue_if_allowed: created Linear issue %s for %s/%s",
            linear_issue_id,
            source_type,
            source_id,
        )
        return {
            "dry_run": False,
            "issue_id": linear_issue_id,
            "title": title,
            "url": linear_issue_url,
            "status": "created",
            "reason": None,
        }

    except Exception as exc:
        _record_sync_log(
            session,
            action_type="create_issue",
            source_type=source_type,
            source_id=source_id,
            status=SyncStatus.FAILED,
            notes=str(exc),
        )
        logger.error(
            "create_issue_if_allowed: Linear API call failed for %s/%s — %s",
            source_type,
            source_id,
            exc,
        )
        raise


def get_issue_rules(session: Session) -> list[LinearIssueRule]:
    """Return all Linear issue rules."""
    stmt = select(LinearIssueRule).order_by(LinearIssueRule.rule_id)
    return list(session.execute(stmt).scalars().all())


def get_linear_links(
    session: Session,
    source_type: Optional[str] = None,
) -> list[LinearLink]:
    """Return all LinearLink records, optionally filtered by source_type."""
    stmt = select(LinearLink)
    if source_type is not None:
        stmt = stmt.where(LinearLink.source_type == source_type)
    stmt = stmt.order_by(LinearLink.linear_link_id.desc())
    return list(session.execute(stmt).scalars().all())
