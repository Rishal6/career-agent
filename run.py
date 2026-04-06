#!/usr/bin/env python3
"""
Career Agent — Main Runner
===========================
Usage:
  python run.py post      - Generate daily LinkedIn post
  python run.py scan      - Scan LinkedIn feed for hiring leads
  python run.py portals   - Scan Greenhouse/Ashby/Lever for jobs
  python run.py apply     - Auto-apply to LinkedIn jobs
  python run.py match     - Match a JD to best resume
  python run.py report    - Generate daily job hunt report
  python run.py score     - Demo job scoring
  python run.py all       - Run everything (post + scan + portals + apply + report)
"""

import sys


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    cmd = sys.argv[1].lower()

    if cmd == "post":
        from agent.daily_post import main as post_main
        post_main()

    elif cmd == "scan":
        from agent.feed_scanner import main as scan_main
        scan_main()

    elif cmd == "portals":
        from agent.portal_scanner import main as portal_main
        portal_main()

    elif cmd == "apply":
        from agent.auto_apply import main as apply_main
        apply_main()

    elif cmd == "match":
        from agent.resume_matcher import recommend
        if len(sys.argv) > 2:
            jd = " ".join(sys.argv[2:])
        else:
            jd = input("Paste the job description: ")
        result = recommend(jd)
        print(f"\nBest resume: {result['resume_type']} ({result['confidence']})")
        print(f"File: {result['best_resume']}")
        print(f"Matched: {', '.join(result['matched_keywords'])}")
        if result.get("alternative"):
            print(f"Alternative: {result['alternative']['type']}")

    elif cmd == "report":
        from agent.daily_report import main as report_main
        report_main()

    elif cmd == "score":
        import runpy
        runpy.run_module("agent.job_scorer", run_name="__main__")

    elif cmd == "all":
        print("=" * 60)
        print("  CAREER AGENT — Full Pipeline")
        print("=" * 60)

        import time

        print("\n>>> Step 1: Daily Post")
        try:
            from agent.daily_post import main as post_main
            post_main()
        except Exception as e:
            print(f"Post failed: {e}")

        print("\n>>> Step 2: LinkedIn Feed Scanner")
        try:
            from agent.feed_scanner import main as scan_main
            scan_main()
        except Exception as e:
            print(f"Feed scan failed: {e}")

        print("\n>>> Step 3: Multi-Portal Scanner")
        try:
            from agent.portal_scanner import main as portal_main
            portal_main()
        except Exception as e:
            print(f"Portal scan failed: {e}")

        time.sleep(10)

        print("\n>>> Step 4: Auto Apply (LinkedIn)")
        try:
            from agent.auto_apply import main as apply_main
            apply_main()
        except Exception as e:
            print(f"Apply failed: {e}")

        print("\n>>> Step 5: Daily Report")
        try:
            from agent.daily_report import main as report_main
            report_main()
        except Exception as e:
            print(f"Report failed: {e}")

        print("\n>>> DONE!")
    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)


if __name__ == "__main__":
    main()
