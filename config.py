"""
Configuration settings for the Smart Kitchen Shopping List application.
All configurations support environment variables with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present (with override to ensure fresh values)
load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent

def get_bot_token() -> str:
    """Reads latest TELEGRAM_BOT_TOKEN from environment or .env."""
    load_dotenv(override=True)
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

def get_telegram_proxy() -> str | None:
    """Reads optional proxy URL from TELEGRAM_PROXY, HTTPS_PROXY, or HTTP_PROXY."""
    load_dotenv(override=True)
    proxy = (
        os.getenv("TELEGRAM_PROXY", "").strip()
        or os.getenv("HTTPS_PROXY", "").strip()
        or os.getenv("HTTP_PROXY", "").strip()
    )
    return proxy if proxy else None

# Telegram Bot Token (obtain from @BotFather on Telegram for free)
TELEGRAM_BOT_TOKEN = get_bot_token()
TELEGRAM_PROXY = get_telegram_proxy()

# SQLite Database Path
DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "kitchen.db"))

# Default Kitchen Regular Items (as mentioned in the synopsis)
DEFAULT_REGULAR_ITEMS = [
    "Milk",
    "Eggs",
    "Rice",
    "Cooking Oil",
    "Tea",
    "Spices",
    "Sugar",
    "Bread",
    "Salt",
    "Onions",
    "Potatoes",
    "Coffee",
]

# Reminder Defaults
DEFAULT_REMINDER_DAY = os.getenv("DEFAULT_REMINDER_DAY", "Sunday")  # 0=Mon ... 6=Sun
DEFAULT_REMINDER_TIME = os.getenv("DEFAULT_REMINDER_TIME", "09:00")  # HH:MM 24h format
DEFAULT_REMINDER_ENABLED = os.getenv("DEFAULT_REMINDER_ENABLED", "1") == "1"

# Flask Application Secret Key for Secure Sessions
SECRET_KEY = os.getenv("SECRET_KEY", "smart_kitchen_secret_session_key_vips_mca_2026")

# Web Simulator settings
WEB_PORT = int(os.getenv("WEB_PORT", "5000"))
WEB_HOST = os.getenv("WEB_HOST", "127.0.0.1")

