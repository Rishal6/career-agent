"""
LinkedIn Auto-Apply Agent
=========================
Searches LinkedIn for jobs matching your profile, scores them,
and applies via Easy Apply using Chrome automation.

Features:
- Configurable search queries (config.yaml)
- Job relevance scoring (0-100)
- Multi-step form filling (text, radio, select, textarea, file upload)
- Crash-safe: one failure doesn't kill the whole run
- Tracks applied/skipped/failed jobs

Usage: python -m agent.auto_apply
Requires: Chrome open, logged into LinkedIn
"""

import json
import time
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .config_loader import load_config, get_profile, OUTPUT_DIR
from .chrome import run_js, navigate, check_linkedin_session, wait_random
from .job_scorer import score_job

PAUSE_BETWEEN_APPS = 6
TRACKER_FILE = OUTPUT_DIR / "applied_jobs.json"
RESULTS_FILE = OUTPUT_DIR / "linkedin_jobs.json"


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def load_tracker():
    if TRACKER_FILE.exists():
        try:
            return json.loads(TRACKER_FILE.read_text())
        except:
            pass
    return {"applied": [], "skipped": [], "failed": []}


def save_tracker(tracker):
    TRACKER_FILE.write_text(json.dumps(tracker, indent=2))


def search_jobs(query: str):
    """Search LinkedIn for jobs and extract card data."""
    encoded = query.replace(" ", "%20")
    url = f"https://www.linkedin.com/jobs/search/?keywords={encoded}&f_AL=true&f_WT=2"
    navigate(url)
    time.sleep(5)

    result = run_js(r'''
    (function() {
        var cards = document.querySelectorAll(".job-card-container, [class*='job-card']");
        var jobs = [];
        for (var i = 0; i < Math.min(cards.length, 7); i++) {
            var card = cards[i];
            var titleEl = card.querySelector(".job-card-list__title, [class*='job-card-container__link']");
            var companyEl = card.querySelector(".job-card-container__primary-description, [class*='company']");
            var title = titleEl ? titleEl.textContent.trim().replace(/\s+/g, ' ') : '';
            var company = companyEl ? companyEl.textContent.trim() : '';
            var jobId = card.getAttribute("data-job-id") || card.getAttribute("data-occludable-job-id") || '';
            if (title) jobs.push({title: title, company: company, job_id: jobId, index: i});
        }
        return JSON.stringify(jobs);
    })()
    ''')

    try:
        return json.loads(result) if result else []
    except:
        return []


def is_relevant_job(title: str, config: dict) -> bool:
    """Check if job title matches target keywords."""
    t = title.lower()
    for skip in config.get("skip_keywords", []):
        if skip in t:
            return False
    for kw in config.get("must_match_keywords", []):
        if kw in t:
            return True
    return False


def click_job_card(index: int) -> bool:
    result = run_js(f'''
    (function() {{
        var cards = document.querySelectorAll(".job-card-container, [class*='job-card']");
        if (cards[{index}]) {{ cards[{index}].click(); return "clicked"; }}
        return "not_found";
    }})()
    ''')
    return "clicked" in result


def has_easy_apply() -> bool:
    result = run_js('''
    (function() {
        var btns = document.querySelectorAll("button.jobs-apply-button");
        for (var i = 0; i < btns.length; i++) {
            var txt = btns[i].textContent.trim().toLowerCase();
            if (txt.indexOf("easy apply") > -1 && !btns[i].disabled) return "yes";
        }
        return "no";
    })()
    ''')
    return result == "yes"


def click_easy_apply() -> bool:
    result = run_js('''
    (function() {
        var btns = document.querySelectorAll("button.jobs-apply-button");
        for (var i = 0; i < btns.length; i++) {
            var txt = btns[i].textContent.trim().toLowerCase();
            if (txt.indexOf("easy apply") > -1 && !btns[i].disabled) {
                btns[i].click(); return "clicked";
            }
        }
        return "not_found";
    })()
    ''')
    return result == "clicked"


