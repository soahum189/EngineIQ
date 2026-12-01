"""Page 8: Training & reproducibility — training curves, per-run metrics, splits, configs, env."""
from __future__ import annotations

import importlib.metadata
import platform
import sys
from functools import partial

import pandas as pd
import streamlit as st
import yaml

from engineiq.dashboard import charts as ch
from engineiq.dashboard import components as ui
from engineiq.dashboard import data_access as da

ui.show_permanent_banner()

st.subheader("Neural training curves (Phase 4)")
logs = da.list_training_logs(include_smoke=False)
if logs:
    parsed = []
    for p in logs:
        stem = p.stem
        parts = stem.split("_")
        # format: FD001_cnn_lstm_42 or FD001_gru_42
        ds = parts[0]
        seed = int(parts[-1])
        model = "_".join(parts[1:-1])
        parsed.append({"path": p, "dataset": ds, "model": model, "seed": seed})
    meta_df = pd.DataFrame(parsed)

    with st.container(horizontal=True, vertical_alignment="bottom"):
        t_ds = st.segmented_control("Dataset", sorted(meta_df["dataset"].unique().tolist()), default="FD001", key="tr_ds") or "FD001"
        avail_m = [m for m in ["lstm", "gru", "cnn_lstm"] if m in meta_df[meta_df["dataset"] == t_ds]["model"].unique()]
        t_model = st.segmented_control(
            "Neural model",
            avail_m,
            format_func=lambda m: ch.MODEL_LABELS.get(m, m),
            default=avail_m[0],
            key="tr_model",
        ) or avail_m[0]
        avail_seeds = sorted(meta_df[(meta_df["dataset"] == t_ds) & (meta_df["model"] == t_model)]["seed"].unique().tolist())
        sel_seed_val = st.segmented_control("Seed", avail_seeds, default=avail_seeds[0], key="tr_seed")
        t_seed = int(sel_seed_val if sel_seed_val is not None else avail_seeds[0])
    st.caption("Note: LightGBM uses gradient-boosted trees with early stopping (see Uncertainty page `lgbm_best_iterations.csv`) rather than neural epoch logs.")

    match = meta_df[(meta_df["dataset"] == t_ds) & (meta_df["model"] == t_model) & (meta_df["seed"] == t_seed)]
    if len(match):
        log_res = da.read_csv_safe(match.iloc[0]["path"])
        if log_res.ok:
            ui.show_chart(
                ch.training_curve_altair(log_res.data, t_ds, t_model, t_seed),
                partial(ch.training_curve_png, log_res.data, t_ds, t_model, t_seed),
                png_filename=f"training_{t_ds}_{t_model}_{t_seed}.png",
                alt_text=f"Training and validation loss curves for {t_ds} {t_model} seed {t_seed}",
                what_this_shows="Normalized MSE training and validation loss per epoch with early stopping.",
                key=f"tr_curve_{t_ds}_{t_model}_{t_seed}",
            )
            ui.show_table(
                log_res.data,
                csv_filename=f"training_log_{t_ds}_{t_model}_{t_seed}.csv",
                alt_text="Epoch-by-epoch training log",
                key=f"tr_tbl_{t_ds}_{t_model}_{t_seed}",
            )
        else:
            ui.show_load_error(log_res)
else:
    st.info("No training log CSVs found under `results/phase4/training_logs/`.")

st.subheader("Per-run metrics across all seeds and splits")
runs_res = ui.cached_csv("results/phase5/per_run_metrics.csv")
if runs_res.ok:
    ui.show_table(
        runs_res.data,
        csv_filename="per_run_metrics.csv",
        alt_text="Per-seed accuracy metrics for all 40 trained model runs across splits",
        key="per_run_tbl",
    )
else:
    ui.show_load_error(runs_res)

st.subheader("Data setup and engine splits (Phase 3 & counts)")
counts_res = ui.cached_csv("results/paper/counts.csv")
if counts_res.ok:
    ui.show_table(
        counts_res.data,
        csv_filename="counts.csv",
        alt_text="Dataset window counts, cap fractions, and test ceiling counts",
        key="repro_counts",
    )
else:
    ui.show_load_error(counts_res)

sc1, sc2 = st.columns(2)
for col, ds in zip([sc1, sc2], ["FD001", "FD003"], strict=True):
    with col:
        m_res = ui.cached_json(f"results/phase3/split_manifest_{ds}.json")
        if m_res.ok:
            m = m_res.data
            with st.container(border=True):
                st.markdown(f"**{ds} split manifest (seed {m.get('seed')})**")
                st.write(f"Train engines: {len(m.get('train_units', []))} · Validation engines: {len(m.get('val_units', []))} · Features kept: {len(m.get('features', []))}")
                with st.expander(f"{ds} kept features & engine IDs"):
                    st.json(m)
        else:
            ui.show_load_error(m_res)

st.subheader("Model & pipeline configuration (`configs/base.yaml`, read-only)")
cfg_res = ui.cached_yaml("configs/base.yaml")
if cfg_res.ok:
    st.code(yaml.safe_dump(cfg_res.data, sort_keys=False), language="yaml")
else:
    ui.show_load_error(cfg_res)

st.subheader("Runtime environment")
pkgs = ["streamlit", "torch", "lightgbm", "pandas", "numpy", "scipy", "scikit-learn", "altair", "matplotlib", "fastapi", "faiss-cpu", "sentence-transformers", "rank-bm25"]
env_rows = [
    {"item": "Python", "value": sys.version.split()[0]},
    {"item": "Platform", "value": platform.platform()},
]
for pkg in pkgs:
    try:
        ver = importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        ver = "not installed"
    env_rows.append({"item": pkg, "value": ver})
ui.show_table(
    pd.DataFrame(env_rows),
    csv_filename="environment_versions.csv",
    alt_text="Python version, OS platform, and installed package versions",
    key="env_versions_tbl",
)
