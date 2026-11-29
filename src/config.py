"""Application configuration loaded from environment and sensible defaults."""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
REPORTS_DIR = ROOT_DIR / "reports"
ITEMS_CSV = DATA_DIR / "items.csv"
TAGS_CSV = DATA_DIR / "tags.csv"

# Load .env if present
load_dotenv(ROOT_DIR / ".env")

# App settings
MAX_DESC_CHARS: int = 500
MODEL_VERSION: str = "tfidf-v1"
CF_MODEL_VERSION: str = "svd-cf-v1"
ENABLE_COMMUNITY: bool = os.getenv("ENABLE_COMMUNITY", "false").lower() in ("true", "1", "yes")

# Database URL
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'app.db'}")

# LLM settings
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
LLM_API_KEY: str | None = os.getenv("LLM_API_KEY")
LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-1.5-flash")
