from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
REPOS_DIR = DATA_DIR / "repos"
DB_PATH = DATA_DIR / "investigator.db"

DEFAULT_MAX_FILE_BYTES = int(os.getenv("MAX_FILE_BYTES", 200_000))
DEFAULT_TOP_K = int(os.getenv("TOP_K_CHUNKS", 8))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_AUDIT_MODEL = os.getenv("OPENAI_AUDIT_MODEL", "gpt-4.1-mini")
