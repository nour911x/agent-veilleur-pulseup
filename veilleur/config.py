import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOG_DIR = ROOT / "logs"

load_dotenv(ROOT / ".env")

API_URL = os.getenv("PULSEUP_API_URL", "").rstrip("/")
API_TOKEN = os.getenv("PULSEUP_API_TOKEN", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
RUN_INTERVAL_MINUTES = int(os.getenv("RUN_INTERVAL_MINUTES", "30"))
MAX_ARTICLES_TO_LLM = int(os.getenv("MAX_ARTICLES_TO_LLM", "5"))
MAX_ARTICLE_AGE_HOURS = int(os.getenv("MAX_ARTICLE_AGE_HOURS", "48"))
USER_AGENT = os.getenv("USER_AGENT", "PulseUpVeilleur/1.0")

MOCK_DB = DATA_DIR / "mock_db.json"
STATE_DB = DATA_DIR / "state.sqlite"
LLM_CACHE = DATA_DIR / "llm_cache.json"
RUN_LOG = LOG_DIR / "runs.jsonl"
