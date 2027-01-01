"""CLI entry point for UN Comtrade acquisition."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from config.settings import DATABASE_URL, LOG_DIR, SELECTED_HS4
from src.acquisition.comtrade import ComtradeClient
from src.acquisition.models import Base
from src.acquisition.service import AcquisitionService


LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_DIR / "acquisition.log", encoding="utf-8"),
    ],
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Acquire UN Comtrade data")
    parser.add_argument("--discover-only", action="store_true")
    parser.add_argument("--hs-codes", nargs="+")
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()

    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(engine)
    client = ComtradeClient()
    with Session(engine) as session:
        service = AcquisitionService(client, session)
        if args.discover_only:
            selected = service.discover_hs4()
            print(json.dumps(selected))
            return
        if args.retry_failed:
            count = service.retry_failed()
            print(f"Retried failed requests; upserted {count} trade rows")
            return
        hs_codes = args.hs_codes or list(SELECTED_HS4)
        count = service.acquire_hs4(hs_codes)
        print(f"Upserted {count} trade rows")


if __name__ == "__main__":
    main()
