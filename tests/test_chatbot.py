"""Tests for grounded chatbot explanations."""

import pandas as pd

from src.ai.chatbot import (
    answer_question,
    explain_recommendation,
    validate_freeform_questions,
)


def test_chatbot_uses_actual_recommendation_facts() -> None:
    recommendations = pd.DataFrame(
        [
            {
                "partner": "India",
                "hs_code": "2701",
                "product": "Coal",
                "rank": 1,
                "potential_score": 72.31,
                "latest_value": 4980114154.78,
                "cagr": 0.079887,
                "growth_consistency": 0.4,
                "completeness": 1.0,
                "status": "data lengkap",
            }
        ]
    )

    answer = explain_recommendation(recommendations, "India", "2701")

    assert "peringkat 1" in answer
    assert "72.31" in answer
    assert "4,980,114,155" in answer


def test_chatbot_refuses_freeform_unknown_question() -> None:
    recommendations = pd.DataFrame(
        [
            {
                "partner": "India",
                "hs_code": "2701",
                "product": "Coal",
                "rank": 1,
                "potential_score": 72.31,
                "latest_value": 4980114154.78,
                "cagr": 0.079887,
                "growth_consistency": 0.4,
                "completeness": 1.0,
                "status": "data lengkap",
            }
        ]
    )

    answer = answer_question("Berapa jumlah penduduk Indonesia?", recommendations)

    assert "tidak tahu" in answer.lower()


def test_chatbot_does_not_ignore_unknown_hs_with_known_partner() -> None:
    recommendations = pd.DataFrame(
        [
            {
                "partner": "India",
                "hs_code": "2701",
                "product": "Coal",
                "rank": 1,
                "potential_score": 72.31,
                "latest_value": 4980114154.78,
                "cagr": 0.079887,
                "growth_consistency": 0.4,
                "completeness": 1.0,
                "status": "data lengkap",
            }
        ]
    )

    answer = answer_question("Apa alasan India HS 9999?", recommendations)

    assert "9999" in answer
    assert "2701" not in answer


def test_chatbot_filters_partner_and_recognizes_product_alias() -> None:
    recommendations = pd.DataFrame(
        [
            {
                "partner": "China",
                "hs_code": "2701",
                "product": "Coal",
                "rank": 2,
                "potential_score": 67.33,
                "latest_value": 4571672677.948,
                "cagr": 0.115,
                "growth_consistency": 0.2,
                "completeness": 1.0,
                "status": "data lengkap",
                "reason": "China reason",
            }
        ]
    )

    partner_answer = answer_question(
        "Apa produk terbaik untuk China?", recommendations
    )
    product_answer = answer_question(
        "Mengapa batu bara ke China?", recommendations
    )
    president_answer = answer_question(
        "Siapa presiden Indonesia tahun 2027?", recommendations
    )

    assert "China HS 2701" in partner_answer
    assert "India" not in partner_answer
    assert "China HS 2701" in product_answer
    assert "perdagangan" in president_answer.lower()


def test_chatbot_evaluation_cases_on_real_recommendations() -> None:
    recommendations = pd.read_csv(
        "data/processed/export_recommendations.csv", dtype={"hs_code": "string"}
    )

    result = validate_freeform_questions(recommendations)

    assert (result["evaluation"] == "correct").all(), result.to_string()
