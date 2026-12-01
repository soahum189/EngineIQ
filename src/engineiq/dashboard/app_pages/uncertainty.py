"""Page 3: Uncertainty (Axis 2) — conformal coverage, label ceiling, calibration, LightGBM fix."""
from __future__ import annotations

from functools import partial

import streamlit as st

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui

ui.show_permanent_banner()

unc_res = ui.cached_csv("results/phase6/uncertainty_table.csv")
three_res = ui.cached_csv("results/phase12/three_axis.csv")
cal_res = ui.cached_csv("results/phase6/calibration_curve.csv")
above_res = ui.cached_csv("results/paper/test_coverage_above_cap.csv")
counts_res = ui.cached_csv("results/paper/counts.csv")
bucket_res = ui.cached_csv("results/paper/raw_coverage_by_bucket.csv")
lgbm_q_res = ui.cached_csv("results/paper/lgbm_quantile_check.csv")
lgbm_it_res = ui.cached_csv("results/paper/lgbm_best_iterations.csv")

st.subheader("90% prediction intervals before and after split-conformal widening")
if three_res.ok:
    tdf = three_res.data[
        [
            "dataset",
            "model",
            "picp_before_val_heldout",
            "picp_val_heldout",
            "picp_before_test_raw",
            "picp_test_raw",
            "picp_before_test_capped",
            "picp_test_capped",
            "mpiw_before",
            "mpiw_after",
        ]
    ]
    ui.show_table(
        tdf,
        csv_filename="uncertainty_summary_90.csv",
        alt_text="90% interval coverage before and after conformal widening across splits, plus mean width",
        key="unc_three_axis",
    )
else:
    ui.show_load_error(three_res)

if unc_res.ok:
    udf = unc_res.data
    sel_level = st.segmented_control(
        "Interval level filter (uncertainty_table.csv)",
        sorted(udf["level"].unique().tolist()),
        default=0.90 if 0.90 in udf["level"].unique() else sorted(udf["level"].unique().tolist())[0],
        key="unc_lvl",
    )
    ui.show_table(
        udf[udf["level"] == sel_level],
        csv_filename=f"uncertainty_table_level_{sel_level}.csv",
        alt_text="Full uncertainty table by dataset, model, split, and coverage level",
        key=f"unc_full_{sel_level}",
    )
else:
    ui.show_load_error(unc_res)

st.subheader("The label-ceiling effect: raw vs capped test coverage")
if counts_res.ok:
    cdf = counts_res.data
    parts = [f"{r['dataset']}: {int(r['n_test_above_cap'])} of {int(r['n_test_engines'])} test engines above cap 125 (max {int(r['max_test_rul'])})" for _, r in cdf.iterrows()]
    st.markdown("**Dataset ceiling counts (`counts.csv`):** " + " · ".join(parts))

if three_res.ok:
    datasets = sorted(three_res.data["dataset"].unique().tolist())
    cols = st.columns(len(datasets))
    for col, ds in zip(cols, datasets, strict=True):
        with col:
            ui.show_chart(
                ch.label_ceiling_altair(three_res.data, ds),
                partial(ch.label_ceiling_png, three_res.data, ds),
                png_filename=f"{ds}_label_ceiling_coverage.png",
                alt_text=f"Grouped bar chart comparing raw vs capped 90% test coverage on {ds}",
                what_this_shows=f"On {ds}, conformal coverage against capped labels is near 0.90, showing that the raw-test shortfall comes mainly from engines above the 125-cycle cap.",
                key=f"lbl_ceil_{ds}",
            )

c1, c2 = st.columns(2)
with c1:
    st.markdown("**Test coverage on engines above cap 125**")
    if above_res.ok:
        ui.show_table(
            above_res.data,
            csv_filename="test_coverage_above_cap.csv",
            alt_text="Coverage on test engines whose true RUL exceeds 125 cycles",
            key="above_cap_tbl",
        )
    else:
        ui.show_load_error(above_res)
with c2:
    st.markdown("**Dataset counts (`counts.csv`)**")
    if counts_res.ok:
        ui.show_table(
            counts_res.data,
            csv_filename="counts.csv",
            alt_text="Dataset window counts, cap fractions, and test ceiling counts",
            key="counts_tbl",
        )
    else:
        ui.show_load_error(counts_res)

st.subheader("Calibration curves and raw coverage by RUL bucket")
if cal_res.ok:
    cal_df = cal_res.data
    cal_ds = st.segmented_control("Dataset", sorted(cal_df["dataset"].unique().tolist()), default="FD001", key="cal_ds") or "FD001"
    cal_split = st.segmented_control("Split", sorted(cal_df["split"].unique().tolist()), default="test_raw", key="cal_split") or "test_raw"
    c_left, c_right = st.columns(2)
    with c_left:
        ui.show_chart(
            ch.calibration_curve_altair(cal_df, cal_ds, cal_split),
            partial(ch.calibration_curve_png, cal_df, cal_ds, cal_split),
            png_filename=f"calibration_{cal_ds}_{cal_split}.png",
            alt_text=f"Pre-conformal calibration curves on {cal_ds} {cal_split}",
            what_this_shows="Raw interval coverage before conformal widening falls well below the nominal diagonal.",
            key=f"cal_chart_{cal_ds}_{cal_split}",
        )
    with c_right:
        ui.show_saved_figure(
            f"results/phase6/calibration_{cal_ds}.png",
            caption=f"Saved Phase 6 calibration plot ({cal_ds})",
            alt_text=f"Saved Phase 6 calibration figure for {cal_ds}",
            what_this_shows="Saved Phase 6 comparison of before vs after conformal widening across levels.",
            key=f"cal_saved_{cal_ds}",
        )
else:
    ui.show_load_error(cal_res)

if bucket_res.ok:
    st.markdown("**Raw coverage by RUL bucket (`raw_coverage_by_bucket.csv`)**")
    ui.show_table(
        bucket_res.data,
        csv_filename="raw_coverage_by_bucket.csv",
        alt_text="Pre-conformal interval coverage and width grouped by true RUL bucket",
        key="raw_cov_bucket",
    )
else:
    ui.show_load_error(bucket_res)

st.subheader("LightGBM quantile bug fix")
st.info(
    "Because roughly 30%–44% of training windows sit at the 125-cycle cap, LightGBM's default "
    "boosting initialization caused upper-quantile heads (0.90, 0.95, 0.975) to stop at iteration 1 "
    "and predict exactly 125. Variant A (`boost_from_average=False`) starts boosting at 0, fixing the "
    "bug based on validation pinball loss. All earlier LightGBM interval numbers are invalid and excluded.",
    title="Why LightGBM uses boost_from_average=False",
    icon=":material/info:",
)
c_q1, c_q2 = st.columns(2)
with c_q1:
    if lgbm_q_res.ok:
        ui.show_table(
            lgbm_q_res.data,
            csv_filename="lgbm_quantile_check.csv",
            alt_text="LightGBM quantile diagnostic comparing default vs boost_from_average=False",
            key="lgbm_q_tbl",
        )
    else:
        ui.show_load_error(lgbm_q_res)
with c_q2:
    if lgbm_it_res.ok:
        ui.show_table(
            lgbm_it_res.data,
            csv_filename="lgbm_best_iterations.csv",
            alt_text="Best boosting iterations per LightGBM quantile head",
            key="lgbm_it_tbl",
        )
    else:
        ui.show_load_error(lgbm_it_res)
