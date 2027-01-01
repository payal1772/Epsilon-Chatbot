"""Load .env and hold file paths and settings shared across the project."""
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

CATALOG = ROOT / "catalog.db"
DESCRIPTIONS = ROOT / "data" / "descriptions.csv"
AUDIT_LOG = ROOT / "audit.log"
QUESTIONS = ROOT / "tests" / "questions.csv"
USAGE_BY_DAY = ROOT / "data" / "usage_report.csv"
USAGE_BY_REQUEST = ROOT / "data" / "prompt_usage.csv"
