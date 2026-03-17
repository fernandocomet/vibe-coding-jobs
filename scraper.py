#!/usr/bin/env python3
"""
Vibe Coding & AI Jobs Scraper — v4
Greenhouse: REST API (works great)
Ashby: posting-api/job-board endpoint (the real public one)
Lever: REST API
"""

import json
import requests
from datetime import datetime, timezone

HEADERS = {"User-Agent": "vibe-coding-jobs/4.0"}

INCLUDE_KEYWORDS = [
    "engineer", "engineering",
    "software", "developer",
    "product manager", "product management",
    "machine learning", " ml ",
    " ai ", "artificial intelligence",
    "llm", "agent ", "inference",
    "research scientist", "research engineer",
    "devrel", "developer relations", "developer advocate",
    "data scientist", "data engineer",
    "platform engineer", "infrastructure", " infra",
    "backend", "back-end",
    "frontend", "front-end",
    "full stack", "full-stack",
    "founding engineer",
    "staff engineer", "senior engineer", "principal engineer",
]

EXCLUDE_KEYWORDS = [
    "recruiter", "recruiting", "talent acquisition",
    "accountant", "accounting", "finance manager", "controller", "fp&a",
    "legal", "counsel", "paralegal",
    "office manager", "executive assistant",
    "facilities",
    "human resources", " hr ",
    "content marketing", "demand generation",
    "social media",
    "sales development", "account executive", "account manager",
    "customer success", "customer support",
    "data analyst", "business analyst", "analytics manager",
    "program manager", "project manager",
    "policy", "trust and safety", "compliance",
    "payroll", "benefits",
]

COMPANIES = [
    # Vibe Coding
    ("Cursor",              "ashby",        "cursor"),
    ("Lovable",             "ashby",        "lovable"),
    ("Replit",              "ashby",        "replit"),
    ("Cognition (Devin)",   "ashby",        "cognition"),
    ("Codegen",             "ashby",        "codegen"),
    ("Augment Code",        "greenhouse",   "augmentcomputing"),
    ("Warp",                "greenhouse",   "warp"),
    ("Zed",                 "ashby",        "zed-industries"),

    # Foundation Models
    ("Anthropic",           "greenhouse",   "anthropic"),
    ("OpenAI",              "ashby",        "openai"),
    ("xAI",                 "greenhouse",   "xai"),
    ("Mistral AI",          "lever",        "mistral"),
    ("Cohere",              "greenhouse",   "cohere"),

    # Infrastructure
    ("Together AI",         "greenhouse",   "togetherai"),
    ("Replicate",           "ashby",        "replicate"),
    ("Groq",                "ashby",        "groq"),
    ("Modal",               "ashby",        "modal-labs"),
    ("Baseten",             "ashby",        "baseten"),
    ("Fireworks AI",        "ashby",        "fireworks-ai"),
    ("Hugging Face",        "greenhouse",   "huggingface"),
    ("Runway",              "greenhouse",   "runwayml"),
    ("Scale AI",            "greenhouse",   "scaleai"),
    ("Databricks",          "greenhouse",   "databricks"),
    ("CoreWeave",           "greenhouse",   "coreweave"),

    # AI Apps & Agents
    ("Perplexity",          "ashby",        "Perplexity"),
    ("Harvey AI",           "ashby",        "harvey"),
    ("Glean",               "greenhouse",   "gleanwork"),
    ("Sierra AI",           "ashby",        "sierra"),
    ("Lindy",               "ashby",        "lindy"),
    ("ElevenLabs",          "ashby",        "elevenlabs"),
    ("Character.ai",        "ashby",        "character"),
    ("Ideogram",            "ashby",        "ideogram"),
    ("Pika",                "ashby",        "pika"),
    ("Suno",                "ashby",        "suno"),
    ("HeyGen",              "greenhouse",   "heygen"),
    ("Synthesia",           "ashby",        "synthesia"),
    ("Hebbia",              "greenhouse",   "hebbia"),
    ("Cresta",              "greenhouse",   "cresta"),

    # Dev Tools
    ("Vercel",              "greenhouse",   "vercel"),
    ("Linear",              "ashby",        "Linear"),
    ("Raycast",             "ashby",        "raycast"),
    ("Resend",              "ashby",        "resend"),
    ("Railway",             "ashby",        "railway"),
    ("Descript",            "greenhouse",   "descript"),
    ("Granola",             "ashby",        "granola"),
    ("Braintrust",          "ashby",        "braintrust"),
    ("LangChain",           "ashby",        "langchain"),

    # Enterprise AI
    ("Notion",              "lever",        "notion"),
    ("Figma",               "greenhouse",   "figma"),
    ("Ramp",                "ashby",        "ramp"),
    ("Writer",              "ashby",        "writer"),
    ("Gong",                "greenhouse",   "gongio"),
    ("Mercor",              "ashby",        "mercor"),
    ("Factory",             "ashby",        "factory"),
    ("Clay",                "ashby",        "clay"),

    # MLOps
    ("Weights & Biases",    "ashby",        "wandb"),
]


