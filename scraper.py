#!/usr/bin/env python3
"""
Vibe Coding & AI Jobs Scraper
Fetches real open positions from Greenhouse, Ashby and Lever public APIs.
Outputs: jobs.json — ready to be consumed by the HTML job board.

Usage:
    python scraper.py

Schedule with GitHub Actions (free):
    - runs-on: ubuntu-latest
    - cron: '0 8 * * 1'   # every Monday at 8am UTC
"""

import json
import requests
from datetime import datetime, timezone

# ─── Keywords to keep a job (case-insensitive OR match) ──────────────────────
INCLUDE_KEYWORDS = [
    "engineer", "engineering",
    "software", "developer", "development",
    "product manager", "product management",
    "ml", "machine learning",
    "ai", "artificial intelligence",
    "llm", "agent", "inference",
    "research",
    "devrel", "developer relations", "developer advocate",
    "data scientist", "data engineer",
    "platform", "infrastructure", "infra",
    "backend", "back-end", "back end",
    "frontend", "front-end", "front end",
    "full stack", "full-stack",
    "founding",
]

# ─── Keywords that disqualify a job ──────────────────────────────────────────
EXCLUDE_KEYWORDS = [
    "recruiter", "recruiting",
    "accountant", "accounting",
    "legal", "counsel",
    "office manager",
    "executive assistant",
    "facilities",
    "janitor",
    "hr ", "human resources",
    "finance manager",
    "controller",
]

# ─── Company list ─────────────────────────────────────────────────────────────
# Format: (display_name, ats_platform, ats_slug)
# Platforms: "greenhouse" | "ashby" | "lever"

COMPANIES = [
    # ── Vibe Coding ──────────────────────────────────────────────────────────
    ("Cursor",          "greenhouse",   "anysphere"),
    ("Lovable",         "ashby",        "lovable"),
    ("Replit",          "ashby",        "replit"),
    ("Cognition (Devin)","ashby",       "cognition"),
    ("Codegen",         "ashby",        "codegen"),
    ("Augment Code",    "greenhouse",   "augmentcomputing"),
    ("Warp",            "greenhouse",   "warp"),
    ("Zed",             "ashby",        "zed-industries"),

    # ── Foundation Models ─────────────────────────────────────────────────────
    ("Anthropic",       "greenhouse",   "anthropic"),
    ("OpenAI",          "greenhouse",   "openai"),
    ("xAI",             "greenhouse",   "xai"),
    ("Mistral AI",      "lever",        "mistral"),
    ("Cohere",          "greenhouse",   "cohere"),
    ("AI21 Labs",       "greenhouse",   "ai21labs"),
    ("Aleph Alpha",     "lever",        "aleph-alpha"),

    # ── Infrastructure & Serving ──────────────────────────────────────────────
    ("Together AI",     "greenhouse",   "togetherai"),
    ("Replicate",       "ashby",        "replicate"),
    ("Groq",            "lever",        "groq"),
    ("Modal",           "ashby",        "modal"),
    ("Baseten",         "ashby",        "baseten"),
    ("Fireworks AI",    "greenhouse",   "fireworks-ai"),
    ("Hugging Face",    "lever",        "huggingface"),
    ("Runway",          "greenhouse",   "runwayml"),
    ("Scale AI",        "greenhouse",   "scaleai"),
    ("Databricks",      "greenhouse",   "databricks"),
    ("CoreWeave",       "greenhouse",   "coreweave"),

    # ── AI Agents & Apps ──────────────────────────────────────────────────────
    ("Perplexity",      "ashby",        "perplexityai"),
    ("Harvey AI",       "ashby",        "harvey"),
    ("Glean",           "greenhouse",   "gleanwork"),
    ("Sierra AI",       "ashby",        "sierra"),
    ("Lindy",           "ashby",        "lindy"),
    ("ElevenLabs",      "ashby",        "elevenlabs"),
    ("Character.ai",    "ashby",        "character"),
    ("Ideogram",        "ashby",        "ideogram"),
    ("Pika",            "ashby",        "pika"),
    ("Suno",            "ashby",        "suno"),
    ("HeyGen",          "greenhouse",   "heygen"),
    ("Synthesia",       "ashby",        "synthesia"),
    ("Hebbia",          "greenhouse",   "hebbia"),
    ("Cresta",          "greenhouse",   "cresta"),

    # ── Developer Tools (AI-native) ───────────────────────────────────────────
    ("Vercel",          "greenhouse",   "vercel"),
    ("Linear",          "ashby",        "Linear"),
    ("Raycast",         "ashby",        "raycast"),
    ("Resend",          "ashby",        "resend"),
    ("Railway",         "ashby",        "railway"),
    ("Modal",           "ashby",        "modal-labs"),
    ("Descript",        "greenhouse",   "descript"),
    ("Granola",         "ashby",        "granola"),
    ("Braintrust",      "ashby",        "braintrust"),
    ("LangChain",       "greenhouse",   "langchain"),

    # ── Enterprise AI ─────────────────────────────────────────────────────────
    ("Notion",          "lever",        "notion"),
    ("Figma",           "greenhouse",   "figma"),
    ("Ramp",            "ashby",        "ramp"),
    ("Rippling",        "lever",        "rippling"),
    ("Glean",           "greenhouse",   "glean"),
    ("Gong",            "greenhouse",   "gongio"),
    ("Writer",          "ashby",        "writer"),
    ("Forethought",     "greenhouse",   "forethought"),
    ("Mercor",          "ashby",        "mercor"),
    ("Factory",         "ashby",        "factory"),
    ("Clay",            "ashby",        "clay"),
    ("Lindy",           "ashby",        "lindy"),

    # ── AI Infra / MLOps ──────────────────────────────────────────────────────
    ("Weights & Biases","lever",        "wandb"),
    ("Comet ML",        "lever",        "comet-ml"),
    ("Arize AI",        "lever",        "arize-ai"),
    ("Verta",           "lever",        "verta"),
]

