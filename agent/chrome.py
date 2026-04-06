"""
Chrome automation via AppleScript (macOS only).
All LinkedIn automation uses Chrome's active tab with JS injection.
No Python requests — LinkedIn blocks non-browser requests with 403.
"""

import subprocess
import time
import random


def run_js(code: str, timeout: int = 15) -> str:
    """Execute JavaScript in Chrome's active tab via temp file."""
    with open("/tmp/career_agent.js", "w") as f:
        f.write(code)
    r = subprocess.run(
        ['osascript', '-e',
         'tell application "Google Chrome" to tell active tab of window 1 '
         'to execute javascript (read POSIX file "/tmp/career_agent.js" as text)'],
        capture_output=True, text=True, timeout=timeout
    )
    result = r.stdout.strip()
    return "" if result == "missing value" else result


def navigate(url: str):
    """Navigate Chrome's active tab to a URL."""
    subprocess.run(
        ['osascript', '-e',
         f'tell application "Google Chrome" to set URL of active tab of window 1 to "{url}"'],
        capture_output=True, text=True
    )


def check_linkedin_session() -> bool:
    """Check if LinkedIn is logged in."""
    navigate("https://www.linkedin.com/feed/")
    time.sleep(5)
    result = run_js('''
    (function() {
        var url = window.location.href;
        if (url.indexOf("/login") > -1 || url.indexOf("/authwall") > -1) return "not_logged_in";
        return "logged_in";
    })()
    ''')
    return result == "logged_in"


def wait_random(min_sec: float = 2, max_sec: float = 5):
    """Human-like random delay."""
    time.sleep(random.uniform(min_sec, max_sec))