def fill_form_fields(profile: dict):
    """Fill form fields inside Easy Apply modal."""
    profile_json = json.dumps(profile)
    run_js(f'''
    (function() {{
        var profile = {profile_json};
        var modal = document.querySelector("[role='dialog'], .artdeco-modal") || document;
        var fieldMap = {{
            "first name": profile.first_name, "last name": profile.last_name,
            "email": profile.email, "phone": profile.phone, "city": profile.city,
            "years of experience": profile.years_experience, "years of work experience": profile.years_experience,
            "how many years": profile.years_experience, "current title": profile.current_title,
            "linkedin": profile.linkedin_url, "website": profile.website, "github": profile.website,
            "salary": "80000", "notice period": "0", "start date": "Immediately",
        }};

        var inputs = modal.querySelectorAll("input[type='text'], input[type='email'], input[type='tel'], input[type='number'], textarea");
        inputs.forEach(function(inp) {{
            if (!inp.offsetParent || (inp.value && inp.value.trim().length > 0)) return;
            var label = (inp.getAttribute("aria-label") || "").toLowerCase();
            if (!label) {{
                var id = inp.getAttribute("id");
                if (id) {{ var lbl = document.querySelector("label[for='" + id + "']"); if (lbl) label = lbl.textContent.toLowerCase(); }}
            }}
            if (!label) label = (inp.getAttribute("placeholder") || "").toLowerCase();
            for (var key in fieldMap) {{
                if (label.indexOf(key) > -1 && fieldMap[key]) {{
                    inp.focus();
                    var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    setter.call(inp, fieldMap[key]);
                    inp.dispatchEvent(new Event('input', {{bubbles: true}}));
                    inp.dispatchEvent(new Event('change', {{bubbles: true}}));
                    break;
                }}
            }}
        }});

        // Handle radio buttons
        var fieldsets = modal.querySelectorAll("fieldset");
        fieldsets.forEach(function(fs) {{
            var text = fs.textContent.toLowerCase();
            var answer = null;
            if (text.indexOf("authorized") > -1 || text.indexOf("legally") > -1) answer = "Yes";
            else if (text.indexOf("sponsor") > -1) answer = "No";
            else if (text.indexOf("relocate") > -1 || text.indexOf("commute") > -1) answer = "Yes";
            if (answer) {{
                var labels = fs.querySelectorAll("label");
                labels.forEach(function(lbl) {{ if (lbl.textContent.trim() === answer) lbl.click(); }});
            }}
        }});

        // Handle select dropdowns
        var selects = modal.querySelectorAll("select");
        selects.forEach(function(sel) {{
            if (!sel.offsetParent || sel.value) return;
            var opts = sel.querySelectorAll("option");
            for (var i = 0; i < opts.length; i++) {{
                if (opts[i].value && opts[i].value !== "") {{ sel.value = opts[i].value; break; }}
            }}
            sel.dispatchEvent(new Event('change', {{bubbles: true}}));
        }});
    }})()
    ''')


def fill_textareas():
    """Fill open-ended text areas (cover letter, why this role, etc.)."""
    run_js('''
    (function() {
        var modal = document.querySelector("[role='dialog'], .artdeco-modal") || document;
        var textareas = modal.querySelectorAll("textarea");
        textareas.forEach(function(ta) {
            if (!ta.offsetParent || (ta.value && ta.value.trim().length > 0)) return;
            var label = (ta.getAttribute("aria-label") || "").toLowerCase();
            if (!label) {
                var id = ta.getAttribute("id");
                if (id) { var lbl = document.querySelector("label[for='" + id + "']"); if (lbl) label = lbl.textContent.toLowerCase(); }
            }
            var answer = "3 years of AI/ML engineering experience with Python, AWS Bedrock, LangChain, and LLM integration. Available immediately.";
            if (label.indexOf("cover") > -1 || label.indexOf("why") > -1) {
                answer = "I am an AI Engineer with 3 years of experience building LLM-powered systems at scale. Hands-on with Python, AWS Bedrock, LangChain, RAG pipelines, and multi-agent architectures.";
            }
            ta.focus();
            var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
            setter.call(ta, answer);
            ta.dispatchEvent(new Event('input', {bubbles: true}));
            ta.dispatchEvent(new Event('change', {bubbles: true}));
        });
    })()
    ''')


def try_submit() -> str:
    """Click Submit/Next inside the Easy Apply modal. Returns 'submitted', 'next', or 'stuck'."""
    result = run_js('''
    (function() {
        var modal = document.querySelector("[role='dialog'], .artdeco-modal");
        if (!modal) return "no_modal";
        var btns = modal.querySelectorAll("button");
        for (var i = 0; i < btns.length; i++) {
            var btn = btns[i]; if (btn.disabled || !btn.offsetParent) continue;
            var txt = (btn.textContent || "").trim().toLowerCase();
            if (txt.indexOf("submit application") > -1 || txt === "submit") { btn.click(); return "submitted"; }
        }
        for (var i = 0; i < btns.length; i++) {
            var btn = btns[i]; if (btn.disabled || !btn.offsetParent) continue;
            var txt = (btn.textContent || "").trim().toLowerCase();
            var aria = (btn.getAttribute("aria-label") || "").toLowerCase();
            if (aria.indexOf("page") > -1 || aria.indexOf("dismiss") > -1) continue;
            if (txt === "next" || txt === "continue" || txt === "review") { btn.click(); return "next"; }
        }
        return "stuck";
    })()
    ''')
    return result


