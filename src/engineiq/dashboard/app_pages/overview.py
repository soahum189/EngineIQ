"""Page 1: Overview — project summary, research question, status cards, and RESULTS.md."""
from __future__ import annotations

import streamlit as st

from engineiq.dashboard import components as ui

ui.show_permanent_banner()

st.markdown(
    "EngineIQ evaluates explainable remaining-useful-life (RUL) prediction on simulated "
    "NASA C-MAPSS turbofan engines (FD001 and FD003). It compares four predictors "
    "(LSTM, GRU, CNN-LSTM, LightGBM) with calibrated 90% intervals, sensor attribution, "
    "and retrieval-augmented LLM explanations checked by a rule-based validator (R1–R7)."
)

with st.container(border=True):
    st.subheader("Research question")
    st.markdown(
        "Does the most accurate model also give the most trustworthy uncertainty and the "
        "most useful explanations, or do these favor different models?"
    )

cfg_res = ui.cached_yaml("configs/base.yaml")
runs_res = ui.cached_csv("results/phase5/per_run_metrics.csv")

n_models: int | str = len(cfg_res.data.get("models", {})) if cfg_res.ok else "—"
n_subsets: int | str = len(cfg_res.data.get("data", {}).get("subsets", [])) if cfg_res.ok else "—"
n_seeds: int | str = len(cfg_res.data.get("training_seeds", [])) if cfg_res.ok else "—"
n_runs: int | str
if runs_res.ok:
    test_raw_runs = runs_res.data[runs_res.data["split"] == "test_raw"]
    n_runs = int(len(test_raw_runs))
else:
    n_runs = "—"

with st.grid(4, gap="medium"):
    st.metric("Models", n_models, border=True, height="stretch")
    st.metric("Subsets", n_subsets, border=True, height="stretch")
    st.metric("Seeds per model", n_seeds, border=True, height="stretch")
    st.metric("Evaluated runs", n_runs, border=True, height="stretch")

st.subheader("Key findings (from RESULTS.md)")
results_md = ui.cached_text("RESULTS.md")
if results_md.ok:
    st.markdown(results_md.data)
else:
    ui.show_load_error(results_md)
