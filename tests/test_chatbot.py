"""Tests for grounded chatbot explanations."""

import pandas as pd

from src.ai.chatbot import answer_question, explain_recommendation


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
