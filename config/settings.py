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
SELECTED_HS4 = (
    "2701",
    "1511",
    "0306",
    "1605",
    "1513",
    "1404",
    "0304",
    "0901",
    "1804",
    "2306",
    "1517",
    "2710",
    "1905",
    "1516",
    "1805",
    "2008",
    "0303",
    "1604",
    "2402",
    "0307",
    "0908",
    "0906",
    "0904",
    "0907",
    "0305",
    "2615",
    "2309",
    "1520",
    "0801",
    "1702",
)
HS4_LABELS = {
    "0303": "Fish, frozen",
    "0304": "Fish fillets and other fish meat",
    "0305": "Fish, dried, salted or in brine",
    "0306": "Crustaceans",
    "0307": "Molluscs",
    "0801": "Coconuts, Brazil nuts and cashew nuts",
    "0901": "Coffee",
    "0904": "Pepper",
    "0906": "Cinnamon",
    "0907": "Cloves",
    "0908": "Nutmeg, mace and cardamoms",
    "1404": "Vegetable products n.e.c.",
    "1511": "Palm oil and fractions",
    "1513": "Coconut oil and fractions",
    "1516": "Animal or vegetable fats and oils",
    "1517": "Margarine",
    "1520": "Glycerol",
    "1604": "Prepared or preserved fish",
    "1605": "Prepared or preserved crustaceans, molluscs",
    "1702": "Other sugars",
    "1804": "Cocoa butter",
    "1805": "Cocoa powder",
    "1905": "Bread, pastry, cakes and biscuits",
    "2008": "Prepared or preserved fruit and nuts",
    "2306": "Oil-cake",
    "2309": "Preparations for animal feeding",
    "2402": "Cigars, cigarettes and tobacco",
    "2615": "Niobium, tantalum, vanadium ores",
    "2701": "Coal",
    "2710": "Petroleum oils",
}
API = {
    "base_url": "https://comtradeapi.un.org/data/v1",
    "timeout_seconds": 30,
    "max_retries": 5,
    "backoff_seconds": 2,
    "max_records": 500,
}
POTENTIAL_WEIGHTS = {
    "latest_value": 0.35,
    "cagr": 0.25,
    "growth_consistency": 0.20,
    "completeness": 0.20,
}
SMALL_VALUE_THRESHOLD_USD = 1_000_000
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://analytics:analytics@localhost:5433/trade_analytics",
)
COMTRADE_API_KEY = os.getenv("COMTRADE_API_KEY")
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw" / "comtrade"
LOG_DIR = PROJECT_ROOT / "data" / "logs"
