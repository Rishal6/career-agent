"""
Resume Matcher — Auto-picks the best resume for a job description.
Compares JD keywords against each resume variant's focus areas.

Usage: python -m agent.resume_matcher "Senior GenAI Engineer at Accenture, needs agentic AI, LangGraph, MCP"
"""

import json
import re
from pathlib import Path
from .config_loader import load_config


# Resume variants with their focus keywords
# Users configure this in config.yaml under 'resumes' section
DEFAULT_RESUMES = [
    {
        "name": "GenAI / Agentic AI",
        "file": "Rishal_Rishi_Consulting_GenAI.pdf",
        "keywords": ["agentic", "agent", "multi-agent", "mcp", "langchain", "langgraph", "orchestration",
                      "genai", "gen ai", "consulting", "accenture", "enterprise"],
        "strength": "Agentic AI, multi-agent orchestration, MCP, enterprise consulting"
    },
    {
        "name": "AI/ML Engineer",
        "file": "Rishal_Rishi_AI_ML_Engineer.pdf",
        "keywords": ["ai engineer", "ml engineer", "machine learning", "deep learning", "pytorch",
                      "scikit", "model training", "nlp", "computer vision"],
        "strength": "Classical ML + deep learning + production AI systems"
    },
    {
        "name": "AI Backend / Python",
        "file": "Rishal_Rishi_Pfizer_AI_Backend.pdf",
        "keywords": ["backend", "fastapi", "python developer", "microservices", "api", "rest",
                      "lambda", "eks", "docker", "kubernetes", "litellm", "langfuse"],
        "strength": "Python backend, FastAPI, AWS, LLM integration, clean code"
    },
    {
        "name": "Forward Deployed Engineer",
        "file": "Rishal_Rishi_HappyRobot_FDE.pdf",
        "keywords": ["forward deployed", "customer facing", "deployment", "implementation",
                      "field engineer", "solutions engineer", "technical account"],
        "strength": "Customer-facing AI deployment, end-to-end delivery"
    },
    {
        "name": "Ema / AI Platform",
        "file": "Rishal_Rishi_Ema_AI.pdf",
        "keywords": ["ai platform", "ai applications", "integrations", "saas", "product",
                      "ema", "agentic platform", "tool use"],
        "strength": "AI platform engineering, agentic AI products, integrations"
    },
    {
        "name": "General AI Engineer",
        "file": "Rishal_Rishi_AI_Engineer.pdf",
        "keywords": ["ai", "artificial intelligence", "prompt engineer", "llm", "rag",
                      "bedrock", "automation"],
        "strength": "General purpose AI/GenAI engineering"
    },
]


def match_resume(jd_text: str, resumes: list = None) -> list:
    """Match a job description against available resumes.

    Args:
        jd_text: Job description text (title + description)
        resumes: List of resume dicts. Uses DEFAULT_RESUMES if None.

    Returns:
        Sorted list of (score, resume) tuples, best match first.
    """
    if resumes is None:
        resumes = DEFAULT_RESUMES

    jd_lower = jd_text.lower()
    results = []

    for resume in resumes:
        score = 0
        matched_keywords = []

        for kw in resume["keywords"]:
            if kw in jd_lower:
                score += 10
                matched_keywords.append(kw)

        # Bonus: title/role keywords in JD
        name_words = resume["name"].lower().split()
        for word in name_words:
            if len(word) > 2 and word in jd_lower:
                score += 5

        results.append({
            "name": resume["name"],
            "file": resume["file"],
            "score": score,
            "matched_keywords": matched_keywords,
            "strength": resume["strength"],
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def recommend(jd_text: str) -> dict:
    """Get the top resume recommendation for a JD.

    Returns:
        dict with recommended resume + reasoning
    """
    results = match_resume(jd_text)
    best = results[0]
    runner_up = results[1] if len(results) > 1 else None

    recommendation = {
        "best_resume": best["file"],
        "resume_type": best["name"],
        "score": best["score"],
        "matched_keywords": best["matched_keywords"],
        "strength": best["strength"],
        "confidence": "HIGH" if best["score"] >= 40 else "MEDIUM" if best["score"] >= 20 else "LOW",
    }

    if runner_up and runner_up["score"] > 0:
        recommendation["alternative"] = {
            "file": runner_up["file"],
            "type": runner_up["name"],
            "score": runner_up["score"],
        }

    return recommendation


if __name__ == "__main__":
    import sys

    demos = [
        (
            "Agentic AI Developer at Accenture/L&T",
            "We're hiring Agentic AI Developers to design, build, and deploy intelligent LLM-powered systems. "
            "Multi-agent orchestration, MCP, LangGraph, enterprise systems, GCP and Azure."
        ),
        (
            "AI Backend Python Engineer at Pfizer",
            "Develop Python backend services using FastAPI for AI workloads. LLM integration, "
            "Lambda, EKS, Docker, LangChain, litellm, Langfuse. REST APIs, microservices."
        ),
        (
            "ML Engineer at Turing",
            "Machine learning engineer for model training, evaluation, benchmarking. "
            "PyTorch, deep learning, NLP, scikit-learn. Remote."
        ),
        (
            "Forward Deployed Engineer at HappyRobot",
            "Customer-facing AI deployment. Build and ship AI solutions directly with customers. "
            "Technical implementation, solutions engineering."
        ),
        (
            "General AI Engineer posting on LinkedIn",
            "Hiring AI engineer with experience in LLM, RAG, prompt engineering, Python, AWS Bedrock."
        ),
    ]

    # Allow command line JD
    if len(sys.argv) > 1:
        jd = " ".join(sys.argv[1:])
        demos = [("Custom JD", jd)]

    print("=" * 60)
    print("  RESUME MATCHER — Auto-pick best resume for JD")
    print("=" * 60)

    for title, jd in demos:
        result = recommend(jd)
        print(f"\n  JD: {title}")
        print(f"  Best Resume: {result['resume_type']} ({result['confidence']} confidence)")
        print(f"  File: {result['best_resume']}")
        print(f"  Score: {result['score']}")
        print(f"  Matched: {', '.join(result['matched_keywords'])}")
        if result.get("alternative"):
            alt = result["alternative"]
            print(f"  Alternative: {alt['type']} (score: {alt['score']})")
