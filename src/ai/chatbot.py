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


PARTNER_ALIASES = {
    "China": ("china", "cina", "tiongkok"),
    "Japan": ("japan", "jepang"),
    "India": ("india",),
    "United States": ("united states", "amerika serikat", "amerika", "usa"),
    "South Korea": ("south korea", "korea selatan", "korea"),
}

PRODUCT_ALIASES = {
    "2701": ("coal", "batu bara", "batubara"),
    "1511": ("palm oil", "minyak sawit", "kelapa sawit", "sawit", "cpo"),
    "0306": ("crustaceans", "udang"),
    "1605": ("prepared crustaceans", "udang olahan"),
    "1513": ("coconut oil", "minyak kelapa"),
    "1404": ("vegetable products", "produk nabati"),
    "0304": ("fish fillet", "filet ikan"),
    "0901": ("coffee", "kopi"),
    "1804": ("cocoa butter", "lemak kakao", "mentega kakao"),
    "2306": ("oil-cake", "oil cake", "bungkil"),
}

HELP = (
    "Saya tidak tahu jawabannya dari snapshot perdagangan yang tersedia. "
    "Tanyakan, misalnya, 'Mengapa India HS 2701 direkomendasikan?' "
    "atau 'Top 5 rekomendasi apa?'"
)


def _has(text: str, phrase: str) -> bool:
    return re.search(rf"\b{re.escape(phrase)}\b", text) is not None


def _find_partners(text: str) -> list[str]:
    return [
        partner
        for partner, aliases in PARTNER_ALIASES.items()
        if any(_has(text, alias) for alias in aliases)
    ]


def _find_products(text: str) -> list[str]:
    """Return HS4 codes; the longest alias wins ("minyak kelapa sawit")."""
    found = []
    remaining = text.replace("minyak kelapa sawit", "minyak sawit")
    pairs = sorted(
        ((alias, code) for code, names in PRODUCT_ALIASES.items() for alias in names),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
    for alias, code in pairs:
        if _has(remaining, alias):
            found.append(code)
            remaining = remaining.replace(alias, " ")
    return list(dict.fromkeys(found))


def answer_question(question: str, recommendations: pd.DataFrame) -> str:
    """Answer a grounded question using recommendation rows only."""
    text = question.lower().strip()
    if not text:
        return "Pertanyaan kosong. Silakan tanyakan skor, peringkat, atau alasan."

    partners = _find_partners(text)
    codes = re.findall(r"\bhs\s*(\d{4})\b", text) or _find_products(text)
    top = re.search(r"\b(top|teratas|terbaik)\b", text)
    intent = top or re.search(
        r"\b(mengapa|kenapa|why|skor|score|peringkat|rank|rekomendasi|"
        r"recommend\w*|bandingkan|compare|cagr|nilai|alasan)\b",
        text,
    )
    if not intent:
        return HELP

    rows = recommendations.copy()
    rows["hs_code"] = rows["hs_code"].astype(str).str.zfill(4)
    if partners:
        rows = rows[rows["partner"].isin(partners)]
    if codes:
        rows = rows[rows["hs_code"].isin(codes)]
    elif not partners and not top:
        return HELP
    if not partners and not codes:
        # A question naming an unknown country or product must not get a guess.
        if re.search(r"\b(untuk|ke|to|for)\s+(?!rekomendasi)[a-z]", text):
            return HELP

    label = ", ".join(partners) or "semua negara"
    if codes:
        label += " HS " + ", ".join(codes)
    if rows.empty:
        return (
            f"Tidak ada di daftar rekomendasi: {label}. "
            f"Daftar hanya memuat {len(recommendations)} kombinasi teratas."
        )
    rows = rows.sort_values("rank")

    if top:
        match = re.search(r"\b(?:top|teratas|terbaik)\s*(\d+)", text)
        limit = int(match.group(1)) if match else 5
        if limit <= 0:
            return "Jumlah top harus lebih besar dari nol."
        note = (
            f"snapshot hanya memiliki {len(rows)} baris; " if limit > len(rows) else ""
        )
        items = "; ".join(
            f"{int(r['rank'])}. {r['partner']} HS {r['hs_code']} "
            f"(skor {float(r['potential_score']):.2f})"
            for _, r in rows.head(limit).iterrows()
        )
        return f"Rekomendasi teratas untuk {label}: {note}{items}."

    compare = re.search(r"\b(bandingkan|compare)\b", text)
    if compare and len(rows) < 2:
        prefix = "Hanya satu dari yang diminta ada di daftar rekomendasi. "
    else:
        prefix = ""
    selected = rows.groupby("partner", sort=False).head(1) if compare else rows.head(1)
    return prefix + "\n\n".join(
        explain_recommendation(recommendations, r["partner"], r["hs_code"])
        for _, r in selected.iterrows()
    )


# (question, text that must appear, text that must not appear)
EVALUATION_CASES = [
    ("Mengapa India HS 2701 direkomendasikan?", ["India HS 2701"], []),
    ("Top 5 rekomendasi apa?", ["1. India HS 2701"], []),
    ("Apa produk terbaik untuk China?", ["China HS 2701"], ["India HS"]),
    ("Why is palm oil to China recommended?", ["China HS 1511"], ["HS 2701"]),
    ("Mengapa minyak sawit ke India?", ["India HS 1511"], []),
    ("Bandingkan India dan China untuk HS 2701",
     ["India HS 2701", "China HS 2701"], []),
    ("Apa rekomendasi untuk Amerika Serikat?", ["Tidak ada di daftar"], []),
    ("Apa rekomendasi untuk Mars?", ["tidak tahu"], []),
    ("Apa alasan untuk India HS 9999?", ["Tidak ada di daftar"], ["India HS 2701"]),
    ("Siapa presiden Indonesia tahun 2027?", ["tidak tahu"], []),
    ("Komoditas mana yang risikonya paling tinggi?", ["tidak tahu"], []),
]


def validate_freeform_questions(recommendations: pd.DataFrame) -> pd.DataFrame:
    """Compare each answer with expected facts; failures stay visible."""
    rows = []
    for question, required, forbidden in EVALUATION_CASES:
        answer = answer_question(question, recommendations)
        ok = all(t in answer for t in required) and not any(
            t in answer for t in forbidden
        )
        rows.append(
            {
                "question": question,
                "answer": answer,
                "expected": "; ".join(required),
                "evaluation": "correct" if ok else "incorrect",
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
