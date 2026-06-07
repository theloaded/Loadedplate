# Google API Authentication Setup

This covers setting up Google Sheets and Gmail access for the Loaded Plate Ops system.

## Overview

The system uses Google service accounts (recommended for Sheets) and OAuth (required for Gmail sending).

## Step 1: Create a Google Cloud Project

1. Go to https://console.cloud.google.com/
2. Click "New Project" → name it "Loaded Plate Ops"
3. Note your Project ID

## Step 2: Enable APIs

In your project, go to APIs & Services → Library and enable:
- **Google Sheets API**
- **Gmail API**
- **Google Drive API** (needed for Sheets access)

## Step 3: Service Account (for Google Sheets)

Service accounts are the cleanest way to read/write Google Sheets without user login prompts.

1. Go to APIs & Services → Credentials
2. Click "Create Credentials" → "Service Account"
3. Name: `loaded-plate-ops`
4. Click "Create and Continue" → skip optional steps → "Done"
5. Click the service account you just created
6. Go to "Keys" tab → "Add Key" → "Create new key" → JSON → "Create"
7. Save the downloaded JSON as `credentials/service_account.json`
8. Add `credentials/` to your `.gitignore` (already done)

### Share your Google Sheet with the service account

1. Open the downloaded JSON and copy the `client_email` value
2. Open your Google Sheet
3. Click "Share" → paste the service account email → set to "Editor"
4. The service account can now read/write the sheet

### Update .env

```
GOOGLE_SERVICE_ACCOUNT_JSON=credentials/service_account.json
ORDERS_SHEET_ID=<your-sheet-id-from-the-url>
ORDERS_WORKSHEET=Orders
```

The Sheet ID is the long string in your Google Sheets URL:
`https://docs.google.com/spreadsheets/d/THIS_IS_YOUR_SHEET_ID/edit`

## Step 4: OAuth Credentials (for Gmail)

Gmail sending requires user OAuth because it acts on behalf of your email account.

1. Go to APIs & Services → Credentials
2. Click "Create Credentials" → "OAuth client ID"
3. Application type: "Desktop app"
4. Name: `loaded-plate-ops-gmail`
5. Download the JSON → save as `credentials/client_secret.json`

### Configure OAuth consent screen first

If prompted:
1. Go to APIs & Services → OAuth consent screen
2. User type: "External"
3. App name: "Loaded Plate Ops"
4. Add your email as test user
5. Add scopes: Gmail Send, Gmail Read

### Run the OAuth flow

```bash
python -c "
from google_auth_oauthlib.flow import InstalledAppFlow
import json

SCOPES = ['https://www.googleapis.com/auth/gmail.send',
          'https://www.googleapis.com/auth/gmail.readonly']

flow = InstalledAppFlow.from_client_secrets_file('credentials/client_secret.json', SCOPES)
creds = flow.run_local_server(port=0)

with open('credentials/token.json', 'w') as f:
    f.write(creds.to_json())
print('Token saved to credentials/token.json')
"
```

A browser window will open. Log in with your Gmail account and grant permissions.

### Update .env

```
GOOGLE_CLIENT_SECRET_JSON=credentials/client_secret.json
GOOGLE_TOKEN_JSON=credentials/token.json
GMAIL_ACCOUNT=yourbusiness@gmail.com
```

## Testing the connection

```bash
# Test Sheets connection
python -c "
from loaded_plate_ops.app.sheets_client import SheetsClient
from loaded_plate_ops.app.config import get_settings
client = SheetsClient(get_settings())
rows = client.get_order_rows(dry_run=False)
print(f'Found {len(rows)} rows')
"

# Test Gmail connection
python -c "
from loaded_plate_ops.app.gmail_client import GmailClient
from loaded_plate_ops.app.config import get_settings
client = GmailClient(get_settings())
print('Gmail configured:', client.configured)
"
```

## Troubleshooting

**"The caller does not have permission"** — The service account email was not shared on the Sheet.

**"Token has been expired or revoked"** — Delete `credentials/token.json` and re-run the OAuth flow.

**"Access blocked: app not verified"** — Add your email as a test user in the OAuth consent screen.

**Sheet ID not found** — Double-check the ORDERS_SHEET_ID in .env matches the URL of your Sheet exactly.
