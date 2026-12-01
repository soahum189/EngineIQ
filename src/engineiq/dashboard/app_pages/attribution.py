"""Page 4: Attribution — permutation importance, stability, component roll-up, local occlusion."""
from __future__ import annotations

from functools import partial

import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui

ui.show_permanent_banner()

perm_res = ui.cached_csv("results/phase7/permutation_importance.csv")
stab_res = ui.cached_csv("results/phase7/stability.csv")
comp_res = ui.cached_csv("results/phase7/component_importance.csv")
loc_res = ui.cached_csv("results/phase7/local_examples.csv")

st.subheader("Global permutation importance (10 repeats per model & seed)")
if perm_res.ok:
    pdf = perm_res.data
    with st.container(horizontal=True, vertical_alignment="bottom"):
        p_ds = st.segmented_control("Dataset", sorted(pdf["dataset"].unique().tolist()), default="FD001", key="perm_ds") or "FD001"
        p_model = st.segmented_control(
            "Model",
            [m for m in ch.MODEL_ORDER if m in pdf["model"].unique()],
            format_func=lambda m: ch.MODEL_LABELS.get(m, m),
            default="gru",
            key="perm_model",
        ) or "gru"
    ui.show_chart(
        ch.perm_importance_altair(pdf, p_ds, p_model),
        partial(ch.perm_importance_png, pdf, p_ds, p_model),
        png_filename=f"permutation_{p_ds}_{p_model}.png",
        alt_text=f"Horizontal bar chart of top features by permutation RMSE increase for {p_ds} {p_model}",
        what_this_shows="Sensors s11, s9, s12, and s7 dominate across models; operating settings do not appear in the top five.",
        key=f"perm_{p_ds}_{p_model}",
    )
    sub = pdf[(pdf["dataset"] == p_ds) & (pdf["model"] == p_model)]
    ui.show_table(
        sub,
        csv_filename=f"permutation_{p_ds}_{p_model}.csv",
        alt_text="Permutation importance per seed and feature",
        key=f"perm_tbl_{p_ds}_{p_model}",
    )
else:
    ui.show_load_error(perm_res)

st.subheader("Rank stability across models and seeds")
if stab_res.ok:
    sdf = stab_res.data
    c1, c2 = st.columns(2)
    s_ds = c1.segmented_control("Dataset", sorted(sdf["dataset"].unique().tolist()), default="FD001", key="stab_ds") or "FD001"
    s_metric = c2.segmented_control("Metric", ["kendall_tau", "top5_overlap"], default="kendall_tau", key="stab_met") or "kendall_tau"

    left, right = st.columns([1, 1])
    with left:
        ui.show_chart(
            ch.stability_heatmap_altair(sdf, s_ds, s_metric),
            partial(ch.stability_heatmap_png, sdf, s_ds, s_metric),
            png_filename=f"stability_heatmap_{s_ds}_{s_metric}.png",
            alt_text=f"Model-pair rank stability heatmap ({s_metric}) for {s_ds}",
            what_this_shows="Agreement in feature importance rankings between model pairs; neural models agree closely while LightGBM differs more.",
            key=f"stab_hm_{s_ds}_{s_metric}",
        )
    with right:
        ui.show_table(
            sdf[sdf["dataset"] == s_ds],
            csv_filename=f"stability_{s_ds}.csv",
            alt_text="Kendall tau and top-5 overlap across seeds and across models",
            key=f"stab_tbl_{s_ds}",
        )
else:
    ui.show_load_error(stab_res)

st.subheader("Component roll-up (unreviewed mapping)")
st.warning(ui.COMPONENT_MAP_NOTICE, title="Unreviewed sensor-to-component mapping", icon=":material/warning:")
if comp_res.ok:
    ui.show_table(
        comp_res.data,
        csv_filename="component_importance.csv",
        alt_text="Component-level attribution roll-up table",
        key="comp_imp_tbl",
    )
else:
    ui.show_load_error(comp_res)

st.subheader("Local occlusion examples (Phase 7)")
if loc_res.ok:
    ldf = loc_res.data
    c1, c2, c3 = st.columns(3)
    l_ds = c1.segmented_control("Dataset", sorted(ldf["dataset"].unique().tolist()), default="FD001", key="loc_ds")
    l_model = c2.segmented_control(
        "Model",
        [m for m in ch.MODEL_ORDER if m in ldf["model"].unique()],
        format_func=lambda m: ch.MODEL_LABELS.get(m, m),
        default="gru",
        key="loc_model",
    )
    units = sorted(ldf[(ldf["dataset"] == l_ds) & (ldf["model"] == l_model)]["test_unit"].unique().tolist())
    l_unit = c3.selectbox("Example test engine", units, key="loc_unit")
    ex_df = ldf[(ldf["dataset"] == l_ds) & (ldf["model"] == l_model) & (ldf["test_unit"] == l_unit)].sort_values("rank")
    if len(ex_df):
        m1, m2, m3 = st.columns(3)
        m1.metric("Example category", str(ex_df["example"].iloc[0]), border=True)
        m2.metric("Predicted RUL (cycles)", f"{ex_df['pred_rul'].iloc[0]:.1f}", border=True)
        m3.metric("Official true RUL (cycles)", f"{ex_df['true_rul'].iloc[0]:.0f}", border=True)
    ui.show_table(
        ex_df,
        csv_filename=f"local_occlusion_{l_ds}_{l_model}_unit{l_unit}.csv",
        alt_text="Top occlusion sensor effects for the selected example engine",
        key=f"loc_tbl_{l_ds}_{l_model}_{l_unit}",
    )
else:
    ui.show_load_error(loc_res)
