"""
Daily Job Hunt Report
=====================
Generates a summary of pipeline status + actionable items for today.
Thinks like a recruiter — what gets callbacks?

Usage: python -m agent.daily_report
"""

import json
import re
from datetime import date
from pathlib import Path
from .config_loader import load_config, OUTPUT_DIR

LEADS_FILE = OUTPUT_DIR / "feed_leads.json"
APPLIED_FILE = OUTPUT_DIR / "applied_jobs.json"
POST_FILE = OUTPUT_DIR / "post_history.json"
REPORT_DIR = OUTPUT_DIR / "daily_reports"


def load_json(path):
    if Path(path).exists():
        try:
            return json.loads(Path(path).read_text())
        except:
            pass
    return {}


def main():
    config = load_config()
    today = date.today().isoformat()
    profile = config.get("profile", {})

    leads = load_json(LEADS_FILE) or []
    applied = load_json(APPLIED_FILE)
    posts = load_json(POST_FILE)

    total_applied = len(applied.get("applied", []))
    total_leads = len(leads) if isinstance(leads, list) else 0
    relevant_leads = [l for l in leads if isinstance(l, dict) and l.get("is_relevant")]
    total_posts = len(posts.get("posted", []))

    # Find actionable leads with emails
    actionable = []
    for l in relevant_leads:
        author = l.get("author", "").strip()
        content = l.get("content", "")
        if not author or len(author) < 4:
            continue
        emails = re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', content)
        score = 0
        if emails:
            score += 30
        if any(kw in l.get("role_matches", []) for kw in ["llm", "genai", "ai engineer", "rag"]):
            score += 20
        if "remote" in content.lower():
            score += 15
        if score >= 20:
            actionable.append({"author": author, "emails": emails, "score": score, "content": content[:200]})

    actionable.sort(key=lambda x: x["score"], reverse=True)

    report = f"""
{'='*60}
  DAILY JOB HUNT REPORT — {today}
{'='*60}

PIPELINE:
  Applications: {total_applied}
  Leads: {total_leads} ({len(relevant_leads)} AI/ML relevant)
  Posts: {total_posts}

WHAT GETS INTERVIEWS:
  1. Referrals (80% of hires)
  2. Direct DM/email to hiring managers — {len(actionable)} actionable leads
  3. Targeted applications (Pfizer, Ema, etc.)
  4. Easy Apply ({total_applied} done, low conversion)

TOP LEADS TO CONTACT:
"""
    for i, lead in enumerate(actionable[:5], 1):
        report += f"  {i}. {lead['author']}\n"
        if lead['emails']:
            report += f"     Email: {lead['emails'][0]}\n"
        report += f"     {lead['content'][:120]}...\n\n"

    report += f"""
DM TEMPLATE:
  Hi [Name], saw your post about hiring [role].
  I'm a Prompt Engineer at Amazon building multi-agent
  orchestration systems. Available immediately.
  Happy to share my resume. — {profile.get('first_name', 'Your Name')}
"""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"report_{today}.txt"
    report_path.write_text(report)

    print(report)
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()
