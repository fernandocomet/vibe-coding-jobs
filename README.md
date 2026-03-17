# Vibe Coding Jobs — Scraper

Fetches real open positions from Greenhouse, Ashby and Lever public APIs
and generates a `jobs.json` consumed by the job board HTML.

## Setup local

```bash
pip install requests
python scraper.py
```

Generates `jobs.json` in the same folder.

## Automate with GitHub Actions (free)

Create `.github/workflows/scrape.yml`:

```yaml
name: Scrape jobs

on:
  schedule:
    - cron: '0 8 * * 1'  # Every Monday 8am UTC
  workflow_dispatch:       # Also allow manual trigger

jobs:
  scrape:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install requests

      - name: Run scraper
        run: python scraper.py

      - name: Commit updated jobs.json
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add jobs.json
          git diff --staged --quiet || git commit -m "chore: update jobs $(date +'%Y-%m-%d')"
          git push
```

Once pushed, Vercel (or Netlify) re-deploys automatically on every commit.
The HTML reads `jobs.json` at load time — always fresh.

## Adding a company

Open `scraper.py` and add a line to the `COMPANIES` list:

```python
("Company Name", "greenhouse",  "their-greenhouse-slug"),
("Company Name", "ashby",       "their-ashby-slug"),
("Company Name", "lever",       "their-lever-slug"),
```

To find the slug, look at their careers page URL:
- boards.greenhouse.io/**slug**/jobs
- jobs.ashbyhq.com/**slug**
- jobs.lever.co/**slug**
