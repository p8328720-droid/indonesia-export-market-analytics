"""Tests for ETL validation and missing-data representation."""

import pandas as pd

from src.etl.quality import build_processed_panel, validate_and_clean


def test_validate_and_clean_marks_invalid_rows() -> None:
    raw = pd.DataFrame(
        [
            {
                "reporter": "Indonesia",
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "year": 2024,
                "trade_flow": "export",
                "trade_value": -1,
                "source": "UN Comtrade",
                "retrieved_at": "2025-01-01",
            },
            {
                "reporter": "Indonesia",
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "year": 2024,
                "trade_flow": "export",
                "trade_value": 100,
                "source": "UN Comtrade",
                "retrieved_at": "2025-01-01",
            },
        ]
    )

    clean, metrics = validate_and_clean(raw)

    assert len(clean) == 1
    assert metrics["negative_value_rows"] == 1


def test_processed_panel_keeps_missing_as_null_not_zero() -> None:
    raw = pd.DataFrame(
        [
            {
                "reporter": "Indonesia",
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "year": 2024,
                "trade_flow": "export",
                "trade_value": 100,
                "source": "UN Comtrade",
                "retrieved_at": "2025-01-01",
            }
        ]
    )
    clean, _ = validate_and_clean(raw)
    panel, metrics = build_processed_panel(clean)

    missing = panel[
        (panel["partner"] == "China")
        & (panel["hs_code"] == "2701")
        & (panel["year"] == 2024)
        & (panel["trade_flow"] == "import")
    ].iloc[0]
    assert pd.isna(missing["trade_value"])
    assert missing["quality_status"] == "missing"
    assert metrics["missing_rows"] > 0
