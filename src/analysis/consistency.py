"""Run reproducible sensitivity scenarios for export-potential recommendations."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import POTENTIAL_WEIGHTS, PROJECT_ROOT
from src.analysis.potential import calculate_potential


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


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
            (panel["year"] == 2025)
            & (panel["trade_flow"] == "export")
        )
    ].copy()
    missing_scores = calculate_potential(missing)

    doubled = panel.copy()
    target = doubled[
        (doubled["trade_flow"] == "export")
        & (doubled["quality_status"] == "valid")
    ].sort_values("trade_value").iloc[-1]
    target_partner = target["partner"]
    target_hs_code = target["hs_code"]
    target_year = target["year"]
    doubled.loc[
        (doubled["partner"] == target_partner)
        & (doubled["hs_code"] == target_hs_code)
        & (doubled["year"] == target_year)
        & (doubled["trade_flow"] == "export"),
        "trade_value",
    ] *= 2
    doubled_scores = calculate_potential(doubled)

    removed_completeness_weights = {
        "latest_value": POTENTIAL_WEIGHTS["latest_value"],
        "cagr": POTENTIAL_WEIGHTS["cagr"],
        "growth_consistency": POTENTIAL_WEIGHTS["growth_consistency"],
        "completeness": 0.0,
    }
    removed_cagr_weights = {
        "latest_value": POTENTIAL_WEIGHTS["latest_value"],
        "cagr": 0.0,
        "growth_consistency": POTENTIAL_WEIGHTS["growth_consistency"],
        "completeness": POTENTIAL_WEIGHTS["completeness"],
    }
    removed_value_weights = {
        "latest_value": 0.0,
        "cagr": POTENTIAL_WEIGHTS["cagr"],
        "growth_consistency": POTENTIAL_WEIGHTS["growth_consistency"],
        "completeness": POTENTIAL_WEIGHTS["completeness"],
    }
    removed_completeness_scores = calculate_potential(
        panel, weights=removed_completeness_weights
    )
    removed_cagr_scores = calculate_potential(panel, weights=removed_cagr_weights)
    removed_value_scores = calculate_potential(panel, weights=removed_value_weights)

    scenarios = {
        "baseline": baseline_scores,
        "tahun_terakhir_hilang": missing_scores,
        "satu_nilai_naik_100_persen": doubled_scores,
        "kelengkapan_dihapus": removed_completeness_scores,
        "cagr_dihapus": removed_cagr_scores,
        "nilai_ekspor_dihapus": removed_value_scores,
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
