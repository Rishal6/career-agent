# Career Agent

AI-powered job search automation for LinkedIn. Auto-apply to jobs, find hiring leads, generate daily posts, and track your pipeline — all from your terminal.

## What It Does

| Feature | Description |
|---------|-------------|
| **Auto-Apply** | Searches LinkedIn, scores job fit (0-100), fills Easy Apply forms automatically |
| **Lead Finder** | Scans LinkedIn feed + searches for "hiring" posts, extracts recruiter contacts |
| **Daily Posts** | Generates senior-level AI/tech posts using Claude via AWS Bedrock |
| **Job Scorer** | Evaluates jobs on title match, skills, location, experience, remote-friendliness |
| **Daily Report** | Pipeline summary + actionable items: who to DM, who to email, what to apply to |
| **Crash-Safe** | One failed application doesn't kill the whole run |

## Architecture

```
config.yaml (your profile, keywords, preferences)
     |
     v
run.py all
     |
     +-- daily_post.py    --> Claude generates post --> clipboard (paste on LinkedIn)
     |
     +-- feed_scanner.py  --> Scans feed + searches --> output/feed_leads.json
     |
     +-- auto_apply.py    --> Search --> Score --> Fill forms --> Apply
     |
     +-- daily_report.py  --> Pipeline summary --> output/daily_reports/
```

## Quick Start

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/career-agent
cd career-agent

# 2. Setup
cp .env.example .env              # Add your AWS Bedrock credentials
cp config.example.yaml config.yaml # Fill in your profile

# 3. Install
pip install -r requirements.txt

# 4. Open Chrome, log into LinkedIn

# 5. Run
python run.py all                  # Full pipeline
python run.py apply                # Just auto-apply
python run.py scan                 # Just find leads
python run.py post                 # Just generate a post
python run.py report               # Just the daily report
python run.py score                # Demo job scoring
```

## Requirements

- **macOS** (uses AppleScript for Chrome automation)
- **Google Chrome** logged into LinkedIn
- **AWS account** with Bedrock access (for post generation)
- **Python 3.10+**

## Configuration

### config.yaml

```yaml
profile:
  first_name: "Your Name"
  email: "you@email.com"
  city: "Your City"
  years_experience: "3"

search_queries:
  - "AI Engineer"
  - "GenAI Engineer"

must_match_keywords:
  - "ai"
  - "llm"
  - "python"

skip_keywords:
  - "devops"
  - "frontend"
```

### .env

```
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-east-1
```

## Job Scoring

Jobs are scored 0-100 on configurable dimensions:

| Dimension | Weight | What it checks |
|-----------|--------|---------------|
| Title Match | 25 | Does title contain your target keywords? |
| Skills Match | 25 | How many of your skills appear in the JD? |
| Location Fit | 15 | Remote? Your city? India? |
| Experience Fit | 15 | Does the range include your years? |
| Remote Friendly | 10 | Remote/hybrid/onsite? |

```
Score 70+  = STRONG MATCH (apply immediately)
Score 50-69 = GOOD MATCH (worth applying)
Score 30-49 = PARTIAL MATCH (apply if nothing better)
Score <30   = SKIP
```

## Cron Setup (Optional)

```bash
# Run morning (8:30 AM) and afternoon (5:30 PM) every day
crontab -e

30 8 * * *  cd /path/to/career-agent && python run.py all >> logs/cron.log 2>&1
30 17 * * * cd /path/to/career-agent && python run.py apply >> logs/cron.log 2>&1
```

## Output Files

| File | Contents |
|------|----------|
| `output/applied_jobs.json` | Applied/skipped/failed job IDs |
| `output/feed_leads.json` | All hiring leads with contact info |
| `output/post_history.json` | Posted topics (prevents repeats) |
| `output/daily_reports/` | Daily pipeline summaries |

## How It Works (Technical)

- **Chrome Automation**: Uses `osascript` to execute JavaScript in Chrome's active tab via temp files. No Selenium/Playwright needed.
- **Form Filling**: Handles text inputs, textareas, radio buttons, select dropdowns, and file upload checkboxes inside LinkedIn's Easy Apply modal.
- **Crash Safety**: Each job application is wrapped in try/except. One failure logs the error and continues to the next job.
- **Lead Extraction**: Searches LinkedIn content for hiring keywords, matches against your target role keywords, extracts emails from post text.
- **Post Generation**: Claude via AWS Bedrock generates senior-level technical posts with production metrics and specific tech stack mentions.

## Limitations

- **macOS only** — AppleScript Chrome automation doesn't work on Linux/Windows
- **LinkedIn DOM changes** — selectors may need updating when LinkedIn updates their UI
- **Easy Apply only** — can't fill external application forms
- **No file uploads** — skips forms requiring resume upload (checks for existing resume checkbox)

## License

MIT
