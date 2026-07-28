#!/usr/bin/env python3
"""bots/reader.py
Simple CSV-driven bot that validates rows, renders templates, creates a branch, commits, pushes, and opens a PR using the `gh` CLI.

Usage:
  python bots/reader.py companies.csv

Requirements:
  - git and gh CLI configured (GH token or gh auth login)
  - repo checked out and writable

Secrets:
  - Set NETLIFY_AUTH_TOKEN and NETLIFY_SITE_ID in GitHub secrets (for CI deploys)
"""
import csv
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = REPO_ROOT / "templates"
SITES_DIR = REPO_ROOT / "sites"
REQUIRED = ["company_id", "name", "domain", "hero_text", "contact_email"]

TEMPLATE_FILE = TEMPLATES / "simple.html"


def render(template: str, values: dict) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v or "")
    return out


def run(cmd, cwd=REPO_ROOT):
    print(f"> {cmd}")
    res = subprocess.run(cmd, shell=True, cwd=cwd)
    if res.returncode != 0:
        raise SystemExit(f"Command failed: {cmd}")


def make_branch_and_pr(company_id: str, content_path: Path, title: str, body: str):
    # compute content hash for idempotent branch naming
    h = hashlib.sha1(company_id.encode() + content_path.read_bytes()).hexdigest()[:8]
    branch = f"bot/update-{company_id}-{h}"

    # create branch, add, commit if changes
    run(f"git checkout -b {branch}")
    run(f"git add {str(content_path).replace('\\','/')}")
    # commit only if there are changes
    res = subprocess.run("git status --porcelain", shell=True, cwd=REPO_ROOT, capture_output=True, text=True)
    if not res.stdout.strip():
        print("No changes to commit, skipping PR creation.")
        run("git checkout -")
        return

    run(f"git commit -m \"Bot: update {company_id}\"")
    run(f"git push --set-upstream origin {branch}")

    # create PR with gh cli
    run(f"gh pr create --fill --title \"{title}\" --body \"{body}\"")
    print(f"PR created for {company_id} on branch {branch}")


def process_csv(csv_path: Path):
    if not TEMPLATE_FILE.exists():
        print("Template not found:", TEMPLATE_FILE)
        raise SystemExit(1)

    template = TEMPLATE_FILE.read_text(encoding="utf-8")

    with csv_path.open(newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            missing = [c for c in REQUIRED if not (row.get(c) or '').strip()]
            if missing:
                print(f"Skipping row, missing required columns: {missing}")
                continue

            company_id = row['company_id'].strip()
            site_dir = SITES_DIR / company_id
            site_dir.mkdir(parents=True, exist_ok=True)

            values = {k: (row.get(k) or '').strip() for k in row.keys()}
            html = render(template, values)

            out_file = site_dir / 'index.html'
            out_file.write_text(html, encoding='utf-8')

            title = f"Bot: update {company_id}"
            body = f"Automated update for {company_id} (domain {row.get('domain')}).\n\nSource: {csv_path.name}"

            try:
                make_branch_and_pr(company_id, out_file, title, body)
            except Exception as e:
                print(f"Error creating PR for {company_id}: {e}")
                # restore to previous branch
                run("git checkout -")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python bots/reader.py path/to/companies.csv")
        raise SystemExit(1)
    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print("CSV file not found:", csv_path)
        raise SystemExit(1)
    process_csv(csv_path)
