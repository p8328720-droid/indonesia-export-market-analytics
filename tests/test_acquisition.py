"""Tests for acquisition aggregation and HS4 selection."""

from src.acquisition.service import aggregate_hs4, select_common_hs4


def test_aggregate_hs4_uses_primary_value() -> None:
    payload = {
        "data": [
            {"cmdCode": "010121", "primaryValue": 10},
            {"cmdCode": "010129", "primaryValue": 20},
            {"cmdCode": "TOTAL", "primaryValue": 999},
        ]
    }

    assert aggregate_hs4(payload) == {"0101": 30}


def test_aggregate_hs4_rejects_details_that_would_double_count() -> None:
    payload = {
        "data": [
            {
                "cmdCode": "010121",
                "primaryValue": 10,
                "partner2Code": 0,
                "customsCode": "C00",
                "motCode": 0,
            },
            {
                "cmdCode": "010110",
                "primaryValue": 5,
                "partner2Code": 0,
                "customsCode": "C00",
                "motCode": 0,
            },
            {
                "cmdCode": "010110",
                "primaryValue": 100,
                "partner2Code": 4,
                "customsCode": "C00",
                "motCode": 0,
            },
        ]
    }

    assert aggregate_hs4(payload) == {"0101": 15}


def test_select_common_hs4_requires_every_partner_and_year() -> None:
    totals = {}
    for partner in ("A", "B", "C", "D", "E"):
        for year in range(2020, 2025):
            totals[(partner, year)] = {
                "0101": 10,
                "0202": 5,
            }

    selected = select_common_hs4(totals, minimum=2)

    assert selected == ["0101", "0202"]
