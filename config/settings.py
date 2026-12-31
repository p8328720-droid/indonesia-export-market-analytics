"""Central configuration for the export market analytics project."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORTER = {"name": "Indonesia", "code": "360"}
PARTNERS = {
    "China": "156",
    "Japan": "392",
    "India": "699",
    "United States": "842",
    "South Korea": "410",
}
YEARS = tuple(range(2020, 2026))
SELECTION_YEARS = tuple(range(2020, 2025))
TRADE_FLOWS = {"export": "X", "import": "M"}
HS_SELECTION = {"minimum": 30, "selection_level": "HS4"}
API = {
    "base_url": "https://comtradeapi.un.org/public/v1",
    "timeout_seconds": 30,
    "max_retries": 5,
    "backoff_seconds": 2,
    "max_records": 500,
}
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://analytics:analytics@localhost:5433/trade_analytics",
)
COMTRADE_API_KEY = os.getenv("COMTRADE_API_KEY")
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw" / "comtrade"
LOG_DIR = PROJECT_ROOT / "data" / "logs"
