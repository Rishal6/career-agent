"""
LinkedIn Daily Post Generator
==============================
Generates AI/tech posts using Claude via AWS Bedrock and posts to LinkedIn.
Tracks posted topics to avoid repeats.

Usage: python -m agent.daily_post
"""

import json
import time
import subprocess
from datetime import date, datetime
from pathlib import Path

import boto3
from .config_loader import load_config, get_aws_config, get_model_id, OUTPUT_DIR

STATE_FILE = OUTPUT_DIR / "post_history.json"

TOPICS = [
    ("Prompt Engineering in Production", "How I cut 45% token costs without losing accuracy", ["#PromptEngineering", "#GenAI"]),
    ("RAG Pipeline - The Real Engineering", "Our chatbot worked on paper but users hated it", ["#RAG", "#GenAI"]),
    ("Multi-Agent Systems", "Why we split one AI into four specialized agents", ["#AIAgents", "#GenAI"]),
    ("LLM Cost Optimization", "The invoice that changed how we think about token budgets", ["#GenAI", "#CloudCost"]),
    ("Structured Outputs from LLMs", "JSON schema enforcement saved our pipeline", ["#LLM", "#GenAI"]),
    ("Multi-Model Execution", "Why one LLM isn't enough for production", ["#LLM", "#AIEngineering"]),
    ("Fine-Tuning vs RAG", "We tried both. Here's when each one wins", ["#FineTuning", "#RAG"]),
    ("LLM Observability", "You can't optimize what you can't see", ["#MLOps", "#GenAI"]),
    ("Agentic AI Architecture", "From chatbots to autonomous systems", ["#AIAgents", "#GenAI"]),
    ("AI System Design", "Designing for 99.8% stability with non-deterministic components", ["#SystemDesign", "#AI"]),
]


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def load_history():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except:
            pass
    return {"posted": [], "last_index": -1}


def save_history(history):
    STATE_FILE.write_text(json.dumps(history, indent=2))


def pick_topic(history):
    posted_topics = set(h["topic"] for h in history.get("posted", []))
    idx = history.get("last_index", -1) + 1
    if idx >= len(TOPICS):
        idx = 0
    while TOPICS[idx][0] in posted_topics:
        idx = (idx + 1) % len(TOPICS)
        if idx == history.get("last_index", -1) + 1:
            history["posted"] = []
            break
    return idx, TOPICS[idx]


def generate_post(topic_name, subtitle, hashtags, experience=""):
    aws_config = get_aws_config()
    model_id = get_model_id()

    client = boto3.client("bedrock-runtime", **aws_config)

    prompt = f"""You are a senior AI/GenAI engineer writing a LinkedIn post.

TOPIC: "{topic_name}"
ANGLE: "{subtitle}"

POST STRUCTURE:
1. HOOK (1-2 lines): Specific production incident or metric. NOT a question.
2. THE PROBLEM (2-3 lines): What broke, what was slow, what cost too much. Mention tech stack.
3. WHAT I DID (4-6 bullet points): Each bullet = one engineering decision with outcome.
4. THE NON-OBVIOUS LESSON (2-3 lines): Something counterintuitive only someone who shipped this would know.
5. CLOSER (1 line): Sharp technical take.

RULES:
- Write like a senior engineer, not an influencer
- Every claim needs a NUMBER or SPECIFIC TECH
- NEVER name companies
- Under 1500 characters, max 1 emoji
- NO filler: no "I'm excited", "Here's what I learned"

HASHTAGS: {' '.join(hashtags)} #AIEngineering #OpenToWork

Return ONLY the post text."""

    resp = client.converse(
        modelId=model_id,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 1500, "temperature": 0.7},
    )
    return resp["output"]["message"]["content"][0]["text"]


def main():
    config = load_config()
    log("=" * 50)
    log("CAREER AGENT — Daily Post Generator")
    log("=" * 50)

    history = load_history()
    topic_idx, topic = pick_topic(history)
    topic_name, subtitle, hashtags = topic
    log(f"Topic: {topic_name}")

    post_text = generate_post(topic_name, subtitle, hashtags)
    log(f"Generated {len(post_text)} chars")
    print(f"\n--- POST PREVIEW ---\n{post_text}\n--- END ---\n")

    # Copy to clipboard for manual paste
    subprocess.run(['pbcopy'], input=post_text.encode(), check=True)
    log("Post copied to clipboard. Paste on LinkedIn with Cmd+V.")

    history["posted"].append({
        "topic": topic_name,
        "date": date.today().isoformat(),
        "chars": len(post_text),
    })
    history["last_index"] = topic_idx
    save_history(history)


if __name__ == "__main__":
    main()
