"""K-Means clustering for export potential product-country combinations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from config.settings import PROJECT_ROOT


ML_DIR = PROJECT_ROOT / "data" / "processed"
FEATURES = [
    "latest_value_for_score",
    "cagr_for_score",
    "growth_consistency_for_score",
    "completeness",
]


def prepare_features(scores: pd.DataFrame) -> tuple[np.ndarray, StandardScaler]:
    """Scale the four scoring features used by K-Means."""
    features = scores[FEATURES].copy()
    features = features.replace([np.inf, -np.inf], np.nan)
    features = features.fillna(features.median())
    scaler = StandardScaler()
    matrix = scaler.fit_transform(features)
    return matrix, scaler


def evaluate_k(matrix: np.ndarray, k_values: range = range(2, 7)) -> pd.DataFrame:
    """Evaluate candidate k values with inertia and silhouette score."""
    rows: list[dict[str, Any]] = []
    for k in k_values:
        if k >= len(matrix):
            continue
        model = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = model.fit_predict(matrix)
        rows.append(
            {
                "k": k,
                "inertia": model.inertia_,
                "silhouette": silhouette_score(matrix, labels),
            }
        )
    return pd.DataFrame(rows)


def choose_k(evaluation: pd.DataFrame) -> int:
    """Choose k with the highest silhouette score."""
    if evaluation.empty:
        raise ValueError("No candidate k values can be evaluated")
    return int(evaluation.loc[evaluation["silhouette"].idxmax(), "k"])


def cluster_scores(
    scores: pd.DataFrame,
    k: int,
    seeds: tuple[int, ...] = (42, 7, 2027),
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Cluster scores and measure label stability across random seeds."""
    matrix, scaler = prepare_features(scores)
    seed_labels: dict[int, np.ndarray] = {}
    for seed in seeds:
        model = KMeans(n_clusters=k, random_state=seed, n_init=20)
        seed_labels[seed] = model.fit_predict(matrix)

    baseline = seed_labels[seeds[0]]
    stability = {
        f"ari_seed_{seed}": float(adjusted_rand_score(baseline, seed_labels[seed]))
        for seed in seeds
    }
    stability["mean_ari"] = float(np.mean(list(stability.values())))

    final_model = KMeans(n_clusters=k, random_state=seeds[0], n_init=20)
    labels = final_model.fit_predict(matrix)
    result = scores.copy()
    result["cluster"] = labels
    result["distance_to_centroid"] = np.linalg.norm(
        matrix - final_model.cluster_centers_[labels], axis=1
    )
    cluster_summary = (
        result.groupby("cluster")
        .agg(
            count=("cluster", "size"),
            mean_potential=("potential_score", "mean"),
            mean_latest_value=("latest_value", "mean"),
            mean_cagr=("cagr", "mean"),
            mean_consistency=("growth_consistency", "mean"),
            mean_completeness=("completeness", "mean"),
        )
        .reset_index()
    )
    model_metrics = {
        "k": k,
        "inertia": float(final_model.inertia_),
        "silhouette": float(silhouette_score(matrix, labels)),
        **stability,
    }
    return result, {
        "model_metrics": model_metrics,
        "cluster_summary": cluster_summary,
        "scaler": scaler,
    }


def run_clustering(input_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run K-Means evaluation and persist cluster assignments."""
    path = input_path or ML_DIR / "export_potential_scores.csv"
    scores = pd.read_csv(path, dtype={"hs_code": "string"})
    matrix, _ = prepare_features(scores)
    evaluation = evaluate_k(matrix)
    k = choose_k(evaluation)
    clustered, details = cluster_scores(scores, k)

    ML_DIR.mkdir(parents=True, exist_ok=True)
    evaluation.to_csv(ML_DIR / "kmeans_evaluation.csv", index=False)
    clustered.to_csv(ML_DIR / "kmeans_clusters.csv", index=False)
    details["cluster_summary"].to_csv(
        ML_DIR / "kmeans_cluster_summary.csv", index=False
    )
    pd.DataFrame([details["model_metrics"]]).to_csv(
        ML_DIR / "kmeans_metrics.csv", index=False
    )
    return clustered, evaluation


if __name__ == "__main__":
    clustered, evaluation = run_clustering()
    print(evaluation.to_string(index=False))
    print(clustered[
        ["partner", "hs_code", "potential_score", "cluster"]
    ].to_string(index=False))
