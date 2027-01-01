"""Run reproducible sensitivity scenarios for export-potential recommendations."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import POTENTIAL_WEIGHTS, PROJECT_ROOT
from src.analysis.potential import calculate_potential


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
TARGET = ("India", "2701", 2025)


def _top_recommendations(scores: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    selected = scores.head(limit).copy()
    selected["recommendation_key"] = (
        selected["partner"].astype(str) + "|" + selected["hs_code"].astype(str)
    )
    return selected[
        ["rank", "recommendation_key", "potential_score", "latest_value", "cagr"]
    ]


def run_scenarios(
    input_path: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    path = input_path or PROCESSED_DIR / "trade_data_processed.csv"
    panel = pd.read_csv(path, dtype={"hs_code": "string"})
    exports = panel[
        (panel["trade_flow"] == "export")
        & (panel["quality_status"] == "valid")
    ].copy()
    baseline_scores = calculate_potential(panel)
    baseline = _top_recommendations(baseline_scores)

    missing = panel[
        ~(
            (panel["partner"] == TARGET[0])
            & (panel["hs_code"] == TARGET[1])
            & (panel["year"] == TARGET[2])
            & (panel["trade_flow"] == "export")
        )
    ].copy()
    missing_scores = calculate_potential(missing)

    doubled = panel.copy()
    doubled.loc[
        (doubled["partner"] == TARGET[0])
        & (doubled["hs_code"] == TARGET[1])
        & (doubled["year"] == TARGET[2])
        & (doubled["trade_flow"] == "export"),
        "trade_value",
    ] *= 2
    doubled_scores = calculate_potential(doubled)

    removed_weights = {
        "latest_value": POTENTIAL_WEIGHTS["latest_value"],
        "cagr": POTENTIAL_WEIGHTS["cagr"],
        "growth_consistency": POTENTIAL_WEIGHTS["growth_consistency"],
        "completeness": 0.0,
    }
    removed_scores = calculate_potential(panel, weights=removed_weights)

    scenarios = {
        "baseline": baseline_scores,
        "tahun_terakhir_hilang": missing_scores,
        "satu_nilai_naik_100_persen": doubled_scores,
        "indikator_dihapus": removed_scores,
    }
    comparison_rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []
    baseline_keys = baseline["recommendation_key"].tolist()

    for scenario_name, scores in scenarios.items():
        top = _top_recommendations(scores)
        top_keys = top["recommendation_key"].tolist()
        top_rank = dict(zip(top["recommendation_key"], top["rank"]))
        rank_changes = {
            key: top_rank.get(key)
            for key in baseline_keys
            if top_rank.get(key) != baseline.loc[
                baseline["recommendation_key"] == key, "rank"
            ].iloc[0]
        }
        for row in top.to_dict("records"):
            comparison_rows.append({"scenario": scenario_name, **row})
        baseline_set = set(baseline_keys)
        top_set = set(top_keys)
        summary_rows.append(
            {
                "scenario": scenario_name,
                "top10_overlap": len(baseline_set & top_set),
                "changed_rank_count": len(rank_changes),
                "new_recommendations": "|".join(sorted(top_set - baseline_set)),
                "removed_recommendations": "|".join(sorted(baseline_set - top_set)),
            }
        )

    comparison = pd.DataFrame(comparison_rows)
    summary = pd.DataFrame(summary_rows)
    comparison.to_csv(PROCESSED_DIR / "consistency_scenarios.csv", index=False)
    summary.to_csv(PROCESSED_DIR / "consistency_scenario_summary.csv", index=False)
    return comparison, summary


if __name__ == "__main__":
    comparison, summary = run_scenarios()
    print(summary.to_string(index=False))
