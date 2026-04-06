#!/usr/bin/env python3
"""
Career Agent — Main Runner
===========================
Usage:
  python run.py post      - Generate daily LinkedIn post
  python run.py scan      - Scan feed for hiring leads
  python run.py apply     - Auto-apply to LinkedIn jobs
  python run.py report    - Generate daily job hunt report
  python run.py score     - Demo job scoring
  python run.py all       - Run everything (post + scan + apply + report)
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
    elif cmd == "apply":
        from agent.auto_apply import main as apply_main
        apply_main()
    elif cmd == "report":
        from agent.daily_report import main as report_main
        report_main()
    elif cmd == "score":
        from agent.job_scorer import main as score_demo
        # Run demo
        import runpy
        runpy.run_module("agent.job_scorer", run_name="__main__")
    elif cmd == "all":
        print("=" * 60)
        print("  CAREER AGENT — Full Pipeline")
        print("=" * 60)

        print("\n>>> Step 1: Daily Post")
        try:
            from agent.daily_post import main as post_main
            post_main()
        except Exception as e:
            print(f"Post failed: {e}")

        print("\n>>> Step 2: Feed Scanner")
        try:
            from agent.feed_scanner import main as scan_main
            scan_main()
        except Exception as e:
            print(f"Scan failed: {e}")

        import time
        time.sleep(30)

        print("\n>>> Step 3: Auto Apply")
        try:
            from agent.auto_apply import main as apply_main
            apply_main()
        except Exception as e:
            print(f"Apply failed: {e}")

        print("\n>>> Step 4: Daily Report")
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
