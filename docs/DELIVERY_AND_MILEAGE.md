# Delivery and Mileage Tracking

## Delivery routes

Routes are generated from approved delivery orders for a given date. Pickup orders are NOT included in delivery routes.

### Route types
- `DELIVERY` — customer delivery route
- `GROCERY` — grocery shopping trip
- `SUPPLY_PICKUP` — supply or packaging pickup
- `BUSINESS_ERRAND` — other business-related driving
- `OTHER` — miscellaneous

### Route status flow
```
PROPOSED → APPROVED → IN_PROGRESS → COMPLETED
```

Routes must be APPROVED before mileage entries are finalized.

### Creating a route

**From the dashboard:** Delivery Routes → "Create Route for [date]"

1. Select delivery date
2. System groups approved orders by county/zone
3. Review the proposed stop order
4. Adjust stop order if needed (drag to reorder — Phase 4)
5. Set driver name and vehicle
6. Click "Approve Route"

### Stop statuses
- `PENDING` — not yet reached
- `COMPLETED` — delivered, customer confirmed
- `SKIPPED` — intentionally skipped (reschedule)
- `FAILED` — attempted but failed (not home, gate access issue)
- `RESCHEDULED` — moved to another date

### Manual routing (MVP)

The routing provider defaults to `manual` in MVP. Manual routing:
- Estimates 4.5 miles per stop
- Estimates 12 minutes per stop
- Does not optimize the stop order
- Provides a Google Maps URL with all stops as waypoints

### Real routing (Phase 5)

Connect Google Maps Routes API or OpenRouteService for:
- Actual distance calculations
- Route optimization (shortest distance or time)
- Turn-by-turn directions
- Traffic-aware estimates

## Mileage tracking

### Why track mileage

Business mileage is a tax deduction. The IRS standard mileage rate for 2025 is $0.67/mile. For 150 delivery miles per week, that's ~$10/week or ~$500/year in deductions.

### Estimated vs confirmed mileage

These values are always kept separate:

| Value | Source | Used for |
|-------|--------|---------|
| `estimated_miles` | Route API or manual estimate | Planning, not tax records |
| `actual_miles` | Odometer reading or confirmed GPS | Tax filing |
| `estimated_deduction_value` | estimated_miles × IRS rate | Preliminary estimate |
| `confirmed_deduction_value` | actual_miles × IRS rate | Tax records |

**Never use estimated mileage for tax filing.** Always confirm with odometer or GPS.

### Recording mileage

**Option 1: From a route**
1. Create and approve a route
2. System creates a PROPOSED mileage entry automatically
3. After the trip, click "Confirm Mileage"
4. Enter odometer start and end (or actual miles)
5. System calculates confirmed deduction value

**Option 2: Manual entry**
1. Go to Mileage page
2. Click "Add Mileage Entry"
3. Fill in trip type, date, start/end locations
4. Enter actual miles (or odometer readings)
5. Status starts as PROPOSED
6. Click "Approve" to confirm

### Mileage sources
- `ROUTE_API` — calculated by Google Maps or OpenRouteService
- `ODOMETER` — odometer start and end entered manually
- `MANUAL_ENTRY` — mileage typed in directly without odometer

### Exporting mileage

Confirmed mileage can be exported to CSV for your accountant or for import into the mileage tracking Google Sheet:

**Dashboard:** Mileage → "Export Confirmed Mileage to CSV"

**CLI:**
```bash
python -c "
from loaded_plate_ops.app.services.mileage_service import export_mileage_to_csv
from loaded_plate_ops.app.db.database import get_db
with get_db() as session:
    path = export_mileage_to_csv(session, 'mileage_export.csv', status='CONFIRMED')
    print(f'Exported to {path}')
"
```

### IRS mileage rate

Set in `.env`:
```
IRS_MILEAGE_RATE=0.67
```

Update this annually when the IRS announces the new standard rate. All future mileage entries will use the new rate. Historical entries retain the rate that was set when they were confirmed.

### Trip types for tax purposes

| Trip type | Deductible? |
|-----------|------------|
| DELIVERY | Yes — business delivery |
| GROCERY | Yes — business ingredient purchase |
| SUPPLY_PICKUP | Yes — business supply purchase |
| BUSINESS_ERRAND | Depends — document the business purpose |
| OTHER | Depends — document the business purpose |

Always record the `business_purpose` field for any trip that might be questioned.

## Route tips

- Always verify delivery addresses before the route goes out
- Call customers if address looks incomplete
- Note gate codes and parking notes in the route stop record
- For failed deliveries, record the reason in the stop notes
- Failed deliveries should trigger an OrderAdjustment if applicable
