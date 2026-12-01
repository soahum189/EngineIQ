"""Paper statistics computed only from saved Phase 5/6 outputs.

No retraining and no torch: every input is a file already under results/.
Each number the paper reports that is not already in a results/ table comes from here.

Usage: python -m engineiq.evaluation.paper_stats
Outputs: results/paper/*.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from engineiq.config import load_settings
from engineiq.data.prepare import prepare_dataset

MODELS = ["lstm", "gru", "cnn_lstm", "lightgbm"]
LEVEL = 0.90
TAG = 90
N_REPEATS = 20  # must match evaluation/conformal.py
VAL_BUCKETS = [("<30", 0.0, 30.0), ("30-100", 30.0, 100.0), (">=100", 100.0, np.inf)]
TEST_BUCKETS = [("<30", 0.0, 30.0), ("30-50", 30.0, 50.0), ("50-100", 50.0, 100.0),
                ("100-125", 100.0, 125.0001), (">125", 125.0001, np.inf)]


def conformal_q(lo: np.ndarray, hi: np.ndarray, y: np.ndarray, level: float) -> float:
    """Same rule as evaluation/conformal.py (copied so this module needs no torch)."""
    scores = np.maximum(lo - y, y - hi)
    n = len(scores)
    k = int(np.ceil((n + 1) * level))
    return float(np.sort(scores)[min(k, n) - 1])


def in_bucket(y: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (y >= lo) & (y < hi)


def main() -> None:
    cfg = load_settings()
    res = Path(cfg.paths.results)
    p5, p6 = res / "phase5" / "predictions", res / "phase6" / "predictions"
    out = res / "paper"
    out.mkdir(parents=True, exist_ok=True)
    cap = float(cfg.data.rul_cap)
    seeds = list(cfg.training_seeds)
    rng = np.random.RandomState(cfg.seed)  # replays the conformal.py engine splits exactly

    counts, raw_rows, err_rows, resid_rows, worst_rows, ew_rows, ub_rows = ([] for _ in range(7))
    above_rows, veng_rows = [], []

    for ds in cfg.data.subsets:
        t = np.load(p5 / f"truth_{ds}.npz")
        y_val, units = t["y_val"].astype(float), t["units_val"]
        y_raw = t["y_test_raw"].astype(float)
        test_ids = t["test_units"]
        engines = np.unique(units)
        n_test = len(y_raw)
        prep = prepare_dataset(ds, cfg, save=False)  # rebuilds windows only; writes nothing
        counts.append({"dataset_": ds,
            "n_features": len(prep.features), "n_train_windows": len(prep.y_train),
            "frac_train_windows_at_cap": float((np.asarray(prep.y_train) == cap).mean()),
            "n_test_engines": n_test,
            "n_test_above_cap": int((y_raw > cap).sum()), "n_test_eol_lt30": int((y_raw < 30).sum()),
            "max_test_rul": float(y_raw.max()), "n_val_engines": len(engines),
            "n_val_windows": len(y_val), "frac_val_windows_at_cap": float((y_val == cap).mean()),
            "binomial_se_coverage_p085": float(np.sqrt(0.85 * 0.15 / n_test)),
        })

        splits = []
        for _ in range(N_REPEATS):
            perm = rng.permutation(engines)
            splits.append(np.isin(units, perm[: len(perm) // 2]))

        for model in MODELS:
            preds_test, preds_val = [], []
            for seed in seeds:
                z5 = np.load(p5 / f"{ds}_{model}_{seed}.npz")
                preds_test.append(z5["test"].astype(float))
                preds_val.append(z5["val"].astype(float))
                resid = z5["val"].astype(float) - y_val
                resid_rows.append({"dataset": ds, "model": model, "seed": seed,
                                   "val_resid_mean": float(resid.mean()),
                                   "val_resid_std": float(resid.std(ddof=1))})

                z6 = np.load(p6 / f"{ds}_{model}_{seed}.npz")
                lo_v, hi_v = z6[f"lo_val_{TAG}"], z6[f"hi_val_{TAG}"]
                lo_t, hi_t = z6[f"lo_test_{TAG}"], z6[f"hi_test_{TAG}"]
                inside_raw = (y_val >= lo_v) & (y_val <= hi_v)
                for name, lo, hi in VAL_BUCKETS:
                    m = in_bucket(y_val, lo, hi)
                    raw_rows.append({"dataset": ds, "model": model, "seed": seed, "bucket": name,
                                     "n_windows": int(m.sum()),
                                     "raw_coverage": float(inside_raw[m].mean()),
                                     "raw_width": float((hi_v - lo_v)[m].mean())})

                pooled, eweighted, qs = [], [], []
                for cal in splits:
                    ev = ~cal
                    q = conformal_q(lo_v[cal], hi_v[cal], y_val[cal], LEVEL)
                    qs.append(q)
                    inside = (y_val >= lo_v - q) & (y_val <= hi_v + q)
                    pooled.append(inside[ev].mean())
                    eweighted.append(np.mean([inside[ev & (units == e)].mean()
                                              for e in np.unique(units[ev])]))
                ew_rows.append({"dataset": ds, "model": model, "seed": seed,
                                "val_heldout_pooled_windows": float(np.mean(pooled)),
                                "val_heldout_engine_weighted": float(np.mean(eweighted))})
                above = y_raw > cap
                cov_above = [((y_raw >= lo_t - q) & (y_raw <= hi_t + q))[above].mean() for q in qs]
                above_rows.append({"dataset": ds, "model": model, "seed": seed,
                                   "n_engines_above_cap": int(above.sum()),
                                   "after_coverage_above_cap": float(np.mean(cov_above))})
                ub_rows.append({"dataset": ds, "model": model, "seed": seed,
                                "max_test_upper_raw": float(hi_t.max()),
                                "max_test_upper_after": float(hi_t.max() + np.mean(qs)),
                                "max_test_point": float(z5["test"].max())})

            pv = np.mean(preds_val, axis=0)
            for e in engines:
                m = units == e
                veng_rows.append({"dataset": ds, "model": model, "val_engine": int(e),
                                  "rmse_seed_mean_pred": float(np.sqrt(((pv[m] - y_val[m]) ** 2).mean()))})
            p_mean = np.mean(preds_test, axis=0)  # seed-averaged prediction per test engine
            err = p_mean - y_raw
            for name, lo, hi in TEST_BUCKETS:
                m = in_bucket(y_raw, lo, hi)
                err_rows.append({"dataset": ds, "model": model, "bucket": name,
                                 "n_engines": int(m.sum()),
                                 "mean_signed_error": float(err[m].mean()) if m.any() else np.nan,
                                 "rmse": float(np.sqrt((err[m] ** 2).mean())) if m.any() else np.nan})
            order = np.argsort(-np.abs(err))
            for rank, i in enumerate(order[:10], start=1):
                worst_rows.append({"dataset": ds, "model": model, "rank": rank,
                                   "engine": int(test_ids[i]), "true_rul": float(y_raw[i]),
                                   "pred_seed_mean": float(p_mean[i]), "error": float(err[i])})

    pd.DataFrame(counts).rename(columns={"dataset_": "dataset"}).to_csv(out / "counts.csv", index=False)
    ab = pd.DataFrame(above_rows)
    ab.groupby(["dataset", "model"], sort=False)[["n_engines_above_cap", "after_coverage_above_cap"]] \
      .mean().reset_index().to_csv(out / "test_coverage_above_cap.csv", index=False)
    pd.DataFrame(veng_rows).to_csv(out / "val_engine_rmse.csv", index=False)
    raw = pd.DataFrame(raw_rows)
    raw.to_csv(out / "raw_coverage_by_bucket_per_seed.csv", index=False)
    raw.groupby(["dataset", "model", "bucket"], sort=False)[["n_windows", "raw_coverage", "raw_width"]] \
       .mean().reset_index().to_csv(out / "raw_coverage_by_bucket.csv", index=False)
    pd.DataFrame(err_rows).to_csv(out / "test_error_by_bucket.csv", index=False)
    resid = pd.DataFrame(resid_rows)
    resid.groupby(["dataset", "model"], sort=False)[["val_resid_mean", "val_resid_std"]].mean() \
         .reset_index().to_csv(out / "val_residuals.csv", index=False)
    worst = pd.DataFrame(worst_rows)
    worst.to_csv(out / "worst_test_engines.csv", index=False)
    ov = []
    for ds, g in worst.groupby("dataset", sort=False):
        sets = [set(g[g.model == m].engine) for m in MODELS]
        shared = sorted(set.intersection(*sets))
        ov.append({"dataset": ds, "top_k": 10, "shared_by_all_4_models": " ".join(map(str, shared)),
                   "n_shared": len(shared)})
    pd.DataFrame(ov).to_csv(out / "worst_engine_overlap.csv", index=False)
    ew = pd.DataFrame(ew_rows)
    ew.groupby(["dataset", "model"], sort=False)[
        ["val_heldout_pooled_windows", "val_heldout_engine_weighted"]].mean() \
      .reset_index().to_csv(out / "val_coverage_engine_weighted.csv", index=False)
    ub = pd.DataFrame(ub_rows)
    ub.groupby(["dataset", "model"], sort=False)[
        ["max_test_point", "max_test_upper_raw", "max_test_upper_after"]].mean() \
      .reset_index().to_csv(out / "test_upper_bounds.csv", index=False)
    print("Saved to", out)


if __name__ == "__main__":
    main()
