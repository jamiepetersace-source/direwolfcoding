#!/usr/bin/env python3
"""bots/sheets_reader.py
Fetch rows from a Google Sheet and feed them to bots/reader.process_csv.

Usage (service account):
  export SHEETS_SERVICE_ACCOUNT_JSON='{"type":...}'
  python bots/sheets_reader.py <SPREADSHEET_ID> "Sheet1!A1:Z"

Usage (google application credentials file):
  set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\service-account.json
  python bots/sheets_reader.py <SPREADSHEET_ID> "Sheet1!A1:Z"

Notes:
  - Share the spreadsheet with the service account email (if using a service account).
  - Requires: google-api-python-client, google-auth, google-auth-httplib2
    pip install google-api-python-client google-auth google-auth-httplib2
"""
from __future__ import print_function
import os
import sys
import json
import tempfile
from pathlib import Path

# allow importing bots/reader regardless of CWD
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from bots.reader import process_csv
except Exception as e:
    print("Failed to import bots.reader.process_csv:", e)
    print("Make sure this script is run from the repo or that the repo root is on PYTHONPATH.")
    raise


def get_credentials_from_env():
    # Prefer full JSON in SHEETS_SERVICE_ACCOUNT_JSON for CI-friendly secrets
    env_json = os.environ.get("SHEETS_SERVICE_ACCOUNT_JSON")
    if env_json:
        return json.loads(env_json)
    # Otherwise rely on GOOGLE_APPLICATION_CREDENTIALS file or adc
    return None


def fetch_sheet_to_csv(spreadsheet_id, sheet_range):
    # Lazy import so the script fails with helpful message only when used
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from google.auth.transport.requests import Request
    except Exception as e:
        print("Missing Google client libraries. Install with:\n  pip install google-api-python-client google-auth google-auth-httplib2")
        raise

    creds = None
    sa_json = get_credentials_from_env()
    if sa_json:
        creds = service_account.Credentials.from_service_account_info(sa_json, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    else:
        # If GOOGLE_APPLICATION_CREDENTIALS is set, the client will pick it up automatically
        # but we try to load it explicitly for clarity
        gac_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if gac_path and os.path.exists(gac_path):
            creds = service_account.Credentials.from_service_account_file(gac_path, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"]) 

    if creds is None:
        print("No service account credentials found in SHEETS_SERVICE_ACCOUNT_JSON or GOOGLE_APPLICATION_CREDENTIALS.")
        print("For CI, set SHEETS_SERVICE_ACCOUNT_JSON to the service account JSON. Share the sheet with the service account email.")
        raise SystemExit(1)

    service = build('sheets', 'v4', credentials=creds)
    sheet = service.spreadsheets()
    result = sheet.values().get(spreadsheetId=spreadsheet_id, range=sheet_range).execute()
    values = result.get('values', [])

    if not values:
        print('No data found in sheet range', sheet_range)
        return None

    # Write to a temp CSV file (first row is header)
    import csv
    fd, tmp_path = tempfile.mkstemp(prefix='sheet-', suffix='.csv', text=True)
    os.close(fd)
    with open(tmp_path, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        for row in values:
            writer.writerow(row)

    return tmp_path


def main(argv):
    if len(argv) < 3:
        print("Usage: python bots/sheets_reader.py <SPREADSHEET_ID> <RANGE>")
        print("Example: python bots/sheets_reader.py 1A2b3C4D 'Sheet1!A1:Z'")
        return 2

    spreadsheet_id = argv[1]
    sheet_range = argv[2]

    tmp_csv = fetch_sheet_to_csv(spreadsheet_id, sheet_range)
    if not tmp_csv:
        print("No CSV produced from sheet")
        return 1

    try:
        # delegate to existing CSV processor
        process_csv(Path(tmp_csv))
    finally:
        try:
            os.remove(tmp_csv)
        except Exception:
            pass

    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
