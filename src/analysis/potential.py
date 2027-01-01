"""Calculate export potential scores and prioritized recommendations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config.settings import (
    PARTNERS,
    POTENTIAL_WEIGHTS,
    PROJECT_ROOT,
    SMALL_VALUE_THRESHOLD_USD,
)


ANALYSIS_DIR = PROJECT_ROOT / "data" / "processed"


def winsorize(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Clip outliers at configured quantiles."""
    lower_value = series.quantile(lower)
    upper_value = series.quantile(upper)
    return series.clip(lower_value, upper_value)


def normalize(series: pd.Series) -> pd.Series:
    """Min-max normalize, returning zero for a constant series."""
    if series.empty or series.nunique(dropna=True) == 0:
        return pd.Series(0.0, index=series.index)
    minimum = series.min()
    maximum = series.max()
    if maximum == minimum:
        return pd.Series(0.0, index=series.index)
    return (series - minimum) / (maximum - minimum)


def calculate_potential(
    panel: pd.DataFrame,
    weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Calculate CAGR, consistency, completeness, and weighted potential."""
    selected_weights = weights or POTENTIAL_WEIGHTS
    weight_total = sum(selected_weights.values())
    normalized_weights = {
        key: float(value) / weight_total for key, value in selected_weights.items()
    }
    exports = panel[
        (panel["trade_flow"] == "export")
        & panel["trade_value"].notna()
    ].copy()
    exports["hs_code"] = exports["hs_code"].astype("string").str.zfill(4)
    exports = exports.sort_values(["partner", "hs_code", "year"])
    rows: list[dict[str, Any]] = []

    for (partner, hs_code), group in exports.groupby(["partner", "hs_code"]):
        group = group.sort_values("year")
        if len(group) < 2:
            continue
        first = group.iloc[0]
        last = group.iloc[-1]
        years = int(last["year"] - first["year"])
        if years <= 0 or first["trade_value"] <= 0:
            cagr = np.nan
        else:
            cagr = (last["trade_value"] / first["trade_value"]) ** (1 / years) - 1

        annual_growth = group["trade_value"].pct_change().replace([np.inf, -np.inf], np.nan)
        positive_growth = annual_growth.dropna().gt(0).mean()
        consistency = positive_growth if not annual_growth.dropna().empty else np.nan
        completeness = float(len(group) / 6)
        latest_value = float(last["trade_value"])
        rows.append(
            {
                "partner": partner,
                "hs_code": hs_code,
                "product": group["product"].iloc[-1],
                "latest_year": int(last["year"]),
                "latest_value": latest_value,
                "cagr": cagr,
                "growth_consistency": consistency,
                "completeness": completeness,
                "data_points": int(len(group)),
            }
        )

    result = pd.DataFrame(rows)
    if result.empty:
        return result

    result["small_value_flag"] = result["latest_value"] < SMALL_VALUE_THRESHOLD_USD
    result["latest_value_for_score"] = result["latest_value"]
    result.loc[
        result["small_value_flag"], "latest_value_for_score"
    ] = np.maximum(
        result.loc[result["small_value_flag"], "latest_value_for_score"],
        SMALL_VALUE_THRESHOLD_USD,
    )
    result["latest_value_for_score"] = winsorize(
        result["latest_value_for_score"]
    )
    result["cagr_for_score"] = winsorize(result["cagr"].fillna(0))
    result["growth_consistency_for_score"] = result["growth_consistency"].fillna(0)

    for column in (
        "latest_value_for_score",
        "cagr_for_score",
        "growth_consistency_for_score",
        "completeness",
    ):
        result[f"{column}_normalized"] = normalize(result[column])

    result["potential_score"] = (
        result["latest_value_for_score_normalized"]
        * normalized_weights["latest_value"]
        + result["cagr_for_score_normalized"] * normalized_weights["cagr"]
        + result["growth_consistency_for_score_normalized"]
        * normalized_weights["growth_consistency"]
        + result["completeness_normalized"] * normalized_weights["completeness"]
    )
    result["potential_score"] = (result["potential_score"] * 100).round(2)
    result["rank"] = result["potential_score"].rank(
        method="min", ascending=False
    ).astype(int)
    return result.sort_values(["rank", "partner", "hs_code"]).reset_index(drop=True)


def build_recommendations(scores: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    """Attach evidence and risks to the highest-scoring combinations."""
    recommendations = scores.head(limit).copy()
    recommendations["reason"] = (
        "Nilai ekspor terakhir "
        + recommendations["latest_value"].map(lambda value: f"USD {value:,.0f}")
        + "; CAGR "
        + recommendations["cagr"].map(
            lambda value: "tidak tersedia" if pd.isna(value) else f"{value:.1%}"
        )
        + "; konsistensi pertumbuhan "
        + recommendations["growth_consistency"].map(
            lambda value: "tidak tersedia" if pd.isna(value) else f"{value:.1%}"
        )
        + "; kelengkapan "
        + recommendations["completeness"].map(lambda value: f"{value:.1%}")
        + "."
    )
    recommendations["risk"] = np.where(
        recommendations["completeness"] < 1,
        "Hasil berisiko karena data belum lengkap.",
        "Nilai besar tidak menjamin permintaan masa depan; validasi tren pasar.",
    )
    recommendations["status"] = np.where(
        recommendations["completeness"] < 1,
        "sementara",
        "data lengkap",
    )
    return recommendations


def run_analysis(input_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run export potential analysis and persist outputs."""
    path = input_path or ANALYSIS_DIR / "trade_data_processed.csv"
    panel = pd.read_csv(path, dtype={"hs_code": "string"})
    scores = calculate_potential(panel)
    recommendations = build_recommendations(scores)
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    scores.to_csv(ANALYSIS_DIR / "export_potential_scores.csv", index=False)
    recommendations.to_csv(
        ANALYSIS_DIR / "export_recommendations.csv", index=False
    )
    return scores, recommendations


if __name__ == "__main__":
    scores, recommendations = run_analysis()
    print(recommendations[
        ["rank", "partner", "hs_code", "potential_score", "reason", "risk"]
    ].to_string(index=False))
