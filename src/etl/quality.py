"""ETL and quality checks for acquired UN Comtrade data."""

from __future__ import annotations

from itertools import product
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text

from config.settings import (
    DATABASE_URL,
    PARTNERS,
    PROJECT_ROOT,
    SELECTED_HS4,
    TRADE_FLOWS,
    YEARS,
)


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
KEY_COLUMNS = ["reporter", "partner", "hs_code", "year", "trade_flow", "source"]


def validate_and_clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw rows and return validation metrics."""
    clean = raw.copy()
    clean["hs_code"] = clean["hs_code"].astype("string").str.zfill(4)
    clean["trade_flow"] = clean["trade_flow"].astype("string").str.lower()
    clean["trade_value"] = pd.to_numeric(clean["trade_value"], errors="coerce")
    clean["retrieved_at"] = pd.to_datetime(clean["retrieved_at"], utc=True, errors="coerce")

    invalid_type = int(
        clean["hs_code"].str.fullmatch(r"\d{4}", na=False).eq(False).sum()
    )
    invalid_year = int(
        pd.to_numeric(clean["year"], errors="coerce").between(2020, 2025).eq(False).sum()
    )
    invalid_flow = int(
        clean["trade_flow"].isin(TRADE_FLOWS).eq(False).sum()
    )
    invalid_retrieved = int(clean["retrieved_at"].isna().sum())
    invalid_value = int(clean["trade_value"].isna().sum())
    negative_value = int((clean["trade_value"] < 0).sum())
    duplicate_rows = int(clean.duplicated(KEY_COLUMNS, keep="first").sum())

    clean = clean[
        clean["hs_code"].str.fullmatch(r"\d{4}", na=False)
        & clean["year"].isin(YEARS)
        & clean["trade_flow"].isin(TRADE_FLOWS)
        & clean["trade_value"].notna()
        & clean["retrieved_at"].notna()
        & (clean["trade_value"] >= 0)
    ]
    clean = clean.sort_values("retrieved_at").drop_duplicates(
        KEY_COLUMNS, keep="last"
    )
    clean["unit"] = "USD"

    metrics = {
        "raw_rows": int(len(raw)),
        "valid_rows": int(len(clean)),
        "invalid_type_rows": invalid_type,
        "invalid_year_rows": invalid_year,
        "invalid_flow_rows": invalid_flow,
        "invalid_value_rows": invalid_value,
        "invalid_retrieved_at_rows": invalid_retrieved,
        "negative_value_rows": negative_value,
        "duplicate_rows": duplicate_rows,
    }
    return clean.reset_index(drop=True), metrics


def build_processed_panel(clean: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build expected product-country-year-flow panel and mark missing values."""
    expected = pd.DataFrame(
        [
            {
                "reporter": "Indonesia",
                "partner": partner,
                "hs_code": hs_code,
                "year": year,
                "trade_flow": flow,
                "source": "UN Comtrade Public API",
            }
            for partner, hs_code, year, flow in product(
                PARTNERS,
                SELECTED_HS4,
                YEARS,
                TRADE_FLOWS,
            )
        ]
    )
    product_lookup = (
        clean.groupby(["hs_code"], as_index=False)["product"]
        .last()
        .rename(columns={"product": "product_label"})
    )
    panel = expected.merge(
        clean,
        on=KEY_COLUMNS,
        how="left",
        suffixes=("", "_raw"),
    )
    panel = panel.merge(product_lookup, on="hs_code", how="left")
    panel["product"] = panel["product"].fillna(panel["product_label"])
    panel["product"] = panel["product"].fillna(panel["hs_code"])
    panel["unit"] = panel["unit"].fillna("USD")
    panel["quality_status"] = "valid"
    panel.loc[panel["trade_value"].isna(), "quality_status"] = "missing"
    panel["retrieved_at"] = panel["retrieved_at"].where(
        panel["trade_value"].notna(), pd.NaT
    )
    panel = panel[
        [
            "reporter",
            "partner",
            "hs_code",
            "product",
            "year",
            "trade_flow",
            "trade_value",
            "unit",
            "source",
            "retrieved_at",
            "quality_status",
        ]
    ]

    metrics = {
        "expected_rows": int(len(panel)),
        "valid_rows": int(panel["quality_status"].eq("valid").sum()),
        "missing_rows": int(panel["quality_status"].eq("missing").sum()),
        "missing_rate": float(panel["quality_status"].eq("missing").mean()),
        "expected_hs4": len(SELECTED_HS4),
        "actual_hs4": int(clean["hs_code"].nunique()),
    }
    return panel, metrics


def build_quality_report(
    raw: pd.DataFrame,
    validation: dict[str, Any],
    completeness: dict[str, Any],
) -> pd.DataFrame:
    """Build a readable quality report, including 2025 coverage."""
    rows = [
        {"metric": f"validation_{key}", "value": value}
        for key, value in validation.items()
    ]
    rows.extend(
        {"metric": f"completeness_{key}", "value": value}
        for key, value in completeness.items()
    )
    for partner in PARTNERS:
        subset = raw[
            (raw["partner"] == partner)
            & (raw["year"] == 2025)
        ]
        expected_partner_rows = len(SELECTED_HS4) * len(TRADE_FLOWS)
        rows.append(
            {
                "metric": f"2025_partner_{partner}_rows",
                "value": int(len(subset)),
            }
        )
        rows.append(
            {
                "metric": f"2025_partner_{partner}_complete",
                "value": bool(len(subset) >= expected_partner_rows),
            }
        )
    return pd.DataFrame(rows)


def run_etl(database_url: str = DATABASE_URL) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load raw acquisition rows, validate, build panel, and persist outputs."""
    engine = create_engine(database_url)
    raw = pd.read_sql("SELECT * FROM trade_data", engine)
    clean, validation = validate_and_clean(raw)
    panel, completeness = build_processed_panel(clean)
    quality = build_quality_report(raw, validation, completeness)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_csv(PROCESSED_DIR / "trade_data_processed.csv", index=False)
    quality.to_csv(PROCESSED_DIR / "data_quality_report.csv", index=False)

    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE trade_data_processed"))
        panel.to_sql(
            "trade_data_processed",
            connection,
            if_exists="append",
            index=False,
            chunksize=500,
        )
        connection.execute(text("TRUNCATE TABLE data_quality_report"))
        quality.to_sql(
            "data_quality_report",
            connection,
            if_exists="append",
            index=False,
            chunksize=500,
        )
    return panel, quality


if __name__ == "__main__":
    processed, quality = run_etl()
    print(processed.shape)
    print(quality.to_string(index=False))
