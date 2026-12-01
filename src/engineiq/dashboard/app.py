"""EngineIQ Streamlit multipage entrypoint.

Run with:
    python tasks.py dashboard
or:
    streamlit run src/engineiq/dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parents[2])
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import streamlit as st

st.set_page_config(
    page_title="EngineIQ",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="auto",
)

pages = {
    "Results & analysis": [
        st.Page(
            "app_pages/overview.py",
            title="Overview",
            icon=":material/home:",
            help="Project summary, research question, status cards, and generated RESULTS.md findings.",
            default=True,
        ),
        st.Page(
            "app_pages/accuracy.py",
            title="Accuracy (Axis 1)",
            icon=":material/analytics:",
            help="RMSE, NASA score, paired bootstrap verdicts, RUL error buckets, and Phase 5 diagnostic plots.",
        ),
        st.Page(
            "app_pages/uncertainty.py",
            title="Uncertainty (Axis 2)",
            icon=":material/shield:",
            help="90% conformal coverage, label-ceiling chart, calibration curves, and LightGBM quantile fix.",
        ),
        st.Page(
            "app_pages/attribution.py",
            title="Attribution",
            icon=":material/hub:",
            help="Permutation importance, rank stability heatmaps, component roll-up, and local occlusion examples.",
        ),
    ],
    "RAG & explanations": [
        st.Page(
            "app_pages/retrieval_kb.py",
            title="Retrieval & KB",
            icon=":material/menu_book:",
            help="Retrieval metrics, paired comparisons, knowledge base statistics, chunk browser, and example retrievals.",
        ),
        st.Page(
            "app_pages/explanations.py",
            title="Explanations",
            icon=":material/chat:",
            help="Live and saved explanations, R1-R7 validator breakdown, prompt history, failures, and human spot-check.",
        ),
        st.Page(
            "app_pages/relevance.py",
            title="Relevance study (Axis 3)",
            icon=":material/fact_check:",
            help="Axis 3 metrics, 40-pair relevance label editor, and re-run evaluation trigger.",
        ),
    ],
    "Reproducibility & export": [
        st.Page(
            "app_pages/training_repro.py",
            title="Training & reproducibility",
            icon=":material/tune:",
            help="Training loss curves, per-run metrics, split manifests, base.yaml config, and environment versions.",
        ),
        st.Page(
            "app_pages/export_print.py",
            title="Export & print",
            icon=":material/download:",
            help="Download all results as one ZIP and access CSV/PNG inventory.",
        ),
        st.Page(
            "app_pages/printable_summary.py",
            title="Printable summary",
            icon=":material/print:",
            help="Clean one-page light printable summary with the headline table and mandatory notices.",
        ),
        st.Page(
            "app_pages/verification.py",
            title="Verification",
            icon=":material/verified:",
            help="Source file paths and UTC timestamps for every key metric displayed in the UI.",
        ),
    ],
}

page = st.navigation(pages, position="sidebar")

with st.sidebar:
    st.caption("EngineIQ · C-MAPSS FD001 & FD003")

st.title(page.title, icon=page.icon)
page.run()
