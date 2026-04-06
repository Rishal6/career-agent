"""
Config loader — reads config.yaml and .env for all agent modules.
No hardcoded credentials anywhere.
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_FILE = PROJECT_ROOT / "config.yaml"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOGS_DIR = PROJECT_ROOT / "logs"


def load_config() -> dict:
    """Load config.yaml and .env"""
    load_dotenv(PROJECT_ROOT / ".env")

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            "config.yaml not found. Copy config.example.yaml to config.yaml and fill in your details."
        )

    with open(CONFIG_FILE) as f:
        config = yaml.safe_load(f)

    # Ensure output dirs exist
    OUTPUT_DIR.mkdir(exist_ok=True)
    LOGS_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "daily_reports").mkdir(exist_ok=True)

    return config


def get_profile(config: dict) -> dict:
    return config.get("profile", {})


def get_aws_config() -> dict:
    return {
        "aws_access_key_id": os.getenv("AWS_ACCESS_KEY_ID"),
        "aws_secret_access_key": os.getenv("AWS_SECRET_ACCESS_KEY"),
        "region_name": os.getenv("AWS_REGION", "us-east-1"),
    }


def get_model_id() -> str:
    return os.getenv("BEDROCK_MODEL", "us.anthropic.claude-sonnet-4-5-20250929-v1:0")
