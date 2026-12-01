"""Page 2: Accuracy (Axis 1) — RMSE, NASA score, paired tests, buckets, and figures."""
from __future__ import annotations

from functools import partial

import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui

ui.show_permanent_banner()
st.info(ui.NO_WINNER_NOTICE, title="Axis 1 verdict", icon=":material/info:")

acc_res = ui.cached_csv("results/phase5/accuracy_table.csv")
pair_res = ui.cached_csv("results/phase5/pairwise_tests.csv")
verdict_res = ui.cached_csv("results/phase12/axis1_verdicts.csv")
bucket_res = ui.cached_csv("results/paper/test_error_by_bucket.csv")

if not acc_res.ok:
    ui.show_load_error(acc_res)
    st.stop()

acc_df = acc_res.data

c1, c2 = st.columns(2)
datasets = sorted(acc_df["dataset"].unique().tolist())
splits = ["test_raw", "test_capped", "val"]
available_splits = [s for s in splits if s in acc_df["split"].unique()] or sorted(acc_df["split"].unique())
sel_ds = c1.pills("Dataset filter", datasets, selection_mode="multi", default=datasets, key="acc_ds")
sel_split = c2.segmented_control("Split filter", available_splits, default=available_splits[0], key="acc_split") or available_splits[0]

filtered = acc_df[acc_df["dataset"].isin(sel_ds or datasets) & (acc_df["split"] == sel_split)]

st.subheader("Model accuracy summary")
ui.show_table(
    filtered,
    csv_filename=f"accuracy_{sel_split}.csv",
    alt_text="Model accuracy table showing RMSE mean, standard deviation, 95% confidence intervals, and NASA score",
    key=f"acc_table_{sel_split}",
)

st.subheader("Official test RMSE (raw labels) with 95% engine-bootstrap CI")
raw_df = acc_df[acc_df["split"] == "test_raw"]
chart_cols = st.columns(len(datasets))
for col, ds in zip(chart_cols, datasets, strict=True):
    sub = raw_df[raw_df["dataset"] == ds]
    with col:
        ui.show_chart(
            ch.accuracy_ci_altair(sub, f"{ds}: Test raw RMSE (95% CI)"),
            partial(ch.accuracy_ci_png, sub, f"{ds}: Test raw RMSE (95% CI)"),
            png_filename=f"{ds}_test_raw_rmse_ci.png",
            alt_text=f"Bar chart of {ds} official test RMSE with 95% confidence intervals across all four models",
            what_this_shows=f"Mean official test RMSE in cycles and 95% engine-bootstrap CI on {ds}; overlapping intervals mean no model separates from the others.",
            key=f"acc_ci_{ds}",
        )

st.subheader("Paired engine-bootstrap tests")
if verdict_res.ok:
    vdf = verdict_res.data
    test_v = vdf[vdf["split"].isin(["test_raw", "test_capped"])]
    n_dist_test = int(test_v["distinguishable"].sum())
    n_pairs_test = int(len(test_v) * 6) if "pairs" not in test_v.columns else int(test_v["pairs"].sum())
    n_dist_val = int(vdf[vdf["split"] == "val"]["distinguishable"].sum())
    n_pairs_val = int(vdf[vdf["split"] == "val"]["pairs"].sum())
    st.markdown(
        f"**Summary from `axis1_verdicts.csv`:** Test sets: **{n_dist_test} of {n_pairs_test}** pairs distinguishable "
        f"(validation set: {n_dist_val} of {n_pairs_val} pairs distinguishable)."
    )
    ui.show_table(
        vdf,
        csv_filename="axis1_verdicts.csv",
        alt_text="Summary of distinguishable model pairs by dataset and split",
        key="axis1_verdicts",
    )
else:
    ui.show_load_error(verdict_res)

if pair_res.ok:
    pdf = pair_res.data
    pair_filtered = pdf[pdf["dataset"].isin(sel_ds or datasets) & (pdf["split"] == sel_split)]
    ui.show_table(
        pair_filtered,
        csv_filename=f"pairwise_tests_{sel_split}.csv",
        alt_text="Pairwise engine-bootstrap RMSE differences and verdicts",
        key=f"pairwise_{sel_split}",
    )
else:
    ui.show_load_error(pair_res)

st.subheader("Official test error by true RUL bucket")
if bucket_res.ok:
    bdf = bucket_res.data[bucket_res.data["dataset"].isin(sel_ds or datasets)]
    ui.show_table(
        bdf,
        csv_filename="test_error_by_bucket.csv",
        alt_text="Mean signed error and RMSE by true RUL bucket on official test engines",
        key="test_error_buckets",
    )
else:
    ui.show_load_error(bucket_res)

st.subheader("Saved diagnostic figures (Phase 5)")
fig_ds = st.segmented_control("Figure dataset", datasets, default=datasets[0], key="acc_fig_ds") or datasets[0]
fig_specs = [
    ("error_vs_rul_test.png", "Error vs true RUL (official test)", "Shows the arch-shaped error structure across true RUL values."),
    ("scatter_test.png", "Predicted vs true RUL (official test)", "Compares predictions against the diagonal ideal line and shows the 125-cycle cap."),
    ("residuals_val.png", "Validation residuals histogram", "Distribution of predicted minus true RUL on held-out validation windows."),
    ("trajectories_val.png", "Validation engine RUL trajectories", "Cycle-by-cycle RUL predictions on five held-out validation engines."),
]
c_left, c_right = st.columns(2)
for idx, (suffix, title, what) in enumerate(fig_specs):
    target_col = c_left if idx % 2 == 0 else c_right
    with target_col:
        ui.show_saved_figure(
            f"results/phase5/figures/{fig_ds}_{suffix}",
            caption=f"{fig_ds}: {title}",
            alt_text=f"{fig_ds} {title}",
            what_this_shows=what,
            key=f"fig_{fig_ds}_{suffix}",
        )
