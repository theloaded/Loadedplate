"""Tests for linear_service."""
import pytest

from loaded_plate_ops.app.db.models import (
    LinearIssueRule,
    LinearLink,
)
from loaded_plate_ops.app.services.linear_service import (
    create_issue_if_allowed,
    get_issue_rules,
)


def test_create_issue_dry_run(session):
    """Returns mock response without making API call."""
    result = create_issue_if_allowed(
        session,
        source_type="order",
        source_id="999",
        title="Test Issue",
        description="Test description",
        dry_run=True,
    )
    assert result["dry_run"] is True
    assert result["status"] == "skipped"
    assert "DRY" in result["issue_id"] or result["issue_id"].startswith("DRY")


def test_create_issue_deduplication(session):
    """Second call for the same source returns existing link info."""
    # Create an existing LinearLink to simulate a prior issue
    existing = LinearLink(
        source_type="order",
        source_id="111",
        linear_issue_id="LIN-001",
        linear_issue_url="https://linear.app/issue/LIN-001",
    )
    session.add(existing)
    session.flush()

    result = create_issue_if_allowed(
        session,
        source_type="order",
        source_id="111",
        title="Duplicate Issue",
        description="Should return existing",
        dry_run=True,
    )
    assert result["status"] == "duplicate"
    assert result["issue_id"] == "LIN-001"


def test_create_issue_blocked_auto_disabled(session):
    """When LINEAR_AUTO_CREATE_ISSUES=false, returns dry_run response."""
    # Settings loaded from env have linear_auto_create_issues=False by default
    result = create_issue_if_allowed(
        session,
        source_type="backup",
        source_id="222",
        title="Auto-Create Disabled Issue",
        description="Should be skipped because auto_create is off",
        dry_run=False,  # Even with dry_run=False, config blocks it
    )
    # Since linear_auto_create_issues=False in test env, this returns dry_run/skipped
    assert result["status"] in ("skipped", "dry_run")


def test_get_issue_rules(session):
    """Returns list of LinearIssueRule records."""
    rule1 = LinearIssueRule(rule_name="test_rule_1", trigger_type="payment_overdue", enabled=False)
    rule2 = LinearIssueRule(rule_name="test_rule_2", trigger_type="backup_failed", enabled=False)
    session.add_all([rule1, rule2])
    session.flush()

    rules = get_issue_rules(session)
    assert len(rules) >= 2
    rule_names = [r.rule_name for r in rules]
    assert "test_rule_1" in rule_names
    assert "test_rule_2" in rule_names
