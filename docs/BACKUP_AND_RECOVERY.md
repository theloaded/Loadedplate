# Backup and Recovery

## How backups work

The backup system copies the SQLite database file to `data/backups/` with a timestamp in the filename. Backups are triggered automatically before risky operations and can be created manually from the dashboard.

Backups are stored locally — they are NOT automatically synced to cloud storage in MVP. Manually copy them to a USB drive, Google Drive, or external hard drive.

## Automatic backup triggers

A backup is created automatically before:
- Bulk order imports from Google Sheets
- Inventory quantity updates
- Receipt and cost record finalization
- Mileage sync to Google Sheets
- Database migrations

If the backup fails, the risky operation is stopped and an error is recorded.

## Manual backup

**From the dashboard:** Settings → Backup & Recovery → "Create Backup Now"

**From the command line:**
```bash
python -m loaded_plate_ops.app.main backup
```

## Backup file location

```
data/
  backups/
    loaded_plate_backup_20250114_213045.db
    loaded_plate_backup_20250115_093012.db
    ...
```

Backup filenames include the date and time so you can identify them chronologically.

## Backup frequency recommendation

| Trigger | Frequency |
|---------|-----------|
| Before order import | Automatic |
| Before cost/receipt finalization | Automatic |
| End of each week | Manual |
| Before any manual database changes | Manual |

## Restoring from backup

**Step 1: Stop the app**

Close the Streamlit dashboard and any running CLI processes.

**Step 2: Locate the backup**

Find the backup file in `data/backups/` with the date you want to restore to.

**Step 3: Replace the database**

```bash
# Windows
copy data\backups\loaded_plate_backup_20250114_213045.db data\loaded_plate.db

# Mac/Linux
cp data/backups/loaded_plate_backup_20250114_213045.db data/loaded_plate.db
```

**Step 4: Verify the restore**

Start the app and verify data looks correct:
```bash
python -m loaded_plate_ops.app.main status
streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py
```

**Step 5: Re-enter any data created after the backup date**

Check the dashboard for any orders, payments, or records that may have been created between the backup date and the incident.

## What is NOT included in backups

- Receipt photos (`data/photos/`) — back these up separately
- Label export files (`data/labels/`) — can be regenerated
- Log files — not needed for recovery
- OAuth tokens (`credentials/token.json`) — back these up separately

## Recommended external backup locations

1. **USB drive** — kept at home or in the business location
2. **Google Drive** — create a folder for backups, drag and drop weekly
3. **External hard drive** — weekly rotation

Never store backups in the same location as the running computer.

## Backup storage cleanup

Backups accumulate over time. Periodically delete old backups to free up space:
- Keep all backups from the last 30 days
- Keep one backup per week for the last 6 months
- Keep one backup per month for older data

The dashboard shows all backups with their size and date. Old backups can be deleted manually from the file system (not from the dashboard — database records are kept).

## Disaster recovery

**Scenario: Computer crashed, database lost**

1. Find the most recent backup from Google Drive, USB, or external drive
2. Reinstall the app on new computer (see SETUP_WINDOWS.md)
3. Copy backup file to `data/loaded_plate.db`
4. Run `python -m loaded_plate_ops.app.main setup` to verify tables
5. Launch dashboard and verify data

**Scenario: Bad data imported, need to rollback**

1. Go to Backup & Recovery page in dashboard
2. Find the backup created just before the bad import
3. Restore that file as `data/loaded_plate.db`
4. Restart the app

**Scenario: Accidentally changed order data**

Check `Order Change History` in the dashboard — all changes are recorded with the old and new values. You can manually reverse the change using the order edit form.
