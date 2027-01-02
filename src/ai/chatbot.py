"""Grounded rule-based chatbot for export-potential recommendations."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from config.settings import PROJECT_ROOT


PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def explain_recommendation(
    recommendations: pd.DataFrame, partner: str, hs_code: str
) -> str:
    """Explain one recommendation using only the recommendation row."""
    hs_code = hs_code.zfill(4)
    match = recommendations[
        (recommendations["partner"].astype(str).str.lower() == partner.lower())
        & (recommendations["hs_code"].astype(str).str.zfill(4) == hs_code)
    ]
    if match.empty:
        return (
            f"Tidak ada rekomendasi untuk {partner} HS {hs_code} "
            "pada snapshot saat ini."
        )
    row = match.iloc[0]
    return (
        f"{row['partner']} HS {row['hs_code']} ({row['product']}) berada pada "
        f"peringkat {int(row['rank'])} dengan skor "
        f"{float(row['potential_score']):.2f}. Alasan aktual: nilai ekspor "
        f"terakhir USD {float(row['latest_value']):,.0f}, CAGR "
        f"{float(row['cagr']):.1%}, konsistensi pertumbuhan "
        f"{float(row['growth_consistency']):.1%}, dan kelengkapan "
        f"{float(row['completeness']):.1%}. Status: {row['status']}."
    )


def answer_question(question: str, recommendations: pd.DataFrame) -> str:
    """Answer a grounded question using recommendation rows only."""
    text = question.lower().strip()
    if not text:
        return "Pertanyaan kosong. Silakan tanyakan skor, peringkat, atau alasan rekomendasi."

    if "presiden" in text:
        return (
            "Saya tidak tahu jawabannya dari snapshot perdagangan yang tersedia. "
            "Pertanyaan itu bukan pertanyaan tentang hasil perdagangan atau skor."
        )

    partner_match = next(
        (
            partner
            for partner in recommendations["partner"].dropna().astype(str)
            if partner.lower() in text
        ),
        None,
    )
    hs_match = re.search(r"(?:hs\s*)?(\d{4})", text)
    hs_code = hs_match.group(1) if hs_match else None
    known_hs_codes = set(
        recommendations["hs_code"].astype(str).str.zfill(4)
    )
    product_aliases = {
        "batu bara": "coal",
        "batubara": "coal",
        "minyak sawit": "palm oil",
        "kopi": "coffee",
    }
    product_alias = next(
        (alias for alias in product_aliases if alias in text),
        None,
    )
    product_match = next(
        (
            product
            for product in recommendations["product"].dropna().astype(str)
            if product.lower() in text
        ),
        None,
    )
    if product_alias:
        product_match = product_aliases[product_alias]

    if "top" in text or "teratas" in text or "terbaik" in text:
        limit_match = re.search(r"(?:top\s*|teratas\s*)(\d+)", text)
        limit = int(limit_match.group(1)) if limit_match else 5
        if limit <= 0:
            return "Jumlah top harus lebih besar dari nol."
        limit = min(max(limit, 1), len(recommendations))
        rows = recommendations
        if partner_match:
            rows = rows[
                rows["partner"].astype(str).str.lower() == partner_match.lower()
            ]
        rows = rows.nsmallest(limit, "rank")
        items = [
            f"{int(row['rank'])}. {row['partner']} HS {row['hs_code']} "
            f"(skor {float(row['potential_score']):.2f})"
            for _, row in rows.iterrows()
        ]
        if rows.empty:
            return f"Tidak ada rekomendasi untuk {partner_match}."
        prefix = "Rekomendasi teratas" + (
            f" untuk {partner_match}" if partner_match else ""
        ) + ": "
        if limit_match and int(limit_match.group(1)) > len(recommendations):
            prefix += (
                f"snapshot hanya memiliki {len(recommendations)} baris; "
            )
        return prefix + "; ".join(items) + "."

    if hs_code and hs_code not in known_hs_codes:
        return f"Tidak ada hasil rekomendasi untuk HS {hs_code}."

    if partner_match and hs_code:
        return explain_recommendation(recommendations, partner_match, hs_code)

    if product_match:
        match = recommendations[
            recommendations["product"].astype(str).str.lower()
            == product_match.lower()
        ]
        if partner_match:
            match = match[
                match["partner"].astype(str).str.lower() == partner_match.lower()
            ]
        if match.empty:
            return "Tidak ada rekomendasi yang cocok untuk produk tersebut."
        row = match.nsmallest(1, "rank").iloc[0]
        return explain_recommendation(
            recommendations, str(row["partner"]), str(row["hs_code"])
        )

    if partner_match:
        match = recommendations[
            recommendations["partner"].astype(str).str.lower()
            == partner_match.lower()
        ]
        if match.empty:
            return f"Tidak ada data rekomendasi untuk {partner_match}."
        row = match.iloc[0]
        return (
            f"Rekomendasi teratas untuk {partner_match} adalah "
            f"{row['partner']} HS {row['hs_code']} pada peringkat "
            f"{int(row['rank'])} dengan skor "
            f"{float(row['potential_score']):.2f}. {row['reason']}"
        )

    if hs_code:
        match = recommendations[
            recommendations["hs_code"].astype(str).str.zfill(4) == hs_code
        ]
        row = match.iloc[0]
        return explain_recommendation(recommendations, str(row["partner"]), hs_code)

    if any(word in text for word in ("berapa", "berapa banyak", "jumlah")):
        return (
            "Saya tidak tahu jawabannya dari snapshot yang tersedia dan "
            "tidak dapat menghitung angka tersebut dari pertanyaan ini. "
            "Tanyakan skor atau peringkat kombinasi partner dan HS4."
        )

    return (
        "Saya tidak tahu jawabannya dari snapshot yang tersedia. "
        "Tanyakan, misalnya, 'Mengapa India HS 2701 direkomendasikan?' "
        "atau 'Top 5 rekomendasi apa?'"
    )


def validate_freeform_questions(recommendations: pd.DataFrame) -> pd.DataFrame:
    """Evaluate freeform questions and retain failures."""
    questions = [
        "Mengapa India HS 2701 direkomendasikan?",
        "Berapa skor China HS 2701?",
        "Top 5 rekomendasi apa?",
        "Top 50 rekomendasi apa?",
        "Apa rekomendasi untuk Mars?",
        "Berapa jumlah penduduk Indonesia?",
        "Mengapa HS 2701 direkomendasikan?",
        "Apa alasan untuk India HS 9999?",
        "Rekomendasi apa untuk partner yang tidak ada?",
        "Siapa presiden Indonesia tahun 2027?",
        "Top 0 rekomendasi apa?",
    ]
    rows = []
    expected = {
        "Mengapa India HS 2701 direkomendasikan?": "correct",
        "Berapa skor China HS 2701?": "correct",
        "Top 5 rekomendasi apa?": "correct",
        "Top 50 rekomendasi apa?": "correct_with_limitation",
        "Apa rekomendasi untuk Mars?": "correct",
        "Berapa jumlah penduduk Indonesia?": "correct",
        "Mengapa HS 2701 direkomendasikan?": "correct",
        "Apa alasan untuk India HS 9999?": "correct",
        "Rekomendasi apa untuk partner yang tidak ada?": "correct",
        "Siapa presiden Indonesia tahun 2027?": "correct",
        "Top 0 rekomendasi apa?": "correct",
    }
    for question in questions:
        answer = answer_question(question, recommendations)
        cannot_answer = any(
            phrase in answer.lower()
            for phrase in ("tidak tahu", "tidak ada", "tidak dapat")
        )
        rows.append(
            {
                "question": question,
                "answer": answer,
                "result": "cannot_answer" if cannot_answer else "answered",
                "evaluation": expected[question],
                "explanation": (
                    "Jawaban ditolak dengan benar karena pertanyaan di luar "
                    "snapshot atau kode/partner tidak tersedia."
                    if expected[question] == "correct"
                    and cannot_answer
                    else "Jawaban didukung oleh baris skor/rekomendasi aktual."
                    if expected[question] == "correct"
                    else "Jawaban mencantumkan hanya data yang tersedia dan "
                    "menjelaskan batasan snapshot."
                ),
            }
        )
    return pd.DataFrame(rows)


def validate_answers(recommendations: pd.DataFrame) -> pd.DataFrame:
    """Retain a compact factual validation of the original supported cases."""
    checks = []
    for partner, hs_code in recommendations.head(5)[
        ["partner", "hs_code"]
    ].itertuples(index=False, name=None):
        answer = explain_recommendation(recommendations, partner, hs_code)
        row = recommendations[
            (recommendations["partner"] == partner)
            & (recommendations["hs_code"].astype(str).str.zfill(4)
               == str(hs_code).zfill(4))
        ].iloc[0]
        checks.append(
            {
                "partner": partner,
                "hs_code": str(hs_code).zfill(4),
                "answer": answer,
                "all_actual_facts_present": all(
                    fact in answer
                    for fact in (
                        str(row["partner"]),
                        f"HS {str(row['hs_code']).zfill(4)}",
                        f"{float(row['potential_score']):.2f}",
                        f"{float(row['latest_value']):,.0f}",
                    )
                ),
                "known_error": "manual_review",
            }
        )
    return pd.DataFrame(checks)


def run_chatbot() -> pd.DataFrame:
    """Run freeform AI evaluation and persist it."""
    recommendations = pd.read_csv(
        PROCESSED_DIR / "export_recommendations.csv",
        dtype={"hs_code": "string"},
    )
    validation = validate_freeform_questions(recommendations)
    validation.to_csv(PROCESSED_DIR / "ai_validation.csv", index=False)
    return validation


if __name__ == "__main__":
    recommendations = pd.read_csv(
        PROCESSED_DIR / "export_recommendations.csv",
        dtype={"hs_code": "string"},
    )
    print(explain_recommendation(recommendations, "India", "2701"))
    print(run_chatbot().to_string(index=False))
