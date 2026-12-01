"""Page 7: Relevance study (Axis 3) — summary plots, tables, and editable 40-pair labels."""
from __future__ import annotations

import subprocess
import sys
from functools import partial

import pandas as pd
import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui
from engineiq.dashboard import data_access as da

ui.show_permanent_banner()
st.warning(ui.RELEVANCE_NOTICE, title="Relevance annotation caveat", icon=":material/warning:")

rel_res = ui.cached_csv("results/phase11/relevance_summary.csv")
a3_sum_res = ui.cached_csv("results/phase11/axis3_summary.csv")
a3_pair_res = ui.cached_csv("results/phase11/axis3_paired.csv")
a3_ov_res = ui.cached_csv("results/phase11/axis3_overlap.csv")

st.subheader("Relevance evaluation summary (`relevance_summary.csv`)")
if rel_res.ok:
    rdf = rel_res.data
    with st.container(horizontal=True, vertical_alignment="bottom"):
        sel_metric = st.segmented_control(
            "Metric",
            sorted(rdf["metric"].unique().tolist()),
            default="mean_label",
            key="rel_metric",
        ) or "mean_label"
        default_ds = "all" if "all" in rdf["dataset"].unique() else sorted(rdf["dataset"].unique().tolist())[0]
        sel_ds = st.segmented_control(
            "Scope / Dataset",
            sorted(rdf["dataset"].unique().tolist()),
            default=default_ds,
            key="rel_ds",
        ) or default_ds
    ui.show_chart(
        ch.relevance_ci_altair(rdf, sel_metric, sel_ds),
        partial(ch.relevance_ci_png, rdf, sel_metric, sel_ds),
        png_filename=f"relevance_{sel_ds}_{sel_metric}.png",
        alt_text=f"Bar chart with 95% bootstrap CI for {sel_metric} on {sel_ds}",
        what_this_shows="Wide overlapping bootstrap confidence intervals across models show no statistically distinct relevance winner.",
        key=f"rel_chart_{sel_ds}_{sel_metric}",
    )
    ui.show_table(
        rdf,
        csv_filename="relevance_summary.csv",
        alt_text="Relevance summary with 95% bootstrap confidence intervals",
        key="rel_sum_tbl",
    )
else:
    ui.show_load_error(rel_res)

st.subheader("Automatic Axis 3 retrieval metrics (secondary evidence)")
t1, t2, t3 = st.tabs(["Axis 3 summary", "Paired comparisons", "Model evidence overlap"])
with t1:
    if a3_sum_res.ok:
        ui.show_table(
            a3_sum_res.data,
            csv_filename="axis3_summary.csv",
            alt_text="Automatic Axis 3 metrics per dataset and model",
            key="a3_sum_tbl",
        )
    else:
        ui.show_load_error(a3_sum_res)
with t2:
    if a3_pair_res.ok:
        ui.show_table(
            a3_pair_res.data,
            csv_filename="axis3_paired.csv",
            alt_text="Paired bootstrap differences on automatic Axis 3 metrics",
            key="a3_pair_tbl",
        )
    else:
        ui.show_load_error(a3_pair_res)
with t3:
    if a3_ov_res.ok:
        ui.show_table(
            a3_ov_res.data,
            csv_filename="axis3_overlap.csv",
            alt_text="Mean Jaccard overlap of retrieved evidence between model pairs",
            key="a3_ov_tbl",
        )
    else:
        ui.show_load_error(a3_ov_res)

st.subheader("Edit 40 relevance labels (`data/knowledge_base/relevance_labels.csv`)")
st.caption("Rubric: 0 = irrelevant · 1 = related background · 2 = directly relevant and sufficient to support a claim.")
labels_path = da.REPO_ROOT / "data" / "knowledge_base" / "relevance_labels.csv"
lbl_res = da.read_csv_safe(labels_path, keep_default_na=False)
if not lbl_res.ok:
    ui.show_load_error(lbl_res)
else:
    ldf = lbl_res.data.copy()
    edited_lbl = st.data_editor(
        ldf,
        hide_index=True,
        disabled=["dataset", "model", "unit", "query", "chunk_id", "chunk_text"],
        column_config={
            "label_0_1_2": st.column_config.SelectboxColumn(
                "label_0_1_2",
                options=["", "0", "1", "2", 0, 1, 2],
                required=False,
            ),
            "notes": st.column_config.TextColumn("notes"),
        },
        alt="Editable 40-pair relevance labels table",
        key="rel_editor",
    )
    b1, b2, b3 = st.columns(3)
    if b1.button("Save relevance labels", type="primary", icon=":material/save:", key="save_rel_btn"):
        try:
            _, backup = da.save_relevance_labels(edited_lbl, labels_path)
            st.cache_data.clear()
            msg = f"Saved UTF-8 labels to `{labels_path.relative_to(da.REPO_ROOT)}`."
            if backup is not None:
                msg += f" Created initial backup `{backup.name}`."
            st.success(msg)
        except Exception as exc:
            st.error(f"Could not save relevance_labels.csv: {exc}")

    if b2.button("Re-run relevance evaluation", icon=":material/refresh:", key="rerun_rel_btn"):
        with st.spinner("Running python -m engineiq.rag.eval_relevance..."):
            proc = subprocess.run(
                [sys.executable, "-m", "engineiq.rag.eval_relevance"],
                cwd=str(da.REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            st.cache_data.clear()
            if proc.returncode == 0:
                st.success("Relevance evaluation completed.")
            else:
                st.error(f"Relevance evaluation exited with code {proc.returncode}.")
            st.code((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""), language="text")

    b3.download_button(
        "Download relevance_labels.csv",
        data=edited_lbl.to_csv(index=False).encode("utf-8"),
        file_name="relevance_labels.csv",
        mime="text/csv",
        icon=":material/download:",
        key="dl_rel_csv",
    )
