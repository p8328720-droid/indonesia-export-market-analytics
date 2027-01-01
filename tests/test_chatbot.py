"""Tests for grounded chatbot explanations."""

import pandas as pd

from src.ai.chatbot import explain_recommendation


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