def matches(title):
    t = " " + title.lower() + " "
    if any(k in t for k in EXCLUDE_KEYWORDS):
        return False
    return any(k in t for k in INCLUDE_KEYWORDS)


def get(url):
    try:
        r = requests.get(url, timeout=10, headers=HEADERS)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def fetch_greenhouse(slug, company):
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    if not data:
        return []
    return [
        {
            "company": company,
            "role": j.get("title", ""),
            "location": j.get("location", {}).get("name", ""),
            "url": j.get("absolute_url", ""),
        }
        for j in data.get("jobs", [])
        if matches(j.get("title", ""))
    ]


def fetch_ashby(slug, company):
    # The correct public Ashby endpoint
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
    data = get(url)
    if data and isinstance(data, dict) and data.get("jobs"):
        jobs = []
        for j in data["jobs"]:
            title = j.get("title", "")
            if not matches(title):
                continue
            loc = j.get("location", j.get("workplaceType", ""))
            if isinstance(loc, dict):
                loc = loc.get("name", "")
            job_url = j.get("jobUrl", j.get("applyUrl", f"https://jobs.ashbyhq.com/{slug}"))
            jobs.append({"company": company, "role": title, "location": str(loc), "url": job_url})
        if jobs:
            return jobs

    # Fallback: try old endpoint
    data2 = get(f"https://api.ashbyhq.com/posting-public/apiKey/{slug}/jobs")
    if data2:
        entries = data2 if isinstance(data2, list) else data2.get("jobs", [])
        jobs = []
        for j in entries:
            title = j.get("title", j.get("name", ""))
            if not matches(title):
                continue
            loc = j.get("location", j.get("locationName", ""))
            if isinstance(loc, dict):
                loc = loc.get("name", "")
            job_url = j.get("jobUrl", j.get("url", f"https://jobs.ashbyhq.com/{slug}"))
            jobs.append({"company": company, "role": title, "location": str(loc), "url": job_url})
        if jobs:
            return jobs

    return []


def fetch_lever(slug, company):
    data = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not data or not isinstance(data, list):
        return []
    return [
        {
            "company": company,
            "role": j.get("text", ""),
            "location": j.get("categories", {}).get("location", ""),
            "url": j.get("hostedUrl", ""),
        }
        for j in data
        if matches(j.get("text", ""))
    ]


def main():
    print(f"🔍 Scraping {len(COMPANIES)} companies...\n")
    all_jobs = []

    for company, platform, slug in COMPANIES:
        if platform == "greenhouse":
            jobs = fetch_greenhouse(slug, company)
        elif platform == "ashby":
            jobs = fetch_ashby(slug, company)
        elif platform == "lever":
            jobs = fetch_lever(slug, company)
        else:
            jobs = []

        print(f"  {'✓' if jobs else '○'} {company:<25} {len(jobs)}")
        all_jobs.extend(jobs)

    all_jobs.sort(key=lambda j: j["company"].lower())

    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%b %d, %Y"),
        "total": len(all_jobs),
        "companies": len({j["company"] for j in all_jobs}),
        "jobs": all_jobs,
    }

    with open("jobs.json", "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✅ {len(all_jobs)} jobs from {output['companies']} companies → jobs.json")


if __name__ == "__main__":
    main()
