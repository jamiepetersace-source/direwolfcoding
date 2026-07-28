# Bot-driven site scaffolding (HTML + Netlify)

This repo contains scaffolding so bots can read CSVs/spreadsheets, generate site content under `sites/<company_id>/`, open PRs, and trigger preview builds on Netlify.

CSV spec (required columns):
- company_id (slug)
- name
- domain
- hero_text
- contact_email
- template (optional, template file name under /templates)
- image_urls (optional, comma-separated)
- deploy_target (optional)

Quickstart (local):
1. Ensure git and `gh` CLI are installed and authenticated.
2. Create `templates/simple.html` or edit the provided one.
3. Run the bot:
   ```bash
   python bots/reader.py path/to/companies.csv
   ```
   This will create branches, push commits, and open PRs using `gh pr create`.

GitHub Actions workflows

Two workflows included:

1) site-preview.yml — Runs on PRs touching `sites/`, `templates/`, or `bots/`:
   - Runs htmlhint (basic validation).
   - Deploys a draft preview to Netlify (if secrets NETLIFY_AUTH_TOKEN and NETLIFY_SITE_ID are set).

2) scheduled-sheets-sync.yml — Runs on a cron schedule (default: daily at 08:00 UTC):
   - Fetches data from Google Sheets.
   - Runs bots/sheets_reader.py to generate site content and open PRs.
   - Can also be triggered manually with override inputs for the spreadsheet ID and range.

Setup for scheduled syncs:
- Set repo secrets:
  - SHEETS_SERVICE_ACCOUNT_JSON (the service account JSON file contents)
  - SHEETS_SPREADSHEET_ID (the Google Sheets ID)
  - GITHUB_TOKEN (auto-provided by GitHub Actions, no need to set manually)
- Ensure the service account has Editor or Viewer access to the spreadsheet (share the sheet with the service account email).
- Adjust the cron schedule in scheduled-sheets-sync.yml if needed (see crontab.guru).

Security:
- Prefer creating a machine user or GitHub App for automation and grant it limited repo permissions.
- Store tokens in GitHub Secrets; never commit tokens.


Next improvements:
- Support Google Sheets / direct spreadsheet polling (see below)
- Per-site Netlify Site ID mapping
- Better idempotency checks and conflict handling
- Add unit tests and HTML snapshot testing

Google Sheets integration

To allow the bots to read spreadsheets directly, enable the Sheets API and provide service-account credentials. Two options supported:

1) Service account JSON in an environment secret (recommended for CI):
   - Create a service account in Google Cloud, give it the "Editor" or specific Sheets access, and create a JSON key.
   - Share the Google Sheet with the service account email (viewer or editor depending on needs).
   - Add the JSON contents as a repository secret named SHEETS_SERVICE_ACCOUNT_JSON (set to the whole JSON text).
   - Run the reader: python bots/sheets_reader.py <SPREADSHEET_ID> "Sheet1!A1:Z"

2) Local credentials file (developer):
   - Download the service-account JSON and set GOOGLE_APPLICATION_CREDENTIALS to the file path on the machine running the bot.
   - Run: python bots/sheets_reader.py <SPREADSHEET_ID> "Sheet1!A1:Z"

Notes:
- The sheets_reader writes a temporary CSV and delegates to bots/reader.process_csv so behavior matches CSV processing (branch + PR creation).
- Install dependencies: pip install google-api-python-client google-auth google-auth-httplib2
- For interactive OAuth flows, adjust the script; service accounts are simplest for automation.

