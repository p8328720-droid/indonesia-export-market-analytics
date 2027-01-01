"""Tests for export potential scoring."""

import pandas as pd

from src.analysis.potential import calculate_potential


def test_potential_score_is_calculated_without_missing_as_zero() -> None:
    panel = pd.DataFrame(
        [
            {
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "year": year,
                "trade_flow": "export",
                "trade_value": value,
            }
            for year, value in [(2020, 100), (2021, 110), (2022, 121)]
        ]
    )

    result = calculate_potential(panel)

    assert len(result) == 1
    assert result.iloc[0]["data_points"] == 3
    assert pd.notna(result.iloc[0]["potential_score"])
