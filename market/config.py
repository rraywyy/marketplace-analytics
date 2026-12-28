from datetime import datetime, timedelta
from pathlib import Path
import os
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = ROOT / "data"
API = os.getenv("API_URL", "http://final-project.simulative.ru/data/")
TZ = ZoneInfo(os.getenv("MARKET_TZ", "Europe/Moscow"))
DSN = os.getenv("DATABASE_URL", "")


def yesterday():
    return datetime.now(TZ).date() - timedelta(days=1)
