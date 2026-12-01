"""One-page printable summary: clean light layout, headline table, mandatory notices, and date."""
from __future__ import annotations

from datetime import date

import streamlit as st

from engineiq.dashboard import components as ui

# Print-friendly clean light surface & hide sidebar/nav/buttons when printing
st.html(
    """
    <style>
    @media print {
        [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], button {
            display: none !important;
        }
        body, .stApp { background: #FFFFFF !important; color: #000000 !important; }
    }
    </style>
    """
)

st.caption(f"EngineIQ — One-page printable summary · Date: {date.today().isoformat()}")
st.caption("Tip: Collapse the sidebar (top-left arrow) and use browser Print (Ctrl+P -> Save as PDF) for a single-page handout.")

st.subheader("Mandatory notices")
st.markdown(
    f"- **Prototype:** {ui.PERMANENT_BANNER}\n"
    f"- **Accuracy:** {ui.NO_WINNER_NOTICE}\n"
    f"- **Relevance study:** {ui.RELEVANCE_NOTICE}\n"
    f"- **Explanations:** {ui.EXPLANATION_VALIDATION_NOTICE}"
)

st.subheader("Three-axis headline table (`results/phase12/three_axis.csv`)")
three_res = ui.cached_csv("results/phase12/three_axis.csv")
if three_res.ok:
    df = three_res.data.copy()
    cols = [
        "dataset",
        "model",
        "rmse_test_raw",
        "rmse_test_raw_ci_lo",
        "rmse_test_raw_ci_hi",
        "picp_val_heldout",
        "picp_test_raw",
        "picp_test_capped",
        "mpiw_after",
        "sensor_hit",
        "evidence_overlap",
        "relevance_mean_label",
        "relevance_n_pairs",
    ]
    avail = [c for c in cols if c in df.columns]
    view = df[avail].round(3)
    st.table(view)
    st.download_button(
        "Download headline CSV",
        data=view.to_csv(index=False).encode("utf-8"),
        file_name="engineiq_headline_summary.csv",
        mime="text/csv",
        icon=":material/download:",
        key="print_headline_csv",
    )
else:
    ui.show_load_error(three_res)
