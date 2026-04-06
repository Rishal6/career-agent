"""
LinkedIn Feed Scanner — Finds hiring posts and job leads.
Searches LinkedIn for "hiring AI engineer" etc and extracts leads.

Usage: python -m agent.feed_scanner
"""

import json
import time
import random
from datetime import datetime
from pathlib import Path

from .config_loader import load_config, OUTPUT_DIR
from .chrome import run_js, navigate

LEADS_FILE = OUTPUT_DIR / "feed_leads.json"

HIRING_KEYWORDS = [
    "hiring", "we're hiring", "we are hiring", "open role", "open position",
    "looking for", "join my team", "join our team", "job opening",
    "dm me", "send me your resume", "send your cv", "apply now",
    "referral", "#hiring", "#opentowork", "#jobalert",
]


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def load_leads():
    if LEADS_FILE.exists():
        try:
            return json.loads(LEADS_FILE.read_text())
        except:
            pass
    return []


def save_leads(leads):
    LEADS_FILE.write_text(json.dumps(leads, indent=2))


def extract_posts():
    code = r"""
    (function() {
        var allDivs = document.querySelectorAll('main div[class]');
        var postTexts = new Set();
        var posts = [];
        for (var i = 0; i < allDivs.length; i++) {
            var div = allDivs[i];
            var text = div.textContent.trim().replace(/\s+/g, ' ');
            if (text.indexOf('Feed post') !== 0 || text.length < 200) continue;
            var key = text.substring(0, 150);
            if (postTexts.has(key)) continue;
            postTexts.add(key);
            var spans = div.querySelectorAll('span[aria-hidden="true"]');
            var author = '';
            for (var j = 0; j < spans.length; j++) {
                var s = spans[j].textContent.trim();
                if (s.length > 3 && s.length < 60 && s.indexOf('Feed') === -1) { author = s; break; }
            }
            posts.push({author: author, content: text.substring(0, 800)});
        }
        return JSON.stringify(posts);
    })()
    """
    result = run_js(code, timeout=60)
    try:
        return json.loads(result) if result else []
    except:
        return []


def is_hiring(text):
    t = text.lower()
    return [kw for kw in HIRING_KEYWORDS if kw in t] or None


def is_relevant(text, config):
    t = text.lower()
    return [kw for kw in config.get("must_match_keywords", []) if kw in t] or None


def main():
    config = load_config()
    search_queries = config.get("scanner", {}).get("search_queries", ["hiring AI engineer"])
    max_scrolls = config.get("scanner", {}).get("max_scrolls", 8)

    log("=" * 55)
    log("CAREER AGENT — LinkedIn Lead Finder")
    log("=" * 55)

    all_leads = []

    # Scan feed
    log("Scanning LinkedIn feed...")
    navigate("https://www.linkedin.com/feed/")
    time.sleep(random.uniform(5, 8))
    for scroll in range(max_scrolls):
        log(f"Scroll {scroll+1}/{max_scrolls}...")
        posts = extract_posts()
        for post in posts:
            hiring = is_hiring(post.get("content", ""))
            roles = is_relevant(post.get("content", ""), config)
            if hiring:
                lead = {
                    "author": post.get("author", ""),
                    "content": post.get("content", "")[:500],
                    "hiring_signals": hiring,
                    "role_matches": roles or [],
                    "is_relevant": bool(roles),
                    "found_at": datetime.now().isoformat(),
                }
                all_leads.append(lead)
                tag = "AI/ML MATCH" if roles else "general"
                log(f"  Lead: {post.get('author', '')[:40]} [{tag}]")
        try:
            run_js(f"window.scrollBy(0, {random.randint(700, 1200)})")
        except:
            pass
        time.sleep(random.uniform(3, 5))

    # Search for hiring posts
    for q in search_queries:
        try:
            log(f"Searching: '{q}'...")
            encoded = q.replace(" ", "%20")
            navigate(f"https://www.linkedin.com/search/results/content/?keywords={encoded}&sortBy=%22date_posted%22")
            time.sleep(random.uniform(6, 10))
            for _ in range(2):
                try:
                    run_js("window.scrollBy(0, 800)")
                except:
                    pass
                time.sleep(random.uniform(2, 4))

            posts = extract_posts()
            for post in posts:
                hiring = is_hiring(post.get("content", ""))
                roles = is_relevant(post.get("content", ""), config)
                if hiring and roles:
                    lead = {
                        "author": post.get("author", ""),
                        "content": post.get("content", "")[:500],
                        "hiring_signals": hiring,
                        "role_matches": roles,
                        "is_relevant": True,
                        "source": f"search:{q}",
                        "found_at": datetime.now().isoformat(),
                    }
                    all_leads.append(lead)
                    log(f"  Lead: {post.get('author', '')[:40]} — {', '.join(roles[:2])}")
            time.sleep(random.uniform(3, 5))
        except Exception as e:
            log(f"  Error: {e}")
            continue

    # Merge with existing
    existing = load_leads()
    existing_keys = set(l.get("content", "")[:80] for l in existing)
    new_leads = [l for l in all_leads if l["content"][:80] not in existing_keys]
    all_data = existing + new_leads
    save_leads(all_data)

    relevant = [l for l in new_leads if l.get("is_relevant")]
    log(f"\nNew leads: {len(new_leads)} ({len(relevant)} AI/ML relevant)")
    log(f"Total leads: {len(all_data)}")
    log("Done!")


if __name__ == "__main__":
    main()
