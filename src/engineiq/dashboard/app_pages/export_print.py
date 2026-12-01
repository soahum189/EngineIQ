"""Page 9: Export and print — bulk ZIP download, CSV/PNG index, and quick links."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from engineiq.dashboard import components as ui
from engineiq.dashboard import data_access as da

ui.show_permanent_banner()

st.subheader("Download all results as one ZIP")
st.markdown(
    "Packages all CSV tables and PNG figures under `results/`, plus `RESULTS.md` and `LIMITATIONS.md`, "
    "into a single archive for offline review or viva submission."
)
zip_bytes = ui.cached_zip_bytes()
st.download_button(
    "Download all results as ZIP",
    data=zip_bytes,
    file_name=f"engineiq_results_{date.today().isoformat()}.zip",
    mime="application/zip",
    type="primary",
    icon=":material/download:",
    key="download_all_zip",
)

st.subheader("Individual CSV & PNG index")
st.caption("Every table and chart on each page also has its own Download CSV / Download PNG button directly underneath it.")
rows = da.verify_all_ui_files()
idx_df = pd.DataFrame(rows)[["label", "rel_path", "exists", "mtime_utc", "size_bytes"]]
ui.show_table(
    idx_df,
    csv_filename="results_file_inventory.csv",
    alt_text="Inventory of all EngineIQ CSV, JSON, Markdown, and PNG result files",
    key="export_inventory_tbl",
)

st.subheader("Quick navigation")
c1, c2 = st.columns(2)
with c1:
    st.page_link("app_pages/printable_summary.py", label="Open one-page printable summary", icon=":material/print:")
with c2:
    st.page_link("app_pages/verification.py", label="Open source-file verification page", icon=":material/verified:")
