"""Verification page: source file paths and modification timestamps for every key number."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from engineiq.dashboard import components as ui
from engineiq.dashboard import data_access as da

ui.show_permanent_banner()

st.markdown(
    "Every number displayed in EngineIQ is loaded directly from saved files under `results/`, `configs/`, and `data/`. "
    "This page lists each source file's path, existence check, UTC modification timestamp, and byte size."
)

rows = da.verify_all_ui_files()
vdf = pd.DataFrame(rows)

n_total = len(vdf)
n_ok = int(vdf["exists"].sum())
n_missing = n_total - n_ok

with st.grid(3, gap="medium"):
    st.metric("Tracked source files", n_total, border=True, height="stretch")
    st.metric("Present", n_ok, border=True, height="stretch")
    st.metric("Missing", n_missing, border=True, height="stretch")

if n_missing > 0:
    st.error(f"{n_missing} required source file(s) are missing. See rows with exists=False below.")
else:
    st.success("All required UI source files exist and are readable.", icon=":material/check_circle:")

st.subheader("Key metric source provenance")
key_sources = [
    ("Accuracy table (RMSE, CI, NASA score)", "results/phase5/accuracy_table.csv"),
    ("Pairwise bootstrap verdicts", "results/phase5/pairwise_tests.csv"),
    ("Three-axis headline summary", "results/phase12/three_axis.csv"),
    ("Uncertainty & conformal coverage", "results/phase6/uncertainty_table.csv"),
    ("Calibration curve data", "results/phase6/calibration_curve.csv"),
    ("Relevance study summary (Axis 3)", "results/phase11/relevance_summary.csv"),
    ("Axis 3 automatic summary", "results/phase11/axis3_summary.csv"),
    ("Phase 10 explanation summary", "results/phase10/summary.csv"),
    ("Retrieval metrics (Phase 9)", "results/phase9/retrieval_metrics.csv"),
    ("Knowledge base stats (Phase 8)", "results/phase8/kb_stats.json"),
]
key_rows = []
for label, rel in key_sources:
    p = da.REPO_ROOT / rel
    key_rows.append({
        "metric_group": label,
        "source_path": str(p),
        "exists": p.exists(),
        "last_modified_utc": da.file_mtime_iso(p) or "missing",
    })
ui.show_table(
    pd.DataFrame(key_rows),
    csv_filename="key_metrics_provenance.csv",
    alt_text="Source file paths and timestamps for key accuracy, coverage, and relevance metrics",
    key="key_prov_tbl",
)

st.subheader("Complete file verification table")
ui.show_table(
    vdf,
    csv_filename="all_ui_files_verification.csv",
    alt_text="Verification status and timestamps for all UI source files",
    key="all_prov_tbl",
)
