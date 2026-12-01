"""Phase 6: interval quality for every run, BEFORE any recalibration (Axis 2).

Neural models: MC Dropout, Gaussian interval = mean +/- z * std.
LightGBM: quantile heads (lower/upper quantile pair per level).

Usage: python -m engineiq.evaluation.run_uncertainty
"""
from __future__ import annotations

from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from scipy.stats import norm

from engineiq.config import load_settings
from engineiq.data.prepare import prepare_dataset
from engineiq.evaluation.uncertainty import mc_dropout_predict
from engineiq.models.factory import build_model
from engineiq.models.gbm import engineer_features

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]
COLORS = {"lstm": "tab:blue", "gru": "tab:orange", "cnn_lstm": "tab:green", "lightgbm": "tab:red"}
GRID = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]  # neural calibration curve
CRIT = 30.0


def interval_metrics(y: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> dict[str, float]:
    inside = (y >= lo) & (y <= hi)
    crit = y < CRIT
    width = hi - lo
    return {
        "picp": float(inside.mean()),
        "mpiw": float(width.mean()),
        "picp_crit": float(inside[crit].mean()) if crit.any() else float("nan"),
        "mpiw_crit": float(width[crit].mean()) if crit.any() else float("nan"),
        "n_crit": int(crit.sum()),
    }


def gaussian_interval(center: np.ndarray, std: np.ndarray, level: float):
    z = norm.ppf(0.5 + level / 2.0)
    return center - z * std, center + z * std


def lgbm_interval(bundle: dict, F: np.ndarray, level: float):
    a = round((1 - level) / 2, 4)
    b = round(1 - (1 - level) / 2, 4)
    lo = bundle["quantiles"][a].predict(F)
    hi = bundle["quantiles"][b].predict(F)
    return np.minimum(lo, hi), np.maximum(lo, hi)  # guard against quantile crossing


def main() -> None:
    cfg = load_settings()
    cap = cfg.data.rul_cap
    passes = int(cfg.uncertainty["mc_passes"])
    levels = [float(x) for x in cfg.uncertainty["levels"]]
    out = Path(cfg.paths.results) / "phase6"
    (out / "predictions").mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    curve_rows: list[dict] = []

    for dataset in cfg.data.subsets:
        prep = prepare_dataset(dataset, cfg, save=False)
        nfeat = len(prep.features)
        sources = {"val": prep.X_val, "test": prep.X_test}
        splits = [
            ("val", "val", prep.y_val),
            ("test_raw", "test", prep.y_test_raw),
            ("test_capped", "test", prep.y_test_capped),
        ]
        for model in MODELS:
            lv_needed = levels if model == "lightgbm" else sorted(set(levels) | set(GRID))
            for seed in cfg.training_seeds:
                run_dir = Path(cfg.paths.models) / dataset / model / str(seed)
                center: dict[str, np.ndarray] = {}
                std: dict[str, np.ndarray] = {}
                iv: dict[tuple[str, float], tuple[np.ndarray, np.ndarray]] = {}

                if model == "lightgbm":
                    bundle = joblib.load(run_dir / "model.joblib")
                    for src, X in sources.items():
                        F = engineer_features(X)
                        center[src] = bundle["point"].predict(F)
                        std[src] = np.full(len(X), np.nan)
                        for lv in lv_needed:
                            iv[(src, lv)] = lgbm_interval(bundle, F, lv)
                else:
                    net = build_model(model, nfeat, cfg.models)
                    net.load_state_dict(torch.load(run_dir / "model.pt", weights_only=True))
                    for src, X in sources.items():
                        mean, sd, _ = mc_dropout_predict(net, X, cap, passes, seed=seed)
                        center[src], std[src] = mean, sd
                        for lv in lv_needed:
                            iv[(src, lv)] = gaussian_interval(mean, sd, lv)

                arrays: dict[str, np.ndarray] = {}
                for src in sources:
                    arrays[f"center_{src}"] = center[src]
                    arrays[f"std_{src}"] = std[src]
                    for lv in levels:
                        lo, hi = iv[(src, lv)]
                        arrays[f"lo_{src}_{int(round(lv * 100))}"] = lo
                        arrays[f"hi_{src}_{int(round(lv * 100))}"] = hi
                np.savez_compressed(out / "predictions" / f"{dataset}_{model}_{seed}.npz", **arrays)

                base = {"dataset": dataset, "model": model, "seed": seed}
                for split, src, y in splits:
                    for lv in levels:
                        lo, hi = iv[(src, lv)]
                        rows.append({**base, "split": split, "level": lv,
                                     **interval_metrics(y, lo, hi)})
                    for lv in lv_needed:
                        lo, hi = iv[(src, lv)]
                        curve_rows.append({**base, "split": split, "nominal": lv,
                                           "empirical": float(((y >= lo) & (y <= hi)).mean())})
            print("done", dataset, model, flush=True)

    per = pd.DataFrame(rows)
    per.to_csv(out / "per_run_uncertainty.csv", index=False)
    curve = pd.DataFrame(curve_rows)
    curve.to_csv(out / "calibration_curve.csv", index=False)

    agg = per.groupby(["dataset", "model", "split", "level"]).agg(
        picp_mean=("picp", "mean"), picp_std=("picp", "std"),
        mpiw_mean=("mpiw", "mean"), mpiw_std=("mpiw", "std"),
        picp_crit_mean=("picp_crit", "mean"), mpiw_crit_mean=("mpiw_crit", "mean"),
    ).reset_index()
    agg["coverage_minus_nominal"] = agg["picp_mean"] - agg["level"]
    agg.to_csv(out / "uncertainty_table_raw.csv", index=False)

    per["abs_gap"] = (per["picp"] - per["level"]).abs()
    cal = per.groupby(["dataset", "model", "split", "seed"])["abs_gap"].mean().reset_index()
    cal_err = cal.groupby(["dataset", "model", "split"])["abs_gap"].agg(["mean", "std"]).reset_index()
    cal_err.columns = ["dataset", "model", "split", "calib_error_mean", "calib_error_std"]
    cal_err.to_csv(out / "calibration_error_raw.csv", index=False)

    # calibration plots (validation windows, mean over seeds)
    for dataset in cfg.data.subsets:
        fig, axes = plt.subplots(1, 4, figsize=(18, 4.5), sharex=True, sharey=True)
        for ax, m in zip(axes, MODELS):
            c = curve[(curve.dataset == dataset) & (curve.model == m) & (curve.split == "val")]
            c = c.groupby("nominal")["empirical"].mean().reset_index()
            ax.plot([0, 1], [0, 1], "k--", lw=1, label="perfect")
            ax.plot(c["nominal"], c["empirical"], "o-", color=COLORS[m], label="empirical")
            ax.set_title(m)
            ax.set_xlabel("nominal coverage")
        axes[0].set_ylabel("empirical coverage")
        axes[0].legend()
        fig.suptitle(f"{dataset}: calibration, validation windows, raw intervals (mean over 5 seeds)")
        fig.tight_layout()
        fig.savefig(out / f"calibration_{dataset}.png", dpi=130)
        plt.close(fig)

    pd.set_option("display.width", 220)
    cols = ["dataset", "model", "level", "picp_mean", "picp_std", "mpiw_mean",
            "picp_crit_mean", "mpiw_crit_mean"]
    for split in ("val", "test_raw"):
        print(f"\n=== {split}: PICP / MPIW at 80/90/95% (mean over 5 seeds) ===")
        print(agg[agg.split == split][cols].round(3).to_string(index=False))
    print("\n=== calibration error (mean |coverage - nominal| over 3 levels) ===")
    print(cal_err[cal_err.split.isin(["val", "test_raw"])].round(3).to_string(index=False))

    print("\n=== STATEMENT (90% level) ===")
    for split in ("val", "test_raw"):
        for _, r in agg[(agg.split == split) & (agg.level == 0.9)].iterrows():
            gap = r["coverage_minus_nominal"]
            word = ("OVERCONFIDENT (intervals too narrow)" if gap < -0.02
                    else "UNDERCONFIDENT (intervals too wide)" if gap > 0.02
                    else "roughly calibrated")
            print(f"{split:9s} {r['dataset']} {r['model']:9s} coverage={r['picp_mean']:.3f} -> {word}")
    print("\nSaved to", out)


if __name__ == "__main__":
    main()