# ── Remove duplicate slugs ────────────────────────────────────────────────────
seen_slugs = set()
COMPANIES_DEDUPED = []
for c in COMPANIES:
    key = (c[1], c[2])
    if key not in seen_slugs:
        seen_slugs.add(key)
        COMPANIES_DEDUPED.append(c)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def matches(title: str) -> bool:
    t = title.lower()
    if any(k in t for k in EXCLUDE_KEYWORDS):
        return False
    return any(k in t for k in INCLUDE_KEYWORDS)


def safe_get(url: str, timeout: int = 8):
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "jobs-scraper/1.0"})
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


# ─── Fetchers ────────────────────────────────────────────────────────────────

def fetch_greenhouse(slug: str, company: str) -> list:
    data = safe_get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    if not data:
        return []
    jobs = []
    for j in data.get("jobs", []):
        title = j.get("title", "")
        if not matches(title):
            continue
        location = j.get("location", {}).get("name", "")
        url = j.get("absolute_url", "")
        jobs.append({"company": company, "role": title, "location": location, "url": url})
    return jobs


def fetch_ashby(slug: str, company: str) -> list:
    data = safe_get(f"https://api.ashbyhq.com/posting-public/apiKey/{slug}/jobs")
    # Ashby also supports this endpoint format:
    if not data:
        data = safe_get(f"https://jobs.ashbyhq.com/{slug}/jobs.json")
    if not data:
        return []
    entries = data if isinstance(data, list) else data.get("jobs", data.get("data", []))
    jobs = []
    for j in entries:
        title = j.get("title", j.get("name", ""))
        if not matches(title):
            continue
        loc = j.get("location", j.get("locationName", ""))
        if isinstance(loc, dict):
            loc = loc.get("name", "")
        url = j.get("jobUrl", j.get("url", f"https://jobs.ashbyhq.com/{slug}"))
        jobs.append({"company": company, "role": title, "location": loc, "url": url})
    return jobs


def fetch_lever(slug: str, company: str) -> list:
    data = safe_get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not data:
        return []
    jobs = []
    for j in (data if isinstance(data, list) else []):
        title = j.get("text", "")
        if not matches(title):
            continue
        loc = j.get("categories", {}).get("location", "")
        url = j.get("hostedUrl", "")
        jobs.append({"company": company, "role": title, "location": loc, "url": url})
    return jobs


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    print(f"🔍 Scraping {len(COMPANIES_DEDUPED)} companies...\n")
    all_jobs = []
    errors = []

    for company, platform, slug in COMPANIES_DEDUPED:
        try:
            if platform == "greenhouse":
                jobs = fetch_greenhouse(slug, company)
            elif platform == "ashby":
                jobs = fetch_ashby(slug, company)
            elif platform == "lever":
                jobs = fetch_lever(slug, company)
            else:
                jobs = []

            print(f"  {'✓' if jobs else '○'} {company:<25} {len(jobs)} jobs")
            all_jobs.extend(jobs)

        except Exception as e:
            print(f"  ✗ {company:<25} ERROR: {e}")
            errors.append(company)

    # Sort by company name
    all_jobs.sort(key=lambda j: j["company"].lower())

    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%b %d, %Y"),
        "total": len(all_jobs),
        "companies": len({j["company"] for j in all_jobs}),
        "jobs": all_jobs,
    }

    with open("jobs.json", "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Done — {len(all_jobs)} jobs from {output['companies']} companies")
    print(f"📄 Saved to jobs.json")
    if errors:
        print(f"⚠️  Errors on: {', '.join(errors)}")


if __name__ == "__main__":
    main()
