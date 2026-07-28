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

GitHub Actions / Netlify:
- Configure secrets in the repository settings:
  - NETLIFY_AUTH_TOKEN
  - NETLIFY_SITE_ID
- The workflow `.github/workflows/site-preview.yml` runs on PRs touching `sites/`, `templates/`, or `bots/` and will attempt a draft Netlify deploy when the secrets are set.

Security:
- Prefer creating a machine user or GitHub App for automation and grant it limited repo permissions.
- Store tokens in GitHub Secrets; never commit tokens.

Next improvements:
- Support Google Sheets / direct spreadsheet polling
- Per-site Netlify Site ID mapping
- Better idempotency checks and conflict handling
- Add unit tests and HTML snapshot testing
