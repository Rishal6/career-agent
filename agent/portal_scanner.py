"""
Multi-Portal Job Scanner
========================
Scans job boards beyond LinkedIn — Greenhouse, Ashby, Lever, Wellfound.
Fetches job listings from company career pages and scores them.

Usage: python -m agent.portal_scanner

Supports:
- Greenhouse (greenhouse.io)
- Ashby (ashbyhq.com)
- Lever (lever.co)
- Wellfound (wellfound.com)
- Custom career page URLs

Configure target companies in config.yaml under 'portals' section.
"""

import json
import re
import time
import requests
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from .config_loader import load_config, OUTPUT_DIR
from .job_scorer import score_job

PORTAL_RESULTS_FILE = OUTPUT_DIR / "portal_jobs.json"

# Default companies to scan — users can override in config.yaml
DEFAULT_COMPANIES = [
    # Greenhouse
    {"name": "Anthropic", "type": "greenhouse", "board_token": "anthropic"},
    {"name": "OpenAI", "type": "greenhouse", "board_token": "openai"},
    {"name": "Stripe", "type": "greenhouse", "board_token": "stripe"},
    {"name": "Notion", "type": "greenhouse", "board_token": "notion"},
    {"name": "Figma", "type": "greenhouse", "board_token": "figma"},
    {"name": "Vercel", "type": "greenhouse", "board_token": "vercel"},
    {"name": "Scale AI", "type": "greenhouse", "board_token": "scaleai"},
    {"name": "Cohere", "type": "greenhouse", "board_token": "cohere"},
    {"name": "Weights & Biases", "type": "greenhouse", "board_token": "wandb"},
    {"name": "Hugging Face", "type": "greenhouse", "board_token": "huggingface"},

    # Ashby
    {"name": "Ema", "type": "ashby", "board_token": "ema"},

    # Lever
    {"name": "Anyscale", "type": "lever", "board_token": "anyscale"},

    # Custom URLs
    {"name": "Amazon Jobs", "type": "url", "url": "https://www.amazon.jobs/en/search?base_query=AI+engineer&loc_query=India"},
]


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def fetch_greenhouse(board_token: str) -> list:
    """Fetch jobs from Greenhouse API (public, no auth needed)."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code != 200:
            return []
        data = resp.json()
        jobs = []
        for job in data.get("jobs", []):
            jobs.append({
                "title": job.get("title", ""),
                "location": job.get("location", {}).get("name", ""),
                "url": job.get("absolute_url", ""),
                "department": ", ".join(d.get("name", "") for d in job.get("departments", [])),
                "updated_at": job.get("updated_at", ""),
            })
        return jobs
    except Exception as e:
        log(f"    Error fetching {board_token}: {e}")
        return []


def fetch_ashby(board_token: str) -> list:
    """Fetch jobs from Ashby API."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{board_token}"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code != 200:
            return []
        data = resp.json()
        jobs = []
        for job in data.get("jobs", []):
            location = job.get("location", "")
            if isinstance(location, dict):
                location = location.get("name", "")
            jobs.append({
                "title": job.get("title", ""),
                "location": location,
                "url": f"https://jobs.ashbyhq.com/{board_token}/{job.get('id', '')}",
                "department": job.get("department", ""),
            })
        return jobs
    except Exception as e:
        log(f"    Error fetching {board_token}: {e}")
        return []


def fetch_lever(board_token: str) -> list:
    """Fetch jobs from Lever API."""
    url = f"https://api.lever.co/v0/postings/{board_token}"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code != 200:
            return []
        data = resp.json()
        jobs = []
        for job in data:
            categories = job.get("categories", {})
            jobs.append({
                "title": job.get("text", ""),
                "location": categories.get("location", ""),
                "url": job.get("hostedUrl", ""),
                "department": categories.get("team", ""),
            })
        return jobs
    except Exception as e:
        log(f"    Error fetching {board_token}: {e}")
        return []


