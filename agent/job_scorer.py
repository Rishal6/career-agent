"""
Job Scorer — Evaluates job fit on 0-100 scale.
Inspired by career-ops A-F scoring but uses numeric scores.

Scoring dimensions (configurable in config.yaml):
  - title_match: Does the job title match target roles?
  - skills_match: Do required skills overlap with your skills?
  - location_fit: Is the location acceptable?
  - experience_fit: Does experience level match?
  - company_size: Startup vs enterprise preference
  - remote_friendly: Remote/hybrid/onsite preference
"""


def score_job(title: str, description: str, config: dict) -> dict:
    """Score a job posting on 0-100 scale.

    Args:
        title: Job title
        description: Full job description text
        config: Config dict with scoring weights and keywords

    Returns:
        dict with score, breakdown, and recommendation
    """
    weights = config.get("scoring", {})
    must_match = config.get("must_match_keywords", [])
    skip_keywords = config.get("skip_keywords", [])
    profile = config.get("profile", {})

    title_lower = title.lower()
    desc_lower = description.lower()
    breakdown = {}

    # 1. Title match (0-25)
    title_score = 0
    for kw in must_match:
        if kw in title_lower:
            title_score = weights.get("title_match", 25)
            break
    for skip in skip_keywords:
        if skip in title_lower:
            title_score = 0
            break
    breakdown["title_match"] = title_score

    # 2. Skills match (0-25)
    skills_found = sum(1 for kw in must_match if kw in desc_lower)
    skills_total = len(must_match)
    skills_ratio = skills_found / skills_total if skills_total > 0 else 0
    skills_score = int(skills_ratio * weights.get("skills_match", 25))
    breakdown["skills_match"] = skills_score

    # 3. Location fit (0-15)
    location_score = 0
    city = profile.get("city", "").lower()
    if "remote" in desc_lower:
        location_score = weights.get("location_fit", 15)
    elif city and city in desc_lower:
        location_score = weights.get("location_fit", 15)
    elif "india" in desc_lower:
        location_score = int(weights.get("location_fit", 15) * 0.7)
    breakdown["location_fit"] = location_score

    # 4. Experience fit (0-15)
    exp_score = 0
    years = int(profile.get("years_experience", "3"))
    # Check if description mentions experience range
    import re
    exp_match = re.search(r'(\d+)\s*[-+to]\s*(\d+)\s*year', desc_lower)
    if exp_match:
        min_exp, max_exp = int(exp_match.group(1)), int(exp_match.group(2))
        if min_exp <= years <= max_exp:
            exp_score = weights.get("experience_fit", 15)
        elif years >= min_exp:
            exp_score = int(weights.get("experience_fit", 15) * 0.7)
    else:
        exp_score = int(weights.get("experience_fit", 15) * 0.5)  # unknown = partial
    breakdown["experience_fit"] = exp_score

    # 5. Remote friendly (0-10)
    remote_score = 0
    if "remote" in desc_lower or "work from home" in desc_lower or "wfh" in desc_lower:
        remote_score = weights.get("remote_friendly", 10)
    elif "hybrid" in desc_lower:
        remote_score = int(weights.get("remote_friendly", 10) * 0.5)
    breakdown["remote_friendly"] = remote_score

    # Total
    total = sum(breakdown.values())

    # Recommendation
    if total >= 70:
        recommendation = "STRONG MATCH — Apply immediately"
    elif total >= 50:
        recommendation = "GOOD MATCH — Worth applying"
    elif total >= 30:
        recommendation = "PARTIAL MATCH — Apply if no better options"
    else:
        recommendation = "WEAK MATCH — Skip"

    return {
        "score": total,
        "max_score": 100,
        "grade": "A" if total >= 80 else "B" if total >= 65 else "C" if total >= 50 else "D" if total >= 35 else "F",
        "breakdown": breakdown,
        "recommendation": recommendation,
    }


if __name__ == "__main__":
    # Demo
    demo_config = {
        "scoring": {"title_match": 25, "skills_match": 25, "location_fit": 15, "experience_fit": 15, "remote_friendly": 10},
        "must_match_keywords": ["ai", "ml", "llm", "genai", "python", "rag", "agent"],
        "skip_keywords": ["devops", "frontend", "react"],
        "profile": {"city": "chennai", "years_experience": "3"},
    }

    jobs = [
        ("Senior GenAI Engineer", "We need a GenAI engineer with 2-4 years experience in Python, LLM, RAG, LangChain. Remote India."),
        ("Frontend React Developer", "Build beautiful UIs with React and TypeScript. 3+ years. Bangalore onsite."),
        ("AI Agent Developer", "Build agentic AI systems with LangGraph, MCP, and multi-agent orchestration. 3-5 years. Hybrid Chennai."),
    ]

    for title, desc in jobs:
        result = score_job(title, desc, demo_config)
        print(f"\n{title}")
        print(f"  Score: {result['score']}/100 ({result['grade']})")
        print(f"  {result['recommendation']}")
        print(f"  Breakdown: {result['breakdown']}")
