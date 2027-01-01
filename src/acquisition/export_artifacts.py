"""Export acquired raw rows and acquisition audit evidence to repository files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from config.settings import DATABASE_URL, PROJECT_ROOT


RAW_DIR = PROJECT_ROOT / "data" / "raw"
LOG_DIR = PROJECT_ROOT / "data" / "logs"


def export_artifacts(database_url: str = DATABASE_URL) -> tuple[Path, Path]:
    engine = create_engine(database_url)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    raw_path = RAW_DIR / "trade_data_raw.csv"
    log_path = LOG_DIR / "acquisition_log.csv"

    raw = pd.read_sql("SELECT * FROM trade_data ORDER BY retrieved_at", engine)
    logs = pd.read_sql(
        "SELECT * FROM acquisition_log ORDER BY retrieved_at, id", engine
    )
    raw.to_csv(raw_path, index=False)
    logs.to_csv(log_path, index=False)
    return raw_path, log_path


if __name__ == "__main__":
    raw_path, log_path = export_artifacts()
    print(raw_path)
    print(log_path)
