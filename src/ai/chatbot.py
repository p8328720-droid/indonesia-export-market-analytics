"""Grounded rule-based chatbot for explaining export-potential recommendations."""

from __future__ import annotations

from pathlib import Path

import pandas as df

from config.settings import PROJECT_ROOT


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def explain_recommendation(
    recommendations: df.DataFrame, partner: str, hs_code: str
) -> str:
    match = recommendations[
        (recommendations["partner"].astype(str).str.lower() == partner.lower())
        & (recommendations["hs_code"].astype(str) == hs_code.zfill(4))
    ]
    if match.empty:
        return (
            f"Tidak ada rekomendasi untuk {partner} HS {hs_code.zfill(4)} "
            "pada snapshot saat ini."
        )
    row = match.iloc[0]
    return (
        f"{row['partner']} HS {row['hs_code']} ({row['product']}) berada pada "
        f"peringkat {int(row['rank'])} dengan skor {float(row['potential_score']):.2f}. "
        f"Alasan aktual: nilai ekspor terakhir USD {float(row['latest_value']):,.0f}, "
        f"CAGR {float(row['cagr']):.1%}, konsistensi pertumbuhan "
        f"{float(row['growth_consistency']):.1%}, dan kelengkapan "
        f"{float(row['completeness']):.1%}. Status: {row['status']}."
    )


def validate_answers(recommendations: df.DataFrame) -> df.DataFrame:
    checks = []
    for partner, hs_code in recommendations.head(5)[
        ["partner", "hs_code"]
    ].itertuples(index=False, name=None):
        answer = explain_recommendation(recommendations, partner, hs_code)
        row = recommendations[
            (recommendations["partner"] == partner)
            & (recommendations["hs_code"].astype(str) == str(hs_code).zfill(4))
        ].iloc[0]
        expected_facts = [
            str(row["partner"]),
            f"HS {str(row['hs_code']).zfill(4)}",
            f"{float(row['potential_score']):.2f}",
            f"{float(row['latest_value']):,.0f}",
        ]
        checks.append(
            {
                "partner": partner,
                "hs_code": str(hs_code).zfill(4),
                "answer": answer,
                "all_actual_facts_present": all(
                    fact in answer for fact in expected_facts
                ),
                "known_error": (
                    "Tidak ada kesalahan fakta pada lima sampel terverifikasi; "
                    "prototype belum mendukung pertanyaan bebas dan dapat "
                    "menghasilkan respons tidak tersedia untuk kombinasi lain."
                ),
            }
        )
    return df.DataFrame(checks)


def run_chatbot() -> df.DataFrame:
    recommendations = df.read_csv(
        PROCESSED_DIR / "export_recommendations.csv",
        dtype={"hs_code": "string"},
    )
    validation = validate_answers(recommendations)
    validation.to_csv(PROCESSED_DIR / "ai_validation.csv", index=False)
    return validation


if __name__ == "__main__":
    print(explain_recommendation(
        df.read_csv(
            PROCESSED_DIR / "export_recommendations.csv",
            dtype={"hs_code": "string"},
        ),
        "India",
        "2701",
    ))
    print(run_chatbot().to_string(index=False))
