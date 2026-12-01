"""Phase 5: accuracy evaluation (Axis 1).

Usage: python -m engineiq.evaluation.accuracy
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch

from engineiq.config import Settings, load_settings
from engineiq.data.prepare import prepare_dataset
from engineiq.evaluation.metrics import bucketed_rmse, mae, nasa_score, rmse
from engineiq.models.factory import build_model
from engineiq.models.gbm import engineer_features
from engineiq.training.trainer import predict_cycles

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]


def make_predictor(dataset: str, model: str, seed: int, n_features: int, cfg: Settings):
    """Return f(X windows) -> predicted RUL in cycles for one saved run."""
    run_dir = Path(cfg.paths.models) / dataset / model / str(seed)
    if model == "lightgbm":
        bundle = joblib.load(run_dir / "model.joblib")
        return lambda X: bundle["point"].predict(engineer_features(X))
    net = build_model(model, n_features, cfg.models)
    net.load_state_dict(torch.load(run_dir / "model.pt", weights_only=True))
    return lambda X: predict_cycles(net, X, cfg.data.rul_cap)


def unit_sse(units: np.ndarray, y: np.ndarray, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-engine sum of squared errors and window counts (for engine-level bootstrap)."""
    _, inv = np.unique(units, return_inverse=True)
    sse = np.bincount(inv, weights=(p.astype(float) - y.astype(float)) ** 2)
    cnt = np.bincount(inv).astype(float)
    return sse, cnt


def boot_rmse(S: np.ndarray, cnt: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """S: (n_seeds, U) per-engine SSE. idx: (B, U) resampled engine indices.
    Returns (B,) seed-averaged RMSE for each resample."""
    num = S[:, idx].sum(axis=2)      # (n_seeds, B)
    den = cnt[idx].sum(axis=1)       # (B,)
    return np.sqrt(num / den).mean(axis=0)


def main() -> None:
    cfg = load_settings()
    out = Path(cfg.paths.results) / "phase5"
    (out / "predictions").mkdir(parents=True, exist_ok=True)
    B = int(cfg.evaluation["bootstrap_resamples"])
    rng = np.random.RandomState(cfg.seed)

    run_rows: list[dict] = []
    ci_rows: list[dict] = []
    pair_rows: list[dict] = []

    for dataset in cfg.data.subsets:
        prep = prepare_dataset(dataset, cfg, save=False)
        nfeat = len(prep.features)
        test_units = np.arange(len(prep.y_test_raw))
        splits = {
            "val": (prep.units_val, prep.y_val),
            "test_raw": (test_units, prep.y_test_raw),
            "test_capped": (test_units, prep.y_test_capped),
        }
        np.savez_compressed(
            out / "predictions" / f"truth_{dataset}.npz",
            y_val=prep.y_val, units_val=prep.units_val, end_val=prep.end_val,
            y_test_raw=prep.y_test_raw, y_test_capped=prep.y_test_capped,
            test_units=prep.test_units,
        )

        S_store: dict[tuple[str, str], np.ndarray] = {}
        cnt_store: dict[str, np.ndarray] = {}
        for model in MODELS:
            per_split: dict[str, list[np.ndarray]] = {k: [] for k in splits}
            for seed in cfg.training_seeds:
                predict = make_predictor(dataset, model, seed, nfeat, cfg)
                p_val, p_test = predict(prep.X_val), predict(prep.X_test)
                np.savez_compressed(
                    out / "predictions" / f"{dataset}_{model}_{seed}.npz", val=p_val, test=p_test
                )
                for split, (units, y) in splits.items():
                    p = p_val if split == "val" else p_test
                    row = {
                        "dataset": dataset, "model": model, "seed": seed, "split": split,
                        "rmse": rmse(y, p), "mae": mae(y, p),
                        "nasa": nasa_score(y, p) if split != "val" else np.nan,
                    }
                    row.update({f"rmse_{k}": v for k, v in bucketed_rmse(y, p).items()})
                    run_rows.append(row)
                    sse, cnt = unit_sse(units, y, p)
                    per_split[split].append(sse)
                    cnt_store[split] = cnt
            for split in splits:
                S_store[(model, split)] = np.stack(per_split[split])
            print(f"evaluated {dataset} {model}")

        # paired bootstrap: the SAME engine resamples for every model
        for split in splits:
            cnt = cnt_store[split]
            idx = rng.randint(0, len(cnt), size=(B, len(cnt)))
            boots = {m: boot_rmse(S_store[(m, split)], cnt, idx) for m in MODELS}
            for m in MODELS:
                lo, hi = np.percentile(boots[m], [2.5, 97.5])
                ci_rows.append({"dataset": dataset, "model": m, "split": split,
                                "rmse_ci_lo": lo, "rmse_ci_hi": hi, "n_engines": len(cnt)})
            for a, b in combinations(MODELS, 2):
                d = boots[a] - boots[b]
                lo, hi = np.percentile(d, [2.5, 97.5])
                verdict = "distinguishable" if (lo > 0 or hi < 0) else "NOT distinguishable"
                pair_rows.append({
                    "dataset": dataset, "split": split, "model_a": a, "model_b": b,
                    "mean_diff_a_minus_b": float(d.mean()),
                    "ci_lo": lo, "ci_hi": hi, "verdict": verdict,
                })

    runs = pd.DataFrame(run_rows)
    runs.to_csv(out / "per_run_metrics.csv", index=False)

    agg = runs.groupby(["dataset", "model", "split"]).agg(
        rmse_mean=("rmse", "mean"), rmse_std=("rmse", "std"),
        mae_mean=("mae", "mean"), mae_std=("mae", "std"),
        nasa_mean=("nasa", "mean"), nasa_std=("nasa", "std"),
        rmse_0_30=("rmse_0-30", "mean"), rmse_30_100=("rmse_30-100", "mean"),
        rmse_100_125=("rmse_100-125", "mean"),
    ).reset_index()
    table = agg.merge(pd.DataFrame(ci_rows), on=["dataset", "model", "split"])
    table.to_csv(out / "accuracy_table.csv", index=False)
    pairs = pd.DataFrame(pair_rows)
    pairs.to_csv(out / "pairwise_tests.csv", index=False)

    pd.set_option("display.width", 200)
    show = table[table.split == "test_raw"][
        ["dataset", "model", "rmse_mean", "rmse_std", "rmse_ci_lo", "rmse_ci_hi",
         "mae_mean", "nasa_mean", "rmse_0_30"]]
    print("\n=== OFFICIAL TEST SET (raw RUL), mean over 5 seeds, 95% CI by engine ===")
    print(show.round(2).to_string(index=False))
    print("\n=== PAIRWISE (official test, raw RUL) ===")
    pt = pairs[pairs.split == "test_raw"]
    print(pt.drop(columns="split").round(2).to_string(index=False))
    print("\nSaved to", out)


if __name__ == "__main__":
    main()