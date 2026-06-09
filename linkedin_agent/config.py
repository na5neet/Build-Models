"""
config.py
---------
Central place to load and validate all environment variables.
Every other module imports from here — never reads .env directly.
"""

import os
from dotenv import load_dotenv

# Load the .env file sitting next to this file
load_dotenv()


def _require(key: str) -> str:
    """Return env var or raise a clear error if it's missing."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"\n❌ Missing required env variable: {key}\n"
            f"   Copy .env.template → .env and fill it in."
        )
    return value


# ── Google AI Studio ───────────────────────────────────────────
GOOGLE_API_KEY: str = _require("GOOGLE_API_KEY")

# gemini-2.5-flash: 5 RPM / 250K TPM free tier (confirmed available in your region)
# gemini-2.0-flash: NOT available on free tier in your region — don't use
GEMINI_MODEL: str = "gemini-2.5-flash"

# ── Unsplash ───────────────────────────────────────────────────
UNSPLASH_ACCESS_KEY: str = os.getenv("UNSPLASH_ACCESS_KEY", "")

# ── LinkedIn ───────────────────────────────────────────────────
LINKEDIN_CLIENT_ID: str = _require("LINKEDIN_CLIENT_ID")
LINKEDIN_CLIENT_SECRET: str = _require("LINKEDIN_CLIENT_SECRET")
# Access token is optional at startup (populated after first OAuth run)
LINKEDIN_ACCESS_TOKEN: str = os.getenv("LINKEDIN_ACCESS_TOKEN", "")

# ── Agent settings ─────────────────────────────────────────────
POST_NICHE: str = os.getenv("POST_NICHE", "AI and data analytics")
RESEARCH_DEPTH: int = int(os.getenv("RESEARCH_DEPTH", "5"))
