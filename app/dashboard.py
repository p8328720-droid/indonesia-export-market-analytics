"""Interactive Streamlit dashboard for export-market analytics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st
from src.ai.chatbot import answer_question

st.set_page_config(page_title="Indonesia Export Market Analytics", layout="wide")


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


@st.cache_data
def load_csv(name: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / name, **kwargs)


panel = load_csv("trade_data_processed.csv", dtype={"hs_code": "string"})
recommendations = load_csv(
    "export_recommendations.csv", dtype={"hs_code": "string"}
)
clusters = load_csv("kmeans_clusters.csv", dtype={"hs_code": "string"})
cluster_metrics = load_csv("kmeans_metrics.csv")
scenario_summary = load_csv("consistency_scenario_summary.csv")

st.title("Indonesia Export Market Analytics")
st.caption("Dashboard analitis UN Comtrade 2020-2025")

partners = ["Semua"] + sorted(panel["partner"].dropna().unique())
selected_partner = st.sidebar.selectbox("Negara partner", partners)
flow = st.sidebar.selectbox("Aliran perdagangan", ["export", "import"])
valid_products = sorted(
    panel.loc[panel["quality_status"] == "valid", "product"].dropna().unique()
)
selected_products = st.sidebar.multiselect(
    "Produk", valid_products, default=valid_products[:5]
)

filtered = panel[
    (panel["trade_flow"] == flow)
    & (panel["quality_status"] == "valid")
].copy()
if selected_partner != "Semua":
    filtered = filtered[filtered["partner"] == selected_partner]
if selected_products:
    filtered = filtered[filtered["product"].isin(selected_products)]

valid = panel[
    (panel["quality_status"] == "valid")
    & (panel["partner"].eq(selected_partner) if selected_partner != "Semua" else True)
    & (panel["product"].isin(selected_products) if selected_products else True)
]
missing = panel[
    (panel["quality_status"] == "missing")
    & (panel["partner"].eq(selected_partner) if selected_partner != "Semua" else True)
    & (panel["product"].isin(selected_products) if selected_products else True)
]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Baris valid", f"{len(valid):,}")
col2.metric("Baris missing", f"{len(missing):,}")
col3.metric("HS4 tersedia", valid["hs_code"].nunique())
col4.metric(f"Nilai {flow} sesuai filter", f"USD {filtered['trade_value'].sum():,.0f}")

st.subheader("Ringkasan kinerja perdagangan")
if filtered.empty:
    st.warning("Tidak ada data valid untuk filter yang dipilih.")
else:
    summary = (
        filtered.groupby(["year", "partner"], as_index=False)["trade_value"]
        .sum()
        .rename(columns={"trade_value": "Nilai perdagangan"})
    )
    st.line_chart(
        summary.pivot(index="year", columns="partner", values="Nilai perdagangan")
    )

flow_comparison = (
    valid.groupby(["year", "trade_flow"], as_index=False)["trade_value"]
    .sum()
)
if not flow_comparison.empty:
    st.subheader("Perbandingan ekspor dan impor")
    st.line_chart(
        flow_comparison.pivot(
            index="year", columns="trade_flow", values="trade_value"
        )
    )

st.subheader("Tren perdagangan per produk dan negara")
trend = filtered.groupby(["year", "partner", "product"], as_index=False)[
    "trade_value"
].sum()
if not trend.empty:
    chart = trend.assign(
        seri=trend["partner"].astype(str) + " - " + trend["product"].astype(str)
    )
    st.line_chart(chart.pivot(index="year", columns="seri", values="trade_value"))
    st.dataframe(trend, use_container_width=True)

st.subheader("Analisis potensi ekspor")
st.dataframe(
    recommendations[
        [
            "rank",
            "partner",
            "hs_code",
            "product",
            "potential_score",
            "latest_value",
            "cagr",
            "growth_consistency",
            "completeness",
            "status",
        ]
    ],
    use_container_width=True,
)

st.subheader("Hasil K-Means")
st.write(
    f"Model terbaik: k={int(cluster_metrics.iloc[0]['k'])}; "
    f"silhouette={cluster_metrics.iloc[0]['silhouette']:.4f}; "
    f"inertia={cluster_metrics.iloc[0]['inertia']:.2f}"
)
cluster_counts = clusters.groupby("cluster", as_index=False).size()
st.bar_chart(cluster_counts.set_index("cluster")["size"])
st.dataframe(clusters, use_container_width=True)

st.subheader("Rekomendasi prioritas")
for _, row in recommendations.head(5).iterrows():
    with st.expander(
        f"{row['rank']}. {row['partner']} - HS {row['hs_code']} "
        f"{row['product']} ({row['potential_score']:.2f})"
    ):
        st.write(row["reason"])
        st.write(row["risk"])
        st.write(f"Status: {row['status']}")

st.subheader("Uji konsistensi")
st.dataframe(scenario_summary, use_container_width=True)

st.subheader("Asisten analisis")
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

question = st.chat_input("Tanyakan skor, peringkat, atau alasan rekomendasi")
if question:
    answer = answer_question(question, recommendations)
    st.session_state.chat_history.append((question, answer))

for old_question, old_answer in st.session_state.chat_history:
    with st.chat_message("user"):
        st.write(old_question)
    with st.chat_message("assistant"):
        st.write(old_answer)
