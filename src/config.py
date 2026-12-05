"""Application configuration loaded from environment and sensible defaults."""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

# Base paths
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
REPORTS_DIR = ROOT_DIR / "reports"
ITEMS_CSV = DATA_DIR / "items.csv"
TAGS_CSV = DATA_DIR / "tags.csv"
_SESSION_SECRET_FILE = DATA_DIR / ".session_secret"

# Load .env if present
load_dotenv(ROOT_DIR / ".env")

# App settings
MAX_DESC_CHARS: int = 500
MAX_PASSWORD_CHARS: int = 128
MAX_CUSTOM_TITLE_CHARS: int = 150
MAX_CUSTOM_ITEMS_PER_USER: int = 50
MODEL_VERSION: str = "tfidf-v1"
CF_MODEL_VERSION: str = "svd-cf-v1"
ENABLE_COMMUNITY: bool = os.getenv("ENABLE_COMMUNITY", "false").lower() in ("true", "1", "yes")
ADMIN_DEFAULT_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin123")

# Database URL
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'app.db'}")

# LLM settings
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
LLM_API_KEY: str | None = os.getenv("LLM_API_KEY")
LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-1.5-flash")


def get_session_secret() -> str:
    """Return HMAC signing key from env, or a persisted local random key in data/."""
    env_secret = (os.getenv("SESSION_SECRET") or "").strip()
    if env_secret:
        return env_secret

    try:
        if _SESSION_SECRET_FILE.exists():
            existing = _SESSION_SECRET_FILE.read_text(encoding="utf-8").strip()
            if len(existing) >= 32:
                return existing
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        generated = secrets.token_hex(32)
        _SESSION_SECRET_FILE.write_text(generated, encoding="utf-8")
        return generated
    except OSError:
        return secrets.token_hex(32)