def close_modal():
    try:
        subprocess.run(['osascript', '-e', '''
        tell application "Google Chrome" to activate
        delay 0.2
        tell application "System Events" to key code 53
        '''], capture_output=True, text=True, timeout=15)
    except subprocess.TimeoutExpired:
        pass
    time.sleep(1)
    run_js('''
    (function() {
        var btns = document.querySelectorAll("button");
        for (var i = 0; i < btns.length; i++) {
            var txt = btns[i].textContent.trim().toLowerCase();
            if (txt === "discard" || txt === "yes, discard" || txt === "dismiss") { btns[i].click(); return; }
        }
    })()
    ''')
    time.sleep(1)


def apply_to_job(profile: dict) -> dict:
    """Apply to the currently selected job."""
    if not click_easy_apply():
        return {"status": "skipped", "reason": "No Easy Apply button"}

    time.sleep(3)
    stuck_count = 0

    for step in range(20):
        fill_form_fields(profile)
        fill_textareas()
        time.sleep(1)

        result = try_submit()
        if result == "submitted":
            time.sleep(3)
            run_js('''(function() {
                var btns = document.querySelectorAll("button");
                for (var i = 0; i < btns.length; i++) {
                    var txt = btns[i].textContent.trim().toLowerCase();
                    if (txt === "done" || txt === "dismiss") { btns[i].click(); return; }
                }
            })()''')
            return {"status": "applied"}
        elif result == "next":
            stuck_count = 0
            time.sleep(2)
        elif result == "no_modal":
            return {"status": "skipped", "reason": "Modal closed"}
        else:
            stuck_count += 1
            if stuck_count > 3:
                close_modal()
                return {"status": "skipped", "reason": f"Stuck at step {step + 1}"}
            time.sleep(2)

    close_modal()
    return {"status": "failed", "reason": "Exceeded max steps"}


def main():
    config = load_config()
    profile = get_profile(config)
    queries = config.get("search_queries", ["AI Engineer"])

    log("=" * 60)
    log("CAREER AGENT — LinkedIn Auto-Apply")
    log("=" * 60)

    if not check_linkedin_session():
        log("Not logged into LinkedIn. Open Chrome and log in first.")
        sys.exit(1)

    log("LinkedIn session active")

    tracker = load_tracker()
    processed_ids = set(tracker["applied"] + tracker["skipped"] + tracker["failed"])
    applied_count = 0

    for qi, query in enumerate(queries):
        log(f"\n--- [{qi+1}/{len(queries)}] Searching: {query} ---")
        cards = search_jobs(query)
        log(f"  Found {len(cards)} job cards")

        for card in cards:
            job_id = card.get("job_id", "")
            if job_id in processed_ids:
                continue

            title = card["title"][:60]
            company = card.get("company", "")[:30]

            if not is_relevant_job(title, config):
                log(f"\n  >> {title} @ {company} — SKIP (not relevant)")
                continue

            log(f"\n  >> {title} @ {company}")

            try:
                if not click_job_card(card["index"]):
                    continue
                time.sleep(3)

                if not has_easy_apply():
                    log(f"     No Easy Apply - skipping")
                    tracker["skipped"].append(job_id)
                    processed_ids.add(job_id)
                    save_tracker(tracker)
                    continue

                result = apply_to_job(profile)

                if result["status"] == "applied":
                    tracker["applied"].append(job_id)
                    applied_count += 1
                    log(f"     APPLIED! ({applied_count} total)")
                elif result["status"] == "skipped":
                    tracker["skipped"].append(job_id)
                    log(f"     Skipped: {result.get('reason', '')}")
                else:
                    tracker["failed"].append(job_id)
                    log(f"     Failed: {result.get('reason', '')}")

                processed_ids.add(job_id)
                save_tracker(tracker)
                time.sleep(PAUSE_BETWEEN_APPS)

            except Exception as e:
                log(f"     CRASH: {e} — continuing")
                tracker["failed"].append(job_id)
                processed_ids.add(job_id)
                save_tracker(tracker)
                try:
                    close_modal()
                except:
                    pass

        time.sleep(3)

    log(f"\n{'='*60}")
    log(f"DONE! Applied: {applied_count}")
    log(f"All-time: Applied={len(tracker['applied'])}, Skipped={len(tracker['skipped'])}, Failed={len(tracker['failed'])}")
    log(f"{'='*60}")


if __name__ == "__main__":
    main()