def filter_relevant_jobs(jobs: list, config: dict) -> list:
    """Filter jobs by relevance to user's target keywords."""
    must_match = config.get("must_match_keywords", [])
    skip_keywords = config.get("skip_keywords", [])
    relevant = []

    for job in jobs:
        title = job.get("title", "").lower()

        # Skip irrelevant
        skip = False
        for kw in skip_keywords:
            if kw in title:
                skip = True
                break
        if skip:
            continue

        # Check relevance
        for kw in must_match:
            if kw in title:
                relevant.append(job)
                break

    return relevant


def load_results():
    if PORTAL_RESULTS_FILE.exists():
        try:
            return json.loads(PORTAL_RESULTS_FILE.read_text())
        except:
            pass
    return {"scans": [], "jobs": []}


def save_results(data):
    PORTAL_RESULTS_FILE.write_text(json.dumps(data, indent=2))


def main():
    config = load_config()
    companies = config.get("portals", DEFAULT_COMPANIES)

    log("=" * 60)
    log("CAREER AGENT — Multi-Portal Job Scanner")
    log("=" * 60)

    all_jobs = []
    results_data = load_results()
    seen_urls = set(j.get("url", "") for j in results_data.get("jobs", []))

    for company in companies:
        name = company.get("name", "Unknown")
        portal_type = company.get("type", "")
        token = company.get("board_token", "")

        log(f"\n  Scanning {name} ({portal_type})...")

        jobs = []
        if portal_type == "greenhouse":
            jobs = fetch_greenhouse(token)
        elif portal_type == "ashby":
            jobs = fetch_ashby(token)
        elif portal_type == "lever":
            jobs = fetch_lever(token)
        elif portal_type == "url":
            log(f"    Custom URL scanning not implemented yet (open {company.get('url', '')} manually)")
            continue
        else:
            log(f"    Unknown portal type: {portal_type}")
            continue

        if not jobs:
            log(f"    No jobs found or API error")
            continue

        # Filter relevant
        relevant = filter_relevant_jobs(jobs, config)
        log(f"    Total: {len(jobs)} | Relevant: {len(relevant)}")

        # Score and add new jobs
        for job in relevant:
            if job.get("url", "") in seen_urls:
                continue

            # Score the job
            score_result = score_job(
                job.get("title", ""),
                f"{job.get('title', '')} {job.get('department', '')} {job.get('location', '')}",
                config
            )

            job_entry = {
                "company": name,
                "title": job.get("title", ""),
                "location": job.get("location", ""),
                "department": job.get("department", ""),
                "url": job.get("url", ""),
                "score": score_result["score"],
                "grade": score_result["grade"],
                "source": portal_type,
                "found_at": datetime.now().isoformat(),
            }
            all_jobs.append(job_entry)
            seen_urls.add(job.get("url", ""))

            grade = score_result["grade"]
            log(f"    [{grade}] {job['title'][:50]} — {job.get('location', 'N/A')}")

        time.sleep(1)  # Be nice to APIs

    # Save
    results_data["jobs"].extend(all_jobs)
    results_data["scans"].append({
        "date": datetime.now().isoformat(),
        "companies_scanned": len(companies),
        "new_jobs_found": len(all_jobs),
    })
    save_results(results_data)

    # Summary
    log(f"\n{'='*60}")
    log(f"SCAN COMPLETE")
    log(f"  Companies scanned: {len(companies)}")
    log(f"  New relevant jobs: {len(all_jobs)}")
    log(f"  Total jobs in database: {len(results_data['jobs'])}")

    # Top picks
    top = sorted(all_jobs, key=lambda x: x["score"], reverse=True)[:10]
    if top:
        log(f"\n  TOP PICKS:")
        for j in top:
            log(f"    [{j['grade']}] {j['title'][:40]} @ {j['company']} — {j['location']}")
            log(f"         {j['url']}")

    log(f"\nResults saved to {PORTAL_RESULTS_FILE}")


if __name__ == "__main__":
    main()
