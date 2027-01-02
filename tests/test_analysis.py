"""Tests for export potential scoring."""

import pandas as pd

from config.settings import SMALL_VALUE_THRESHOLD_USD
from src.analysis.potential import calculate_potential
from src.analysis.consistency import run_scenarios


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


def test_consistency_scenarios_include_each_indicator_removal(tmp_path) -> None:
    panel = pd.DataFrame(
        [
            {
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "year": year,
                "trade_flow": "export",
                "trade_value": value,
                "quality_status": "valid",
            }
            for year, value in [(2020, 100), (2021, 110), (2022, 121)]
        ]
    )
    path = tmp_path / "panel.csv"
    panel.to_csv(path, index=False)

    comparison, summary = run_scenarios(path)

    assert "cagr_dihapus" in summary["scenario"].tolist()
    assert "nilai_ekspor_dihapus" in summary["scenario"].tolist()


def test_hs_code_is_preserved_as_text_and_small_values_are_floored() -> None:
    panel = pd.DataFrame(
        [
            {
                "partner": "China",
                "hs_code": "0901",
                "product": "Coffee",
                "year": year,
                "trade_flow": "export",
                "trade_value": value,
            }
            for year, value in [(2020, 100), (2021, 110)]
        ]
    )

    result = calculate_potential(panel)

    assert result.iloc[0]["hs_code"] == "0901"
    assert result.iloc[0]["latest_value_for_score"] == SMALL_VALUE_THRESHOLD_USD
