"""Tests for K-Means preprocessing and cluster evaluation."""

import pandas as pd

from src.ml.clustering import evaluate_k, prepare_features


def test_prepare_features_scales_all_indicators() -> None:
    scores = pd.DataFrame(
        {
            "latest_value_for_score": [10, 20, 30],
            "cagr_for_score": [0.1, 0.2, 0.3],
            "growth_consistency_for_score": [0.2, 0.4, 0.8],
            "completeness": [0.5, 1.0, 1.0],
        }
    )

    matrix, _ = prepare_features(scores)

    assert matrix.shape == (3, 4)
    assert abs(matrix[:, 0].mean()) < 1e-12


def test_evaluate_k_returns_silhouette_and_inertia() -> None:
    scores = pd.DataFrame(
        {
            "latest_value_for_score": [10, 11, 100, 101, 200, 201],
            "cagr_for_score": [0.1, 0.1, 0.5, 0.5, 0.9, 0.9],
            "growth_consistency_for_score": [0.2, 0.2, 0.6, 0.6, 0.8, 0.8],
            "completeness": [1, 1, 1, 1, 1, 1],
        }
    )
    matrix, _ = prepare_features(scores)

    evaluation = evaluate_k(matrix, range(2, 4))

    assert set(evaluation.columns) == {"k", "inertia", "silhouette"}
