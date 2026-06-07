# Linear Integration

Linear is used for exception tracking and operational follow-up — NOT as the source of truth for orders, recipes, or costs.

## What Linear is used for

| Trigger | When |
|---------|------|
| Failed customer communication | Email or text failed to send |
| Overdue payment | Order unpaid >3 days after approval |
| Customer complaint | Quality issue, wrong order, late delivery |
| Capacity issue | Meal approaching or hit sell-out |
| Refund/credit review | Refund or comp needs owner attention |
| Meal margin alert | Meal estimated margin below target |
| Repeated ingredient shortage | Ingredient shorted 2+ weeks in a row |
| Order change after cutoff | Change to locked or in-production order |
| Label reprint problem | Labels damaged or wrong after printing |
| Backup failure | Backup did not complete successfully |
| Repeated sync failures | Google Sheets or Gmail sync failing |

## What Linear is NOT used for

- Normal orders (no issue per order)
- Routine grocery runs
- Regular mileage entries
- Standard communications

## Setup

1. Create a Linear account at linear.app
2. Create a workspace and team (e.g., "The Loaded Plate")
3. Create a project for operational issues (e.g., "Ops Exceptions")
4. Generate an API key: Settings → API → "Create new key"
5. Copy your team ID from the URL: `linear.app/WORKSPACE/team/TEAM_ID/...`

### Update .env

```
LINEAR_API_KEY=lin_api_...
LINEAR_TEAM_ID=your-team-id
LINEAR_PROJECT_ID=your-project-id
LINEAR_DEFAULT_ASSIGNEE_ID=your-user-id  # optional
LINEAR_AUTO_CREATE_ISSUES=false  # keep false until tested
```

## Enabling issue rules

Issue creation rules are stored in the `linear_issue_rules` table and managed in the Settings page of the dashboard.

Default rules (all disabled in MVP):
- `payment_overdue` — creates issue when order unpaid >3 days
- `backup_failed` — creates issue when backup fails
- `capacity_near_limit` — creates issue when meal >80% sold
- `label_reprint_needed` — creates issue when labels need reprint after cutoff
- `order_change_after_cutoff` — creates issue when locked order is changed

To enable a rule:
1. Go to Settings → Linear → Issue Rules
2. Toggle the rule on
3. Set team ID and project ID for the rule
4. Set `LINEAR_AUTO_CREATE_ISSUES=true` in `.env`

## Safe mode behavior

When `SAFE_MODE=true` or `DRY_RUN=true`, Linear issues are simulated:
- A mock issue ID is returned
- The issue is logged locally
- Nothing is sent to Linear

## Duplicate prevention

The system checks `linear_links` before creating a new issue. If an issue already exists for the same source_type + source_id, no duplicate is created. The existing issue URL is returned instead.

## Customer PII in Linear

By default, customer full names, emails, phone numbers, and addresses are NOT included in Linear issue titles or descriptions. Issues reference the internal order_id and customer_id only.

If you need to include customer name in an issue, enable this per-rule in Settings. Be aware that Linear issues may be visible to team members — keep sensitive data out of issue descriptions.

## Linear sync log

All Linear API calls are recorded in the `linear_sync_log` table, whether they succeed, fail, or are dry-run. View this in the Linear Issues page of the dashboard.

## Troubleshooting

**"Linear not configured"** — Set LINEAR_API_KEY and LINEAR_TEAM_ID in .env and restart.

**Issues creating but not appearing** — Check LINEAR_PROJECT_ID is correct. Issues may be in the wrong project.

**Duplicate issues appearing** — Check the `linear_links` table — the deduplication check uses source_type + source_id. If those changed, the system won't detect the duplicate.

**"Auto-create disabled"** — LINEAR_AUTO_CREATE_ISSUES is false. Enable it in .env or create issues manually from the dashboard.
