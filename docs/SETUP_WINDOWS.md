# Windows Setup Guide

## Prerequisites

1. **Python 3.12+** — download from python.org. During install, check "Add Python to PATH".
2. **Git** — download from git-scm.com.
3. **Windows Terminal** (optional but recommended) — from Microsoft Store.

## Installation

Open Command Prompt or Windows Terminal and run:

```cmd
:: Navigate to where you want the project
cd C:\Users\YourName\Documents

:: Clone the repository
git clone https://github.com/theloaded/loadedplate.git
cd loadedplate

:: Create a virtual environment
python -m venv .venv
.venv\Scripts\activate

:: Install dependencies
pip install -r requirements.txt

:: Copy and configure .env
copy .env.example .env
notepad .env
```

## Initialize the database

```cmd
python -m loaded_plate_ops.app.main setup
```

## Launch the dashboard

```cmd
streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py
```

The dashboard opens automatically at http://localhost:8501.

## Run tests

```cmd
pytest tests\ -v
```

## Windows Task Scheduler (for automated backups and sync)

To schedule a daily backup:

1. Open Task Scheduler (search in Start menu)
2. Click "Create Basic Task"
3. Set trigger: Daily at 11 PM
4. Set action: Start a program
   - Program: `C:\Users\YourName\Documents\loadedplate\.venv\Scripts\python.exe`
   - Arguments: `-m loaded_plate_ops.app.main backup`
   - Start in: `C:\Users\YourName\Documents\loadedplate`
5. Save the task

To schedule daily order import from Google Sheets (once configured):

- Same steps, but arguments: `-m loaded_plate_ops.app.main import_orders`

## Firewall notes

Streamlit runs on localhost port 8501. No inbound firewall rules needed. If using Google Sheets or Gmail, outbound HTTPS (port 443) must be allowed — it usually is by default on Windows.

## Credential files

Store credential files (service account JSON, OAuth tokens) in a `credentials/` folder in the project root. This folder is gitignored. Never move credentials into cloud sync folders (OneDrive, Google Drive).

## Troubleshooting

**"Python is not recognized"** — reinstall Python and make sure "Add to PATH" is checked.

**"Module not found"** — make sure your virtual environment is activated: `.venv\Scripts\activate`

**Streamlit opens but shows errors** — run `python -m loaded_plate_ops.app.main setup` first to create the database.

**Google API errors** — see `docs/GOOGLE_AUTH_SETUP.md` for credential setup steps.
